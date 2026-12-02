"""Read-only readiness check for the Africa app; no private values are printed."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import numpy as np


def inspect(data, assets=None, runs=None):
    """Check required arrays, pH tiles, catalogues and every native reference tile."""
    data = Path(data).resolve()
    assets = Path(assets) if assets else data / '_assets'
    missing = []
    required = ['catalogue.json', 'africa-tiles.json', 'africa-1991-2020-inventory.json',
                'africa-extraction-mask.geojson', 'demo-climate/monthly.npz']
    for name in required:
        if not (data / name).is_file():
            missing.append(name)
    if not (assets / 'africa-boundaries.json').is_file():
        missing.append('_assets/africa-boundaries.json')
    if missing:
        return {'ready': False, 'missing_count': len(missing), 'missing_examples': missing[:10]}
    catalogue = json.loads((data / 'catalogue.json').read_text(encoding='utf-8'))
    if not catalogue.get('records'):
        raise ValueError('The authorized tolerance catalogue has no records.')
    plan = json.loads((data / 'africa-tiles.json').read_text())
    inventory = (data / 'africa-1991-2020-inventory.json').read_text()
    mask = (data / 'africa-extraction-mask.geojson').read_text()
    signature = hashlib.sha256((json.dumps(plan, sort_keys=True) + mask + inventory).encode()).hexdigest()[:16]
    with np.load(data / 'demo-climate/monthly.npz', allow_pickle=False) as array:
        if array['values'].ndim != 4 or array['values'].shape[2:] != (2, 12):
            raise ValueError('Invalid monthly display-array shape.')
        if int(array['step']) < 1:
            raise ValueError('Invalid display-grid sampling step.')
    markers = 0
    for tile in plan['tiles']:
        row, col = tile['row'], tile['col']
        ph = f'soil-ph-0-30-diagnostic/ph_0-30cm_provisional_r{row}-c{col}.tif'
        if not (data / ph).is_file():
            missing.append(ph)
        for variable in ['tas', 'pr']:
            for month in range(1, 13):
                name = f'africa-jobs/{signature}/r{row}-c{col}-{variable}-{month:02d}.json'
                path = data / name
                if not path.is_file():
                    missing.append(name)
                    continue
                job = json.loads(path.read_text())
                raw = str(job.get('folder', ''))
                stored = Path(raw)
                folder = stored if stored.is_absolute() else data / stored
                if not (folder / 'africa-mean.tif').is_file():
                    folder = data / 'climate-tiles' / PureWindowsPath(raw).name
                if job.get('status') != 'complete' or not (folder / 'africa-mean.tif').is_file():
                    missing.append('native tile for ' + path.name)
                markers += 1
    writable = runs is None or (Path(runs).is_dir() and os.access(runs, os.W_OK))
    return {'ready': not missing and writable, 'tile_count': len(plan['tiles']),
            'marker_count': markers, 'missing_count': len(missing),
            'missing_examples': missing[:10], 'runs_directory_writable': writable,
            'tolerance_catalogue_present': True,
            'public_reference_present': (data / 'reference/rwanda_potato_guide_2025.json').is_file(),
            'internal_reference_present': (data / 'reference/rab_sweetpotato_2018_internal.json').is_file(),
            'climate_signature': signature}


def main():
    """Inspect the installed data path without creating outputs or revealing records."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', required=True)
    parser.add_argument('--assets-dir')
    parser.add_argument('--runs-dir')
    args = parser.parse_args()
    report = inspect(args.data_dir, args.assets_dir, args.runs_dir)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report['ready'] else 1)


if __name__ == '__main__':
    main()
