from .AllFieldsProcedure import AllFieldsProcedure
from .Exports import J3DExport


class AllFields3DProcedure(AllFieldsProcedure):
    """Root-case field sequence with Cartesian volume current-density sampling."""
    j_export_type = J3DExport
