from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest
from pytest_postgresql import factories
from sqlalchemy.engine import URL

from benchmark_results_collector import common, sync_log_mode
from benchmark_results_collector.db_adapter import Db
from benchmark_results_collector.sync_log_mode import InfoType
from tests.test_common import PATH_OF_MIXED_SYNC_LOGS

MappedDbData = common.MappedDbData

DB_SCHEMA: Final = Path(__file__).parent.parent / 'db/db-schema.sql'

postgresql_external = factories.postgresql_noproc()
postgresql = factories.postgresql("postgresql_external", load=[str(DB_SCHEMA)])


def mock_mapped(caller: str, method: str, params: str, value: int, unit: str, id_: int = None, hash_: str = None) \
        -> MappedDbData:
    # pylint: disable=too-many-arguments

    mapped = MappedDbData(caller, method, params, value, unit)
    mapped.id_ = id_
    mapped.hash_ = hash_
    return mapped


def first_testcase(id_: int) -> MappedDbData:
    return mock_mapped(caller='bridge',
                       method='get_account_posts',
                       params='{"sort": "replies", "account": "gtg", "observer": "gtg"}',
                       value=74,
                       unit='ms',
                       id_=id_,
                       hash_='6e1d6e836a45438f7e8c130f8f85a2cdacf81ab7d0b5fae4875d4ed2f083cd4a',
                       )


def second_testcase(id_: int) -> MappedDbData:
    return mock_mapped(caller='bridge',
                       method='get_community',
                       params='{"name": "hive-135485"}',
                       value=15,
                       unit='ms',
                       id_=id_,
                       hash_='60db22f04dfe57632c5ac6b03a154caeb16db50a87d2be9670a525d5c57637f1',
                       )


def third_testcase(id_: int) -> MappedDbData:
    return mock_mapped(caller='bridge',
                       method='get_account_posts',
                       params='{"sort": "blog", "account": "steemit"}',
                       value=26,
                       unit='ms',
                       id_=id_,
                       hash_='e67acec4eef88c4e462efea6846004ad0487d20982f537d4e7bd87da3b50d730',
                       )


@pytest.fixture
def mock_mapped_list() -> list[MappedDbData]:
    return [first_testcase(id_=1),
            first_testcase(id_=1),
            first_testcase(id_=1),
            second_testcase(id_=1),
            third_testcase(id_=1),
            ]


@pytest.fixture
def mock_mapped_list_distinguished() -> list[MappedDbData]:
    return [first_testcase(id_=1),
            first_testcase(id_=2),
            first_testcase(id_=3),
            second_testcase(id_=1),
            third_testcase(id_=1),
            ]


@pytest.fixture
def mock_testcase_row() -> dict[str, str]:
    return {'caller': 'bridge',
            'method': 'get_account_posts',
            'parameters': '{"sort": "replies", "account": "gtg", "observer": "gtg"}',
            'hash': '3fb95b06c2116b63740dfabf971380a26d0612934eeebf990ba033fd3aa28e75',
            }


@pytest.mark.asyncio
@pytest.fixture
async def database(postgresql) -> Db:
    # pylint: disable=redefined-outer-name

    config = {'drivername': 'postgresql',
              'username': postgresql.info.user,
              'password': postgresql.info.password,
              'host': postgresql.info.host,
              'port': postgresql.info.port,
              'database': postgresql.info.dbname,
              }
    db_ = await Db.create(URL.create(**config))

    yield db_
    db_.close()
    await db_.wait_closed()


@pytest.fixture
def sql_select_all() -> str:
    return "SELECT b.description, " \
           " b.execution_environment_description," \
           " b.timestamp," \
           " b.server_name," \
           " b.app_version," \
           " b.testsuite_version," \
           " b.runner," \
           " t.caller," \
           " t.method," \
           " t.params," \
           " t.hash," \
           " bv.value," \
           " bv.unit" \
           " FROM" \
           " public.benchmark_values bv" \
           " JOIN public.benchmark_description b ON (bv.benchmark_description_id=b.id)" \
           " JOIN public.testcase t ON (bv.testcase_hash = t.hash)"


@pytest.fixture
def interesting_sync_log_strings() -> dict[InfoType, list]:
    text = common.get_text_from_log_file(PATH_OF_MIXED_SYNC_LOGS)
    return sync_log_mode.extract_interesting_log_strings(text)


@pytest.fixture
def sample_measurement() -> dict:
    return {
        "block_number": 5000000,
        "real_ms": 877896,
        "cpu_ms": 560396,
        "current_mem": 7183280,
        "peak_mem": 7183280,
        "index_memory_details_cntr": [],
    }


@pytest.fixture
def startup_args() -> list[str]:
    return ['-j', '22',
            '-db', '',
            '--desc', 'functional test',
            '--exec-env-desc', 'mock db',
            '--server-name', 'localhost',
            '--app-version', '1.0',
            '--testsuite-version', '2.0',
            ]
