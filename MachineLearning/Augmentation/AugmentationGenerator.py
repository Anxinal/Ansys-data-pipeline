"""Generate rotated variants from a complete analysis sample."""
from ..MFieldData.ComposedData import ComposedData
from .Augmentation import RotationAugmentation


class AugmentGenerator:
    def __init__(self,angles=(90,180,270)):
        self.augmentations = tuple(RotationAugmentation(angle) for angle in angles)

    def augment_with_function(self,original):
        if isinstance(original, ComposedData):
            sample = original.to_composed()
            return [original.with_composed(augmentation.augment_individual_data(sample))
                    for augmentation in self.augmentations]
        return [augmentation.augment_individual_data(original) for augmentation in self.augmentations]
