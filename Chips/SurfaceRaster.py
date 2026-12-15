"""Vertical intersections with a tessellated conductor; no AEDT calls."""
import numpy as np
from .SurfaceIntersections import projected_hits


def surface_distances(triangles, x, y, probe_z):
    x, y, triangles = (np.asarray(a, dtype=float) for a in (x, y, triangles))
    for axis in (x, y):
        if axis.ndim != 1 or not len(axis) or not np.isfinite(axis).all() or np.any(np.diff(axis) <= 0):
            raise ValueError('Surface grid axes must be finite, increasing one-dimensional arrays')
    if triangles.ndim != 3 or triangles.shape[1:] != (3, 3) or not len(triangles):
        raise ValueError('Expected nonempty triangular surface geometry')
    if not np.isfinite(triangles).all() or not np.isfinite(probe_z):
        raise ValueError('Nonfinite surface geometry or probe height')
    tolerance = max(float(np.ptp(triangles, axis=(0, 1)).max()), 1) * 1e-10
    if triangles[:, :, 2].max() > probe_z + tolerance:
        raise ValueError('Conductor surface extends above the probe plane')
    surface = np.full((len(y), len(x)), np.nan)
    for rows, cols, heights in projected_hits(triangles, x, y, tolerance):
        surface[rows, cols] = np.fmax(surface[rows, cols], heights)
    valid = np.isfinite(surface)
    if not valid.any():
        raise ValueError('No conductor surface intersects the field grid')
    distance = np.where(valid, np.maximum(probe_z-surface, 0), np.nan)
    return {'x':x, 'y':y, 'conductor_surface_z':surface,
            'probe_to_surface_z':distance, 'valid':valid}
