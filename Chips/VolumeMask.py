"""Classify voxel centers against the selected solid's tessellation."""
import numpy as np
from .SurfaceIntersections import closed_columns


def interior_voxels(triangles, x, y, z):
    tol = max(float(np.ptp(triangles, axis=(0, 1)).max()), 1) * 1e-10
    inside = np.zeros((len(z), len(y), len(x)), dtype=bool)
    for (row, col), heights in closed_columns(triangles, x, y, tol):
        for low, high in heights.reshape(-1, 2):
            first = z.searchsorted(low + tol, side='right')
            last = z.searchsorted(high - tol)
            inside[first:last, row, col] = True
    # A ray on a vertical face can have an even crossing count. Exclude
    # just the voxels on that triangle using horizontal slices of the face.
    for triangle in triangles:
        a, b, c = triangle
        normal = np.cross(b-a, c-a)
        if not np.any(normal):
            continue
        if abs(normal[2]) > np.finfo(float).eps * np.max(np.abs(triangle[:,:2]-a[:2]))**2 * 32:
            continue
        low, high = triangle.min(axis=0), triangle.max(axis=0)
        cols = np.flatnonzero((x >= low[0]-tol) & (x <= high[0]+tol))
        rows = np.flatnonzero((y >= low[1]-tol) & (y <= high[1]+tol))
        if not len(cols) or not len(rows):
            continue
        xx, yy = np.meshgrid(x[cols], y[rows])
        on_plane = np.abs(normal[0]*(xx-a[0])+normal[1]*(yy-a[1])) <= tol*np.linalg.norm(normal)
        for k in np.flatnonzero((z >= low[2]-tol) & (z <= high[2]+tol)):
            on_face = on_plane.copy()
            for p, q in zip(triangle, np.roll(triangle, -1, axis=0)):
                edge = q-p
                inward = np.cross(normal, edge)
                on_face &= (inward[0]*(xx-p[0])+inward[1]*(yy-p[1])+inward[2]*(z[k]-p[2])
                            >= -tol*np.linalg.norm(inward))
            rr, cc = np.nonzero(on_face)
            inside[k, rows[rr], cols[cc]] = False
    return inside
