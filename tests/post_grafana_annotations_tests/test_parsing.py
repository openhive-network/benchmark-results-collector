from benchmark_results_collector import post_grafana_annotations as main
from tests.post_grafana_annotations_tests.constants import DATETIME, TIMESTAMP_MILLIS


def test_datetime_to_timestamp_millis_parsing():
    assert main.parse_datetime_to_timestamp_millis(datetime_=DATETIME) == TIMESTAMP_MILLIS


def test_timestamp_millis_to_datetime_parsing():
    assert main.parse_timestamp_millis_to_datetime(timestamp=TIMESTAMP_MILLIS) == DATETIME


def test_annotation_timestamps_to_datetimes_parsing():
    annotation = {'created': TIMESTAMP_MILLIS,
                  'updated': TIMESTAMP_MILLIS,
                  'time': TIMESTAMP_MILLIS,
                  'timeEnd': TIMESTAMP_MILLIS,
                  }

    assert main.parse_annotation_timestamps_to_datetimes(annotation) == {'created': DATETIME,
                                                                         'updated': DATETIME,
                                                                         'time': DATETIME,
                                                                         'timeEnd': DATETIME,
                                                                         }
