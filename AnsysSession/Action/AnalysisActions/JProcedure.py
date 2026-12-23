"""Solve the selected design, then export current-density magnitude."""
from pathlib import Path
from configs import BOARD_SURFACE_Z, DEFAULT_X_STEP, DEFAULT_Y_STEP, DEFAULT_OUTPUT_DIR, DEFAULT_SETUP, J_PLANE_FRACTION, DEFAULT_SCAN_HEIGHT, J_SURFACE_OFFSET
from ..Action import AnsysProcedure
from .Analysis import BzAnalysis as SetupAnalysis
from .Exports import JExport, ZExport
from .ResolveProbeGeometry import ResolveProbeGeometry


class JProcedure(AnsysProcedure):
    j_export_type = JExport

    def __init__(self, session, board, setup=DEFAULT_SETUP, output_dir=DEFAULT_OUTPUT_DIR/'J',
                 step=None, plane_fraction=J_PLANE_FRACTION, cores=None, solve=True,
                 surface_z=BOARD_SURFACE_Z, probe_height=DEFAULT_SCAN_HEIGHT, geometry=None,
                 z_output_dir=None, case_id='standalone', *, x_step=DEFAULT_X_STEP, y_step=DEFAULT_Y_STEP,
                 surface_offset=J_SURFACE_OFFSET, samples=None, surface_cache=None, **export_options):
        geometry = geometry or ResolveProbeGeometry(session,board,surface_z,probe_height,plane_fraction).run()
        self.export = self.j_export_type(session,board,setup,output_dir,step=step,geometry=geometry,**export_options,
                              x_step=x_step,y_step=y_step,surface_offset=surface_offset,samples=samples,surface_cache=surface_cache)
        self.z_export = ZExport(session,board,geometry,z_output_dir or Path(output_dir).parent/'Z',case_id,[self.export],samples=self.export.samples)
        actions = ([SetupAnalysis(session,setup,cores)] if solve else []) + [self.export.samples,self.export,self.z_export]
        super().__init__(actions, session, 'J')

    def act(self):
        status = super().act()
        self.result = {**self.export.result,**(self.z_export.result or {})} if self.export.result else None
        return status
