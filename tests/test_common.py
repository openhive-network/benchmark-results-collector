from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Final

import pytest

from benchmark_results_collector import common, main
from benchmark_results_collector.db_adapter import Db

MOCKED_DATA_DIRECTORY: Final[Path] = Path(__file__).parent / 'mock_data'
PATH_OF_INVALID_SERVER_LOGS: Final[Path] = MOCKED_DATA_DIRECTORY / 'server_log/sample_invalid.log'
PATH_OF_MIXED_SERVER_LOGS: Final[Path] = MOCKED_DATA_DIRECTORY / 'server_log/sample_mixed.log'
PATH_OF_MIXED_SYNC_LOGS: Final[Path] = MOCKED_DATA_DIRECTORY / 'sync_log/sample_mixed.log'
PATH_OF_SAMPLE_REPLAY_LOGS: Final[Path] = MOCKED_DATA_DIRECTORY / 'replay_benchmark/sample.json'


def test_args_parsing():
    args = main.init_argparse(['-m', '1',
                               '-j', '1',
                               '-f', 'input/sample_mixed.log',
                               '-db', 'testurl',
                               '--desc', 'Test description',
                               '--exec-env-desc', 'environment',
                               '--server-name', 'server',
                               '--app-version', '1.00',
                               '--testsuite-version', '2.00',
                               ])

    assert args.mode == 1
    assert args.job_id == 1
    assert args.file == 'input/sample_mixed.log'
    assert args.database_url == 'testurl'
    assert args.desc == 'Test description'
    assert args.exec_env_desc == 'environment'
    assert args.server_name == 'server'
    assert args.app_version == '1.00'
    assert args.testsuite_version == '2.00'


def test_args_parsing_defaults():
    args = main.init_argparse(['-m', '1',
                               '-j', '1',
                               '-f', 'input/sample_mixed.log',
                               '-db', 'testurl',
                               ])

    assert args.mode == 1
    assert args.job_id == 1
    assert args.file == 'input/sample_mixed.log'
    assert args.database_url == 'testurl'
    assert args.desc == ''
    assert args.exec_env_desc == ''
    assert args.server_name == ''
    assert args.app_version == ''
    assert args.testsuite_version == ''


def test_get_lines_from_log_file():
    log_lines = common.get_lines_from_log_file(PATH_OF_MIXED_SERVER_LOGS)
    assert len(log_lines) != 0


def test_get_text_from_log_file():
    text = common.get_lines_from_log_file(PATH_OF_MIXED_SERVER_LOGS)
    assert text


def test_calculating_hash(mock_testcase_row):
    text = f'{mock_testcase_row["caller"]},{mock_testcase_row["method"]},{mock_testcase_row["parameters"]}'
    assert common.calculate_hash(text) == '3cb9508b3fdc131a32dd8085fd62e3718ffe03f09e031961c94f36d9b210ef84'


def test_retrieving_cols_and_params_from_dict(mock_testcase_row):
    expected_cols = 'caller, method, parameters, hash'
    expected_params = ':caller, :method, :parameters, :hash'
    actual = common.retrieve_cols_and_params(mock_testcase_row)

    assert actual == (expected_cols, expected_params)


def test_distinguishing_objects_having_same_hash(mock_mapped_list, mock_mapped_list_distinguished):
    common.distinguish_objects_having_same_hash(mock_mapped_list)
    assert mock_mapped_list == mock_mapped_list_distinguished


@pytest.mark.asyncio
async def test_db_connection(database: Db):
    db_name = await database.query_one('SELECT current_database();')
    assert db_name == 'benchmark_results_tests'


@pytest.mark.asyncio
async def test_creating_tables(database: Db):
    sql = "SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY 1;"
    result_rows = await database.query_all(sql)
    result = [r[0] for r in result_rows]

    assert result in (['benchmark_description', 'benchmark_results_collector_merged', 'benchmark_values', 'testcase'],
                      ['benchmark_description', 'benchmark_results_collector_merged', 'benchmark_values',
                       'pg_stat_statements', 'testcase'])


def test_converting_millis_to_datetime():
    millis = 1645172030604
    assert common.convert_millis_to_datetime(millis) == dt.datetime(year=2022,
                                                                    month=2,
                                                                    day=18,
                                                                    hour=8,
                                                                    minute=13,
                                                                    second=50,
                                                                    microsecond=604000
                                                                    )
