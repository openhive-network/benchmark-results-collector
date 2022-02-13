from http import HTTPStatus

import pytest

from benchmark_results_collector.post_grafana_annotations import get_all_annotations
import benchmark_results_collector.post_grafana_annotations as main
from tests.post_grafana_annotations_tests.constants import TIMESTAMP_MILLIS


@pytest.mark.parametrize(argnames=['dashboard_id', 'panel_id'],
                         argvalues=[(None, None),
                                    (101, None),
                                    (None, 23),
                                    (101, 23),
                                    ])
def test_posting_global_annotation(dashboard_id, panel_id, bearer_token, delete_annotations):
    text = 'test posting global mock_annotation'
    dashboard_id_dict = {'dashboardId': dashboard_id} if dashboard_id else {}
    panel_id_dict = {'panelId': panel_id} if panel_id else {}
    mock_annotation = {**dashboard_id_dict,
                       **panel_id_dict,
                       'time': TIMESTAMP_MILLIS,
                       'text': text,
                       'tags': ['test']
                       }

    assert main.post_annotation(bearer_token=bearer_token, data=mock_annotation) == HTTPStatus.OK

    all_annotations = get_all_annotations(bearer_token=bearer_token)

    response_annotation = next((annotation for annotation in all_annotations if annotation['text'] == text), None)
    assert response_annotation
    assert response_annotation['dashboardId'] == (dashboard_id or 0)
    assert response_annotation['panelId'] == (panel_id or 0)

    delete_annotations.append(response_annotation['id'])
