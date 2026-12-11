from app import ai
from app.rag import scope_filter
from app.schema import inspect_schema, seed_local


def test_graph_retries_and_never_executes(monkeypatch):
    seed_local()
    async def schema():
        return inspect_schema()
    monkeypatch.setattr(ai, 'load_mcp_schema', schema)
    monkeypatch.setattr(ai.rag, 'retrieve', lambda *a: [{'question': 'unsafe', 'sql': 'SELECT * FROM users'}])
    responses = iter(['SELECT missing FROM customers', 'SELECT name FROM customers'])
    monkeypatch.setattr(ai, 'chat', lambda *a: next(responses))
    result = ai.generate('Names', 'user-a')
    assert result['attempts'] == 2
    assert result['examples'] == []
    assert result['error'] == ''


def test_scoped_retrieval_filter():
    f = scope_filter('u1', 'commerce', 'hash1').model_dump()
    values = {c['key']: c['match']['value'] for c in f['must']}
    assert values == {'user_id': 'u1', 'database_id': 'commerce', 'schema_hash': 'hash1', 'verified': True}
