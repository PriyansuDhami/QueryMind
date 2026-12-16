"""Generate a fresh OCI server configuration without overwriting secrets."""
import argparse
import base64
import ipaddress
import os
from pathlib import Path
import re
import secrets
from urllib.parse import urlparse


def valid_hostname(value):
    value = value.lower().rstrip('.')
    try:
        ipaddress.ip_address(value)
    except ValueError:
        pass
    else:
        raise ValueError('Use a public DNS hostname, not a raw IP or self-signed HTTPS endpoint.')
    if not re.fullmatch(r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', value):
        raise ValueError('Enter only the public API DNS hostname, without a URL path.')
    if value.endswith(('.localhost', '.local', '.internal', '.invalid', '.example')) or value in {'localhost', 'example.com'}:
        raise ValueError('A real public DNS hostname is required for trusted HTTPS.')
    return value


def generate(output, hostname, origin, email):
    hostname = valid_hostname(hostname)
    parsed = urlparse(origin)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment or parsed.port:
        raise ValueError('Frontend origin must be an HTTPS origin without credentials, port, path, or query.')
    valid_hostname(parsed.hostname)
    if not re.fullmatch(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', email):
        raise ValueError('A valid certificate contact email is required.')
    values = {
        'MYSQL_ROOT_PASSWORD': secrets.token_hex(24),
        'APP_DB_PASSWORD': secrets.token_hex(24),
        'QUERY_DB_PASSWORD': secrets.token_hex(24),
        'CONNECTION_ENCRYPTION_KEY': base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
        'API_HOST': hostname,
        'PUBLIC_ORIGIN': origin.rstrip('/'),
        'ACME_EMAIL': email,
        'REGISTRATION_ENABLED': 'false',
        'OLLAMA_MODEL': 'llama3.2:3b',
        'EMBEDDING_MODEL': 'nomic-embed-text',
        'QM_DATA_DIR': '/srv/querymind/data',
        'QM_PUBLIC_DIR': '/srv/querymind/public',
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(''.join(f'{key}={value}\n' for key, value in values.items()))
    print('Created private server configuration. Values were not printed. Existing files are never replaced.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='/srv/querymind/config/.env')
    parser.add_argument('--api-host', required=True)
    parser.add_argument('--frontend-origin', required=True)
    parser.add_argument('--acme-email', required=True)
    args = parser.parse_args()
    try:
        generate(args.output, args.api_host, args.frontend_origin, args.acme_email)
    except (ValueError, FileExistsError) as error:
        raise SystemExit('Configuration refused: ' + str(error))
