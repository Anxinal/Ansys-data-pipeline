"""A named sample with ordinary dictionary and PyTorch collation behaviour."""
from collections.abc import Mapping, Set
from abc import ABC, abstractmethod
from copy import copy, deepcopy

import torch


class ComposedData(dict, ABC):
    def __new__(cls, *args, **kwargs):
        if cls.__abstractmethods__:
            raise TypeError(f'{cls.__name__} has abstract methods: {cls.__abstractmethods__}')
        return super().__new__(cls)

    @classmethod
    def from_mapping(cls, values):
        return cls(values)

    def to_mapping(self):
        """Portable checkpoint payload, paired with the subclass's from_mapping()."""
        return dict(self)

    def to_composed(self):
        return self

    def with_composed(self, values):
        return type(self).from_mapping(values)

    def __init__(self, to_compose=None, *, metadata=None):
        if to_compose is not None and not isinstance(to_compose, Mapping):
            raise TypeError('ComposedData requires a mapping')
        super().__init__(to_compose if to_compose is not None else {})
        if metadata is not None or 'metadata' in self:
            self['metadata'] = dict(self.get('metadata', {}) if metadata is None else metadata)

    @classmethod
    def from_tensors(cls, labels, tensors, *, metadata=None):
        """Pair ordered field names and tensors without copying or stacking them."""
        if isinstance(labels, (str, Set)) or isinstance(tensors, (torch.Tensor, Set)):
            raise TypeError('Provide sequences of field names and tensors in matching order')
        items = list(zip(labels, tensors, strict=True))
        names = [name for name, _ in items]
        if any(not isinstance(name, str) or not name or name == 'metadata' for name in names):
            raise ValueError('Field names must be nonempty strings distinct from metadata')
        if len(names) != len(set(names)):
            raise ValueError('Field names must be unique')
        if any(not isinstance(value, torch.Tensor) for _, value in items):
            raise TypeError('from_tensors expects PyTorch tensors')
        return cls(dict(items), metadata=metadata)

    @property
    def metadata(self):
        return self.get('metadata', {})

    @abstractmethod
    def read(self):
        return dict(self)

    def get_item_from_index(self, index):
        """Retrieve a value by dictionary insertion order."""
        return self[tuple(self)[index]]

    def copy(self, index=None):
        if index is None:
            return copy(self)
        value = self.get_item_from_index(index)
        return value.clone() if isinstance(value, torch.Tensor) else deepcopy(value)


class FieldSample(ComposedData):
    """Materialized fields, coordinates, masks and case metadata."""

    def read(self):
        return dict(self)
