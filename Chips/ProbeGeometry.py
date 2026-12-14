"""Physical z coordinates and surface-relative distances; no AEDT access."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ProbeGeometry:
    surface_z: float
    probe_height: float
    z_min: float
    z_max: float
    fraction: float
    units: str

    def __post_init__(self):
        values = (self.surface_z,self.probe_height,self.z_min,self.z_max,self.fraction)
        if not all(isinstance(v,(int,float)) and isfinite(v) for v in values):
            raise ValueError('Probe geometry requires finite numeric z coordinates')
        if self.probe_height < 0 or self.z_max < self.z_min or not 0 < self.fraction < 1:
            raise ValueError('Invalid probe height, conductor bounds, or J plane fraction')
        if self.probe_z < self.z_max - 1e-9:
            raise ValueError('The fixed probe plane is below the active conductor top')

    @property
    def probe_z(self):
        return self.surface_z + self.probe_height

    @property
    def current_z(self):
        return self.z_min + self.fraction*(self.z_max-self.z_min)

    def metadata(self):
        return {'board_surface_z':self.surface_z, 'probe_height':self.probe_height,
                'probe_z':self.probe_z, 'current_z':self.current_z,
                'current_reference':'j_sampling_plane',
                'conductor_z_min':self.z_min, 'conductor_z_max':self.z_max,
                'current_depth':self.surface_z-self.current_z,
                'conductor_top_depth':self.surface_z-self.z_max,
                'probe_to_current_z':self.probe_z-self.current_z,
                'probe_to_conductor_top_z':self.probe_z-self.z_max, 'units':self.units}

    def surface_metadata(self):
        return {key:value for key,value in self.metadata().items() if key not in
                ('current_z','current_reference','current_depth','probe_to_current_z')}
