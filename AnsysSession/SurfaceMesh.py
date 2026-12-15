"""Read AEDT's triangulated OBJ surface and check its coordinate system."""
from pathlib import Path
import numpy as np


def read_triangles(path, bounds):
    vertices, faces = [], []
    for line in Path(path).read_text().splitlines():
        values = line.partition('#')[0].split()
        if not values:
            continue
        if values[0] == 'v':
            vertices.append([float(v) for v in values[1:4]])
        elif values[0] == 'f':
            if len(values) != 4:
                raise ValueError('Expected triangular AEDT surface faces')
            indices = [int(v.split('/')[0]) for v in values[1:]]
            if any(i == 0 or i > len(vertices) or i < -len(vertices) for i in indices):
                raise ValueError('Invalid OBJ vertex index')
            faces.append([i-1 if i > 0 else len(vertices)+i for i in indices])
    points = np.asarray(vertices, dtype=float)
    if not faces or points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError('Missing or invalid conductor surface mesh')
    triangles = points[np.asarray(faces)]
    actual = np.r_[triangles.min(axis=(0, 1)), triangles.max(axis=(0, 1))]
    expected = np.asarray(bounds, dtype=float)
    tolerance = max(float(np.max(expected[3:]-expected[:3])), 1) * 1e-4
    if not np.allclose(actual, expected, rtol=1e-4, atol=tolerance):
        raise ValueError(f'Surface mesh coordinates differ from named object bounds: {actual}, {expected}')
    return triangles
