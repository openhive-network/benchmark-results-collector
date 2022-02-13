import pytest


def pytest_addoption(parser):
    parser.addoption("--bearer-token", action="store")


@pytest.fixture(scope='session')
def bearer_token(pytestconfig):
    return pytestconfig.getoption("bearer_token")
