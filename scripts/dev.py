"""Start both installed local services; Ctrl+C stops only these children."""
import os
import shutil
import subprocess
import sys
import time
import socket
import signal
from urllib.request import urlopen
from urllib.error import URLError
from pathlib import Path

root = Path(__file__).resolve().parents[1]
python = root / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
node = shutil.which('node')
if not python.exists() or not node or not (root / 'frontend/node_modules/next').exists():
    raise SystemExit('Install backend and frontend dependencies first; see README.md.')
processes = []
launch_options = {'start_new_session': True} if os.name != 'nt' else {}


def stop_child(process, force=False):
    if os.name == 'nt':
        # The venv Python launcher and Next.js CLI can each own server children.
        # Stop only the process trees created by this launcher.
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL if force else signal.SIGTERM)
        except ProcessLookupError:
            pass


try:
    for port in (8000, 3000):
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=1):
                raise SystemExit(f'Port {port} is already in use. QueryMind may already be running at http://localhost:3000. Stop the existing server before starting another.')
        except OSError:
            pass
    processes.append(subprocess.Popen([str(python), '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000'], cwd=root / 'backend', **launch_options))
    print('Starting the backend and applying database migrations…', flush=True)
    deadline = time.monotonic() + 45
    while True:
        if processes[0].poll() is not None:
            raise SystemExit('The backend could not start. Check the error above; the frontend was not started.')
        try:
            with urlopen('http://127.0.0.1:8000/api/health/live', timeout=1) as response:
                if response.status == 200:
                    break
        except (URLError, OSError):
            pass
        if time.monotonic() >= deadline:
            raise SystemExit('The backend did not become ready within 45 seconds. Check its startup logs above.')
        time.sleep(.25)
    processes.append(subprocess.Popen([node, 'node_modules/next/dist/bin/next', 'dev', '--webpack', '--hostname', '127.0.0.1'], cwd=root / 'frontend', **launch_options))
    print('QueryMind: http://localhost:3000 | API: http://localhost:8000/docs', flush=True)
    while all(p.poll() is None for p in processes):
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    for p in processes:
        if p.poll() is None:
            stop_child(p)
    for p in processes:
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            stop_child(p, force=True)
