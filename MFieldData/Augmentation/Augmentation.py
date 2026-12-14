"""Exact in-plane scalar rotations; positive angles are counterclockwise in physical XY."""
from numbers import Integral
import numpy as np
import torch
from .BaseAugmentation import Augmentation
from .RotationGeometry import rotate_axes


class RotationAugmentation(Augmentation):
    spatial_keys = ('j','z','bz','j_valid','z_valid','bz_valid','valid')

    def __init__(self,rotation_angle):
        if isinstance(rotation_angle,bool) or not isinstance(rotation_angle,Integral) or rotation_angle%90:
            raise ValueError('Rotation angle must be an integer multiple of 90 degrees')
        self.rotation_angle = int(rotation_angle)%360
        self.turns = self.rotation_angle//90

    def rotate(self,values):
        if isinstance(values,torch.Tensor):
            return torch.rot90(values,-self.turns,dims=(-2,-1)).clone(memory_format=torch.contiguous_format)
        return np.rot90(values,-self.turns,axes=(-2,-1)).copy()

    def rotate_axes(self,x,y):
        return rotate_axes(x,y,self.turns)

    transform_values = rotate
    transform_axes = rotate_axes

    def metadata(self,original):
        return {**original,'rotation_degrees':(int(original.get('rotation_degrees',0))+self.rotation_angle)%360}

    def __call__(self,sample):
        x,y = sample['x'],sample['y']
        shape = (len(y),len(x))
        result = self.metadata(sample)
        for key in self.spatial_keys:
            if key in sample:
                if tuple(sample[key].shape[-2:]) != shape:
                    raise ValueError(f'{key} does not match its XY axes')
                result[key] = self.rotate(sample[key])
        result['x'],result['y'] = self.rotate_axes(x,y)
        result['rotation_center'] = torch.stack(((x[0]+x[-1])/2,(y[0]+y[-1])/2))
        return result
