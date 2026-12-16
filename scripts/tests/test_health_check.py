import contextlib
import importlib.util
import io
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.error import URLError

spec = importlib.util.spec_from_file_location('querymind_health', Path(__file__).resolve().parents[1] / 'check_health.py')
health = importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)


class Response:
    def __init__(self, body, status=200):
        self.body = body
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self.body[:limit]


class HealthCheckTests(unittest.TestCase):
    def test_checks_only_liveness_with_no_credentials_or_writes(self):
        with patch.object(health, 'urlopen', return_value=Response(b'{"status":"ok"}')) as send:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(health.check('https://querymind-test.onrender.com/'))
        request = send.call_args.args[0]
        self.assertEqual(request.full_url, 'https://querymind-test.onrender.com/api/health/live')
        self.assertEqual(request.get_method(), 'GET')
        self.assertIsNone(request.data)
        self.assertFalse(any(name.lower() in {'authorization', 'cookie'} for name, value in request.header_items()))

    def test_retries_a_cold_start_but_does_not_accept_a_host_landing_page(self):
        replies = [Response(b'<html>Starting up</html>'), URLError('unreachable'), Response(b'{"status":"ok"}')]
        with patch.object(health, 'urlopen', side_effect=replies) as send, patch.object(health.time, 'sleep') as sleep:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(health.check('https://querymind-test.onrender.com'))
        self.assertEqual(send.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_failure_is_bounded_and_does_not_print_server_data(self):
        with patch.object(health, 'urlopen', return_value=Response(b'{"status":"failed","private":"DO_NOT_LOG"}')) as send:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertFalse(health.check('https://querymind-test.onrender.com', attempts=2, retry_delay=0))
        self.assertEqual(send.call_count, 2)
        self.assertNotIn('DO_NOT_LOG', output.getvalue())

    def test_rejects_credentials_and_non_origin_urls_before_network_access(self):
        with patch.object(health, 'urlopen') as send:
            for origin in ['http://api.test', 'https://name:secret@api.test', 'https://api.test/?token=secret', 'https://api.test/path', 'https://api.test/#secret', 'https://api.test:8000', 'https://api.test\n']:
                with self.subTest(origin=origin), self.assertRaises(ValueError):
                    health.check(origin)
            send.assert_not_called()


if __name__ == '__main__':
    unittest.main()
