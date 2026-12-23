"""A selected geometry-derived height/distance map in model units."""
from .FieldData import FieldData


class ZData(FieldData):
    def __init__(self,path,key='probe_to_surface_z'):
        super().__init__(path)
        self.value_key = key
        self.mask_key = 'sample_valid' if key == 'probe_to_sample_z' else 'valid'
        self.nonnegative = key.startswith('probe_to_')
