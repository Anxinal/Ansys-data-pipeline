"""Solve the selected design, then export current-density magnitude."""
from pathlib import Path
from configs import BOARD_SURFACE_Z, DEFAULT_GRID_STEP, DEFAULT_OUTPUT_DIR, DEFAULT_SETUP, J_PLANE_FRACTION, DEFAULT_SCAN_HEIGHT
from ..Action import AnsysProcedure
from .Analysis import BzAnalysis as SetupAnalysis
from .JExport import JExport
from .ResolveProbeGeometry import ResolveProbeGeometry
from .ZExport import ZExport


class JProcedure(AnsysProcedure):
    def __init__(self, session, board, setup=DEFAULT_SETUP, output_dir=DEFAULT_OUTPUT_DIR/'J',
                 step=DEFAULT_GRID_STEP, plane_fraction=J_PLANE_FRACTION, cores=None, solve=True,
                 surface_z=BOARD_SURFACE_Z, probe_height=DEFAULT_SCAN_HEIGHT, geometry=None,
                 z_output_dir=None, case_id='standalone'):
        geometry = geometry or ResolveProbeGeometry(session,board,surface_z,probe_height,plane_fraction).run()
        self.export = JExport(session,board,setup,output_dir,step,plane_fraction,geometry=geometry)
        self.z_export = ZExport(session,board,geometry,z_output_dir or Path(output_dir).parent/'Z',case_id,[self.export])
        actions = ([SetupAnalysis(session,setup,cores)] if solve else []) + [self.export,self.z_export]
        super().__init__(actions, session, 'J')

    def act(self):
        status = super().act()
        self.result = {**self.export.result,**(self.z_export.result or {})} if self.export.result else None
        return status
