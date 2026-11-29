import pytest

def test_postgres_concurrent_quota_and_duplicate(test_database_url):
    if not test_database_url.startswith('postgresql'):
        pytest.skip('Requires PostgreSQL advisory locks')
    from concurrent.futures import ThreadPoolExecutor
    from cryptography.hazmat.primitives.asymmetric import ec
    from fastapi.testclient import TestClient
    from app.main import create_app
    from test_api import ADMIN, GATEWAY, UPLOAD, AUTH, packet

    key = ec.generate_private_key(ec.SECP256R1())
    packets = [packet(_key=key) for _ in range(40)]
    app = create_app(test_database_url, ADMIN, GATEWAY)
    with TestClient(app) as c:
        with ThreadPoolExecutor(max_workers=8) as pool:
            statuses = list(pool.map(lambda p: c.post('/api/v1/sos', headers=UPLOAD, json=p).status_code, packets))
        assert statuses.count(201) == 30
        assert statuses.count(429) == 10
        accepted = packets[statuses.index(201)]
        with ThreadPoolExecutor(max_workers=8) as pool:
            retries = list(pool.map(lambda _: c.post('/api/v1/sos', headers=UPLOAD, json=accepted), range(12)))
        assert all(r.status_code == 200 and r.json()['duplicate'] for r in retries)
        assert c.get('/api/v1/sos', headers=AUTH).json()['total'] == 30
        assert len(c.get(f"/api/v1/sos/{accepted['message_id']}/events", headers=AUTH).json()) == 1
