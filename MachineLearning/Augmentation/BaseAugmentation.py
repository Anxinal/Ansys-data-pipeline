"""Explicit augmentation of an in-memory mapping or a readable field."""
from abc import ABC
from collections.abc import Mapping
from ..MFieldData.ComposedData import ComposedData


class Augmentation(ABC):
    def __init__(self, function=None):
        self._function = function

    def transform(self, values):
        if self._function is None:
            raise NotImplementedError('Provide a transform function or override transform()')
        return self._function(values)

    def metadata(self,original):
        return dict(original)

    def augment_individual_data(self, data):
        if isinstance(data, ComposedData):
            return data.with_composed(self.transform(data.to_composed()))
        return self.transform(data if isinstance(data, Mapping) else data.read())

    def augment_all(self, data):
        if isinstance(data, Mapping) or hasattr(data, 'read'):
            return self.augment_individual_data(data)
        return [self.augment_individual_data(d) for d in data]


    def flatmap(self, other):
        """Apply this augmentation first, then other."""
        if not isinstance(other, Augmentation):
            raise ValueError(f'Cannot compose {type(other)} with {type(self)}')
        return _ComposedAugmentation(self, other)


class _ComposedAugmentation(Augmentation):
    def __init__(self, first, second):
        self.first, self.second = first, second

    def transform(self, values):
        return self.second.augment_individual_data(self.first.augment_individual_data(values))

    def metadata(self, original):
        return self.second.metadata(self.first.metadata(original))


class _CurrentDensityAugmentation(Augmentation):
    def required_keys(self, data):
        return self.spatial_keys

    def transform(self, data):
        result = super().transform(data)
        missing = set(self.required_keys(result)).difference(result)
        if missing:
            raise ValueError(f'Missing augmentation keys: {", ".join(sorted(missing))}')
        return result


class TwoDSurfaceJAugmentation(_CurrentDensityAugmentation):
    """Augmentation for 2D surface current-density data."""
    spatial_keys = ('j', 'j_valid', 'valid')


class ThreeDVolumeJAugmentation(_CurrentDensityAugmentation):
    """Augmentation for 3D volume current-density data."""
    spatial_keys = ('j', 'z', 'bz', 'j_valid', 'z_valid', 'bz_valid', 'valid')

    def required_keys(self, data):
        if 'j_volume' in data:
            return ('x', 'y', 'z', 'j_volume', 'valid')
        return super().required_keys(data)
