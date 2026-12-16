"""Run as root in a temporary container after stopping application writers."""
import os
from pathlib import Path
import sqlite3
from urllib.parse import quote

source = Path('/source/workspaces')
destination = Path('/backup/workspaces')
destination.mkdir(mode=0o700, parents=True, exist_ok=True)
owner = int(os.environ['BACKUP_OWNER_UID'])
group = int(os.environ['BACKUP_OWNER_GID'])
count = 0
for path in source.glob('*.db'):
    if path.is_symlink():
        raise RuntimeError('Refusing to follow a workspace symlink during backup.')
    target = destination / path.name
    reader = sqlite3.connect('file:' + quote(str(path), safe='/') + '?mode=ro', uri=True)
    writer = sqlite3.connect(target)
    try:
        reader.backup(writer)
        assert writer.execute('PRAGMA quick_check').fetchone() == ('ok',)
    finally:
        writer.close()
        reader.close()
    target.chmod(0o600)
    os.chown(target, owner, group)
    count += 1
os.chown(destination, owner, group)
print(f'Consistent personal workspace snapshots created: {count}')
