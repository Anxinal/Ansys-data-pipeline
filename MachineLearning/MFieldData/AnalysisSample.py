"""Convert between aligned analysis fields and one named augmentation sample."""
from .ComposedData import FieldSample


FIELD_NAMES = ('bz', 'j', 'z')
MASK_NAMES = tuple(f'{name}_valid' for name in FIELD_NAMES)
SAMPLE_KEYS = {*FIELD_NAMES, *MASK_NAMES, 'x', 'y', 'valid', 'field_metadata'}


def compose_analysis_sample(fields, metadata):
    sample = FieldSample(metadata)
    sample.update({axis: fields['bz'][axis] for axis in ('x', 'y')})
    for name in FIELD_NAMES:
        sample[name] = fields[name]['values']
        sample[f'{name}_valid'] = fields[name]['valid']
    sample['valid'] = sample['bz_valid'] & sample['j_valid'] & sample['z_valid']
    sample['field_metadata'] = {name: fields[name]['metadata'] for name in FIELD_NAMES}
    return sample


def split_analysis_sample(sample):
    fields = {}
    for name in FIELD_NAMES:
        fields[name] = {
            'x': sample['x'], 'y': sample['y'], 'values': sample[name],
            'valid': sample[f'{name}_valid'], 'metadata': sample['field_metadata'][name],
        }
    return fields, {key: value for key, value in sample.items() if key not in SAMPLE_KEYS}
