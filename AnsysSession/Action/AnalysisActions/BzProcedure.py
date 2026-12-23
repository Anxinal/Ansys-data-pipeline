"""The Bz procedure: analyse (solve) the active design, then export its Bz image."""

from pathlib import Path
from configs import BOARD_SURFACE_Z, DEFAULT_X_STEP, DEFAULT_Y_STEP, DEFAULT_OUTPUT_DIR, DEFAULT_SCAN_HEIGHT, DEFAULT_SETUP, J_PLANE_FRACTION

from ..Action import AnsysProcedure
from .Analysis import BzAnalysis
from .Exports import BzExport, ZExport
from .ResolveProbeGeometry import ResolveProbeGeometry

# Bz results get their own sub-folder of the shared output root.
BZ_OUTPUT_DIR = DEFAULT_OUTPUT_DIR / "Bz"


class BzProcedure(AnsysProcedure):
    """BzAnalysis then BzExport on the same Session; without ``solve`` only the export runs.

    ``result`` is the export's summary once the procedure has run.
    """

    def __init__(self, session, board, setup=DEFAULT_SETUP, output_dir=BZ_OUTPUT_DIR,
                 scan_height=DEFAULT_SCAN_HEIGHT, step=None, cores=None, solve=True, label="bz",
                 surface_z=BOARD_SURFACE_Z, plane_fraction=J_PLANE_FRACTION, geometry=None,
                 z_output_dir=None, case_id='standalone', *, x_step=DEFAULT_X_STEP, y_step=DEFAULT_Y_STEP, surface_cache=None):
        geometry = geometry or ResolveProbeGeometry(session,board,surface_z,scan_height,plane_fraction).run()
        self.export = BzExport(session, board, setup, output_dir, scan_height, step,geometry=geometry,x_step=x_step,y_step=y_step)
        self.z_export = ZExport(session,board,geometry,z_output_dir or Path(output_dir).parent/'Z',case_id,[self.export],
                                surface_cache=surface_cache,xy_grid=self.export.xy_grid)
        actions = ([BzAnalysis(session,setup,cores)] if solve else []) + [self.export,self.z_export]
        super().__init__(actions, session, label)

    def act(self):
        status = super().act()
        self.result = {**self.export.result,**(self.z_export.result or {})} if self.export.result else None
        return status
