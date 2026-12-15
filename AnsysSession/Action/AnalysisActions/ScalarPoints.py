"""Map unordered custom-point samples onto their complete original XY grid."""
import numpy as np
from .ScalarImage import scalar_rows


def load_scalar_points(path, samples):
    a = samples.arrays
    data = scalar_rows(path)
    if not np.isfinite(data[:, :3]).all():
        raise ValueError('Nonfinite exported point coordinates')
    indices = []
    for axis, coords in ((a['x'], data[:, 0]), (a['y'], data[:, 1])):
        right = np.clip(np.searchsorted(axis, coords), 0, len(axis)-1)
        left = np.maximum(right-1, 0)
        nearest = np.where(abs(axis[left]-coords) < abs(axis[right]-coords), left, right)
        if not np.allclose(axis[nearest], coords, rtol=0, atol=1e-7):
            raise ValueError('Exported XY coordinates differ from requested points')
        indices.append(nearest)
    col, row = indices
    if len(set(zip(row, col))) != len(row):
        raise ValueError('Duplicate XY samples in surface-following export')
    if not a['sample_valid'][row, col].all() or not np.allclose(
            a['z_sample'][row, col], data[:, 2], rtol=0, atol=1e-7):
        raise ValueError('Exported Z coordinates differ from requested surface samples')
    if len(row) != int(a['sample_valid'].sum()):
        raise ValueError('Export did not return every requested sample point')
    values = np.full(a['valid'].shape, np.nan)
    values[row, col] = data[:, 3]
    return a['x'], a['y'], values
