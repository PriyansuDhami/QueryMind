import asyncio
from contextlib import closing
from qdrant_client import QdrantClient, models
from app.rag import scope_filter
from app.ai import load_mcp_schema


def test_real_mcp_stdio():
    metadata = asyncio.run(load_mcp_schema())
    assert metadata['database_id'] == 'commerce'
    assert len(metadata['tables']) == 4


def test_qdrant_local_isolation():
    with closing(QdrantClient(':memory:')) as c:
        c.create_collection('queries', vectors_config=models.VectorParams(size=3, distance=models.Distance.COSINE))
        c.upsert('queries', [models.PointStruct(id=i, vector=[1.0, 0.0, 0.0], payload={'user_id': u, 'database_id': d, 'schema_hash': s, 'verified': True}) for i, (u, d, s) in enumerate([('u1', 'db1', 'h1'), ('u2', 'db1', 'h1'), ('u1', 'db2', 'h1'), ('u1', 'db1', 'h2')])])
        result = c.query_points('queries', query=[1.0, 0.0, 0.0], query_filter=scope_filter('u1', 'db1', 'h1')).points
        assert len(result) == 1
        assert result[0].id == 0
