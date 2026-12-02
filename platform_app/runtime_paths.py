"""Locate external runtime inputs and outputs without changing scientific values."""
import re
from pathlib import Path, PureWindowsPath
from django.conf import settings


def data_root():
    """Use the configured private data directory, retaining the local default."""
    return Path(getattr(settings, 'RTCVARSIM_DATA_DIR', settings.BASE_DIR / 'data'))


def runs_root():
    """Use a writable result directory separate from read-only research inputs."""
    return Path(getattr(settings, 'RTCVARSIM_RUNS_DIR', settings.BASE_DIR / 'runs'))


def job_folder(job, root=None):
    """Resolve portable job markers or a relocated legacy Windows tile directory."""
    root = Path(root) if root is not None else data_root()
    raw = str(job['folder'])
    # New archive markers are relative to data_root. A legacy existing absolute
    # path remains valid on the original research workstation.
    stored = Path(raw)
    candidate = stored if stored.is_absolute() else root / stored
    if root.resolve() in candidate.resolve().parents and (candidate / 'africa-mean.tif').is_file():
        return candidate
    # Only the content-addressed tile name is reused, never a drive or traversal.
    name = PureWindowsPath(raw).name
    if re.fullmatch(r'[a-fA-F0-9]{16,64}', name):
        candidate = root / 'climate-tiles' / name
        if (candidate / 'africa-mean.tif').is_file():
            return candidate
    raise FileNotFoundError('Required native climate tile is missing; run the runtime-data check.')
