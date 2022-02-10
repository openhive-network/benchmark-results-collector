import argparse
import asyncio
import datetime as dt
import logging
from pathlib import Path
import socket
import sys
from typing import Sequence

from benchmark_results_collector import common, replay_benchmark_mode, server_log_mode, sync_log_mode
from benchmark_results_collector.db_adapter import Db
from benchmark_results_collector.logger import logger_setup

log = logging.getLogger('benchmark_results_collector')


def init_argparse(args: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Parse a benchmark log file.',
                                     formatter_class=argparse.RawTextHelpFormatter)
    add = parser.add_argument
    add('--desc', type=str, default='', help='Benchmark description.')
    add('--exec-env-desc', type=str, default='', help='Execution environment description.')
    add('--server-name', type=str, default='', help='Server name when benchmark has been performed')
    add('--app-version', type=str, default='')
    add('--testsuite-version', type=str, default='')

    req = parser.add_argument_group('required arguments')
    add = req.add_argument
    add('-j', '--job-id', type=int, required=True, help='Job (benchmark) ID.')
    add('-m', '--mode', type=int, required=True, choices=[1, 2, 3],
        help='1 - SERVER_LOG,\n2 - SYNC_LOG,\n3 - REPLAY_BENCHMARK')
    add('-f', '--file', type=str, required=True, metavar='FILE_PATH', help='Source .log / .json file path.')
    add('-db', '--database-url', type=str, required=True, metavar='URL', help='Database URL.')

    return parser.parse_args(args)


async def insert_benchmark_description(database: Db, args: argparse.Namespace, timestamp: dt.datetime):
    await common.insert_row(database,
                            table='public.benchmark_description',
                            cols_args={'job_id': args.job_id,
                                       'description': args.desc,
                                       'execution_environment_description': args.exec_env_desc,
                                       'timestamp': timestamp,
                                       'server_name': args.server_name,
                                       'app_version': args.app_version,
                                       'testsuite_version': args.testsuite_version,
                                       'runner': socket.gethostname(),
                                       },
                            additional=' ON CONFLICT (job_id) DO NOTHING',
                            )


async def main():
    start = perf_counter()
    timestamp = dt.datetime.now(dt.timezone.utc)
    timestamp = timestamp.replace(microsecond=round(timestamp.microsecond / 1000) * 1000)  # 1ms precision

    args = init_argparse(sys.argv[1:])
    log.info(f'[START ARGS]={vars(args)}')
    log.info('------------------------------------------------------')

    database = await Db.create(args.database_url)

    await insert_benchmark_description(database, args, timestamp)

    if args.mode == 1:
        log.info('[MODE]=SERVER_LOG')
        await server_log_mode.main(database=database, file=Path(args.file), benchmark_id=args.job_id)
    elif args.mode == 2:
        log.info('[MODE]=SYNC_LOG')
        # no multiple testcases with same hash for one benchmark_description, so we don't need to distinguish them
        await sync_log_mode.main(
            database=database,
            file=Path(args.file),
            benchmark_id=args.job_id,
            measurement_timestamp=timestamp,
        )
    elif args.mode == 3:
        log.info('[MODE]=REPLAY_BENCHMARK')
        # no multiple testcases with same hash for one benchmark_description, so we don't need to distinguish them
        await replay_benchmark_mode.main(
            database=database,
            file=Path(args.file),
            benchmark_id=args.job_id,
            measurement_timestamp=timestamp,
        )

    database.close()
    await database.wait_closed()
    log.info(f'Execution time: {perf_counter() - start:.6f}s')


if __name__ == '__main__':
    logger_setup()
    asyncio.run(main())
