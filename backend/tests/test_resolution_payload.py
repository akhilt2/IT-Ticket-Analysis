import json
from datetime import datetime, timezone

import httpx
from openai import OpenAI

from backend.tests.test_evidence import source
from backend.ticket_api.analysis import Analyzer
from backend.ticket_api.provider import OpenAIProvider
from backend.ticket_api.storage import MemoryStore


def test_only_eligible_retrieval_hits_reach_resolution_model(monkeypatch):
    monkeypatch.setenv('ENABLE_OPENAI_CLASSIFICATION', 'false')
    monkeypatch.setenv('ENABLE_OPENAI_RESOLUTIONS', 'true')
    monkeypatch.setenv('ENABLE_EMBEDDINGS', 'false')
    captured = []

    def respond(request):
        assert request.url.path == '/v1/chat/completions'
        messages = json.loads(request.content)['messages']
        captured.append(json.loads(messages[1]['content']))
        decision = {
            'confidence': 0.9,
            'insufficient_evidence': False,
            'recommendations': [{'source_id': 'KB-VPN', 'step_indexes': [0]}],
        }
        return httpx.Response(200, json={
            'id': 'chat_test', 'object': 'chat.completion', 'created': 1, 'model': 'test',
            'choices': [{'index': 0, 'finish_reason': 'stop',
                         'message': {'role': 'assistant', 'content': json.dumps(decision)}}],
        })

    with httpx.Client(transport=httpx.MockTransport(respond)) as transport:
        client = OpenAI(api_key='test-only', base_url='https://test.invalid/v1',
                        http_client=transport, max_retries=0)
        approved = source()
        store = MemoryStore([approved, source(id='KB-UNREVIEWED', reviewed=False)])
        analyzer = Analyzer(store, OpenAIProvider(client=client))
        ticket = {'description': 'VPN error 809', 'application': 'VPN', 'environment': 'prod'}
        result = analyzer.analyze(ticket, {}, datetime(2026, 12, 10, tzinfo=timezone.utc))

    assert {hit['id'] for hit in result['kb_matches']} == {'KB-VPN', 'KB-UNREVIEWED'}
    assert len(captured) == 1
    assert captured[0]['ticket'] == ticket
    assert [hit['id'] for hit in captured[0]['sources']] == ['KB-VPN']
    assert captured[0]['sources'][0]['steps'] == approved['steps']
    assert result['resolution_paths'][0]['steps'][0]['evidence'][0]['source_id'] == 'KB-VPN'
