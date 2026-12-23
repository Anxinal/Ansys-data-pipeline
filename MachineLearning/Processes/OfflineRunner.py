"""Run one source case at a time, checkpointing each complete variant."""
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
from typing import Callable

from ..MFieldData.ComposedData import ComposedData
from .SampleStore import digest
from .Variant import Variant, type_name


@dataclass
class CaseJob:
    source: str
    files: tuple[Path, ...]
    load: Callable[[], ComposedData]
    partition: str = 'all'
    loader_version: str = '1'


def fingerprint(paths):
    hashes = []
    for path in paths:
        with path.open('rb') as stream:
            hashes.append(file_digest(stream, 'sha256').hexdigest())
    return hashes


class OfflineRunner:
    def __init__(self, store, variants=(), seed=0):
        self.store, self.seed = store, seed
        self.variants = (Variant('original'), *variants)
        if len({v.name for v in self.variants}) != len(self.variants):
            raise ValueError('Variant names must be unique')

    def run(self, jobs, errors=()):
        report = {'samples': [], 'errors': list(errors)}
        for job in jobs:
            try:
                sample = job.load()
                if not isinstance(sample, ComposedData) or type_name(type(sample)) not in self.store.types:
                    raise TypeError('Register the materialized ComposedData subclass with SampleStore')
                base = dict(source=job.source, inputs=fingerprint(job.files), partition=job.partition,
                            loader_version=job.loader_version, sample_type=type_name(type(sample)))
            except Exception as error:
                report['errors'].append(dict(source=job.source, error=str(error)))
                continue
            variants = self.variants if job.partition in ('all', 'train') else self.variants[:1]
            for variant in variants:
                try:
                    record = dict(base, variant=variant.settings(), run_seed=self.seed)
                    record['seed'] = int(digest(record)[:8], 16)
                    path = self.store.root/(digest(record)+'.pt')
                    if path.exists():
                        try:
                            self.store.load(path, record)
                        except Exception:
                            self.store.save(path, record, variant.apply(sample, record['seed']))
                    else:
                        self.store.save(path, record, variant.apply(sample, record['seed']))
                    report['samples'].append(dict(record, file=path.name))
                except Exception as error:
                    report['errors'].append(dict(source=job.source, variant=variant.name, error=str(error)))
            print(f'Processed {job.source}', flush=True)
        self.store.report(report)
        return report
