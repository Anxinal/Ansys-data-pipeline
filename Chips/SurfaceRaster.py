"""Vertical intersections with a tessellated conductor; no AEDT calls."""
import numpy as np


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
    for triangle in triangles:
        a, b, c = triangle
        u, v = b-a, c-a
        determinant = u[0]*v[1]-u[1]*v[0]
        scale = max(abs(u[:2]).max(), abs(v[:2]).max())
        if abs(determinant) <= np.finfo(float).eps * scale**2 * 32:
            continue  # Vertical and degenerate faces have no sampled XY area.
        lo, hi = triangle[:, :2].min(axis=0), triangle[:, :2].max(axis=0)
        i0, i1 = np.searchsorted(x, [lo[0]-tolerance, hi[0]+tolerance], side='left')
        j0, j1 = np.searchsorted(y, [lo[1]-tolerance, hi[1]+tolerance], side='left')
        xx, yy = np.meshgrid(x[i0:i1]-a[0], y[j0:j1]-a[1])
        s = (xx*v[1]-yy*v[0])/determinant
        t = (u[0]*yy-u[1]*xx)/determinant
        inside = (s >= -1e-10) & (t >= -1e-10) & (s+t <= 1+1e-10)
        candidate = np.where(inside, a[2]+s*u[2]+t*v[2], np.nan)
        block = surface[j0:j1, i0:i1]
        np.fmax(block, candidate, out=block)
    valid = np.isfinite(surface)
    if not valid.any():
        raise ValueError('No conductor surface intersects the field grid')
    distance = np.where(valid, np.maximum(probe_z-surface, 0), np.nan)
    return {'x':x, 'y':y, 'conductor_surface_z':surface,
            'probe_to_surface_z':distance, 'valid':valid}
