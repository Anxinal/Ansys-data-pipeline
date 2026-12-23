"""Common lazy NPZ field reading and physical-grid validation; no AEDT access."""
from pathlib import Path
from contextlib import nullcontext
from copy import copy
import numpy as np


class FieldData:
    value_key, mask_key, quantity, field_units, nonnegative = '', 'valid', '', '', False
    metadata_keys = ('units','field_units','quantity','solution','sampling_mode','project',
                     'design','board','case_id','VCC_pin','GND_pin','field_files_json','rotation_degrees')

    def __init__(self,path):
        self.path = Path(path)
        self._arrays = None

    def read(self):
        with (np.load(self.path,allow_pickle=False) if self._arrays is None else nullcontext(self._arrays)) as data:
            x,y = (np.array(data[k],dtype=np.float64) for k in ('x','y'))
            values = np.array(data[self.value_key])
            key = self.mask_key if self.mask_key in data else 'valid'
            mask = np.array(data[key]) if key in data else np.isfinite(values)
            metadata = {k:str(np.asarray(data[k]).item()) for k in self.metadata_keys if k in data}
        if any(a.ndim != 1 or not len(a) or not np.isfinite(a).all() or np.any(np.diff(a) <= 0) for a in (x,y)):
            raise ValueError(f'Invalid XY axes: {self.path}')
        if values.shape != (len(y),len(x)) or values.dtype.kind not in 'fiu':
            raise ValueError(f'Invalid {self.value_key} image: {self.path}')
        if mask.shape != values.shape or mask.dtype != bool:
            raise ValueError(f'Invalid field mask: {self.path}')
        mask &= np.isfinite(values)
        if not mask.any() or (self.nonnegative and np.any(values[mask] < 0)):
            raise ValueError(f'Invalid finite {self.value_key} values: {self.path}')
        for key,expected in (('quantity',self.quantity),('field_units',self.field_units)):
            if expected and key in metadata and metadata[key] != expected:
                raise ValueError(f'Unexpected {key} in {self.path}: {metadata[key]}')
        return {'x':x,'y':y,'values':values,'valid':mask,'metadata':metadata}

    def get_data(self):
        return self.read()['values']

    def with_data(self,data):
        result = copy(self)
        result._arrays = {**data['metadata'],'x':data['x'],'y':data['y'],
                          self.value_key:data['values'],self.mask_key:data['valid']}
        return result
