"""Read the common physical XY grid of the associated field exports."""
from pathlib import Path
import numpy as np


def field_grid(exports):
    fields, x, y = {}, None, None
    for export in exports:
        result = export.result or {}
        path = Path(result.get('npz file', ''))
        if not path.is_file():
            raise ValueError(f'Cannot associate Z map with missing field export: {path}')
        quantity = 'J' if result.get('quantity') == '|J|' else 'Bz'
        with np.load(path, allow_pickle=False) as data:
            xx, yy = data['x'], data['y']
            if x is not None and (not np.array_equal(x, xx) or not np.array_equal(y, yy)):
                raise ValueError('Associated field exports use different XY grids')
            x, y = xx.copy(), yy.copy()
        fields[quantity] = str(path.resolve())
    if not fields:
        raise ValueError('A Z surface map requires an associated field export')
    return fields, x, y
