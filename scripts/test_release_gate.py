"""A stale, cross-platform or container-only receipt must not release a package."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

spec = importlib.util.spec_from_file_location('gate', Path(__file__).with_name('release-gate.py'))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.package = Path(self.temp.name) / 'artex-2.9.0-windows-amd64.zip'
        with zipfile.ZipFile(self.package, 'w') as archive:
            for name, value in {'artex.exe': b'fixture', 'README.md': b'docs', 'LICENSE': b'license',
                                'THIRD_PARTY_NOTICES.md': b'notices', 'screenshots/demo.jpg': b'image',
                                'licenses/font.txt': b'license', 'config.example.json': b'{"database":{"password":""}}'}.items():
                archive.writestr('release/' + name, value)
        self.receipt = {'schema': 1, 'version': '2.9.0', 'os': 'windows', 'arch': 'amd64',
                        'binary_sha256': hashlib.sha256(b'fixture').hexdigest(),
                        'package_sha256': hashlib.sha256(self.package.read_bytes()).hexdigest(),
                        'runtime_environment': 'native', 'real_model_calls': 0, 'target_requests': 0,
                        'checks': {'fresh_install': 'passed', 'database_setup': 'passed'}}

    def test_receipt_bound_to_package(self):
        result = gate.verify(self.package, self.receipt, '2.9.0')
        self.assertEqual(result['sha256'], hashlib.sha256(self.package.read_bytes()).hexdigest())

    def test_mismatches_do_not_establish_support(self):
        for key, value in [('version', '2.8.0'), ('os', 'darwin'), ('arch', 'arm64'),
                           ('binary_sha256', '0'*64), ('runtime_environment', 'linux-container'),
                           ('checks', {'fresh_install': 'passed'}), ('real_model_calls', 1), ('package_sha256', '0'*64)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                gate.verify(self.package, {**self.receipt, key: value}, '2.9.0')

    def test_runtime_file_still_rejected(self):
        with zipfile.ZipFile(self.package, 'a') as archive:
            archive.writestr('release/secrets.key', b'fixture')
        with self.assertRaises(ValueError):
            gate.verify(self.package, self.receipt, '2.9.0')

    def test_binary_only_receipt_cannot_release_an_archive(self):
        receipt = dict(self.receipt)
        del receipt['package_sha256']
        with self.assertRaises(ValueError):
            gate.verify(self.package, receipt, '2.9.0')


if __name__ == '__main__':
    unittest.main()
