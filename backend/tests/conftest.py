"""Optional PostgreSQL runs use a fresh schema per test, never an existing table."""
import os
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url


@pytest.fixture
def test_database_url(tmp_path):
    base = os.getenv('RESCUELINK_TEST_DATABASE_URL')
    if not base:
        return f'sqlite:///{tmp_path}/test.db'
    if make_url(base).get_backend_name() != 'postgresql':
        raise ValueError('RESCUELINK_TEST_DATABASE_URL must be a dedicated PostgreSQL development database')
    schema = 'test_' + uuid.uuid4().hex
    engine = create_engine(base)
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA {schema}'))
    engine.dispose()
    # Keep the test schemas as evidence; never truncate/drop an existing database.
    return make_url(base).update_query_dict({'options': f'-csearch_path={schema}'}).render_as_string(hide_password=False)
