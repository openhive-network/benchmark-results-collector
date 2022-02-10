# pylint: skip-file
# because disabling check for duplicate-code is still not working (https://github.com/PyCQA/pylint/issues/214)

from __future__ import annotations

import datetime as dt
from pathlib import Path
import socket

from benchmark_results_collector import collect_benchmark_results
from benchmark_results_collector.private import common, replay_benchmark_mode
from benchmark_results_collector.private.db_adapter import Db
import pytest
from tests.constants import PATH_OF_SAMPLE_REPLAY_LOGS, ZSCORE_LIMIT_DEFAULT


@pytest.mark.asyncio
async def test_replay_benchmark_mode(database: Db, sql_select_all: str, startup_args: list[str]):
    # pylint: disable=too-many-locals

    time_unit = 'ms'
    mem_unit = 'kB'
    startup_args.extend(['-m', '1',
                         '-f', str(PATH_OF_SAMPLE_REPLAY_LOGS),
                         ])

    args = collect_benchmark_results.init_argparse(startup_args)
    timestamp = dt.datetime.now()

    await common.insert_benchmark_description(database=database, args=args, timestamp=timestamp)
    await replay_benchmark_mode.main(
        database=database,
        file=Path(args.file),
        benchmark_id=args.job_id,
        measurement_timestamp=timestamp,
    )

    actual = await database.query_all(sql_select_all)

    benchmark = ('functional test', 'mock db', timestamp, 'localhost',
                 '1.0', '2.0', socket.gethostname())

    partial_measurement_real_time1 = ('replay_benchmark', 'partial_measurement_real_time',
                                      '{"block": 100000}',
                                      'dce238987d8e39aec85ab197d65c9c4052216d5f28a12c1bf8b53dca424e9cda')
    partial_measurement_cpu_time1 = ('replay_benchmark', 'partial_measurement_cpu_time',
                                     '{"block": 100000}',
                                     '2298044de9c07dba20c52e00082b1cf952504196f4de5e9efa55c01ba0e714bc')
    partial_measurement_current_memory_usage1 = ('replay_benchmark', 'partial_measurement_current_memory_usage',
                                                 '{"block": 100000}',
                                                 'f000a42c4ea389889271a92098ddf6c803576da969f21c293f35a4388cb872a7')
    partial_measurement_peak_memory_usage1 = ('replay_benchmark', 'partial_measurement_peak_memory_usage',
                                              '{"block": 100000}',
                                              'b5db1b2ef42569610bfdb85f14d07f898ba84bbb3555e6ea8280d8b212352e92')

    partial_measurement_real_time2 = ('replay_benchmark', 'partial_measurement_real_time',
                                      '{"block": 200000}',
                                      '9a2e7eb04ae3fb42935ba40bb316e4ee70155a2a2377faabed35b26bd77e680c')
    partial_measurement_cpu_time2 = ('replay_benchmark', 'partial_measurement_cpu_time',
                                     '{"block": 200000}',
                                     'dd8dfdd336bcf69f1287c6ec3e70ecbb00533ad450e979ee0f2ed1426d30d61f')
    partial_measurement_current_memory_usage2 = ('replay_benchmark', 'partial_measurement_current_memory_usage',
                                                 '{"block": 200000}',
                                                 '450397a22f9657f1b8cec87785b9d21351f42cd41f003dd0831feb1c9cf17019')
    partial_measurement_peak_memory_usage2 = ('replay_benchmark', 'partial_measurement_peak_memory_usage',
                                              '{"block": 200000}',
                                              '45fbbe763bd5e7ac11d8319ad34c25aeb3934dbf605eee5d0bcf96da43b4df6b',)

    total_measurement_real_time = ('replay_benchmark', 'total_measurement_real_time',
                                   '{"block": 5000000}',
                                   '66c7db47039a0f20befd699609d50416141e3cce1539baf014419128483631e4')
    total_measurement_cpu_time = ('replay_benchmark', 'total_measurement_cpu_time',
                                  '{"block": 5000000}',
                                  '3a6cf92ea1bf7f393b8032081b77401020043408fe8583f0e0687fa8681ddecb')
    total_measurement_current_memory_usage = ('replay_benchmark', 'total_measurement_current_memory_usage',
                                              '{"block": 5000000}',
                                              'c008a5dc57dfa796dc00ef410235f91f780cc5cec5fe38f1cdb0e13e3b1f140d')
    total_measurement_peak_memory_usage = ('replay_benchmark', 'total_measurement_peak_memory_usage',
                                           '{"block": 5000000}',
                                           '531550150b907e96d74110fb20d23d06eb568b8435cb190e80262544ed9a183e',)

    assert actual == [(*benchmark, *partial_measurement_real_time1, ZSCORE_LIMIT_DEFAULT, timestamp, 451206, time_unit),
                      (*benchmark, *partial_measurement_cpu_time1, ZSCORE_LIMIT_DEFAULT, timestamp, 167582, time_unit),
                      (*benchmark, *partial_measurement_current_memory_usage1, ZSCORE_LIMIT_DEFAULT, timestamp, 25969088, mem_unit),
                      (*benchmark, *partial_measurement_peak_memory_usage1, ZSCORE_LIMIT_DEFAULT, timestamp, 526610236, mem_unit),

                      (*benchmark, *partial_measurement_real_time2, ZSCORE_LIMIT_DEFAULT, timestamp, 671, time_unit),
                      (*benchmark, *partial_measurement_cpu_time2, ZSCORE_LIMIT_DEFAULT, timestamp, 671, time_unit),
                      (*benchmark, *partial_measurement_current_memory_usage2, ZSCORE_LIMIT_DEFAULT, timestamp, 25969088, mem_unit),
                      (*benchmark, *partial_measurement_peak_memory_usage2, ZSCORE_LIMIT_DEFAULT, timestamp, 526610236, mem_unit),

                      (*benchmark, *total_measurement_real_time, ZSCORE_LIMIT_DEFAULT, timestamp, 877896, time_unit),
                      (*benchmark, *total_measurement_cpu_time, ZSCORE_LIMIT_DEFAULT, timestamp, 560396, time_unit),
                      (*benchmark, *total_measurement_current_memory_usage, ZSCORE_LIMIT_DEFAULT, timestamp, 7183280, mem_unit),
                      (*benchmark, *total_measurement_peak_memory_usage, ZSCORE_LIMIT_DEFAULT, timestamp, 7183280, mem_unit),
                      ]
