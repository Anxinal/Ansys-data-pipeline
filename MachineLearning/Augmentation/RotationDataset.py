"""A standard PyTorch dataset wrapper exposing original and quarter-turn samples."""
from torch.utils.data import Dataset
from .Augmentation import RotationAugmentation


class RotationDataset(Dataset):
    def __init__(self,dataset,angles=(0,90,180,270)):
        self.dataset = dataset
        self.rotations = tuple(RotationAugmentation(angle) for angle in angles)
        if not self.rotations or len({r.rotation_angle for r in self.rotations}) != len(self.rotations):
            raise ValueError('Choose a nonempty sequence of distinct rotations')

    def __len__(self):
        return len(self.dataset)*len(self.rotations)

    def __getitem__(self,index):
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        case,rotation = divmod(index,len(self.rotations))
        return self.rotations[rotation].augment_individual_data(self.dataset[case])
