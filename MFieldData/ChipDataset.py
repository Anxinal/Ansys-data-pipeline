"""Lazy, case-matched PyTorch tensors for generated J magnitude, Z and Bz maps."""
from math import isfinite
import numpy as np
import torch
from torch.utils.data import Dataset
from configs import DEFAULT_OUTPUT_DIR
from .CaseFiles import discover_cases
from .ChipData import AnalysisData


class ChipDataset(Dataset):
    def __init__(self,root=DEFAULT_OUTPUT_DIR,*,z_key='probe_to_surface_z',transform=None,
                 dtype=torch.float32,fill_value=None):
        if not torch.empty((),dtype=dtype).is_floating_point():
            raise ValueError('ChipDataset needs a floating-point tensor dtype')
        if fill_value is not None and not isfinite(fill_value):
            raise ValueError('fill_value must be finite or None to preserve NaN')
        self.cases = discover_cases(root)
        self.z_key,self.transform,self.dtype,self.fill_value = z_key,transform,dtype,fill_value

    def __len__(self):
        return len(self.cases)

    def __getitem__(self,index):
        case = self.cases[index]
        try:
            fields,sample = AnalysisData(case,self.z_key).read()
            for key,field in fields.items():
                values = np.where(field['valid'],field['values'],
                                  np.nan if self.fill_value is None else self.fill_value)
                sample[key] = torch.as_tensor(values,dtype=self.dtype).unsqueeze(0)
                sample[key+'_valid'] = torch.from_numpy(field['valid']).unsqueeze(0)
            sample['valid'] = sample['j_valid'] & sample['z_valid'] & sample['bz_valid']
            if not sample['valid'].any():
                raise ValueError('No common finite J/Z/Bz pixels')
            sample.update({axis:torch.from_numpy(fields['bz'][axis]) for axis in ('x','y')})
            return self.transform(sample) if self.transform is not None else sample
        except (ValueError,KeyError,OSError) as error:
            raise ValueError(f'Cannot load {case.manifest}: {error}') from error
