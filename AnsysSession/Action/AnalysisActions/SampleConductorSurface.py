"""Read only the named board's tessellation and sample its upper surface."""
import numpy as np
from Chips.SurfaceRaster import surface_distances
from .SurfaceMeshAction import SurfaceMeshAction


class SampleConductorSurface(SurfaceMeshAction):
    def __init__(self, session, board, geometry, x, y, folder, cache=None):
        super().__init__(session,board,geometry,folder,'Sample_conductor_surface',cache)
        self.x, self.y = x, y

    def act(self):
        key = self.sample_key(self.x,self.y,'surface')
        self.result = self.cached(key)
        if self.result is not None:
            return self.SUCCESS
        triangles = self.mesh()
        arrays = surface_distances(triangles, self.x, self.y, self.geometry.probe_z)
        valid = arrays['valid']
        distance = arrays['probe_to_surface_z'][valid]
        metadata = {'schema_version':2, 'z_reference':'conductor_surface',
                    'surface_source':'aedt_object_tessellation',
                    'surface_object':self.board.name, 'surface_triangles':len(triangles),
                    'surface_selection':'highest_vertical_intersection_below_probe',
                    'grid_shape':list(valid.shape), 'valid_pixels':int(valid.sum()),
                    'masked_pixels':int(valid.size-valid.sum()),
                    'surface_distance_min':float(np.min(distance)),
                    'surface_distance_max':float(np.max(distance))}
        for array in arrays.values():
            array.setflags(write=False)
        self.result = metadata, arrays
        self.remember(key)
        return self.SUCCESS
