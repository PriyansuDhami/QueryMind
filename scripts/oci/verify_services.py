"""Read-only dependency checks, executed inside the production backend container."""
import httpx
from redis import Redis
from sqlalchemy import text
from app.config import settings
from app.db import app_engine
from app.schema import inspect_schema

assert settings.environment == 'production'
assert settings.cookie_secure and settings.connection_encryption_key
with app_engine.connect() as connection:
    connection.execute(text('SELECT 1'))
print('Application database: ready')
inspect_schema()
print('Query database: ready')
redis = Redis.from_url(settings.redis_url, socket_connect_timeout=5, socket_timeout=5)
try:
    assert redis.ping()
finally:
    redis.close()
print('Redis: ready')
with httpx.Client(timeout=15) as client:
    client.get(settings.qdrant_url + '/readyz').raise_for_status()
    tags = client.get(settings.ollama_url + '/api/tags')
    tags.raise_for_status()
    names = {model['name'] for model in tags.json()['models']}
    for model in (settings.ollama_model, settings.embedding_model):
        assert model in names or model + ':latest' in names, 'A configured model has not been downloaded.'
print('Qdrant and both Ollama models: ready')
print('These checks do not benchmark inference or replace a real authenticated SQL-assistant test.')
