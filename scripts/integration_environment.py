"""Generate isolated Docker test secrets, or run tests with task-local credentials."""
import os
from pathlib import Path
import secrets
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
path = root / '.tools/integration.env'
path.parent.mkdir(exist_ok=True)
if not path.exists():
    path.write_text('\n'.join(f'{name}={secrets.token_hex(24)}' for name in ['MYSQL_ROOT_PASSWORD', 'APP_DB_PASSWORD', 'QUERY_DB_PASSWORD', 'POSTGRES_PASSWORD', 'TEST_READER_PASSWORD', 'TEST_WRITER_PASSWORD']) + '\n')
    print('Generated isolated integration secrets without printing values.')
if len(sys.argv) > 1:
    values = dict(line.split('=', 1) for line in path.read_text().splitlines() if '=' in line)
    env = dict(os.environ)
    env['QM_MYSQL_READ_URL'] = f"mysql+pymysql://qm_test_reader:{values['TEST_READER_PASSWORD']}@127.0.0.1:53306/qm_test"
    env['QM_MYSQL_WRITE_URL'] = f"mysql+pymysql://qm_test_writer:{values['TEST_WRITER_PASSWORD']}@127.0.0.1:53306/qm_test"
    env['QM_POSTGRES_READ_URL'] = f"postgresql+psycopg://qm_test_reader:{values['TEST_READER_PASSWORD']}@127.0.0.1:55432/qm_test"
    env['QM_POSTGRES_WRITE_URL'] = f"postgresql+psycopg://qm_test_writer:{values['TEST_WRITER_PASSWORD']}@127.0.0.1:55432/qm_test"
    if sys.argv[1] == 'legacy':
        env['QUERY_DATABASE_URL'] = f"mysql+pymysql://qm_reader:{values['QUERY_DB_PASSWORD']}@127.0.0.1:53306/commerce"
        env['QM_TEST_MYSQL'] = '1'
        args = ['tests/test_mysql_live.py']
    else:
        args = ['tests/test_dialects_live.py']
        if sys.argv[1] == 'ai':
            env['QM_TEST_LIVE_AI'] = '1'
    python = root / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    raise SystemExit(subprocess.call([str(python), '-m', 'pytest', *args, '-q', '--basetemp', str(root / '.tools' / ('dialect-tests-' + secrets.token_hex(4)))], cwd=root / 'backend', env=env))
