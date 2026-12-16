import base64
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import tempfile
import unittest

source = Path(__file__).resolve().parents[1] / 'configure.py'
spec = importlib.util.spec_from_file_location('oci_configuration', source)
configuration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(configuration)


class ConfigurationTests(unittest.TestCase):
    def create(self, path, **overrides):
        arguments = {'hostname': 'querymind-test.duckdns.org', 'origin': 'https://querymind-preview.vercel.app', 'email': 'owner@example.net'}
        arguments.update(overrides)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            configuration.generate(path, **arguments)
        return output.getvalue()

    def test_existing_credentials_are_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env'
            path.write_text('existing private configuration')
            with self.assertRaises(FileExistsError):
                self.create(path)
            self.assertEqual(path.read_text(), 'existing private configuration')

    def test_generated_credentials_are_private_and_not_printed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env'
            output = self.create(path)
            values = dict(line.split('=', 1) for line in path.read_text().splitlines())
            for name in ['MYSQL_ROOT_PASSWORD', 'APP_DB_PASSWORD', 'QUERY_DB_PASSWORD', 'CONNECTION_ENCRYPTION_KEY']:
                self.assertNotIn(values[name], output)
            self.assertEqual(len(base64.urlsafe_b64decode(values['CONNECTION_ENCRYPTION_KEY'])), 32)
            self.assertEqual(len({values[name] for name in ['MYSQL_ROOT_PASSWORD', 'APP_DB_PASSWORD', 'QUERY_DB_PASSWORD']}), 3)
            if os.name == 'posix':
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_untrusted_or_malformed_targets_are_rejected_before_writing(self):
        invalid = [
            {'hostname': '127.0.0.1'}, {'hostname': 'localhost'},
            {'hostname': 'https://api.example.com/path'},
            {'origin': 'http://querymind-preview.vercel.app'},
            {'origin': 'https://user:password@example.com'},
            {'origin': 'https://querymind-preview.vercel.app/path'},
            {'email': 'owner@example.net\nINJECTED=value'},
            {'email': 'owner${MISSING}@example.net'},
        ]
        with tempfile.TemporaryDirectory() as folder:
            for index, values in enumerate(invalid):
                path = Path(folder) / f'{index}.env'
                with self.subTest(values=values), self.assertRaises(ValueError):
                    self.create(path, **values)
                self.assertFalse(path.exists())


if __name__ == '__main__':
    unittest.main()
