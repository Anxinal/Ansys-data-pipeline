"""Export joint training samples from an existing simulation result directory."""
import argparse
from functools import partial
import json
from pathlib import Path

from ..Augmentation import RotationAugmentation
from ..MFieldData.ChipDataset import ChipDataset
from .OfflineRunner import CaseJob, OfflineRunner
from .SampleStore import SampleStore
from .Variant import Variant


def export_dataset(source, destination, *, partitions=None, variants=None, seed=0):
    """Optionally map board names to train, validation or test before augmentation."""
    errors = []
    def record_error(path, error):
        errors.append(dict(source=str(path), error=str(error)))

    dataset = ChipDataset(source, on_case_error=record_error)
    jobs = []
    for index, case in enumerate(dataset.cases):
        board = case.record.get('board')
        if not board:
            record_error(case.manifest, ValueError('Case has no board identity'))
            continue
        partition = 'all' if partitions is None else partitions.get(board)
        if partition not in ('all', 'train', 'validation', 'test'):
            raise ValueError(f'Missing or invalid partition for board {board}')
        jobs.append(CaseJob(str(case.manifest), (case.manifest, case.bz, case.z, case.j),
                            partial(dataset.__getitem__, index), partition))
    if not jobs and not errors:
        raise ValueError(f'No successful cases found in {source}')
    if variants is None:
        variants = [Variant(f'rotate_{angle}', RotationAugmentation, {'rotation_angle': angle})
                    for angle in (90, 180, 270)]
    return OfflineRunner(SampleStore(destination), variants, seed).run(jobs, errors)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--partitions', type=Path, help='JSON mapping board names to partitions')
    parser.add_argument('--seed', type=int, default=0)
    args = parser.parse_args()
    partitions = json.loads(args.partitions.read_text(encoding='utf-8')) if args.partitions else None
    report = export_dataset(args.source, args.destination, partitions=partitions, seed=args.seed)
    print(f"{len(report['samples'])} samples, {len(report['errors'])} errors")
    raise SystemExit(bool(report['errors']))
