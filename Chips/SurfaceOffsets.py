"""Choose interior sample heights and reject vertical mesh boundaries."""
import numpy as np


def boundary_mask(triangles, x, y, tolerance):
    xx, yy = np.meshgrid(x, y)
    boundary = np.zeros(xx.shape, dtype=bool)
    for triangle in triangles:
        a, b, c = triangle
        u, v = b-a, c-a
        scale = max(abs(u[:2]).max(), abs(v[:2]).max())
        if abs(u[0]*v[1]-u[1]*v[0]) > np.finfo(float).eps*scale**2*32:
            continue
        for a, b in zip(triangle, np.roll(triangle, -1, axis=0)):
            delta = b[:2]-a[:2]
            length2 = delta@delta
            if length2 <= tolerance**2:
                continue
            t = np.clip(((xx-a[0])*delta[0]+(yy-a[1])*delta[1])/length2, 0, 1)
            boundary |= (xx-a[0]-t*delta[0])**2+(yy-a[1]-t*delta[1])**2 <= tolerance**2
    return boundary


def interior_heights(surface, bottom, boundary, offset, tolerance):
    if isinstance(offset, bool) or not np.isfinite(offset) or offset <= 0:
        raise ValueError('Surface offset must be finite and positive')
    thickness = surface-bottom
    actual = np.minimum(offset, thickness/4)
    valid = np.isfinite(bottom) & (actual > tolerance) & ~boundary
    return np.where(valid, surface-actual, np.nan), valid
