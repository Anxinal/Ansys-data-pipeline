"""The Bz procedure: analyse (solve) the active design, then export its Bz image."""

from pathlib import Path
from configs import BOARD_SURFACE_Z, DEFAULT_GRID_STEP, DEFAULT_OUTPUT_DIR, DEFAULT_SCAN_HEIGHT, DEFAULT_SETUP, J_PLANE_FRACTION

from ..Action import AnsysProcedure
from .Analysis import BzAnalysis
from .Export import BzExport
from .ResolveProbeGeometry import ResolveProbeGeometry
from .ZExport import ZExport

# Bz results get their own sub-folder of the shared output root.
BZ_OUTPUT_DIR = DEFAULT_OUTPUT_DIR / "Bz"


class BzProcedure(AnsysProcedure):
    """BzAnalysis then BzExport on the same Session; without ``solve`` only the export runs.

    ``result`` is the export's summary once the procedure has run.
    """

    def __init__(self, session, board, setup=DEFAULT_SETUP, output_dir=BZ_OUTPUT_DIR,
                 scan_height=DEFAULT_SCAN_HEIGHT, step=DEFAULT_GRID_STEP, cores=None, solve=True, label="bz",
                 surface_z=BOARD_SURFACE_Z, plane_fraction=J_PLANE_FRACTION, geometry=None,
                 z_output_dir=None, case_id='standalone'):
        geometry = geometry or ResolveProbeGeometry(session,board,surface_z,scan_height,plane_fraction).run()
        self.export = BzExport(session, board, setup, output_dir, scan_height, step,geometry=geometry)
        self.z_export = ZExport(session,board,geometry,z_output_dir or Path(output_dir).parent/'Z',case_id,[self.export])
        actions = ([BzAnalysis(session,setup,cores)] if solve else []) + [self.export,self.z_export]
        super().__init__(actions, session, label)

    def act(self):
        status = super().act()
        self.result = {**self.export.result,**(self.z_export.result or {})} if self.export.result else None
        return status
