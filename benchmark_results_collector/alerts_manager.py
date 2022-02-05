import argparse
import asyncio
import logging
from pathlib import Path
import sys
from time import perf_counter as perf
from typing import Final

import requests

from benchmark_results_collector.db_adapter import Db

logging.basicConfig(level=logging.INFO)
log = logging.getLogger()

DOWNLOAD_PATH: Final[Path] = Path().home()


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


async def main():
    start = perf()
    args = init_argparse(sys.argv[1:])

    database = await Db.create(args.database_url)
    testcases = await database.query_all(f'SELECT * from get_testcases_by_job_id({args.job_id});')

    for index, testcase in enumerate(testcases):
        log.info(f'================| TESTCASE no. {index} |================')
        log.debug(f' | CHECKING TESTCASE {testcase}')

        testcase_hash = testcase[0]

        measurement = dict(
            await database.query_row(f"SELECT * FROM get_testcase_zscore("
                                     f"'{testcase_hash}',"
                                     f"{args.num_of_last_benchmarks},"
                                     f"'{args.exec_env_desc_like}')")
        )

        if not measurement['z_score']:  # when z_score cannot be calculated (no rows or stddev=0)
            continue

        z_score = round(measurement['z_score'], 3)
        log.debug(f' | Z_SCORE={z_score}')

        if z_score <= args.limit_value:
            continue

        log.warning('| Z_SCORE OVER LIMIT VALUE')
        log.warning(measurement)

        if not args.email or not args.password or not args.auth_token:
            continue

        url = get_grafana_renderer_url(testcase_hash)
        image_download(url, args.auth_token, Path(__file__).parent)

    database.close()
    await database.wait_closed()
    log.info(f'Alerts manager execution time: {perf() - start:.6f}s')


if __name__ == '__main__':
    asyncio.run(main())
