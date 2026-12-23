"""Surface-following volume-current magnitude, using common 2D serialization."""
from configs import DEFAULT_OUTPUT_DIR, DEFAULT_SETUP, DEFAULT_X_STEP, DEFAULT_Y_STEP, J_EXPRESSION, J_PLANE_FRACTION, J_SURFACE_OFFSET, BOARD_SURFACE_Z, DEFAULT_SCAN_HEIGHT
from .TwoDimensionFieldExport import TwoDimensionFieldExport
from .ExportFiles import export_native
from ..ResolveProbeGeometry import ResolveProbeGeometry
from ..SampleSurfaceFollowing import SampleSurfaceFollowing
from ..ScalarPoints import load_scalar_points


class JExport(TwoDimensionFieldExport):
    quantity, expression = 'J', J_EXPRESSION
    value_key, field_quantity, field_units, nonnegative = 'j', '|J|', 'A/m^2', True

    def __init__(self, session, board, setup=DEFAULT_SETUP, output_dir=DEFAULT_OUTPUT_DIR/'J',
                 step=None, plane_fraction=J_PLANE_FRACTION, geometry=None, *,
                 x_step=DEFAULT_X_STEP, y_step=DEFAULT_Y_STEP, surface_offset=J_SURFACE_OFFSET, samples=None, surface_cache=None, xy_grid=None):
        geometry = geometry or ResolveProbeGeometry(session,board,BOARD_SURFACE_Z,DEFAULT_SCAN_HEIGHT,plane_fraction).run()
        super().__init__(session,board,setup,output_dir,step=step,x_step=x_step,
                         y_step=y_step,geometry=geometry,label='Export_J',xy_grid=xy_grid)
        self.samples = samples or SampleSurfaceFollowing(session,board,geometry,self.output_dir,self.steps,surface_offset,
                                                        xy_grid=self.xy_grid,cache=surface_cache)

    def prepare(self):
        self.session.ensure_j_expression()

    def plane_z(self):
        raise ValueError('Surface-following J has a height map, not a single plane')

    def sampling_grid(self):
        if self.samples.result is None:
            self.samples.run()
        a = self.samples.result.arrays
        return (a['x'][0],a['y'][0],self.bounds[2]), (a['x'][-1],a['y'][-1],self.bounds[5]), (*self.steps,0)

    image_plane = sampling_grid

    def acquire_field(self, path, grid, solution):
        export_native(path, lambda:self.session.export_field_at_points(self.expression,path,self.samples.result.points,solution))

    def read_image(self, path):
        return load_scalar_points(path,self.samples.result)

    def image_data(self, x, y, values, valid, grid):
        data = self.samples.result
        return ({**data.arrays,'j':values,'j_valid':valid},
                {**self.geometry.surface_metadata(),**data.metadata})

    def write_result(self, path, grid, solution):
        result = super().write_result(path,grid,solution)
        return {**result,'image plane':'surface-following interior points',**self.samples.result.metadata}
