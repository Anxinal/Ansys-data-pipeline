"""Common XYZ-volume grid definition; concrete exporters serialize their results."""
from .BaseExport import Export
from .FieldExport import FieldExportMixin


class ThreeDimensionExport(FieldExportMixin, Export):
    dimensions = 3

    def sampling_grid(self):
        if any(self.bounds[i+3] <= self.bounds[i] for i in range(3)):
            raise ValueError('3D export needs nonzero extent on all three axes')
        return self.bounds[:3],self.bounds[3:],self.steps
