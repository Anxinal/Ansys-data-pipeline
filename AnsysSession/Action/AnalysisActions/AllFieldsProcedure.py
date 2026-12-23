"""One solve, fixed-height Bz, surface-following |J|, and their shared Z maps."""
from pathlib import Path
from Chips.XYGrid import XYGrid
from configs import DEFAULT_SETUP, DEFAULT_OUTPUT_DIR, BOARD_SURFACE_Z, DEFAULT_SCAN_HEIGHT, J_PLANE_FRACTION, J_SURFACE_OFFSET, DEFAULT_X_STEP, DEFAULT_Y_STEP
from ..Action import AnsysProcedure, RetryAction
from .Analysis import BzAnalysis
from .Exports import BzExport,JExport,ZExport
from .ResolveProbeGeometry import ResolveProbeGeometry


class AllFieldsProcedure(AnsysProcedure):
    j_export_type = JExport

    def __init__(self,session,board,setup=DEFAULT_SETUP,output_dir=DEFAULT_OUTPUT_DIR,
                 cores=None,solve=True,surface_z=BOARD_SURFACE_Z,probe_height=DEFAULT_SCAN_HEIGHT,
                 plane_fraction=J_PLANE_FRACTION,geometry=None,z_output_dir=None,case_id='standalone',
                 *,x_step=DEFAULT_X_STEP,y_step=DEFAULT_Y_STEP,surface_offset=J_SURFACE_OFFSET,step=None,surface_cache=None,**export_options):
        output_dir = Path(output_dir)
        geometry = geometry or ResolveProbeGeometry(session,board,surface_z,probe_height,plane_fraction).run()
        self.xy_grid = XYGrid.from_bounds(board.bounding_box, (x_step,y_step) if step is None else step)
        options = dict(geometry=geometry,xy_grid=self.xy_grid)
        self.bz = BzExport(session,board,setup,output_dir/'Bz',**options)
        self.j = self.j_export_type(session,board,setup,output_dir/'J',surface_offset=surface_offset,
                                    surface_cache=surface_cache,**options,**export_options)
        self.z = ZExport(session,board,geometry,z_output_dir or output_dir/'Z',case_id,
                         [self.bz,self.j],samples=self.j.samples,xy_grid=self.xy_grid)
        self.solve_action = RetryAction(BzAnalysis(session,setup,cores)) if solve else None
        actions = [self.solve_action] if solve else []
        super().__init__([*actions,self.bz,self.j.samples,self.j,self.z],session,'All_fields')

    def act(self):
        status = super().act()
        self.result = {'Bz':self.bz.result,'J':self.j.result,'Z':self.z.result}
        if self.solve_action:
            self.result['solve_attempts'] = self.solve_action.attempts
        return status
