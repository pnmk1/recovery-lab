"""Compare two static, trusted file trees without modifying either."""
import hashlib
import os
from pathlib import Path
import sys


def fail(error):
    raise error


def inventory(root):
    files = {}
    for folder, dirs, names in os.walk(root, onerror=fail):
        for name in dirs + names:
            path = Path(folder) / name
            if path.is_symlink() or getattr(path.lstat(), 'st_file_attributes', 0) & 1024:
                raise ValueError(f'Linked path: {path}')
        for name in names:
            path = Path(folder) / name
            if not path.is_file():
                raise ValueError(f'Not a regular file: {path}')
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(block)
            files[path.relative_to(root).as_posix()] = (path.stat().st_size, digest.digest())
    return files


def compare(source, restored):
    a, b = (Path(p).resolve(strict=True) for p in (source, restored))
    if not a.is_dir() or not b.is_dir() or a == b or a in b.parents or b in a.parents:
        raise ValueError('Choose two separate directories')
    expected, actual = inventory(a), inventory(b)
    if not expected:
        raise ValueError('Empty reference')
    changes = []
    for key in sorted(expected.keys() | actual.keys()):
        if key not in actual:
            changes.append(('missing', key))
        elif key not in expected:
            changes.append(('extra', key))
        elif expected[key] != actual[key]:
            changes.append(('changed', key))
    return changes


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(2)
    try:
        differences = compare(*sys.argv[1:])
    except (OSError, ValueError, RuntimeError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
    for status, filename in differences:
        print(status, repr(filename))
    print(f'Differences: {len(differences)}')
    sys.exit(int(bool(differences)))
