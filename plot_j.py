"""Plot a saved current-density FLD file; run directly in VS Code."""
import os
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR'] = str(ROOT/'Result/PlotCache')
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LogNorm

DATA_PATH = ROOT/'Result/BoardSwitch_20261113_155610/cases/case_1_VCC399_GND258/L4321_M16_Maxwell3DDesign3_Setup1_J.fld'


def main():
    data = np.loadtxt(DATA_PATH, skiprows=2)
    if data.ndim != 2 or data.shape[1] != 4 or not np.isfinite(data[:, :3]).all():
        raise ValueError('Expected X, Y, Z, and current-density columns')
    if len(np.unique(data[:, 2])) != 1 or np.nanmin(data[:, 3]) < 0:
        raise ValueError('Expected nonnegative current magnitude on one horizontal plane')
    x, ix = np.unique(data[:, 0], return_inverse=True)
    y, iy = np.unique(data[:, 1], return_inverse=True)
    current = np.full((len(y), len(x)), np.nan)
    current[iy, ix] = data[:, 3]/1000  # A/m² -> kA/m².
    peak = float(np.nanmax(current))
    if peak <= .001:
        raise ValueError('No samples above the logarithmic display floor of 1 A/m²')
    row, column = np.unravel_index(np.nanargmax(current), current.shape)
    fig, axes = plt.subplots(1, 2, figsize=(11, 8), layout='constrained')
    panels = [('Linear colour scale', {'vmin':0, 'vmax':peak}),
              ('Log colour scale (values below 1 A/m² clipped)',
               {'norm':LogNorm(vmin=.001, vmax=peak, clip=True)})]
    for ax, (title, scale) in zip(axes, panels):
        image = ax.pcolormesh(x,y,np.ma.masked_invalid(current),shading='nearest',cmap='inferno',**scale)
        ax.set_aspect('equal')
        ax.set(title=title,xlabel='Global x (mm)',ylabel='Global y (mm)')
        ax.plot(x[column],y[row],'+',color='cyan',markersize=8,label='Maximum')
        ax.legend(loc='upper left',fontsize=8)
        fig.colorbar(image,ax=ax,label='|J| (kA/m²)',shrink=.8)
    fig.suptitle(f'L4L3_Separate87 | VCC 399 / GND 258\n'
                 f'Current-density magnitude at z = {data[0,2]:.6f} mm; peak = {peak:.2f} kA/m²')
    output = DATA_PATH.with_name('j_density_heatmap.png')
    fig.savefig(output,dpi=200)
    plt.close(fig)
    print(f'Grid: {current.shape}; peak: {peak:.6f} kA/m²; saved {output}')

if __name__ == '__main__':
    main()
