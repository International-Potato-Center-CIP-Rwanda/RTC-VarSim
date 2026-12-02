"""Verify and install a PRIVATE runtime ZIP outside the public source tree."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile


def destination(name, root):
    """Map approved bundle sections to local inputs; reject traversal and symlinks."""
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError('Unsafe archive entry.')
    if name.startswith(('public/data/', 'internal/data/')):
        relative = PurePosixPath(*path.parts[2:])
    elif name == 'public/assets/africa-boundaries.json':
        relative = PurePosixPath('_assets/africa-boundaries.json')
    else:
        raise ValueError('Unexpected bundle entry: ' + name)
    target = root.joinpath(*relative.parts)
    if root not in target.resolve().parents:
        raise ValueError('Archive entry escapes the input directory.')
    cursor = target
    while cursor != root:
        if cursor.is_symlink():
            raise ValueError('Archive entry uses a symbolic link.')
        cursor = cursor.parent
    return target


def install(bundle, data_dir, include_internal=True):
    """Stream entries through a verified partial file; never overwrite different data."""
    root = Path(data_dir).resolve()
    repository = Path(__file__).resolve().parents[1]
    if root == repository or repository in root.parents:
        raise ValueError('Install private runtime data outside the public repository.')
    root.mkdir(parents=True, exist_ok=True)
    installed = 0
    with zipfile.ZipFile(bundle) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate archive entry.')
        metadata = json.loads(archive.read('BUNDLE.json'))
        sums = dict(line.split('  ', 1)[::-1] for line in archive.read('SHA256SUMS').decode().splitlines())
        if hashlib.sha256(archive.read('BUNDLE.json')).hexdigest() != sums.get('BUNDLE.json'):
            raise ValueError('Inventory checksum mismatch.')
        records = metadata['files']
        expected = {r['path'] for r in records} | {'BUNDLE.json', 'SHA256SUMS'}
        if set(names) != expected:
            raise ValueError('Archive contents do not match the inventory.')
        targets = {}
        for record in records:
            name = record['path']
            if name.startswith('internal/') and not include_internal:
                continue
            target = destination(name, root)
            if target in targets:
                raise ValueError('Conflicting bundle destinations.')
            targets[target] = record
        for target, record in targets.items():
            name = record['path']
            if sums.get(name) != record['sha256']:
                raise ValueError('Conflicting file checksums.')
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + '.install-partial')
            if temporary.exists():
                raise FileExistsError('A partial installation file requires manual review.')
            h = hashlib.sha256()
            count = 0
            try:
                with archive.open(name) as src, temporary.open('xb') as dst:
                    for block in iter(lambda: src.read(1024 * 1024), b''):
                        dst.write(block)
                        h.update(block)
                        count += len(block)
                if h.hexdigest() != record['sha256'] or count != record['bytes']:
                    raise ValueError('File verification failed: ' + name)
                if target.exists():
                    with target.open('rb') as current:
                        old = hashlib.file_digest(current, 'sha256').hexdigest()
                    if old != record['sha256']:
                        raise FileExistsError('Refusing to overwrite a different runtime input: ' + name)
                    temporary.unlink()
                else:
                    temporary.replace(target)
                installed += 1
                if installed % 500 == 0:
                    print(f'Installed and verified {installed}/{len(targets)} files', flush=True)
            finally:
                if temporary.exists():
                    temporary.unlink()
    print(json.dumps({'verified_files': installed, 'internal_included': include_internal}), flush=True)
    return installed


def main():
    """Install verified entries, with explicit consent to include internal catalogues."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    parser.add_argument('--data-dir', required=True)
    parser.add_argument('--without-internal', action='store_true')
    args = parser.parse_args()
    install(args.archive, args.data_dir, not args.without_internal)


if __name__ == '__main__':
    main()
