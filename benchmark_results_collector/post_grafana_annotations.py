from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from time import perf_counter
from typing import Final, Sequence
import urllib.parse

from benchmark_results_collector.private.db_adapter import Db
from benchmark_results_collector.private.logger import logger_setup

log = logging.getLogger('benchmark_results_collector')

GRAFANA_URL: Final[str] = 'http://benchmark-results.pl.syncad.com:3000/'
ANNOTATIONS_ENDPOINT: Final[str] = urllib.parse.urljoin(base=GRAFANA_URL, url='/api/annotations/')


def init_argparse(args: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Add annotations with benchmark description details'
                                                 ' to the given grafana dashboard',
                                     formatter_class=argparse.RawTextHelpFormatter)

    req = parser.add_argument_group('required arguments')
    add = req.add_argument
    add('-j', '--job-id', type=int, required=True, help='Job (benchmark) ID.')
    add('--database-url', type=str, required=True, metavar='URL', help='Database URL.')
    add('--bearer-token', type=str, required=True, help='Grafana api key bearer token.')

    add = parser.add_argument
    add('--tags', type=str, nargs="+", help="Tags included in annotation.")
    add('--dashboard-id', type=int, help="If not specified then a global annotation is created and can be queried"
                                         " in any dashboard that adds the Grafana annotations data source")
    add('--panel-id', type=int, help="If not specified then a global annotation is created and can be queried"
                                     " in any dashboard that adds the Grafana annotations data source")

    return parser.parse_args(args)


async def main():
    start = perf_counter()
    args = init_argparse(sys.argv[1:])
    database = await Db.create(args.database_url)

    database.close()
    await database.wait_closed()

    log.info(f'Execution time: {perf_counter() - start:.6f}s')


if __name__ == "__main__":
    logger_setup(level=logging.DEBUG)
    asyncio.run(main())
