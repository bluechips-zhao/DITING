"""Create a new cross-platform ZIP while preserving Unix application entrypoints."""
import argparse
from pathlib import Path
import stat
import zipfile


def create(root, destination):
    root, destination = Path(root), Path(destination)
    if not root.is_dir() or root.is_symlink():
        raise ValueError('Distribution root must be an ordinary directory')
    if destination.resolve().is_relative_to(root.resolve()):
        raise ValueError('Archive must be outside the distribution directory')
    files = sorted(root.rglob('*'))
    if any(path.is_symlink() for path in files):
        raise ValueError('Distribution links are forbidden')
    with zipfile.ZipFile(destination, 'x', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            if not path.is_file():
                continue
            relative = path.relative_to(root)
            entry = zipfile.ZipInfo.from_file(path, root.name + '/' + relative.as_posix())
            entry.create_system = 3
            permission = 0o755 if relative.as_posix() in {'artex', 'start.sh'} else 0o644
            entry.external_attr = (stat.S_IFREG | permission) << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, path.read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    create(args.root, args.destination)
