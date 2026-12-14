"""Cooperative field-acquisition behavior shared by plane and volume exporters."""
from abc import abstractmethod
from math import isfinite
from Chips.GridSpacing import grid_steps, xy_steps
from configs import DEFAULT_OUTPUT_DIR, DEFAULT_SETUP, DEFAULT_X_STEP, DEFAULT_Y_STEP, DEFAULT_Z_STEP
from .ExportFiles import field_path, export_field


class FieldExportMixin:
    def __init__(self, session, board, setup=DEFAULT_SETUP, output_dir=DEFAULT_OUTPUT_DIR,
                 *, x_step=DEFAULT_X_STEP, y_step=DEFAULT_Y_STEP, z_step=DEFAULT_Z_STEP,
                 step=None, geometry=None, label='Export'):
        super().__init__(session,board,output_dir,geometry=geometry,label=label)
        self.setup = setup
        self.units = session.units
        xy = xy_steps(step) if step is not None else grid_steps(x_step,y_step)
        self.steps = grid_steps(*(xy+(z_step,) if self.dimensions == 3 else xy))
        self.step = xy[0] if xy[0] == xy[1] else xy
        self.bounds = tuple(board.bounding_box)
        if len(self.bounds) != 6 or not all(isfinite(v) for v in self.bounds):
            raise ValueError('Export needs six finite object bounds')
        if any(self.bounds[i+3] < self.bounds[i] for i in range(3)):
            raise ValueError('Export object bounds must be ordered')

    @property
    def solution(self):
        return self.session.solution_name(self.setup)

    @abstractmethod
    def sampling_grid(self): ...
    @abstractmethod
    def prepare(self): ...
    @abstractmethod
    def write_result(self, path, grid, solution): ...

    def acquire_field(self, path, grid, solution):
        export_field(self.session,path,self.expression,grid,solution)

    def produce(self):
        path = field_path(self.session,self.output_dir,self.setup,self.quantity)
        try:
            grid, solution = self.sampling_grid(),self.solution
            self.prepare()
            self.acquire_field(path,grid,solution)
            return {**self.write_result(path,grid,solution),'grid steps':grid[2]}
        except Exception:
            path.with_suffix('.npz').unlink(missing_ok=True)
            raise
