"""Regular XY sampling axes in global model coordinates."""
from dataclasses import dataclass
import numpy as np
from .GridSpacing import xy_steps


@dataclass(frozen=True, eq=False)
class XYGrid:
    x: np.ndarray
    y: np.ndarray
    steps: tuple

    @classmethod
    def from_bounds(cls, bounds, steps):
        steps = xy_steps(steps)
        xmin, ymin, _, xmax, ymax, _ = bounds
        axes = []
        for low, high, spacing in zip((xmin, ymin), (xmax, ymax), steps):
            if not np.isfinite([low, high]).all() or high < low:
                raise ValueError('XY grid requires finite, ordered board bounds')
            intervals = int(np.floor((high - low) / spacing + 1e-9))
            axis = low + np.arange(intervals + 1) * spacing
            axis.setflags(write=False)
            axes.append(axis)
        return cls(*axes, steps)

    def validate_axes(self, x, y):
        for name, expected, actual, step in zip('XY', (self.x, self.y), (x, y), self.steps):
            # Allow rounding in the native field text, bounded to a fraction of one pixel.
            if np.shape(actual) != expected.shape or not np.allclose(
                    actual, expected, rtol=0, atol=min(1e-8, step / 4)):
                raise ValueError(f'Exported {name} axis differs from the requested XY grid')
