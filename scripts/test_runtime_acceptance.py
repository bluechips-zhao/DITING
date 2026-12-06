"""Verify the evidence runner rejects cross-target and unsafe database inputs."""
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('runtime', Path(__file__).with_name('runtime-acceptance.py'))
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


class RuntimeTests(unittest.TestCase):
    def test_actual_binary_headers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'binary'
            for os_name, arch, header in self.headers():
                with self.subTest(os=os_name, arch=arch):
                    path.write_bytes(header)
                    self.assertEqual(runtime.binary_target(path), (os_name, arch))
            path.write_bytes(b'not a binary')
            with self.assertRaises(ValueError):
                runtime.binary_target(path)

    def headers(self):
        for arch, elf, pe, mach in [('amd64', 62, 0x8664, 0x1000007), ('arm64', 183, 0xAA64, 0x100000C)]:
            header = bytearray(64)
            header[:6] = b'\x7fELF\x02\x01'
            struct.pack_into('<H', header, 18, elf)
            yield 'linux', arch, header
            header = bytearray(70)
            header[:2] = b'MZ'
            struct.pack_into('<I', header, 60, 64)
            header[64:68] = b'PE\0\0'
            struct.pack_into('<H', header, 68, pe)
            yield 'windows', arch, header
            header = bytearray(64)
            header[:4] = b'\xcf\xfa\xed\xfe'
            struct.pack_into('<I', header, 4, mach)
            yield 'darwin', arch, header

    def test_database_scope(self):
        good = {'DITING_FRESH_PG_DSN': 'postgres://ci@127.0.0.1/diting_fresh_test',
                'DITING_SETUP_PG_DSN': 'postgres://ci@localhost/diting_setup_test'}
        runtime.isolated_databases(good)
        for value in ['', 'postgres://ci@example.com/diting_fresh_test',
                      'postgres://ci@127.0.0.1/developer', 'postgres://ci@127.0.0.1/%64eveloper']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                runtime.isolated_databases({**good, 'DITING_FRESH_PG_DSN': value})


if __name__ == '__main__':
    unittest.main()
