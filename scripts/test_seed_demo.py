"""The demo batch must survive re-runs and partial upload retries."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from seed_demo import load_packets
from fastapi.testclient import TestClient
from app.main import create_app
from app.protocol import Envelope, verify_envelope


def test_seed_replay_is_persistent_and_idempotent(tmp_path):
    state = tmp_path / 'private' / 'demo.json'
    original = load_packets(state)
    assert load_packets(state) == original
    assert len({p['message_id'] for p in original}) == 3
    for p in original:
        assert verify_envelope(Envelope(**p)).is_drill
    admin, gateway = 'a' * 40, 'g' * 40
    auth = {'Authorization': 'Bearer ' + admin}
    upload = {'X-Drill-Key': gateway}
    url = f'sqlite:///{tmp_path}/seed.db'
    with TestClient(create_app(url, admin, gateway)) as client:
        assert client.post('/api/v1/sos', headers=upload, json=original[0]).status_code == 201
    # Restart API and replay the entire batch after a partially successful upload.
    with TestClient(create_app(url, admin, gateway)) as client:
        for batch in (load_packets(state), load_packets(state)):
            for p in batch:
                assert client.post('/api/v1/sos', headers=upload, json=p).status_code in (200, 201)
        assert client.get('/api/v1/sos', headers=auth).json()['total'] == 3
        for p in original:
            assert len(client.get(f"/api/v1/sos/{p['message_id']}/events", headers=auth).json()) == 1
