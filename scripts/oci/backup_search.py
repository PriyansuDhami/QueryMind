"""Create and download a Qdrant snapshot while application writers are stopped."""
import hashlib
import os
from pathlib import Path
from urllib.parse import quote
import httpx
from app.config import settings

headers = {'api-key': settings.qdrant_api_key} if settings.qdrant_api_key else {}
target = Path('/backup/search.snapshot')
with httpx.Client(timeout=180, headers=headers) as client:
    response = client.post(settings.qdrant_url + '/snapshots')
    response.raise_for_status()
    name = response.json()['result']['name']
    digest = hashlib.sha256()
    size = 0
    with client.stream('GET', settings.qdrant_url + '/snapshots/' + quote(name, safe='')) as download:
        download.raise_for_status()
        with target.open('xb') as handle:
            for chunk in download.iter_raw():
                handle.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        if download.headers.get('content-length') and size != int(download.headers['content-length']):
            raise RuntimeError('Incomplete search snapshot download; the server copy was retained.')
    if size == 0:
        raise RuntimeError('Empty search snapshot; the server copy was retained.')
    checksum = Path('/backup/search.snapshot.sha256')
    checksum.write_text(digest.hexdigest() + '  search.snapshot\n')
    for path in (target, checksum):
        path.chmod(0o600)
        os.chown(path, int(os.environ['BACKUP_OWNER_UID']), int(os.environ['BACKUP_OWNER_GID']))
    # Remove only the temporary server-side export created above, not live data.
    client.delete(settings.qdrant_url + '/snapshots/' + quote(name, safe='')).raise_for_status()
print('Search/documentation snapshot downloaded and checksummed; temporary server export removed.')
