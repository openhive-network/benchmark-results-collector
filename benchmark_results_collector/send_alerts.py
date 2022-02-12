from __future__ import annotations

import argparse
import asyncio
from decimal import Decimal
from enum import Enum
import logging
from pathlib import Path
import sys
from time import perf_counter
from typing import Final, Optional, Sequence

import requests
from rocketchat_API.rocketchat import RocketChat

from benchmark_results_collector.private.db_adapter import Db
from benchmark_results_collector.private.logger import logger_setup
from benchmark_results_collector.private.smtp_adapter import SMTP

DEFAULT_DOWNLOAD_PATH: Final[Path] = Path().home()

SMTP_SERVER: Final[str] = 'mail.storm.pl'
ROCKET_CHAT_SERVER: Final[str] = 'https://chat.syncad.com/'
ROCKET_CHAT_CHANNEL_ID: Final[str] = '6SMYqD2hejmzz4WsE'

log = logging.getLogger('benchmark_results_collector')


class Destination(Enum):
    ROCKET_CHAT = 'rocket_chat'
    EMAIL = 'email'


def init_argparse(args: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check z_score's and send alerts",
                                     formatter_class=argparse.RawTextHelpFormatter)

    add = parser.add_argument
    add('-z', '--zscore-limit', type=float, default=None, help='Max acceptable z_score, which not triggers alert. '
                                                               '(absolute value)\n'
                                                               "Default: 'None' (for each testcase, the table value "
                                                               "assigned to it will be compared)")

    add('--interval', type=str, default='30d', help='Time period during which the measurements will be taken into'
                                                    ' account for the calculation of the zscore\n'
                                                    "Default: '30d'")
    add('--bearer-token', type=str, help='Grafana api key bearer token.')
    add('--email', type=str, help='Email address of the account which sends alerts.\n'
                                  'If not provided - alerts will not be sent')
    add('--password', type=str, help='Password of the account which sends alerts.\n'
                                     'If not provided - alerts will not be sent')
    add('--desc-like', type=str, default='%',
        help="How the `description` column should look, to be included in the measurements.\n"
             "Default: '%%'")
    add('--exec-env-desc-like', type=str, default='%develop%',
        help="How the `execution_environment_description` column should look, to be included in the measurements.\n"
             "Default: '%%develop%%'")
    add('--notify', type=str, nargs="*", help="Email addresses to be notified. Multiple allowed.")

    req = parser.add_argument_group('required arguments')
    add = req.add_argument
    add('-j', '--job-id', type=int, required=True, help='Job (benchmark) ID.')
    add('--database-url', type=str, required=True, metavar='URL', help='Database URL.')

    return parser.parse_args(args)


def grafana_renderer_image_download(url: str, bearer_token: str, save_path: Path = DEFAULT_DOWNLOAD_PATH) -> Path:
    response = requests.get(url, headers={'Authorization': f'Bearer {bearer_token}'})
    save_path /= Path(url.split('/')[-1] + '.png')
    with open(save_path, 'wb') as file:
        file.write(response.content)
    log.info(f'Image saved to: {save_path}')
    return save_path


def get_grafana_renderer_url(testcase_hash: str, args: argparse.Namespace) -> str:
    return f'http://benchmark-results.pl.syncad.com:3000/render/d-solo/J7MP5gA7k/testcase-by-hash?orgId=1' \
           f'&from=now-14d' \
           f'&to=now' \
           f'&var-hash={testcase_hash}' \
           f"&var-desc_like={args.desc_like.replace('%', '%25')}" \
           f"&var-exec_env_desc_like={args.exec_env_desc_like.replace('%', '%25')}" \
           f"&var-zscore_interval={args.interval}" \
           f'&panelId=17' \
           f'&width=1920' \
           f'&height=1080' \
           f'&tz=Europe%2FWarsaw'


def get_grafana_dashboard_url(testcase_hash: str) -> str:
    return f'http://benchmark-results.pl.syncad.com:3000/d/J7MP5gA7k/testcase-by-hash?orgId=1' \
           f'&var-hash={testcase_hash}' \
           f'&from=now-14d' \
           f'&to=now'


def convert_dict_decimals_to_floats_with_k_places(dictionary: dict, k: int = 2):
    for key in dictionary:
        if isinstance(dictionary[key], Decimal):
            dictionary[key] = float(round(dictionary[key], k))


