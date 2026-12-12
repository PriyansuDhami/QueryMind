"""Real-service HTTP verification. Creates only new synthetic personal workspaces."""
import argparse
import json
import secrets
import time
import uuid
from pathlib import Path
import httpx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--api', default='http://localhost:8000/api')
    parser.add_argument('--output', default='.tools/assistant-live-report.json')
    args = parser.parse_args()
    report = {'checks': [], 'dialect': 'sqlite', 'real_model': True}
    # Long model calls can outlive a reverse proxy's HTTP keep-alive window.
    # Use fresh connections for probes; never replay a possibly completed write.
    with httpx.Client(base_url=args.api, timeout=600, limits=httpx.Limits(max_keepalive_connections=0), headers={'X-QueryMind-Request': '1'}) as client:
        def call(method, path, body=None):
            response = client.request(method, path, json=body)
            if not response.is_success:
                raise RuntimeError(f'{path}: HTTP {response.status_code} {response.text[:1200]}')
            return response.json()
        call('POST', '/auth/register', {'name': 'Assistant verification', 'email': f'live-{uuid.uuid4().hex}@example.test', 'password': secrets.token_urlsafe(32)})
        services = call('GET', '/health/ready')
        if services['environment'] == 'production':
            raise RuntimeError('Refusing to run integration writes in a production installation.')
        workspace = call('POST', '/connections', {'name': 'University integration ' + uuid.uuid4().hex[:8]})
        database_id = workspace['id']
        report['database_id'] = database_id
        conversation_id = None

        def turn(message, expected_operation=None, execute=False):
            nonlocal conversation_id
            print('Testing:', message, flush=True)
            started = time.monotonic()
            response = call('POST', '/assistant/chat', {'database_id': database_id, 'conversation_id': conversation_id, 'message': message})
            conversation_id = response['conversation_id']
            proposal = response.get('preview')
            if expected_operation:
                assert proposal and proposal['operation'] == expected_operation, response
            result = None
            if execute:
                result = call('POST', '/operations/execute', {'approval_token': proposal['approval_token'], 'approved': True, 'confirmation': proposal['confirmation']})
            report['checks'].append({'instruction': message, 'kind': response['kind'], 'sql': response.get('sql'), 'operation': proposal['operation'] if proposal else None, 'executed': execute, 'duration_seconds': round(time.monotonic() - started, 1), 'warnings': response.get('warnings', []), 'result': result})
            print('PASS:', response['kind'], proposal['operation'] if proposal else 'no SQL', flush=True)
            return response, result

        first, _ = turn('Create a students table.')
        assert first['kind'] == 'clarification'
        response, _ = turn('Use these fields: id INTEGER PRIMARY KEY, student_name TEXT, class TEXT, roll_number TEXT, section TEXT.', 'CREATE')
        assert call('GET', f'/schema?database_id={database_id}')['tables'] == [], 'Generation unexpectedly executed SQL.'
        response, _ = turn('Also add email as TEXT to that proposed table. Preserve all existing fields.', 'CREATE', True)
        table = next(t for t in call('GET', f'/schema?database_id={database_id}')['tables'] if t['name'] == 'students')
        assert {'id', 'student_name', 'class', 'roll_number', 'section', 'email'} <= {c['name'] for c in table['columns']}
        turn("Insert one student: id 1, student_name 'Asha', class '10', roll_number '001', section 'A', email 'asha@example.test'.", 'INSERT', True)
        response, result = turn('Show student_name and email for students in class 10, sorted by student_name.', 'SELECT', True)
        assert result['rows'] == [['Asha', 'asha@example.test']], result
        verified = call('POST', f"/queries/{result['query_id']}/verify")
        assert verified['verified']
        report['checks'].append({'check': 'real embedding and Qdrant query verification', 'passed': True})
        turn('Add an age INTEGER column to the existing students table.', 'ALTER', True)
        turn("Update the student with id 1 so age is 16. Keep every other value unchanged.", 'UPDATE', True)
        response, result = turn('Count students in each class. Return class and student_count, ordered by class.', 'SELECT', True)
        assert result['rows'] == [['10', 1]]
        turn('Delete the student whose id is 1.', 'DELETE', True)
        turn('Drop the students table.', 'DROP', True)
        assert call('GET', f'/schema?database_id={database_id}')['tables'] == []
        report['passed'] = True
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, default=str), encoding='utf-8')
    print('PASS: real conversational generation, clarification, refinement, schema refresh, approved DDL/DML, SELECT results, embedding and verification.', flush=True)


if __name__ == '__main__':
    main()
