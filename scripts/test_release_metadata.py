"""Guard against stale CI tags and mismatched container/frontend versions."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('metadata', Path(__file__).with_name('release-metadata.py'))
metadata = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metadata)


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        (self.root / 'web').mkdir()
        for name, value in {
            'web/package.json': {'version': '2.9.0'},
            'web/package-lock.json': {'version': '2.9.0', 'packages': {'': {'version': '2.9.0'}}},
        }.items():
            (self.root / name).write_text(json.dumps(value), encoding='utf-8')
        self.write('Dockerfile', 'ARG VERSION=2.9.0\n')
        self.write('.env.example', 'DITING_IMAGE=diting:2.9.0-local\n')
        self.write('docker-compose.yml', '    VERSION: 2.9.0\n    image: ${DITING_IMAGE:-diting:2.9.0-local}\n')

    def write(self, name, value):
        (self.root / name).write_text(value, encoding='utf-8')

    def test_matching_tag_and_default(self):
        self.assertEqual(metadata.version(self.root), '2.9.0')
        self.assertEqual(metadata.version(self.root, 'v2.9.0'), '2.9.0')

    def test_stale_requested_tag(self):
        with self.assertRaises(ValueError):
            metadata.version(self.root, 'v2.4.0')

    def test_each_metadata_source_must_agree(self):
        for name in ['Dockerfile', '.env.example', 'docker-compose.yml', 'web/package-lock.json']:
            path = self.root / name
            original = path.read_text(encoding='utf-8')
            with self.subTest(name=name):
                self.write(name, original.replace('2.9.0', '2.8.0', 1))
                with self.assertRaises(ValueError):
                    metadata.version(self.root)
            self.write(name, original)

    def test_duplicate_declaration_rejected(self):
        self.write('Dockerfile', 'ARG VERSION=2.9.0\nARG VERSION=2.9.0\n')
        with self.assertRaises(ValueError):
            metadata.version(self.root)


if __name__ == '__main__':
    unittest.main()
