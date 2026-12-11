"""Create local Docker environment without printing or overwriting credentials."""
import secrets
import base64
from pathlib import Path
root = Path(__file__).resolve().parents[1]
path = root / '.env'
if path.exists():
    raise SystemExit('.env already exists; refusing to overwrite secrets.')
path.write_text('\n'.join([f'MYSQL_ROOT_PASSWORD={secrets.token_hex(24)}', f'APP_DB_PASSWORD={secrets.token_hex(24)}', f'QUERY_DB_PASSWORD={secrets.token_hex(24)}', f'CONNECTION_ENCRYPTION_KEY={base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()}', 'OLLAMA_MODEL=llama3.2:3b', 'EMBEDDING_MODEL=nomic-embed-text', 'PUBLIC_ORIGIN=http://localhost:3000', 'REGISTRATION_ENABLED=true', '']), encoding='utf-8')
print('Created .env with independent random database credentials.')
