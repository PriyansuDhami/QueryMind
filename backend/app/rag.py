import uuid
from contextlib import closing
import httpx
from qdrant_client import QdrantClient, models
from .config import settings

COLLECTION = 'querymind_verified_v1'
DOCUMENT_COLLECTION = 'querymind_documents_v1'


def embed(text):
    with httpx.Client(timeout=60) as client:
        response = client.post(f'{settings.ollama_url}/api/embed', headers={'Authorization': f'Bearer {settings.ollama_api_key}'} if settings.ollama_api_key else {}, json={'model': settings.embedding_model, 'input': text[:8000]})
        response.raise_for_status()
        return response.json()['embeddings'][0]


def scope_filter(user_id, database_id, schema_hash):
    return models.Filter(must=[models.FieldCondition(key=k, match=models.MatchValue(value=v)) for k, v in {'user_id': user_id, 'database_id': database_id, 'schema_hash': schema_hash, 'verified': True}.items()])


def retrieve(question, user_id, database_id, schema_hash):
    vector = embed(question)
    with closing(QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None, timeout=5)) as client:
        if not client.collection_exists(COLLECTION):
            return []
        results = client.query_points(collection_name=COLLECTION, query=vector, query_filter=scope_filter(user_id, database_id, schema_hash), limit=3).points
        return [{'question': p.payload['question'], 'sql': p.payload['sql']} for p in results]


def promote(query):
    vector = embed(query.question)
    with closing(QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None, timeout=5)) as client:
        if not client.collection_exists(COLLECTION):
            try:
                client.create_collection(COLLECTION, vectors_config=models.VectorParams(size=len(vector), distance=models.Distance.COSINE))
            except Exception:
                if not client.collection_exists(COLLECTION):
                    raise
        for field in ('user_id', 'database_id', 'schema_hash'):
            client.create_payload_index(COLLECTION, field_name=field, field_schema=models.PayloadSchemaType.KEYWORD, wait=True)
        client.upsert(COLLECTION, points=[models.PointStruct(id=str(uuid.UUID(query.id)), vector=vector, payload={'user_id': query.user_id, 'database_id': query.database_id, 'schema_hash': query.schema_hash, 'verified': True, 'question': query.question, 'sql': query.sql})], wait=True)


def save_document(user_id, database_id, schema_hash, title, content):
    vector = embed(title + '\n' + content)
    with closing(QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None, timeout=5)) as client:
        if not client.collection_exists(DOCUMENT_COLLECTION):
            try:
                client.create_collection(DOCUMENT_COLLECTION, vectors_config=models.VectorParams(size=len(vector), distance=models.Distance.COSINE))
            except Exception:
                if not client.collection_exists(DOCUMENT_COLLECTION):
                    raise
        for field in ('user_id', 'database_id', 'schema_hash'):
            client.create_payload_index(DOCUMENT_COLLECTION, field_name=field, field_schema=models.PayloadSchemaType.KEYWORD, wait=True)
        document_id = str(uuid.uuid5(uuid.NAMESPACE_URL, json_key(user_id, database_id, schema_hash, title)))
        client.upsert(DOCUMENT_COLLECTION, points=[models.PointStruct(id=document_id, vector=vector, payload={'user_id': user_id, 'database_id': database_id, 'schema_hash': schema_hash, 'verified': True, 'title': title, 'content': content})], wait=True)
        return document_id


def json_key(*values):
    import json
    return json.dumps(values)


def retrieve_documents(question, user_id, database_id, schema_hash):
    with closing(QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None, timeout=5)) as client:
        if not client.collection_exists(DOCUMENT_COLLECTION):
            return []
        points = client.query_points(collection_name=DOCUMENT_COLLECTION, query=embed(question), query_filter=scope_filter(user_id, database_id, schema_hash), limit=3).points
        return [{'title': p.payload['title'], 'content': p.payload['content']} for p in points]
