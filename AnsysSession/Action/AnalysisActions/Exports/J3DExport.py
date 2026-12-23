"""Native Cartesian volume export of |J| for the selected board."""
import numpy as np
from Chips.VolumeMask import interior_voxels
from Chips.XYGrid import XYGrid
from configs import DEFAULT_SETUP, DEFAULT_OUTPUT_DIR, J_EXPRESSION, J_SURFACE_OFFSET
from ..SampleSurfaceFollowing import SampleSurfaceFollowing
from ..ScalarVolume import load_volume
from .ExportFiles import field_path
from .JVolumeFiles import write_volume
from .ThreeDimensionExport import ThreeDimensionExport


class J3DExport(ThreeDimensionExport):
    quantity, expression = 'J', J_EXPRESSION

    def __init__(self, session, board, setup=DEFAULT_SETUP, output_dir=DEFAULT_OUTPUT_DIR/'J', *,
                 geometry, xy_grid=None, samples=None, surface_cache=None, surface_offset=J_SURFACE_OFFSET, **kwargs):
        if xy_grid is not None:
            kwargs['step'] = xy_grid.steps
        super().__init__(session,board,setup,output_dir,geometry=geometry,label='Export_J_3D',**kwargs)
        self.xy_grid = xy_grid or XYGrid.from_bounds(self.bounds,self.steps[:2])
        self.samples = samples or SampleSurfaceFollowing(session,board,geometry,self.output_dir,self.steps[:2],
                                                        surface_offset,xy_grid=self.xy_grid,cache=surface_cache)
        low, high, dz = self.bounds[2], self.bounds[5], self.steps[2]
        if high <= low:
            raise ValueError('Voxel J requires positive board thickness')
        first = low + min(high-low,dz)/2
        count = int(np.ceil((high-first)/dz-1e-10))
        self.axes = (self.xy_grid.x,self.xy_grid.y,first+np.arange(max(1,count))*dz)

    def prepare(self):
        self.session.ensure_j_expression()
        if self.samples.result is None:
            self.samples.run()

    def sampling_grid(self):
        return tuple(a[0] for a in self.axes),tuple(a[-1] for a in self.axes),self.steps

    def produce(self):
        path = field_path(self.session,self.output_dir,self.setup,self.quantity)
        path.with_name(path.stem+'_volume.npz').unlink(missing_ok=True)
        return super().produce()

    def write_result(self, path, grid, solution):
        key = self.samples.sample_key(*self.axes[:2],'volume',self.steps[2])
        mask = self.samples.cached(key)
        if mask is None:
            mask = interior_voxels(self.samples.triangles,*self.axes)
            if self.samples.cache is not None:
                self.samples.cache.samples[key] = mask
        return write_volume(path,self.axes,load_volume(path,self.axes,self.steps),mask,self.geometry,solution,self.steps)
