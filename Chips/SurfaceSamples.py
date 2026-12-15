"""Shared geometry and sampling coordinates for current-density and Z exports."""
from dataclasses import dataclass
import numpy as np
from .SurfaceRaster import surface_distances
from .SurfaceIntersections import upper_intervals
from .SurfaceOffsets import boundary_mask, interior_heights


@dataclass(frozen=True)
class SurfaceSamples:
    arrays: dict
    metadata: dict

    @property
    def points(self):
        a = self.arrays
        xx, yy = np.meshgrid(a['x'], a['y'])
        valid = a['sample_valid']
        return np.column_stack((xx[valid], yy[valid], a['z_sample'][valid]))


def sample_surface(triangles, x, y, geometry, offset):
    triangles = np.asarray(triangles, dtype=float)
    arrays = surface_distances(triangles, x, y, geometry.probe_z)
    x, y = arrays['x'], arrays['y']
    tolerance = max(float(np.ptp(triangles, axis=(0, 1)).max()), 1)*1e-10
    bottom = upper_intervals(triangles, x, y, tolerance)
    boundary = boundary_mask(triangles, x, y, tolerance)
    z, valid = interior_heights(arrays['conductor_surface_z'], bottom, boundary, offset, tolerance)
    if not valid.any():
        raise ValueError('No safe interior surface-following sampling points')
    arrays.update(z_sample=z, sample_valid=valid, surface_valid=arrays['valid'].copy(),
                  probe_to_sample_z=geometry.probe_z-z,
                  actual_offset=arrays['conductor_surface_z']-z)
    metadata = {'schema_version':3, 'sampling_mode':'surface_following',
                'surface_offset':offset, 'offset_thickness_cap_fraction':0.25,
                'surface_source':'aedt_object_tessellation', 'surface_triangles':len(triangles),
                'surface_selection':'highest_vertical_intersection_below_probe',
                'sample_valid_pixels':int(valid.sum()), 'surface_valid_pixels':int(arrays['valid'].sum()),
                'grid_shape':list(valid.shape), 'z_reference':'conductor_surface'}
    for array in arrays.values():
        array.setflags(write=False)
    return SurfaceSamples(arrays, metadata)
