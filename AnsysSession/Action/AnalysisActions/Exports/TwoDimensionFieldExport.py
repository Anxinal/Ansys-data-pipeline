"""Ansys field acquisition and scalar-plane metadata over the generic 2D exporter."""
from abc import abstractmethod
from math import isfinite
import numpy as np
from Chips.XYGrid import XYGrid
from .FieldExport import FieldExportMixin
from .TwoDimensionExport import TwoDimensionExport
from ..ScalarImage import load_scalar_image


class TwoDimensionFieldExport(FieldExportMixin, TwoDimensionExport):
    nonnegative = False

    def __init__(self, *args, xy_grid=None, **kwargs):
        if xy_grid is not None:
            kwargs['step'] = xy_grid.steps
        super().__init__(*args, **kwargs)
        self.xy_grid = xy_grid or XYGrid.from_bounds(self.bounds, self.steps)

    @abstractmethod
    def plane_z(self): ...

    def sampling_grid(self):
        x, y = self.xy_grid.x, self.xy_grid.y
        z = self.plane_z()
        if not isfinite(z):
            raise ValueError('Export plane height must be finite')
        return (x[0],y[0],z),(x[-1],y[-1],z),(*self.steps,0)

    image_plane = sampling_grid

    def read_image(self, path):
        x, y, values = load_scalar_image(path)
        self.xy_grid.validate_axes(x, y)
        return self.xy_grid.x, self.xy_grid.y, values

    def image_data(self, x, y, values, valid, grid):
        return ({'x':x,'y':y,self.value_key:values,'valid':valid}, {'z':grid[0][2]})

    def write_result(self, path, grid, solution):
        x,y,values = self.read_image(path)
        valid = np.isfinite(values)
        if not valid.any() or (self.nonnegative and np.any(values[valid] < 0)):
            constraint = 'nonnegative ' if self.nonnegative else ''
            raise ValueError(f'Expected {constraint}finite {self.field_quantity} samples')
        arrays,extra = self.image_data(x,y,values,valid,grid)
        metadata = {**extra,'units':self.units,'solution':solution,'grid_steps':grid[2],
                    'quantity':self.field_quantity,'field_units':self.field_units}
        _,npz = self.serialize(path.parent,path.stem,arrays,metadata)
        iy,ix = np.unravel_index(np.argmax(np.where(valid,np.abs(values),-np.inf)),values.shape)
        return {'quantity':self.field_quantity,'field units':self.field_units,'solution':solution,
                'image plane':f'z = {grid[0][2]} {self.units}, {len(x)} x {len(y)} pixels; XY steps {grid[2][:2]} {self.units}',
                f'{self.quantity} min ({self.field_units})':float(values[valid].min()),
                f'{self.quantity} max ({self.field_units})':float(values[valid].max()),
                'peak at (x, y)':(float(x[ix]),float(y[iy])),
                'missing pixels':int((~valid).sum()),'fld file':str(path),'npz file':str(npz)}
