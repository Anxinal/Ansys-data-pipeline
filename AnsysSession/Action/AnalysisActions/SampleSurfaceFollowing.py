"""One named-object mesh acquisition shared by J and Z actions."""
from Chips.XYGrid import XYGrid
from Chips.SurfaceSamples import sample_surface
from .SurfaceMeshAction import SurfaceMeshAction


class SampleSurfaceFollowing(SurfaceMeshAction):
    def __init__(self, session, board, geometry, folder, steps, offset, source=None, xy_grid=None, cache=None):
        super().__init__(session,board,geometry,folder,'Sample_surface_following',cache)
        self.xy_grid = xy_grid or XYGrid.from_bounds(board.bounding_box, steps)
        self.offset, self.source = offset, source
        self.triangles = None

    def act(self):
        self.result = None
        axes = self.xy_grid.x, self.xy_grid.y
        key = self.sample_key(*axes,'following',self.offset)
        self.result = self.cached(key)
        self.triangles = self.source.triangles if self.source is not None else self.mesh()
        if self.triangles is None:
            raise ValueError('The shared mesh source has not run')
        if self.result is not None:
            return self.SUCCESS
        self.result = sample_surface(self.triangles, *axes, self.geometry, self.offset)
        self.remember(key)
        return self.SUCCESS
