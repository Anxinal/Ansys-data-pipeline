"""Read unordered native Cartesian scalar samples using bounded parser memory."""
from itertools import islice
import numpy as np


def load_volume(path, axes, steps):
    shape = tuple(len(axis) for axis in reversed(axes))
    values = np.empty(shape)
    seen = np.zeros(shape, dtype=bool)
    with path.open(encoding='utf-8-sig') as stream:
        lines = (line.replace(',', ' ').replace('D', 'E') for line in stream
                 if line.strip() and not line.lstrip().startswith(('Grid Output', 'X,', 'X ')))
        while chunk := list(islice(lines, 65536)):
            rows = np.loadtxt(chunk, ndmin=2)
            if rows.shape[1] != 4 or not np.isfinite(rows[:, :3]).all():
                raise ValueError('Expected finite XYZ coordinates and one scalar per voxel')
            indices = []
            for axis, coords, step in zip(axes, rows.T, steps):
                idx = np.rint((coords-axis[0])/step).astype(np.intp)
                if (idx.min() < 0 or idx.max() >= len(axis) or
                        not np.allclose(axis[idx], coords, rtol=0, atol=min(1e-8,step/4))):
                    raise ValueError('Off-grid coordinate in J volume')
                indices.append(idx)
            flat = np.ravel_multi_index(tuple(reversed(indices)), shape)
            if seen.flat[flat].any() or len(np.unique(flat)) != len(flat):
                raise ValueError('Duplicate J voxel')
            seen.flat[flat] = True
            values.flat[flat] = rows[:, 3]
    if not seen.all():
        raise ValueError(f'Missing {seen.size-seen.sum()} J voxels')
    return values
