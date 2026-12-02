"""Build a PRIVATE, read-only-source runtime bundle; never include it in Git."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import zipfile


def digest(path):
    """Hash an input without changing it or loading a whole raster into memory."""
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def runtime_entries(source):
    """List only inputs read by the Africa application and its reference workflow."""
    source = Path(source).resolve()
    entries = {}

    def add(relative, group, category, content=None):
        path = source / relative
        if not path.is_file():
            raise FileNotFoundError('Required runtime input is absent: ' + relative)
        name = group + '/' + relative
        if name not in entries:
            entries[name] = (path, category, content)

    for name in ['africa-tiles.json', 'africa-1991-2020-inventory.json',
                 'africa-extraction-mask.geojson', 'demo-climate/monthly.npz']:
        add('data/' + name, 'public', 'Public environmental data / processing metadata')
    add('assets/africa-boundaries.json', 'public', 'Public geoBoundaries display basemap')
    add('data/catalogue.json', 'internal', 'INTERNAL tolerance catalogue')
    # This particular overlay is needed to reproduce the configured Kabode cycle.
    add('data/reference/rab_sweetpotato_2018_internal.json', 'internal', 'INTERNAL RAB reference overlay')
    add('data/reference/rwanda_potato_guide_2025.json', 'public', 'Public guide extraction, CC BY 4.0')
    data = source / 'data'
    plan = json.loads((data / 'africa-tiles.json').read_text(encoding='utf-8'))
    inventory = (data / 'africa-1991-2020-inventory.json').read_text()
    mask = (data / 'africa-extraction-mask.geojson').read_text()
    signature = hashlib.sha256((json.dumps(plan, sort_keys=True) + mask + inventory).encode()).hexdigest()[:16]
    for tile in plan['tiles']:
        row, col = tile['row'], tile['col']
        add(f'data/soil-ph-0-30-diagnostic/ph_0-30cm_provisional_r{row}-c{col}.tif',
            'public', 'Public SoilGrids derived pH 0-30 cm')
        for variable in ['tas', 'pr']:
            for month in range(1, 13):
                relative = f'data/africa-jobs/{signature}/r{row}-c{col}-{variable}-{month:02d}.json'
                path = source / relative
                job = json.loads(path.read_text(encoding='utf-8'))
                if job.get('status') != 'complete':
                    raise ValueError('Incomplete required climate job: ' + path.name)
                stored = Path(job['folder'])
                folder = stored if stored.is_absolute() else data / stored
                if not (folder / 'africa-mean.tif').is_file():
                    folder = data / 'climate-tiles' / PureWindowsPath(str(job['folder'])).name
                folder = folder.resolve()
                # Never collect an arbitrary path referenced by a JSON marker.
                try:
                    relative_raster = (folder / 'africa-mean.tif').relative_to(source).as_posix()
                except ValueError as exc:
                    raise ValueError('A climate tile is outside the supplied project.') from exc
                portable = dict(job)
                portable['folder'] = 'climate-tiles/' + folder.name
                content = json.dumps(portable, ensure_ascii=False, indent=2).encode('utf-8')
                add(relative, 'public', 'Public climate job marker (portable copied path)', content)
                add(relative_raster, 'public', 'Public CHELSA monthly native-grid normal')
    return entries, signature


def build(source, output):
    """Stream a separate ZIP plus inventory and hashes; original files stay intact."""
    source, output = Path(source).resolve(), Path(output).resolve()
    repository = Path(__file__).resolve().parents[1]
    if output == source or source in output.parents or output == repository or repository in output.parents:
        raise ValueError('Bundle output must be outside both the research project and public repository.')
    output.mkdir(parents=True, exist_ok=True)
    target = output / 'RTC-VarSim-runtime-data.zip'
    partial = output / 'RTC-VarSim-runtime-data.zip.partial'
    if target.exists() or partial.exists():
        raise FileExistsError('A bundle already exists; review it before choosing another output directory.')
    entries, signature = runtime_entries(source)
    records = []
    with zipfile.ZipFile(partial, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
        for number, (name, (path, category, content)) in enumerate(sorted(entries.items()), 1):
            h = hashlib.sha256()
            source_before = digest(path)
            size = 0
            with archive.open(name, 'w', force_zip64=True) as dest:
                if content is not None:
                    dest.write(content)
                    h.update(content)
                    size = len(content)
                else:
                    with path.open('rb') as stream:
                        for block in iter(lambda: stream.read(1024 * 1024), b''):
                            dest.write(block)
                            h.update(block)
                            size += len(block)
            if digest(path) != source_before:
                raise RuntimeError('A source input changed during the read: ' + name)
            records.append({'path': name, 'bytes': size, 'sha256': h.hexdigest(),
                            'source_sha256': source_before, 'classification': category,
                            'copy_metadata_normalized': content is not None})
            if number % 250 == 0:
                print(f'Bundled {number}/{len(entries)} files', flush=True)
        metadata = {'format': 1, 'confidentiality': 'PRIVATE: contains internal catalogues; NEVER upload to GitHub',
                    'climate_signature': signature, 'files': records,
                    'notes': ['Only copied job-folder strings are made portable; input sources are unchanged.',
                              'No trial workbook, variety-source inventory, research PDF, cache or generated run is included.',
                              'Remove internal/ or install with --without-internal to omit catalogues; a usable authorized catalogue is still required.']}
        inventory = json.dumps(metadata, ensure_ascii=False, indent=2).encode('utf-8')
        archive.writestr('BUNDLE.json', inventory)
        sums = ''.join(r['sha256'] + '  ' + r['path'] + '\n' for r in records)
        sums += hashlib.sha256(inventory).hexdigest() + '  BUNDLE.json\n'
        archive.writestr('SHA256SUMS', sums.encode('utf-8'))
    partial.replace(target)
    (output / 'RTC-VarSim-runtime-inventory.json').write_bytes(inventory)
    (output / 'RTC-VarSim-runtime-files.sha256').write_text(sums, encoding='utf-8')
    (output / 'RTC-VarSim-runtime-data.sha256').write_text(digest(target) + '  ' + target.name + '\n', encoding='utf-8')
    print(json.dumps({'archive': target.name, 'files': len(records), 'archive_bytes': target.stat().st_size,
                      'input_bytes': sum(r['bytes'] for r in records), 'signature': signature}), flush=True)
    return metadata


def main():
    """Build only when source and private output locations are explicitly supplied."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-project', required=True)
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    build(args.source_project, args.output_dir)


if __name__ == '__main__':
    main()
