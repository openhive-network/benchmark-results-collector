from benchmark_results_collector import post_grafana_annotations as main
from tests.constants import DATETIME_UTC, MILLIS


def test_annotation_timestamps_to_datetimes_parsing():
    annotation = {
        'created': MILLIS,
        'updated': MILLIS,
        'time': MILLIS,
        'timeEnd': MILLIS,
    }

    assert main.parse_annotation_timestamps_to_datetimes(annotation) == {
        'created': DATETIME_UTC,
        'updated': DATETIME_UTC,
        'time': DATETIME_UTC,
        'timeEnd': DATETIME_UTC,
    }
