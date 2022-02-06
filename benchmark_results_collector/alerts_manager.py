from __future__ import annotations

import argparse
import asyncio
from decimal import Decimal
import logging
from pathlib import Path
import sys
from time import perf_counter as perf
from typing import Final

import requests

from benchmark_results_collector.db_adapter import Db
from benchmark_results_collector.smtp_adapter import SMTP

logging.basicConfig(level=logging.INFO)
log = logging.getLogger()

DOWNLOAD_PATH: Final[Path] = Path().home()

SMTP_SERVER: Final[str] = 'mail.storm.pl'
ADDRESSES_TO_BE_NOTIFIED: Final[list[str]] = ['mzebrak@syncad.com']


def init_argparse(args) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check z_score's and send alerts",
                                     formatter_class=argparse.RawTextHelpFormatter)

    add = parser.add_argument
    add('-l', '--limit-value', type=int, default=2, help='Limit value.\n'
                                                         "! Default: 2")
    add('-a', '--auth-token', type=str, help='Grafana authentication token.')
    add('--email', type=str, help='Email address of the account which sends alerts.\n'
                                  '! If not provided - alerts will not be sent')
    add('--password', type=str, help='Password of the account which sends alerts.\n'
                                     '! If not provided - alerts will not be sent')
    add('--exec-env-desc-like', type=str, default='%develop%',
        help="How the execution_environment_description column should look like to  be included in the measurements.\n"
             "! Default: '%%develop%%'")

    req = parser.add_argument_group('required arguments')
    add = req.add_argument
    add('-j', '--job-id', type=int, required=True, help='Job (benchmark) ID.')
    add('-db', '--database-url', type=str, required=True, metavar='URL', help='Database URL.')
    add('-n', '--num-of-last-benchmarks', type=int, required=True,
        help='Number of last benchmarks to calculate z_score.')

    return parser.parse_args(args)


def grafana_renderer_image_download(url: str, bearer_token: str, save_path: Path = DOWNLOAD_PATH) -> Path:
    response = requests.get(url, headers={'Authorization': f'Bearer {bearer_token}'})
    save_path /= Path(url.split('/')[-1] + '.png')
    with open(save_path, 'wb') as file:
        file.write(response.content)
    log.info(f' | Image saved to: {save_path}')
    return save_path


def get_grafana_renderer_url(testcase_hash: str) -> str:
    return f'http://benchmark-results.pl.syncad.com:3000/render/d-solo/J7MP5gA7k/testcase-by-hash?orgId=1' \
           f'&from=now-7d' \
           f'&to=now' \
           f'&var-hash={testcase_hash}' \
           f'&panelId=17' \
           f'&width=1920' \
           f'&height=1080' \
           f'&tz=Europe%2FWarsaw'


def get_grafana_dashboard_url(testcase_hash: str) -> str:
    return f'http://benchmark-results.pl.syncad.com:3000/d/J7MP5gA7k/testcase-by-hash?orgId=1' \
           f'&var-hash={testcase_hash}' \
           f'&from=now-7d' \
           f'&to=now'


def convert_dict_decimals_to_floats_with_k_places(dictionary: dict, k: int = 2):
    for key in dictionary:
        if isinstance(dictionary[key], Decimal):
            dictionary[key] = float(round(dictionary[key], k))


async def main():
    start = perf()
    args = init_argparse(sys.argv[1:])

    smtp = SMTP(server=SMTP_SERVER, username=args.email, password=args.password)

    database = await Db.create(args.database_url)
    testcases = await database.query_all(f'SELECT * from get_testcases_by_job_id({args.job_id});')
    benchmark_desc = dict(await database.query_row(f"SELECT * FROM benchmark_description WHERE job_id={args.job_id}"))

    for index, testcase in enumerate(testcases):
        log.info(f'================| TESTCASE no. {index} |================')

        testcase = dict(testcase)
        measurement = dict(await database.query_row(f"SELECT * FROM get_testcase_zscore("
                                                    f"'{testcase['hash']}',"
                                                    f"{args.num_of_last_benchmarks},"
                                                    f"'{args.exec_env_desc_like}')"))

        convert_dict_decimals_to_floats_with_k_places(measurement, 3)
        log.debug(f" | Z_SCORE={measurement['z_score']}  --- testcase is {testcase}")

        if measurement['z_score'] is None:  # when z_score cannot be calculated (no rows or stddev=0)
            log.warning(' | measurement Z_SCORE value is NONE')
            continue

        if measurement['z_score'] <= args.limit_value:
            continue

        log.warning(f' | Z_SCORE over LIMIT value  --- measurement is {measurement}')
        log.warning(f' | benchmark description is {benchmark_desc}')

        if not (args.email or args.password or args.auth_token):
            log.warning(' | ALERT was not sent because launch parameters is missing')
            log.warning(f' | --email {args.email} --password {args.password} --auth-token {args.auth_token}')
            continue

        url = get_grafana_renderer_url(testcase['hash'])
        save_path = grafana_renderer_image_download(url=url,
                                                    bearer_token=args.auth_token,
                                                    save_path=Path(__file__).parent)

        if not ADDRESSES_TO_BE_NOTIFIED:
            continue

        message = 'Testcase details:\n' \
                  f'<b>job_id: </b> {args.job_id}\n' \
                  f"<b>caller: </b> {testcase['caller']}\n" \
                  f"<b>method: </b> {testcase['method']}\n" \
                  f"<b>params: </b> {testcase['params']}\n\n" \
                  f'Measurement details:\n' \
                  f"<b>last_value: </b> {measurement['last_value']}\n" \
                  f"<b>avg_value: </b> {measurement['avg_value']}\n" \
                  f"<b>stddev_value: </b> {measurement['stddev_value']}\n\n" \
                  f"Link: {get_grafana_dashboard_url(testcase['hash'])}"

        try:
            smtp.send_mail(send_from='benchmark-results-collector',
                           send_to=ADDRESSES_TO_BE_NOTIFIED,
                           subject=f"Testcase {testcase['hash']} [z_score={measurement['z_score']}]",
                           message=message,
                           files=[save_path],
                           )
            log.info(' | EMAIL HAS BEEN SENT')
        except ConnectionRefusedError as err:
            log.warning(f' | MAIL SERVER NOT RESPONDING {err}')

    smtp.close()
    database.close()
    await database.wait_closed()
    log.info(f'Alerts manager execution time: {perf() - start:.6f}s')


if __name__ == '__main__':
    asyncio.run(main())
