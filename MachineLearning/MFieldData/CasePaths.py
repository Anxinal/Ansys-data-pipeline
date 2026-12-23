"""Resolve scoped manifest paths, preferring local files in relocated runs."""
from pathlib import Path


def result_path(value,manifest,scope=None):
    manifest = Path(manifest).resolve()
    run = manifest.parents[2]
    scope = Path(scope).resolve() if scope is not None else run
    parts = str(value).replace('\\','/').split('/')
    original = Path(value)
    candidates = []
    for marker in ('cases','Z'):
        if marker in parts:
            index = len(parts)-1-parts[::-1].index(marker)
            candidates.append(run.joinpath(*parts[index:]))
    if not original.is_absolute():
        candidates.extend((manifest.parent/original,run/original))
    candidates.append(original)
    for path in candidates:
        path = path.resolve()
        if path.is_relative_to(scope) and path.is_file() and path.suffix == '.npz':
            return path
    raise FileNotFoundError(f'No matching NPZ inside {scope}: {value}')
