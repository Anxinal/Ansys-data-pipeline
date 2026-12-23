"""Rasterize triangle intersections without assuming face winding."""
import numpy as np


def projected_hits(triangles, x, y, tolerance):
    for triangle in triangles:
        a, b, c = triangle
        u, v = b-a, c-a
        determinant = u[0]*v[1]-u[1]*v[0]
        scale = max(abs(u[:2]).max(), abs(v[:2]).max())
        if abs(determinant) <= np.finfo(float).eps * scale**2 * 32:
            continue
        lo, hi = triangle[:, :2].min(axis=0), triangle[:, :2].max(axis=0)
        i0, i1 = np.searchsorted(x, [lo[0]-tolerance, hi[0]+tolerance])
        j0, j1 = np.searchsorted(y, [lo[1]-tolerance, hi[1]+tolerance])
        xx, yy = np.meshgrid(x[i0:i1]-a[0], y[j0:j1]-a[1])
        s = (xx*v[1]-yy*v[0])/determinant
        t = (u[0]*yy-u[1]*xx)/determinant
        inside = (s >= -1e-10) & (t >= -1e-10) & (s+t <= 1+1e-10)
        rows, cols = np.nonzero(inside)
        yield rows+j0, cols+i0, (a[2]+s*u[2]+t*v[2])[inside]


def closed_columns(triangles, x, y, tolerance):
    """Yield sorted entry/exit heights for each unambiguous vertical ray."""
    columns = {}
    for rows, cols, heights in projected_hits(triangles, x, y, tolerance):
        for row, col, height in zip(rows, cols, heights):
            columns.setdefault((row, col), []).append(height)
    for index, heights in columns.items():
        unique = np.sort(heights)
        unique = unique[np.r_[True, np.diff(unique) > tolerance]]
        if len(unique) >= 2 and len(unique) % 2 == 0:
            yield index, unique


def upper_intervals(triangles, x, y, tolerance):
    """The bottom of the highest closed interval at each grid point."""
    bottom = np.full((len(y), len(x)), np.nan)
    for index, heights in closed_columns(triangles, x, y, tolerance):
        bottom[index] = heights[-2]
    return bottom
