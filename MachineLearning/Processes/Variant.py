"""A reproducible whole-sample transformation recipe."""
from copy import deepcopy
from dataclasses import dataclass, field
import random

import numpy as np
import torch


def type_name(cls):
    return f'{cls.__module__}.{cls.__qualname__}'


@dataclass
class Variant:
    name: str
    transform_type: type | None = None
    parameters: dict = field(default_factory=dict)
    version: str = '1'

    def settings(self):
        return dict(name=self.name, transform=type_name(self.transform_type) if self.transform_type else None,
                    parameters=self.parameters, version=self.version)

    def apply(self, sample, seed):
        if self.transform_type is None:
            return sample
        numpy_state, python_state = np.random.get_state(), random.getstate()
        try:
            with torch.random.fork_rng(devices=[]):
                torch.default_generator.manual_seed(seed)
                np.random.seed(seed)
                random.seed(seed)
                transform = self.transform_type(**self.parameters)
                return transform.augment_individual_data(deepcopy(sample))
        finally:
            np.random.set_state(numpy_state)
            random.setstate(python_state)
