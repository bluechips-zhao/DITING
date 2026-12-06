"""Run isolated first-install/setup checks and bind evidence to a native binary.

Create two new local databases first. This command never uses development config.
The receipt omits connection strings, credentials, logs and machine paths.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import urllib.parse


def binary_target(path):
    with Path(path).open('rb') as stream:
        header = stream.read(64)
        if header[:2] == b'MZ':
            offset = struct.unpack_from('<I', header, 60)[0]
            stream.seek(offset)
            pe = stream.read(6)
            if pe[:4] != b'PE\0\0':
                raise ValueError('Invalid PE signature')
            machine = struct.unpack_from('<H', pe, 4)[0]
            return 'windows', {0x8664: 'amd64', 0xAA64: 'arm64'}[machine]
        if header[:4] == b'\x7fELF' and header[4:6] == b'\x02\x01':
            return 'linux', {62: 'amd64', 183: 'arm64'}[struct.unpack_from('<H', header, 18)[0]]
        if header[:4] == b'\xcf\xfa\xed\xfe':
            return 'darwin', {0x1000007: 'amd64', 0x100000C: 'arm64'}[struct.unpack_from('<I', header, 4)[0]]
    raise ValueError('Unsupported binary format or architecture')


def native_target():
    return ({'Windows': 'windows', 'Linux': 'linux', 'Darwin': 'darwin'}[platform.system()],
            {'amd64': 'amd64', 'x86_64': 'amd64', 'arm64': 'arm64', 'aarch64': 'arm64'}[platform.machine().lower()])


def runtime_environment():
    if platform.system() != 'Linux':
        return 'native'
    if Path('/.dockerenv').exists() or Path('/run/.containerenv').exists():
        return 'linux-container'
    if 'microsoft' in platform.release().lower() or os.environ.get('WSL_INTEROP'):
        return 'linux-wsl'
    return 'native'


def isolated_databases(env):
    parsed = []
    for key, prefix in [('DITING_FRESH_PG_DSN', 'diting_fresh_'), ('DITING_SETUP_PG_DSN', 'diting_setup_')]:
        value = urllib.parse.urlsplit(env.get(key, ''))
        if (value.scheme not in {'postgres', 'postgresql'} or value.hostname not in {'localhost', '127.0.0.1'}
                or not urllib.parse.unquote(value.path.removeprefix('/')).startswith(prefix)):
            raise ValueError(f'{key} must name a new local database with prefix {prefix}')
        parsed.append(value)
    if parsed[0].path == parsed[1].path:
        raise ValueError('First-install and setup databases must differ')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('version')
    parser.add_argument('--receipt', required=True, type=Path)
    args = parser.parse_args()
    if args.receipt.exists():
        parser.error('Receipt already exists; preserve prior evidence')
    try:
        target = binary_target(args.binary)
        if target != native_target():
            raise ValueError('Cross-compiled binary cannot produce native runtime evidence on this host')
        isolated_databases(os.environ)
        before = digest(args.binary)
        scripts = Path(__file__).resolve().parent
        # Metadata rejects stale tags before starting a process or touching a database.
        subprocess.run([sys.executable, '-B', str(scripts / 'release-metadata.py'), '--expected', args.version], check=True)
        for name, extra in [('run-fresh-install.py', [args.version.removeprefix('v')]), ('run-setup-install.py', [])]:
            subprocess.run([sys.executable, '-B', str(scripts / name), str(args.binary.resolve()), *extra], check=True, timeout=180)
        if digest(args.binary) != before:
            raise ValueError('Binary changed while running acceptance')
        receipt = {
            'schema': 1, 'version': args.version.removeprefix('v'),
            'os': target[0], 'arch': target[1], 'binary_sha256': before,
            'runtime_environment': runtime_environment(),
            'os_release': platform.release(),
            'checks': {'fresh_install': 'passed', 'database_setup': 'passed'},
            'real_model_calls': 0, 'target_requests': 0,
        }
        with args.receipt.open('x', encoding='utf-8') as stream:
            json.dump(receipt, stream, indent=2)
            stream.write('\n')
    except (ValueError, KeyError, OSError, subprocess.SubprocessError):
        parser.exit(1, 'Runtime acceptance failed; no successful receipt was created.\n')


if __name__ == '__main__':
    main()
