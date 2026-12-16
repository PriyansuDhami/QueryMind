"""Check QueryMind's public liveness endpoint without credentials or application writes."""
import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def health_url(origin):
    parsed = urlsplit(origin)
    if (
        parsed.scheme != 'https'
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.port
        or parsed.path not in ('', '/')
        or parsed.query
        or parsed.fragment
        or any(character.isspace() for character in origin)
    ):
        raise ValueError('Use the public HTTPS API origin, without credentials, port, path, query or fragment.')
    return origin.rstrip('/') + '/api/health/live'


def check(origin, attempts=3, timeout=45, retry_delay=5):
    endpoint = health_url(origin)
    if not 1 <= attempts <= 3 or not 1 <= timeout <= 60 or not 0 <= retry_delay <= 30:
        raise ValueError('Use 1–3 attempts, a 1–60 second timeout and a 0–30 second retry delay.')
    request = Request(endpoint, headers={'Accept': 'application/json', 'User-Agent': 'QueryMind-Health/1.0'})
    for attempt in range(attempts):
        reason = 'unexpected response'
        try:
            with urlopen(request, timeout=timeout) as response:
                if response.status == 200:
                    # A sleeping-host landing page or an HTML frontend is not API health.
                    payload = json.loads(response.read(4096))
                    if isinstance(payload, dict) and payload.get('status') == 'ok':
                        print('QueryMind API is responding.')
                        return True
                    reason = 'API did not report status ok'
                else:
                    reason = f'HTTP {response.status}'
        except HTTPError as error:
            reason = f'HTTP {error.code}'
        except (URLError, TimeoutError, OSError):
            reason = 'network error or timeout'
        except (ValueError, UnicodeError):
            reason = 'response was not valid API JSON'
        # Do not log bodies, cookies, authentication headers or raw exception URLs.
        print(f'Health attempt {attempt + 1}/{attempts}: {reason}.')
        if attempt + 1 < attempts:
            time.sleep(retry_delay)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', required=True, help='Public API origin, for example https://YOUR-SERVICE.onrender.com')
    parser.add_argument('--attempts', type=int, default=3)
    parser.add_argument('--timeout', type=int, default=45)
    args = parser.parse_args()
    try:
        healthy = check(args.url, attempts=args.attempts, timeout=args.timeout)
    except ValueError as error:
        parser.error(str(error))
    return 0 if healthy else 1


if __name__ == '__main__':
    raise SystemExit(main())
