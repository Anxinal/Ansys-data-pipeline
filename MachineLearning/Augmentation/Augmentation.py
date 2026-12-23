"""Exact in-plane scalar rotations; positive angles are counterclockwise in physical XY."""
from numbers import Integral
import numpy as np
import torch
from .BaseAugmentation import Augmentation
from .RotationGeometry import rotate_axes
from .AugmentationConfig import DAMPENING_CONSTANT


class RotationAugmentation(Augmentation):
    spatial_keys = ('j','z','bz','j_valid','z_valid','bz_valid','valid')

    def __init__(self,rotation_angle):
        if isinstance(rotation_angle,bool) or not isinstance(rotation_angle,Integral) or rotation_angle%90:
            raise ValueError('Rotation angle must be an integer multiple of 90 degrees')
        self.rotation_angle = int(rotation_angle) % 360
        self.turns = self.rotation_angle//90

    def rotate(self,values):
        if isinstance(values,torch.Tensor):
            return torch.rot90(values,-self.turns,dims=(-2,-1)).clone(memory_format=torch.contiguous_format)
        return np.rot90(values,-self.turns,axes=(-2,-1)).copy()

    def rotate_axes(self,x,y):
        return rotate_axes(x,y,self.turns)

    def metadata(self,original):
        return {**original,'rotation_degrees':(int(original.get('rotation_degrees',0))+self.rotation_angle)%360}

    def transform(self, sample):
        x, y = sample['x'], sample['y']
        axes = self.rotate_axes(x, y)
        shape = (len(y), len(x))
        if 'values' in sample and 'metadata' in sample:
            keys = ('values', 'valid')
            result = {**sample, 'metadata': self.metadata(sample['metadata'])}
        else:
            keys = self.spatial_keys
            if 'j_volume' in sample:
                keys += ('j_volume', 'inside', 'j_volume_valid')
                if 'z' in sample and sample['z'].ndim == 1:
                    keys = tuple(key for key in keys if key != 'z')
            result = self.metadata(sample)
            center = ((x[0]+x[-1])/2, (y[0]+y[-1])/2)
            result['rotation_center'] = torch.stack(center) if isinstance(x, torch.Tensor) else np.asarray(center)
            if 'field_metadata' in sample:
                result['field_metadata'] = {key: self.metadata(meta)
                                            for key, meta in sample['field_metadata'].items()}
        for key in keys:
            if key in sample:
                if tuple(sample[key].shape[-2:]) != shape:
                    raise ValueError(f'{key} does not match its XY axes')
                result[key] = self.rotate(sample[key])
        result['x'], result['y'] = axes
        return result

class GaussianNoiseAugmentation(Augmentation):
    """Add Gaussian jitter to the shared XY coordinates."""
    def __init__(self,mean=0 , std=1):
        self.mean = mean
        self.std = std

    def transform(self, sample):
        result = {**sample}
        for key in ('x', 'y'):
            if key in sample:
                axis = sample[key]
                if isinstance(axis, torch.Tensor):
                    noise = torch.randn_like(axis)*self.std + self.mean
                else:
                    noise = np.random.normal(self.mean, self.std, axis.shape)
                result[key] = axis + DAMPENING_CONSTANT * noise
        return result

class 