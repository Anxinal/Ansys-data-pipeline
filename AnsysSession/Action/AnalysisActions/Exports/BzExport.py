"""Export Bz on the fixed global probe plane using the shared 2D action."""
from configs import BOARD_SURFACE_Z, BZ_EXPRESSION, DEFAULT_OUTPUT_DIR, DEFAULT_SCAN_HEIGHT, DEFAULT_SETUP, DEFAULT_X_STEP, DEFAULT_Y_STEP
from .TwoDimensionFieldExport import TwoDimensionFieldExport


class BzExport(TwoDimensionFieldExport):
    quantity, expression = 'Bz',BZ_EXPRESSION
    value_key, field_quantity, field_units = 'bz','Bz','T'

    def __init__(self, session, board, setup=DEFAULT_SETUP, output_dir=DEFAULT_OUTPUT_DIR,
                 scan_height=DEFAULT_SCAN_HEIGHT, step=None, label='export',
                 geometry=None, surface_z=BOARD_SURFACE_Z, *,
                 x_step=DEFAULT_X_STEP, y_step=DEFAULT_Y_STEP, xy_grid=None):
        super().__init__(session,board,setup,output_dir,step=step,x_step=x_step,
                         y_step=y_step,geometry=geometry,label=label,xy_grid=xy_grid)
        self.scan_height, self.surface_z = scan_height,surface_z

    def prepare(self):
        self.session.ensure_bz_expression()

    def plane_z(self):
        if self.geometry is not None:
            return self.geometry.probe_z
        if self.surface_z is None:
            raise ValueError('Set BOARD_SURFACE_Z to the physical board surface coordinate')
        return self.surface_z+self.scan_height

    def write_result(self, path, grid, solution):
        result = super().write_result(path,grid,solution)
        result['peak |Bz| (T)'] = max(abs(result['Bz min (T)']),abs(result['Bz max (T)']))
        return result
