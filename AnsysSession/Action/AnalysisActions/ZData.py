"""Compatibility entry point for callers saving existing Z records."""
from .Exports.TwoDimensionExport import TwoDimensionExport


def save_z_record(folder, record, arrays):
    return TwoDimensionExport.serialize(folder,'z',arrays,record,include_json=True)
