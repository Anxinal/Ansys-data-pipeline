"""Plot saved conductor heights in 2D and 3D; run directly in VS Code."""
import os
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR'] = str(ROOT/'Result/PlotCache')
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Patch

DATA_PATH = ROOT/'Result/BoardSwitch_20261113_155610/Z/L4321_M16/Maxwell3DDesign3/L4L3_Separate87/case_1_VCC399_GND258/z.npz'


def main():
    with np.load(DATA_PATH, allow_pickle=False) as data:
        x, y, valid = data['x'], data['y'], data['valid']
        height = np.where(valid, data['conductor_surface_z'], np.nan)
        probe = float(data['probe_z'])
        board, vcc, gnd = (str(data[k]) for k in ('board','VCC_pin','GND_pin'))
    low, high = float(np.nanmin(height)), float(np.nanmax(height))
    xx, yy = np.meshgrid(x, y)
    fig = plt.figure(figsize=(14, 8), layout='constrained')
    top = fig.add_subplot(121)
    surface = top.pcolormesh(x,y,np.ma.masked_invalid(height),shading='nearest',
                             cmap='viridis',vmin=low,vmax=high)
    top.set_aspect('equal')
    top.set_facecolor('#eeeeee')
    top.set(title='Surface height: top view',xlabel='Global x (mm)',ylabel='Global y (mm)')
    top.legend(handles=[Patch(facecolor='#eeeeee',label='No conductor below probe')],loc='upper left',fontsize=8)
    view = fig.add_subplot(122,projection='3d')
    view.scatter(xx[valid],yy[valid],height[valid],c=height[valid],cmap='viridis',
                 vmin=low,vmax=high,s=2,marker='.',depthshade=False,rasterized=True)
    px, py = np.meshgrid([x[0],x[-1]],[y[0],y[-1]])
    view.plot_surface(px,py,np.full_like(px,probe),color='deepskyblue',alpha=.12,shade=False)
    view.set(xlabel='Global x (mm)',ylabel='Global y (mm)',zlabel='Global surface z (mm)',
             title=f'Sampled heights: 3D view (vertical scale ×8)\nBlue plane: probe z = {probe:.6f} mm',
             zlim=(low-.025,probe+.045))
    view.set_box_aspect((np.ptp(x),np.ptp(y),8*(probe+.045-low+.025)))
    view.view_init(elev=28,azim=-60)
    fig.colorbar(surface,ax=[top,view],label='Conductor surface z (mm)',shrink=.75,pad=.04)
    fig.suptitle(f'{board} | VCC {vcc} / GND {gnd}\nSurface range: {low:.3f}–{high:.3f} mm; empty areas masked')
    output = DATA_PATH.with_name('height_diagram.png')
    fig.savefig(output,dpi=200)
    plt.close(fig)
    print(f'Saved {output}')
if __name__ == '__main__':
    main()
