"""Opt-in smoke gate using real Ollama, MCP, Qdrant and the seeded workspace."""
from contextlib import closing
import secrets
import uuid
import httpx
from qdrant_client import QdrantClient, models
from sqlalchemy import delete
from .config import settings
from .db import SessionLocal
from .models import User, Session, Query, Audit
from .rag import retrieve, COLLECTION
from .schema import inspect_schema


def main():
    if settings.environment == 'production':
        raise SystemExit('Smoke test is restricted to development installations with synthetic data.')
    user_id, query_id = None, None
    question = 'List id and name of all customers, ordered by id ascending.'
    try:
        with httpx.Client(base_url='http://127.0.0.1:8000/api', timeout=420, headers={'X-QueryMind-Request': '1'}) as client:
            response = client.post('/auth/register', json={'name': 'Service smoke', 'email': f'smoke-{uuid.uuid4().hex}@example.test', 'password': secrets.token_urlsafe(32)})
            response.raise_for_status()
            user_id = response.json()['id']
            generated = client.post('/assistant/generate', json={'question': question})
            generated.raise_for_status()
            query = generated.json()
            assert query['status'] == 'generated'
            assert not query.get('warnings'), query.get('warnings')
            query_id = query['id']
            result = client.post('/queries/execute', json={'sql': query['sql'], 'query_id': query_id, 'approved': True})
            result.raise_for_status()
            assert result.json()['rows'][0] == [1, 'Asha Rao'], 'Unexpected result; run this gate against the synthetic seed only.'
            verified = client.post(f'/queries/{query_id}/verify')
            verified.raise_for_status()
            assert verified.json()['verified']
            fingerprint = inspect_schema()['fingerprint']
            examples = retrieve(question, user_id, settings.database_id, fingerprint)
            assert any(e['sql'] == query['sql'] for e in examples)
            assert retrieve(question, str(uuid.uuid4()), settings.database_id, fingerprint) == []
        print('PASS: live MCP, Ollama generation, approved database execution, embedding, Qdrant promotion and scoped retrieval.')
    finally:
        if query_id:
            try:
                with closing(QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)) as qdrant:
                    qdrant.delete(COLLECTION, points_selector=models.PointIdsList(points=[query_id]), wait=True)
            except Exception:
                pass
        if user_id:
            with SessionLocal() as db:
                for model in (Session, Query, Audit):
                    db.execute(delete(model).where(model.user_id == user_id))
                db.execute(delete(User).where(User.id == user_id))
                db.commit()


if __name__ == '__main__':
    main()
