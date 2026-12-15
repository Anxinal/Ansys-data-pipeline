"""Generate three matching rotated variants from AnalysisData or a dataset sample."""
from ..ChipData import AnalysisData
from .Augmentation import RotationAugmentation


class AugmentGenerator:
    def __init__(self,angles=(90,180,270)):
        self.augmentations = tuple(RotationAugmentation(angle) for angle in angles)

    def augment_with_function(self,original):
        if isinstance(original,dict):
            return [augmentation(original) for augmentation in self.augmentations]
        fields,metadata = original.read()
        m,j,z = original.get()
        m,j,z = (field.with_data(fields[key]) for field,key in ((m,'bz'),(j,'j'),(z,'z')))
        return [AnalysisData(augmentation.augment_bz(m),augmentation.augment_j(j),
                             augmentation.augment_z(z),metadata=augmentation.metadata(metadata))
                for augmentation in self.augmentations]
