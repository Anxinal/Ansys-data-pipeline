from .Exports import J3DExport
from .JProcedure import JProcedure


class J3DProcedure(JProcedure):
    """Solve once and export voxel J with the standard Z labels."""
    j_export_type = J3DExport
