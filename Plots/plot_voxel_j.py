"""Plot all valid J voxels and the depth profile through the strongest sample."""
import argparse
from pathlib import Path
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.colors import Normalize


def plot(path, output, title):
    with np.load(path, allow_pickle=False) as data:
        x,y,z = (data[k] for k in ('x','y','z'))
        j,valid = data['j_volume']/1000, data['valid']
    k,r,c = np.nonzero(valid)
    values = j[k,r,c]
    peak = np.argmax(values)
    pk,pr,pc = k[peak],r[peak],c[peak]
    fig = plt.figure(figsize=(12,7))
    fig.suptitle(title,x=.07,ha='left',fontsize=20,fontweight='bold',y=.97)
    fig.text(.07,.88,f'{len(values):,} valid voxel centers   /   Peak {values[peak]:,.1f} kA/m²')
    cloud = fig.add_axes([.025,.19,.57,.62],projection='3d')
    points = cloud.scatter(x[c],y[r],z[k],c=values,cmap='YlOrRd',norm=Normalize(0,values[peak]),
                           s=2,linewidths=0,depthshade=False)
    cloud.set(xlabel='Global X (mm)',ylabel='Global Y (mm)',zlabel='Global Z (mm)')
    cloud.set_proj_type('ortho')
    cloud.set_box_aspect([max(np.ptp(axis)*factor,.01) for axis,factor in ((x,1),(y,1),(z,5))])
    cloud.view_init(elev=24,azim=-60)
    bar = fig.colorbar(points,cax=fig.add_axes([.10,.13,.37,.022]),orientation='horizontal')
    bar.set_label('Current-density magnitude (kA/m²) · linear scale')
    profile = fig.add_axes([.68,.25,.265,.51])
    profile.plot(j[:,pr,pc],z,'.-',color='#225774',markersize=5)
    profile.plot(values[peak],z[pk],'o',mfc='none',mec='#9a2532',markersize=10)
    profile.set(xlabel='|J| (kA/m²)',ylabel='Global Z (mm)',ylim=(z[0]-.005,z[-1]+.005),
                title='Depth profile at the peak XY')
    profile.grid(alpha=.2)
    fig.text(.64,.145,f'X {x[pc]:.4f} mm   ·   Y {y[pr]:.4f} mm   ·   Peak Z {z[pk]:.4f} mm')
    fig.text(.07,.035,'Point cloud uses 5× vertical exaggeration. Gaps in the profile mark unsampled or excluded heights.')
    fig.savefig(output,dpi=180,facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('volume',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--title',default='Voxel current-density magnitude')
    args = parser.parse_args()
    plot(args.volume,args.output or args.volume.with_suffix('.png'),args.title)
