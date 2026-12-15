"""Magnetic flux-density z component, in tesla."""
from .FieldData import FieldData


class MFieldData(FieldData):
    value_key,quantity,field_units = 'bz','Bz','T'
