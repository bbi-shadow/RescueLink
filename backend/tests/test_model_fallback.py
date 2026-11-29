import json
from pathlib import Path

import pytest
from test_api import client, packet, AUTH, UPLOAD


@pytest.mark.parametrize('content', ['{broken', '{}', '{"vocabulary": []}'])
def test_invalid_model_falls_back_without_losing_sos(client, tmp_path, monkeypatch, content):
    path = tmp_path/'broken-model.json'
    path.write_text(content)
    monkeypatch.setenv('TRIAGE_MODEL', str(path))
    result = client.post('/api/v1/triage/preview', headers=AUTH, json={'text':'diễn tập có người bất tỉnh'})
    assert result.status_code == 200
    assert result.json()['model_version'] == 'rules-v0.2-no-model'
    assert result.json()['suggested_priority'] == 1
    assert result.json()['requires_review'] and result.json()['confidence'] is None
    assert client.post('/api/v1/sos', headers=UPLOAD, json=packet()).status_code == 201


def test_invalid_weight_dimensions_rejected(tmp_path):
    from app.ml import TextClassifier
    source = Path(__file__).resolve().parents[2]/'ai/artifacts/triage_model.json'
    model = json.loads(source.read_text())
    model['coef'][0] = []
    path = tmp_path/'dimensions.json'
    path.write_text(json.dumps(model))
    with pytest.raises(ValueError):
        TextClassifier(path)


def test_server_and_training_artifacts_match():
    root = Path(__file__).resolve().parents[2]
    assert (root/'backend/models/triage_model.json').read_bytes() == (root/'ai/artifacts/triage_model.json').read_bytes()
