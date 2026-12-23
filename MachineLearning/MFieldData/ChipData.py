"""One aligned analysis case, loaded from files or assembled from augmented fields."""
from abc import ABC, abstractmethod
from copy import deepcopy

import numpy as np
from .MFieldData import MFieldData
from .JFieldData import JFieldData
from .ZData import ZData
from .CaseIdentity import validate_identity

class ComposedData(ABC):
    def __init__(self,metadata=None):
        self.metadata = dict(metadata or {})
    def __init__(self, to_compose: dict):
        self._composed = dict(to_compose)
        self.metadata = dict(self._composed.get('metadata',{}))
    @abstractmethod
    def get(self):
        pass
    @abstractmethod
    def read(self):
        pass

    def get_item_from_index(self,index):
        """Return a single item from the underlying data, if possible."""
        raise NotImplementedError('Override get_item_from_index() to return a single item from the underlying data')

    def copy(self, index):
        return deepcopy(self.get_item_from_index(index), metadata=self.metadata)

    
class TwoDAnalysisData(ComposedData):
    def __init__(self,case,z_key='probe_to_surface_z',z=None,*,metadata=None):
        self.case,self.metadata = None,dict(metadata or {})
        if z is not None:
            self.mfield,self.jfield,self.z = case,z_key,z
        else:
            self.case = case
            self.mfield,self.jfield,self.z = MFieldData(case.bz),JFieldData(case.j),ZData(case.z,z_key)

    def get(self):
        return self.mfield,self.jfield,self.z

    def read(self):
        fields = {'bz':self.mfield.read(),'j':self.jfield.read(),'z':self.z.read()}
        if self.case is not None:
            validate_identity(self.case,fields)
        for field in fields.values():
            if any(not np.array_equal(field[k],fields['bz'][k]) for k in ('x','y')):
                raise ValueError('J/Z/Bz XY grids differ')
        if len({f['metadata'].get('units') for f in fields.values()}) != 1:
            raise ValueError('J/Z/Bz coordinate units differ')
        angles = {int(f['metadata'].get('rotation_degrees',0))%360 for f in fields.values()}
        if len(angles) != 1:
            raise ValueError('J/Z/Bz rotations differ')
        case,z,j = self.case,fields['z']['metadata'],fields['j']['metadata']
        metadata = dict(self.metadata)
        if case is not None:
            metadata.update(case_id=case.manifest.parent.name,source=str(case.manifest),
                            board=z['board'],design=z['design'],project=z.get('project',''),
                            vcc=int(case.record['VCC pin count']),gnd=int(case.record['GND pin count']),
                            z_key=self.z.value_key,coordinate_units=z['units'],
                            j_sampling_mode=j.get('sampling_mode','fixed_plane'))
        if case is None or 'rotation_degrees' in j:
            metadata['rotation_degrees'] = angles.pop()
        return fields,metadata
