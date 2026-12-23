"""Publish the 3D magnitude and its case-compatible 2D maximum projection."""
import numpy as np
from .TwoDimensionExport import TwoDimensionExport


def write_volume(path, axes, values, inside, geometry, solution, steps):
    x, y, z = axes
    valid = inside & np.isfinite(values)
    if not valid.any() or (values[valid] < 0).any():
        raise ValueError('Expected finite, nonnegative current magnitude inside the conductor')
    values[~valid] = np.nan
    columns = valid.any(axis=0)
    # Increasing z gives the lowest sampled height on an exact tie.
    index = np.argmax(np.where(valid, values, -np.inf), axis=0)
    peak = np.take_along_axis(values, index[None], axis=0)[0]
    arrays = dict(x=x,y=y,j=peak,j_valid=columns,valid=columns,z_peak=z[index],
                  probe_to_peak_z=geometry.probe_z-z[index])
    metadata = dict(geometry.surface_metadata(),quantity='|J|',field_units='A/m^2',
                    solution=solution,grid_steps=steps)
    volume = path.with_name(path.stem+'_volume.npz')
    temp = volume.with_suffix('.npz.tmp')
    try:
        with temp.open('wb') as stream:
            np.savez_compressed(stream,**metadata,sampling_mode='voxel',axis_order='zyx',
                                x=x,y=y,z=z,j_volume=values,valid=valid,inside=inside)
        _, projection = TwoDimensionExport.serialize(path.parent,path.stem,arrays,
                            dict(metadata,sampling_mode='voxel_max_projection'))
        temp.replace(volume)
    finally:
        temp.unlink(missing_ok=True)
    return {'quantity':'|J|','field units':'A/m^2','solution':solution,'sampling_mode':'voxel_max_projection',
            'fld file':str(path),'npz file':str(projection),'volume npz file':str(volume),
            'volume shape':values.shape,'valid voxels':int(valid.sum()),'J max (A/m^2)':float(np.nanmax(peak))}
