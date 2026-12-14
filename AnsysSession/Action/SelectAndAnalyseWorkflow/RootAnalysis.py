"""Run selected source sections in place without copying or duplicating designs."""

import json
from pathlib import Path
from Chips.SurfaceCache import SurfaceCache

from .IsolatedProcedure import IsolatedProcedure
from .RootCandidates import RootCandidates
from .RootCase import RootCase
from .SelectForAnalysis import SelectNecessaryComponents
from ..AnalysisActions.ResolveProbeGeometry import ResolveProbeGeometry


class RootAnalysis(IsolatedProcedure):
    """Preflight fixed probe geometry, solve each combination, then restore and save."""

    def __init__(self, session, settings, bz_options, run_dir, procedure=None):
        candidates = RootCandidates(session, settings)
        self.surface_cache = SurfaceCache()
        bz_options = {**bz_options,'surface_cache':self.surface_cache}
        self.cases, previous, geometries = [], None, {}
        for index, candidate in enumerate(candidates.run(), 1):
            board = candidate.section.board
            if board.name not in geometries:
                geometries[board.name] = ResolveProbeGeometry(session,board,settings.BOARD_SURFACE_Z,
                    settings.DEFAULT_SCAN_HEIGHT,settings.J_PLANE_FRACTION).run()
            folder = f"case_{index}_VCC{candidate.pair.a.value}_GND{candidate.pair.b.value}"
            options = {'procedure':procedure} if procedure is not None else {}
            options['geometry'] = geometries[board.name]
            self.cases.append(RootCase(session, candidate, bz_options, Path(run_dir) / folder, previous, **options))
            previous = candidate.section.board
        steps = [SelectNecessaryComponents(session), *self.cases]
        preserve = [settings.DEFAULT_GND, settings.DEFAULT_VCC, *settings.DEFAULT_SPEHRE]
        super().__init__(candidates.names, Path(run_dir) / "original_state.json", steps, session,
                         "Root_Analysis", preserve=preserve)
        Path(run_dir).mkdir(parents=True, exist_ok=True)
        (Path(run_dir)/'candidates.json').write_text(json.dumps([c.summary for c in self.cases], indent=2))

    def act(self):
        print(f'Running {len(self.cases)} root-selection cases', flush=True)
        status = super().act()
        self.result = [case.result for case in self.cases if case.result]
        if self.restore.result and self.restore.result["restored"]:
            self.session.save()
        return status
