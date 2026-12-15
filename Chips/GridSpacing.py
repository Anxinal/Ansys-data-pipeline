"""Shared validation and defaults for physical grid spacing."""
from math import isfinite
from numbers import Real
from configs import DEFAULT_X_STEP, DEFAULT_Y_STEP

DEFAULT_XY_STEP = (DEFAULT_X_STEP,DEFAULT_Y_STEP)


def grid_steps(*values):
    if len(values) not in (2,3) or any(isinstance(v,bool) or not isinstance(v,Real)
            or not isfinite(v) or v <= 0 for v in values):
        raise ValueError('Grid steps must be two or three finite positive numbers')
    return tuple(float(v) for v in values)


def xy_steps(step):
    try:
        values = (step,step) if isinstance(step,Real) else tuple(step)
    except TypeError as error:
        raise ValueError('XY grid spacing needs a number or a pair of steps') from error
    if len(values) != 2:
        raise ValueError('XY grid spacing needs exactly two steps')
    return grid_steps(*values)
