"""Validate native packages against runtime receipts before generating checksums.

Cross-compilation and Linux-container checks cannot establish native host support.
This command performs no upload, tagging or remote mutation.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import zipfile

spec = importlib.util.spec_from_file_location('package_check', Path(__file__).with_name('check-package.py'))
package_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package_check)


def verify(package, receipt, version):
    match = re.fullmatch(r'artex-(.+)-(linux|darwin|windows)-(amd64|arm64)\.zip', package.name)
    if not match or match[1] != version:
        raise ValueError('Package filename/version mismatch')
    os_name, arch = match[2], match[3]
    if (receipt.get('schema') != 1 or receipt.get('version') != version
            or receipt.get('os') != os_name or receipt.get('arch') != arch
            or receipt.get('runtime_environment') != 'native'
            or receipt.get('checks') != {'fresh_install': 'passed', 'database_setup': 'passed'}
            or receipt.get('real_model_calls') != 0 or receipt.get('target_requests') != 0):
        raise ValueError('Missing matching native runtime acceptance')
    package_check.validate(package)
    with zipfile.ZipFile(package) as archive:
        binary_name = 'artex.exe' if os_name == 'windows' else 'artex'
        binaries = [name for name in archive.namelist() if len(name.split('/')) == 2 and name.split('/')[-1] == binary_name]
        if len(binaries) != 1:
            raise ValueError('Ambiguous application binary')
        binary_sha = hashlib.sha256(archive.read(binaries[0])).hexdigest()
        if binary_sha != receipt.get('binary_sha256'):
            raise ValueError('Runtime receipt is for a different binary')
    h = hashlib.sha256()
    with package.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    if receipt.get('package_sha256') != h.hexdigest():
        raise ValueError('Runtime receipt is for a different archive')
    return {'name': package.name, 'sha256': h.hexdigest(), 'binary_sha256': binary_sha,
            'os': os_name, 'arch': arch, 'runtime_environment': 'native'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packages', type=Path)
    parser.add_argument('receipts', type=Path)
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    version = args.version.removeprefix('v')
    try:
        packages = sorted(args.packages.glob('*.zip'))
        if not packages:
            raise ValueError('No packages')
        output = args.packages / 'RELEASE_MANIFEST.json'
        checksums = args.packages / 'SHA256SUMS'
        if output.exists() or checksums.exists():
            raise ValueError('Output already exists; preserve prior release evidence')
        verified = []
        for package in packages:
            # One explicit receipt per target; never select an arbitrary passing run.
            match = re.fullmatch(r'artex-(.+)-(linux|darwin|windows)-(amd64|arm64)\.zip', package.name)
            if not match:
                raise ValueError('Unexpected file in native package directory')
            receipt = json.loads((args.receipts / f'{match[2]}-{match[3]}.json').read_text(encoding='utf-8'))
            verified.append(verify(package, receipt, version))
        output.write_text(json.dumps({'schema': 1, 'version': version, 'packages': verified}, indent=2) + '\n', encoding='utf-8')
        checksums.write_text(''.join(f'{item["sha256"]}  {item["name"]}\n' for item in verified), encoding='utf-8')
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, f'Release gate failed: {error}\n')


if __name__ == '__main__':
    main()
