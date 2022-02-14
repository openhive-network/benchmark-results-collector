from typing import Final

from benchmark_results_collector.private import replay_benchmark_mode

DICT_WITH_NECESSARY_KEYS: Final[dict] = {
    'real_ms': 877896,
    'cpu_ms': 560396,
    'current_mem': 7183280,
    'peak_mem': 7183280,
    'block_number': 5000000,
}


def test_remove_unused_key_from_dict(sample_measurement):
    replay_benchmark_mode.remove_unused_key(sample_measurement, 'index_memory_details_cntr')

    assert sample_measurement == DICT_WITH_NECESSARY_KEYS


def test_remove_unused_key_from_list_of_dicts(sample_measurement):
    actual = [sample_measurement, sample_measurement.copy()]
    replay_benchmark_mode.remove_unused_key(actual, 'index_memory_details_cntr')

    assert actual == [DICT_WITH_NECESSARY_KEYS, DICT_WITH_NECESSARY_KEYS]
