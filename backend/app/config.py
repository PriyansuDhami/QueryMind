from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    app_database_url: str = 'sqlite:///./data/app.db'
    migration_database_url: str = ''
    query_database_url: str = 'sqlite:///./data/commerce.db'
    database_id: str = 'commerce'
    database_name: str = 'Commerce workspace'
    allowed_tables: str = 'customers,orders,products,order_items'
    cors_origins: str = 'http://localhost:3000'
    cookie_secure: bool = False
    environment: str = 'development'
    ollama_url: str = 'http://localhost:11434'
    ollama_model: str = 'llama3.2:3b'
    embedding_model: str = 'nomic-embed-text'
    qdrant_url: str = 'http://localhost:6333'
    qdrant_api_key: str = ''
    ollama_api_key: str = ''
    redis_url: str = ''
    query_timeout_ms: int = 3000
    row_limit: int = 500
    session_hours: int = 24
    registration_enabled: bool = True
    connection_encryption_key: str = ''
    workspace_directory: str = './data/workspaces'
    workspace_provider: str = 'sqlite'
    workspace_admin_database_url: str = ''
    bootstrap_sample_database: bool = False
    approval_seconds: int = 300
    max_affected_rows: int = 1000
    api_requests_per_minute: int = 120
    auth_requests_per_minute: int = 12


settings = Settings()
Path('data').mkdir(exist_ok=True)
