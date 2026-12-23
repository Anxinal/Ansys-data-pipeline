"""Index complete, successful case manifests rather than pairing similar filenames."""
from dataclasses import dataclass
import json
from pathlib import Path
from .CasePaths import result_path


@dataclass(frozen=True)
class CaseFiles:
    manifest: Path
    bz: Path
    j: Path
    z: Path
    record: dict
    scope: Path


def discover_cases(root, on_error=None):
    root = Path(root).resolve()
    if not root.is_dir():
        raise NotADirectoryError(root)
    cases = []
    for manifest in sorted(root.rglob('result.json')):
        if manifest.parent.parent.name != 'cases':
            continue
        try:
            record = json.loads(manifest.read_text(encoding='utf-8'))
            if record.get('status') != 'success':
                continue
            bz,j,z = record.get('Bz',{}),record.get('J',{}),record.get('Z',record)
            if not all(isinstance(v,dict) for v in (bz,j,z)):
                if on_error:
                    raise ValueError('Missing field records')
                continue
            paths = bz.get('npz file'),j.get('npz file'),z.get('z npz file')
            if not all(paths):
                if on_error:
                    raise ValueError('Missing field paths')
                continue
            cases.append(CaseFiles(manifest,*(result_path(p,manifest,root) for p in paths),record,root))
        except (AttributeError, ValueError, TypeError, OSError) as error:
            if on_error is None:
                raise
            on_error(manifest, error)
    if not cases and on_error is None:
        raise ValueError(f'No complete successful J/Z/Bz cases found in {root}')
    return tuple(cases)
