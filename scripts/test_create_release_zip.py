import importlib.util
from pathlib import Path
import stat
import tempfile
import unittest
import zipfile

spec = importlib.util.spec_from_file_location('creator', Path(__file__).with_name('create-release-zip.py'))
creator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(creator)


class ZipTests(unittest.TestCase):
    def test_unix_entrypoints_survive_windows_packaging(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'distribution'
            root.mkdir()
            for name in ['artex', 'start.sh', 'README.md']:
                (root / name).write_bytes(b'fixture')
            output = Path(folder) / 'package.zip'
            creator.create(root, output)
            with zipfile.ZipFile(output) as archive:
                for name, mode in [('artex', 0o755), ('start.sh', 0o755), ('README.md', 0o644)]:
                    info = archive.getinfo('distribution/' + name)
                    self.assertEqual(stat.S_IMODE(info.external_attr >> 16), mode)
                    self.assertEqual(archive.read(info), b'fixture')
            with self.assertRaises(FileExistsError):
                creator.create(root, output)
            with self.assertRaises(ValueError):
                creator.create(root, root / 'recursive.zip')


if __name__ == '__main__':
    unittest.main()
