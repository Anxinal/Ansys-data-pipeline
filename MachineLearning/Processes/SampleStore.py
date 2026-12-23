"""Atomic variant checkpoints containing only tensors and plain metadata."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import torch
from ..MFieldData.ComposedData import FieldSample
from .Variant import type_name


def digest(record):
    return sha256(json.dumps(record, sort_keys=True, allow_nan=False).encode()).hexdigest()


@contextmanager
def atomic_file(path):
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        yield temp
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


class SampleStore:
    def __init__(self, root, sample_types=(FieldSample,)):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.types = {type_name(cls): cls for cls in sample_types}

    def save(self, path, record, sample):
        if self.types[record['sample_type']] is not type(sample):
            raise TypeError('Augmentation changed sample type')
        with atomic_file(path) as temp:
            torch.save({'record': record, 'sample': sample.to_mapping()}, temp)
            self.load(temp, record)

    def load(self, path, expected=None):
        payload = torch.load(path, weights_only=True, map_location='cpu')
        record = payload['record']
        if expected is not None and record != expected:
            raise ValueError('Checkpoint settings differ')
        return self.types[record['sample_type']].from_mapping(payload['sample'])

    def report(self, data):
        with atomic_file(self.root/'manifest.json') as temp:
            temp.write_text(json.dumps(data, indent=2), encoding='utf-8')
