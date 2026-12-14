"""Pointwise volume-current magnitude, in A/m²."""
from .FieldData import FieldData


class JFieldData(FieldData):
    value_key,mask_key,quantity,field_units,nonnegative = 'j','j_valid','|J|','A/m^2',True
