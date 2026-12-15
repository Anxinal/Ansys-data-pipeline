"""One solve, fixed-height Bz, surface-following |J|, and their shared Z maps."""
from pathlib import Path
from configs import DEFAULT_SETUP, DEFAULT_OUTPUT_DIR, BOARD_SURFACE_Z, DEFAULT_SCAN_HEIGHT, J_PLANE_FRACTION, J_SURFACE_OFFSET, DEFAULT_X_STEP, DEFAULT_Y_STEP
from ..Action import AnsysProcedure
from .Analysis import BzAnalysis
from .Exports import BzExport,JExport,ZExport
from .ResolveProbeGeometry import ResolveProbeGeometry


class AllFieldsProcedure(AnsysProcedure):
    def __init__(self,session,board,setup=DEFAULT_SETUP,output_dir=DEFAULT_OUTPUT_DIR,
                 cores=None,solve=True,surface_z=BOARD_SURFACE_Z,probe_height=DEFAULT_SCAN_HEIGHT,
                 plane_fraction=J_PLANE_FRACTION,geometry=None,z_output_dir=None,case_id='standalone',
                 *,x_step=DEFAULT_X_STEP,y_step=DEFAULT_Y_STEP,surface_offset=J_SURFACE_OFFSET,step=None,surface_cache=None):
        output_dir = Path(output_dir)
        geometry = geometry or ResolveProbeGeometry(session,board,surface_z,probe_height,plane_fraction).run()
        options = dict(geometry=geometry,x_step=x_step,y_step=y_step,step=step)
        self.bz = BzExport(session,board,setup,output_dir/'Bz',**options)
        self.j = JExport(session,board,setup,output_dir/'J',surface_offset=surface_offset,surface_cache=surface_cache,**options)
        self.j.samples.grid_source = self.bz
        self.z = ZExport(session,board,geometry,z_output_dir or output_dir/'Z',case_id,
                         [self.bz,self.j],samples=self.j.samples)
        actions = ([BzAnalysis(session,setup,cores)] if solve else [])
        super().__init__([*actions,self.bz,self.j.samples,self.j,self.z],session,'All_fields')

    def act(self):
        status = super().act()
        self.result = {'Bz':self.bz.result,'J':self.j.result,'Z':self.z.result}
        return status
