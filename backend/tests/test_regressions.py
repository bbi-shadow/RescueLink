"""Malformed credentials must be rejected without crashing the API."""
import pytest
from test_api import client


@pytest.mark.parametrize('path,method,header', [
    ('/api/v1/sos', 'get', 'Authorization'),
    ('/api/v1/sos', 'post', 'X-Drill-Key'),
])
def test_non_ascii_token_rejected(client, path, method, header):
    response = getattr(client, method)(path, headers={header.encode(): b'Bearer invalid-\xe9'})
    assert response.status_code == 401

