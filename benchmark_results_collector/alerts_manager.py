from __future__ import annotations

import argparse
import asyncio
import logging
from pathlib import Path
import sys
from time import perf_counter as perf
from typing import Final

import requests

from benchmark_results_collector.contact_points import send_mail
from benchmark_results_collector.db_adapter import Db

logging.basicConfig(level=logging.INFO)
log = logging.getLogger()

DOWNLOAD_PATH: Final[Path] = Path().home()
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


def image_download(url: str, bearer_token: str, path: Path = DOWNLOAD_PATH) -> Path:
    res = requests.get(url, headers={'Authorization': f'Bearer {bearer_token}'})
    save_path = path / Path(url.split('/')[-1] + '.png')
    with open(save_path, 'wb') as file:
        file.write(res.content)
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


async def main():
    # pylint: disable=too-many-locals

    start = perf()
    args = init_argparse(sys.argv[1:])

    database = await Db.create(args.database_url)
    testcases = await database.query_all(f'SELECT * from get_testcases_by_job_id({args.job_id});')

    for index, testcase in enumerate(testcases):
        log.info(f'================| TESTCASE no. {index} |================')
        log.debug(f' | CHECKING TESTCASE {testcase}')

        testcase_hash = testcase[0]
        testcase_caller = testcase[1]
        testcase_method = testcase[2]
        testcase_params = testcase[3]

        measurement = dict(
            await database.query_row(f"SELECT * FROM get_testcase_zscore("
                                     f"'{testcase_hash}',"
                                     f"{args.num_of_last_benchmarks},"
                                     f"'{args.exec_env_desc_like}')")
        )

        if not measurement['z_score']:  # when z_score cannot be calculated (no rows or stddev=0)
            continue

        z_score = round(measurement['z_score'], 3)
        job_id = measurement['id']
        last_value = measurement['last_value']
        avg_value = measurement['avg_value']
        stddev_value = measurement['stddev_value']
        log.debug(f' | Z_SCORE={z_score}')

        if z_score <= args.limit_value:
            continue

        log.warning('| Z_SCORE OVER LIMIT VALUE')
        log.warning(measurement)

        if not args.email or not args.password or not args.auth_token:
            continue

        url = get_grafana_renderer_url(testcase_hash)
        save_path = image_download(url, args.auth_token, Path(__file__).parent)

        try:
            message = 'Testcase details:\n' \
                      f'<b>job_id: </b> {job_id}\n' \
                      f'<b>caller: </b> {testcase_caller}\n' \
                      f'<b>method: </b> {testcase_method}\n' \
                      f'<b>params: </b> {testcase_params}\n\n' \
                      f'Measurement details:\n' \
                      f'<b>last_value: </b> {last_value}\n' \
                      f'<b>avg_value: </b> {avg_value}\n' \
                      f'<b>stddev_value: </b> {stddev_value}\n\n' \
                      f'Link: {get_grafana_dashboard_url(testcase_hash)}'

            send_mail(send_from='benchmark-results-collector',
                      send_to=ADDRESSES_TO_BE_NOTIFIED,
                      subject=f'Testcase {testcase_hash} [z_score={z_score}]',
                      message=message,
                      username=args.email,
                      password=args.password,
                      server='mail.storm.pl',
                      files=[save_path],
                      )
            log.info(' | EMAIL HAS BEEN SENT')
        except ConnectionRefusedError as err:
            log.warning(f' | MAIL SERVER NOT RESPONDING={err}')

    database.close()
    await database.wait_closed()
    log.info(f'Alerts manager execution time: {perf() - start:.6f}s')


if __name__ == '__main__':
    asyncio.run(main())
