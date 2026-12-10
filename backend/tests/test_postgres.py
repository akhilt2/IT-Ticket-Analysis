"""Run against a disposable pgvector database through TEST_DATABASE_URL."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from uuid import uuid4

import pytest

URL = os.getenv('TEST_DATABASE_URL')
pytestmark = pytest.mark.skipif(not URL, reason='Set TEST_DATABASE_URL to a disposable pgvector database')


@pytest.fixture(scope='module')
def store():
    from backend.scripts.migrate import migrate
    from backend.scripts.seed import seed
    from backend.ticket_api.storage import PostgresStore
    migrate(URL)
    migrate(URL)  # Verify safe migration rerun.
    seed(URL)
    repository = PostgresStore(URL)
    yield repository
    repository.pool.close()


def test_durable_session_scoped_workflow(store):
    from fastapi.testclient import TestClient
    from backend.ticket_api.main import create_app
    from backend.ticket_api.storage import PostgresStore
    client = TestClient(create_app(store=store))
    token = client.post('/api/v1/sessions').json()['token']
    client.headers['Authorization'] = 'Bearer ' + token
    body = dict(title='VPN unavailable', description='VPN connection fails with 809', application='VPN', environment='prod')
    created = client.post('/api/v1/tickets', json=body, headers={'Idempotency-Key':'ticket-pg-001'})
    assert created.status_code == 201, created.text
    tid = created.json()['id']
    response = client.post(f'/api/v1/tickets/{tid}/analyses', json={}, headers={'Idempotency-Key':'analysis-pg-01'})
    assert response.status_code == 201, response.text
    assert response.json()['resolution_paths']
    second_store = PostgresStore(URL)
    try:
        reconnected = TestClient(create_app(store=second_store))
        reconnected.headers['Authorization'] = 'Bearer ' + token
        persisted = reconnected.get(f'/api/v1/tickets/{tid}').json()
        assert persisted == client.get(f'/api/v1/tickets/{tid}').json()
        assert persisted['created_at'] == created.json()['created_at']
        assert persisted['recommended_at'] is not None
        audit = reconnected.get(f"/api/v1/analyses/{response.json()['id']}/audit")
        assert audit.status_code == 200
        assert audit.json()['analysis']['kb_matches'][0]['version'] == '1'
        reconnected.headers['Authorization'] = 'Bearer ' + reconnected.post('/api/v1/sessions').json()['token']
        assert reconnected.get(f'/api/v1/tickets/{tid}').status_code == 404
    finally:
        second_store.pool.close()


def test_concurrent_idempotency_and_rollback(store):
    from backend.ticket_api.storage import Conflict
    sid = str(uuid4())
    store.save('sessions', {'id':sid,'session_id':sid})
    calls = []
    def action():
        calls.append(1)
        return store.save('tickets', {'id':str(uuid4()),'session_id':sid})
    def invoke(_):
        return store.atomic(sid, 'concurrent-key', {'payload':'same'}, action)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(invoke, range(4)))
    assert len({r['id'] for r in results}) == 1
    assert len(calls) == 1
    with pytest.raises(Conflict):
        store.atomic(sid, 'concurrent-key', {'payload':'different'}, action)
    def broken():
        action()
        raise ValueError('rollback')
    with pytest.raises(ValueError):
        store.atomic(sid, 'failed-key', {}, broken)
    assert len(store.list('tickets',sid)) == 1


def test_filtered_lexical_and_vector_search(store):
    now = datetime(2026,12,10,tzinfo=timezone.utc)
    hits = store.search('VPN connection 809', {'environment':'prod'}, now)
    assert {h['id'] for h in hits} >= {'KB-VPN','HIST-VPN'}
    assert store.search('VPN 809', {'environment':'dev'}, now) == []
    assert store.search('VPN 809', {'date_from':'2026-02-01'}, now) == []
    # A synthetic unit vector verifies the SQL branch/dimension contract, not embedding quality.
    vector = [1.0] + [0.0] * 1535
    import json
    with store.connection() as conn:
        conn.execute("UPDATE evidence_sources SET embedding=%s::vector, embedding_model='text-embedding-3-small' WHERE id='KB-VPN'", (json.dumps(vector),))
    semantic = store.search('unmatchedword', {}, now, vector)
    assert semantic[0]['id'] == 'KB-VPN'
    assert store.search('unmatchedword', {'environment':'dev'}, now, vector) == []


def test_database_prevents_cross_session_link(store):
    import psycopg
    one, two = str(uuid4()), str(uuid4())
    for sid in (one,two):
        store.save('sessions', {'id':sid,'session_id':sid})
    ticket = store.save('tickets', {'id':str(uuid4()),'session_id':one})
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        store.save('analyses', {'id':str(uuid4()),'session_id':two,'ticket_id':ticket['id']})
