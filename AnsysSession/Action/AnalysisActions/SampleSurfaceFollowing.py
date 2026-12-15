"""One named-object mesh acquisition shared by J and Z actions."""
import numpy as np
from Chips.GridSpacing import grid_steps
from Chips.SurfaceSamples import sample_surface
from .ZFields import field_grid
from .SurfaceMeshAction import SurfaceMeshAction


class SampleSurfaceFollowing(SurfaceMeshAction):
    def __init__(self, session, board, geometry, folder, steps, offset, source=None, grid_source=None, cache=None):
        super().__init__(session,board,geometry,folder,'Sample_surface_following',cache)
        self.steps, self.offset, self.source = grid_steps(*steps), offset, source
        self.triangles = None
        self.grid_source = grid_source

    def act(self):
        self.result = None
        bounds = self.board.bounding_box
        axes = [bounds[i]+np.arange(int(np.floor((bounds[i+3]-bounds[i])/step+1e-9))+1)*step
                for i, step in enumerate(self.steps)]
        if self.grid_source is not None:
            _,x,y = field_grid([self.grid_source])
            axes = [x,y]
            for i,(axis,step) in enumerate(zip(axes,self.steps)):
                if not np.isclose(axis[0],bounds[i],rtol=0,atol=1e-8) or not np.allclose(np.diff(axis),step,rtol=0,atol=1e-8):
                    raise ValueError('Field grid origin/spacing differs from the requested surface grid')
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
