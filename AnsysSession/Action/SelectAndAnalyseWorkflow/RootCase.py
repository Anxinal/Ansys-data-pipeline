import json
from pathlib import Path

from ..Action import AnsysProcedure
from ..AnalysisActions.BzProcedure import BzProcedure
from ..AnalysisActions.CheckValidity import CheckValidity
from ..SetTerminalPositions import SetTerminalPositions
from .SelectForAnalysis import BoardSelect, BoardUpdate


def board_steps(session, board, previous):
    """Select ``board`` for the first case, swap to it when it changes, or nothing for the same board."""
    if previous is None:
        return [BoardSelect(session, [board])]
    return [] if previous.name == board.name else [BoardUpdate(session, previous, board)]


class RootCase(AnsysProcedure):
    """One SectionCandidate solved in place; writes ``result`` to <case_dir>/result.json.

    ``previous_board`` is the board the last case left active, None for the first case.
    ``bz_options`` holds the chosen procedure's options; the export goes to ``case_dir``.
    """

    def __init__(self, session, candidate, bz_options, case_dir, previous_board=None, procedure=BzProcedure, geometry=None):
        section, pair = candidate.section, candidate.pair
        self.case_dir = Path(case_dir)
        self._skip_failed_solve = False
        options = {**bz_options,'output_dir':self.case_dir,'case_id':self.case_dir.name}
        if geometry is not None:
            options['geometry'] = geometry
        self.analysis = procedure(session,section.board,**options)
        steps = [*board_steps(session, section.board, previous_board),
                 SetTerminalPositions(session, section, pair), CheckValidity(session), self.analysis]
        super().__init__(steps, session, self.case_dir.name)
        self.summary = {"design": session.design, "board": section.board.name, "workflow": "root",
                        "VCC pin count": pair.a.value, "GND pin count": pair.b.value}

    def act(self):
        self._skip_failed_solve = False
        self.case_dir.mkdir(parents=True, exist_ok=True)
        print(f'Running {self.case_dir.name}: {self.summary}', flush=True)
        status = super().act()
        self.result = {**self.summary, **(self.analysis.result or {}), "status": "failed" if status else "success"}
        if status:
            self.result["error"] = f"{self.failed.label}: {self.error}"
        (self.case_dir / "result.json").write_text(json.dumps(self.result, indent=2, default=str))
        if status and self.failed is self.analysis:
            solve = getattr(self.analysis, "solve_action", None)
            self._skip_failed_solve = solve is not None and self.analysis.failed is solve
        return status

    def is_skippable(self):
        return self._skip_failed_solve
