"""Start the local SQLite API in Docker without replacing existing app data."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
compose = ['docker', 'compose', '-f', 'docker-compose.yml', '-f',
           'infra/ollama-local.yml', '-f', 'infra/backend-local.yml']


def run(*arguments, **options):
    return subprocess.run(arguments, cwd=root, check=True, **options)


def main():
    if not (root / '.env').exists():
        run(sys.executable, 'scripts/configure.py')
    run(*compose, 'config', '--quiet')
    run(*compose, 'up', '-d', '--wait', 'redis', 'ollama')
    existing = subprocess.run(['docker', 'inspect', 'querymind-qdrant'],
                              cwd=root, capture_output=True, text=True)
    if existing.returncode:
        # A fresh installation gets persistent storage, with no public model/search port.
        run('docker', 'run', '-d', '--name', 'querymind-qdrant',
            '--restart', 'unless-stopped', '--network', 'querymind_default',
            '-v', 'querymind_qdrant_storage:/qdrant/storage', 'qdrant/qdrant:v1.20.2')
    else:
        container = json.loads(existing.stdout)[0]
        if not container['State']['Running']:
            run('docker', 'start', 'querymind-qdrant')
        if 'querymind_default' not in container['NetworkSettings']['Networks']:
            run('docker', 'network', 'connect', 'querymind_default', 'querymind-qdrant')
    run(*compose, 'up', '-d', '--build', '--wait', 'backend')
    print('Docker API: http://localhost:8000')
    print('Frontend: cd frontend, then npm run dev')
    print('Existing backend/data files remain on this computer; containers restart with Docker.')


if __name__ == '__main__':
    main()
