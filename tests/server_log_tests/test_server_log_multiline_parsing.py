from typing import Final

from benchmark_results_collector import server_log_mode
from benchmark_results_collector.constants import ROOT_PATH

SAMPLE_LOG_WITH_MIXED_LINES: Final = ROOT_PATH.parent / 'tests/mock_data/server_log/sample_mixed.log'
SAMPLE_LOG_WITH_INVALID_LINES_ONLY: Final = ROOT_PATH.parent / 'tests/mock_data/server_log' \
                                                               '/sample_invalid.log'


def test_server_log_parsing_and_mapping(mock_mapped_list):
    with open(SAMPLE_LOG_WITH_MIXED_LINES, 'r') as file:
        log_lines = file.readlines()
    assert server_log_mode.parse_and_map_log_lines(log_lines) == mock_mapped_list


def test_server_log_empty_lines_parsing_and_mapping():
    assert server_log_mode.parse_and_map_log_lines(['', '', '']) == []


def test_server_log_invalid_lines_parsing_and_mapping():
    with open(SAMPLE_LOG_WITH_INVALID_LINES_ONLY, 'r') as file:
        log_lines = file.readlines()
    assert server_log_mode.parse_and_map_log_lines(log_lines) == []
