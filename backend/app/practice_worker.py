"""One disposable subprocess per practice request, with OS limits where available."""
import json
import sys
try:
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (384 * 1024 * 1024, 384 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
except ImportError:
    pass  # Windows still receives the parent timeout and SQLite VM-step limit.
from .practice import check_sample, grade, question_by_id

if __name__ == '__main__':
    request = json.loads(sys.stdin.read(131072))
    try:
        question = request.get('question') or question_by_id(request['id'])
        result = grade(question, request['sql']) if request['submit'] else check_sample(question, request['sql'])
        print(json.dumps({'result': result}))
    except Exception as exc:
        print(json.dumps({'error': str(exc)}))
