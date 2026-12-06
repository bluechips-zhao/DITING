"""Check release versions before building; prints only the canonical version."""
import argparse
import json
import re
from pathlib import Path


def version(root, expected=None):
    root = Path(root)
    current = json.loads((root / 'web/package.json').read_text(encoding='utf-8'))['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?', current):
        raise ValueError('Invalid frontend version')
    lock = json.loads((root / 'web/package-lock.json').read_text(encoding='utf-8'))
    if lock.get('version') != current or lock.get('packages', {}).get('', {}).get('version') != current:
        raise ValueError('Frontend lockfile version mismatch')
    if expected and expected.removeprefix('v') != current:
        raise ValueError('Requested version must match web/package.json')
    checks = {
        'Dockerfile': [r'^ARG VERSION=([^\s]+)$'],
        '.env.example': [r'^DITING_IMAGE=diting:([^\s]+)-local$'],
        'docker-compose.yml': [r'^\s+VERSION: ([^\s]+)$', r'^\s+image: \$\{DITING_IMAGE:-diting:([^\s]+)-local\}$'],
    }
    for name, patterns in checks.items():
        contents = (root / name).read_text(encoding='utf-8')
        for pattern in patterns:
            if re.findall(pattern, contents, re.MULTILINE) != [current]:
                raise ValueError(f'Version mismatch or ambiguous declaration: {name}')
    return current


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument('--expected')
    args = parser.parse_args()
    try:
        print(version(args.root, args.expected))
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, f'Release metadata check failed: {error}\n')
