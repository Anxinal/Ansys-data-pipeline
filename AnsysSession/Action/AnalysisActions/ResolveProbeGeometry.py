"""Resolve current/probe coordinates through the session's geometry reader."""
from Chips.ProbeGeometry import ProbeGeometry
from ..Action import AnsysAction


class ResolveProbeGeometry(AnsysAction):
    def __init__(self, session, board, surface_z, probe_height, fraction):
        super().__init__(session,'Resolve_Probe_Geometry')
        self.board, self.surface_z = board, surface_z
        self.probe_height, self.fraction = probe_height, fraction

    def act(self):
        z_min,z_max = self.session.z_bounds(self.board.name)
        self.result = ProbeGeometry(self.surface_z,self.probe_height,z_min,z_max,
                                    self.fraction,self.session.units)
        return self.SUCCESS
