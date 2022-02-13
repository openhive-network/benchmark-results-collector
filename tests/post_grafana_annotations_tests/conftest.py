import urllib.parse

import pytest
import requests

from benchmark_results_collector.post_grafana_annotations import ANNOTATIONS_ENDPOINT


@pytest.fixture(scope='session')
def headers(bearer_token):
    return {'Authorization': f'Bearer {bearer_token}',
            'Content-Type': 'application/json',
            }


@pytest.fixture()
def delete_annotations(headers):
    # pylint: disable=redefined-outer-name

    annotation_ids = []

    yield annotation_ids
    for annotation_id in annotation_ids:
        deletion_endpoint = urllib.parse.urljoin(base=ANNOTATIONS_ENDPOINT, url=str(annotation_id))
        assert requests.delete(url=deletion_endpoint, headers=headers).ok