def get_message(testcase: dict, measurement: dict, benchmark_description: dict, zscore_limit: float,
                destination: Destination) -> str:
    if destination is Destination.ROCKET_CHAT:
        link = f":arrow_right: **[GRAFANA DASHBOARD]({get_grafana_dashboard_url(testcase['hash'])})** :arrow_left:"
    else:
        link = f"<a href=\"{get_grafana_dashboard_url(testcase['hash'])}\">[GRAFANA DASHBOARD]</a>"

    message = f"{':warning: ' if destination is Destination.ROCKET_CHAT else ''}" \
              f"The testcase with hash `{testcase['hash']}` has z_score [<b>{measurement['z_score']}</b>]" \
              f" above the limit [<b>{zscore_limit}</b>]<br><br>" \
              f"<b>BENCHMARK DETAILS</b><br>" \
              f"<b>job id:</b> {benchmark_description['job_id']}<br>" \
              f"<b>timestamp:</b> {benchmark_description['timestamp']}<br>" \
              f"<b>description:</b> {benchmark_description['description']}<br>" \
              f"<b>execution environment description:</b>" \
              f" {benchmark_description['execution_environment_description']}<br>" \
              f"<b>server name:</b> {benchmark_description['server_name']}<br>" \
              f"<b>app version:</b> {benchmark_description['app_version']}<br>" \
              f"<b>testsuite version:</b> {benchmark_description['testsuite_version']}<br><br>" \
              f"<b>TESTCASE DETAILS</b><br>" \
              f"<b>caller:</b> {testcase['caller']}<br>" \
              f"<b>method:</b> {testcase['method']}<br>" \
              f"<b>params:</b> {testcase['params']}<br><br>" \
              f"<b>MEASUREMENT DETAILS</b><br>" \
              f"<b>measurement timestamp:</b> {measurement['measurement_timestamp']}<br>" \
              f"<b>last value:</b> {measurement['last_value']}<br>" \
              f"<b>avg value:</b> {measurement['avg_value']}<br>" \
              f"<b>stddev value:</b> {measurement['stddev_value']}<br><br>" \
              f'{link}'

    return message.replace('<b>', '**').replace('</b>', '**').replace('<br>', '\n') \
        if destination is destination.ROCKET_CHAT else message


def connect_with_rocket_chat(username: str, password: str) -> Optional[RocketChat]:
    if username and password:
        return RocketChat(user=username, password=password, server_url=ROCKET_CHAT_SERVER)
    return None


def connect_with_smtp_server(username: str, password: str) -> Optional[SMTP]:
    if username and password:
        return SMTP(username=username, password=password, server=SMTP_SERVER)
    return None


async def main():
    start = perf_counter()
    args = init_argparse(sys.argv[1:])

    rocket = connect_with_rocket_chat(username=args.email, password=args.password)
    smtp = connect_with_smtp_server(username=args.email, password=args.password)

    database = await Db.create(args.database_url)
    testcases = await database.query_all(f'SELECT * from get_testcases_by_job_id({args.job_id});')
    benchmark_desc = dict(await database.query_row(f"SELECT * FROM benchmark_description WHERE job_id={args.job_id}"))
    log.info(f'benchmark description is {benchmark_desc}')

    for number, testcase in enumerate(testcases):
        log.info(f'================| TESTCASE no. {number} |================')

        testcase = dict(testcase)
        measurement = dict(await database.query_row(f"SELECT * FROM get_testcase_zscore("
                                                    f"'{testcase['hash']}',"
                                                    f"'{args.interval}',"
                                                    f"'{args.desc_like}',"
                                                    f"'{args.exec_env_desc_like}')"))

        convert_dict_decimals_to_floats_with_k_places(measurement, 3)
        log.debug(f"Z_SCORE={measurement['z_score']}  --- testcase is {testcase}")

        if measurement['z_score'] is None:  # when z_score cannot be calculated (no rows or stddev=0)
            log.warning('measurement Z_SCORE could not be calculated')
            continue

        zscore_limit = args.zscore_limit or float(testcase['zscore_limit'])

        if abs(measurement['z_score']) <= zscore_limit:
            continue

        log.warning(
            f"Z_SCORE [{measurement['z_score']}] over LIMIT [{zscore_limit}] value  --- measurement is {measurement}")

        if not args.bearer_token:
            log.warning('CHART WILL NOT BE DOWNLOADED BECAUSE LAUNCH PARAMETER IS MISSING')
            log.warning(f'--bearer-token={args.bearer_token}')
            continue

        url = get_grafana_renderer_url(testcase['hash'], args)
        save_path = grafana_renderer_image_download(url=url,
                                                    bearer_token=args.bearer_token,
                                                    save_path=Path(__file__).parent)

        if not rocket:
            log.warning('ALERT WILL NOT BE SENT BECAUSE LAUNCH PARAMETER IS MISSING')
            log.warning(f'--email={args.email} --password={args.password}')
            continue

        rocket_message = get_message(testcase, measurement, benchmark_desc, zscore_limit, Destination.ROCKET_CHAT)
        rocket.rooms_upload(rid=ROCKET_CHAT_CHANNEL_ID, file=save_path, msg=rocket_message)
        log.info('ROCKETCHAT MESSAGE HAS BEEN SENT')

        if not (args.notify and smtp):
            log.warning('EMAIL MESSAGE WILL NOT BE SENT BECAUSE LAUNCH PARAMETER IS MISSING')
            log.warning(f'--email={args.email} --password={args.password} --notify={args.notify}')
            continue

        email_message = get_message(testcase, measurement, benchmark_desc, zscore_limit, Destination.EMAIL)
        smtp.send_mail(send_from='benchmark-results-collector',
                       send_to=args.notify,
                       subject=f"Testcase {testcase['hash']} [z_score={measurement['z_score']}]",
                       message=email_message,
                       files=[save_path],
                       )
        log.info(f'EMAIL MESSAGE HAS BEEN SENT TO {args.notify}')

    database.close()
    await database.wait_closed()

    if smtp:
        smtp.close()

    log.info(f'Execution time: {perf_counter() - start:.6f}s')


if __name__ == '__main__':
    logger_setup()
    asyncio.run(main())
