"""Quarter-turn coordinates about the sampled XY grid's centre, with increasing axes."""
import numpy as np
import torch


def rotate_axes(x,y,turns):
    tensor = isinstance(x,torch.Tensor)
    if tensor != isinstance(y,torch.Tensor):
        raise ValueError('X and Y must use the same array backend')
    library = torch if tensor else np
    if any(a.ndim != 1 or not len(a) or not library.isfinite(a).all() or
           (a[1:] <= a[:-1]).any() for a in (x,y)):
        raise ValueError('Rotation requires finite increasing XY axes')
    flip = lambda a:a.flip((0,)) if tensor else a[::-1]
    clone = lambda a:a.clone() if tensor else a.copy()
    cx,cy = (x[0]+x[-1])/2,(y[0]+y[-1])/2
    axes = ((x,y),(cx+cy-flip(y),cy+x-cx),
            (2*cx-flip(x),2*cy-flip(y)),(cx+y-cy,cy+cx-flip(x)))[turns%4]
    return tuple(clone(a) for a in axes)
