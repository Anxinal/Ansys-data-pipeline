"""Shared field-data augmentation while preserving each field's concrete class."""
from abc import ABC,abstractmethod


class Augmentation(ABC):
    @abstractmethod
    def transform_values(self,values): ...

    @abstractmethod
    def transform_axes(self,x,y): ...

    def metadata(self,original):
        return dict(original)

    def augment_field(self,field):
        data = field.read()
        x,y = self.transform_axes(data['x'],data['y'])
        return field.with_data({'x':x,'y':y,'values':self.transform_values(data['values']),
                                'valid':self.transform_values(data['valid']),
                                'metadata':self.metadata(data['metadata'])})

    augment_j = augment_field
    augment_z = augment_field
    augment_bz = augment_field
