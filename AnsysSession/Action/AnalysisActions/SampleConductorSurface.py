"""Read only the named board's tessellation and sample its upper surface."""
from tempfile import TemporaryDirectory
import numpy as np
from Chips.SurfaceRaster import surface_distances
from ..Action import AnsysAction


class SampleConductorSurface(AnsysAction):
    def __init__(self, session, board, geometry, x, y, folder):
        super().__init__(session, 'Sample_conductor_surface')
        self.board, self.geometry = board, geometry
        self.x, self.y, self.folder = x, y, folder

    def act(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='surface_', dir=self.folder) as temporary:
            triangles = self.session.surface_triangles(self.board.name, temporary)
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
        self.result = metadata, arrays
        return self.SUCCESS
