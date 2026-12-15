"""Plot the masked probe-to-conductor-surface distance on the exported XY grid."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR'] = str(ROOT / 'Result' / 'PlotCache')
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Patch
import numpy as np

# Change this folder to inspect another completed case.
CASE_DIR = ROOT / 'Result/ZTest_20261113_142832/cases/case_1_VCC317_GND376'


def main():
    case = json.loads((CASE_DIR / 'result.json').read_text())
    metadata = json.loads(Path(case['z json file']).read_text())
    if metadata.get('schema_version', 1) < 2:
        raise ValueError('This is a scalar Z export; run refresh_z_surface.py first')
    with np.load(case['z npz file'], allow_pickle=False) as data:
        x, y = data['x'], data['y']
        z_grid = np.ma.array(data['probe_to_surface_z'], mask=~data['valid'])
    low, high = float(z_grid.min()), float(z_grid.max())
    fig, ax = plt.subplots(figsize=(6, 8), layout='constrained')
    heatmap = ax.pcolormesh(x, y, z_grid, shading='nearest', cmap='viridis',
                           vmin=0, vmax=max(high * 1.05, 0.001))
    ax.set_facecolor('#eeeeee')
    ax.set_aspect('equal')
    ax.set(xlabel='Global x (mm)', ylabel='Global y (mm)',
           title=f"{case['board']} | VCC {metadata['VCC_pin']} / GND {metadata['GND_pin']}\n"
                 f'Probe-to-surface distance: {low:.3f}–{high:.3f} mm')
    ax.legend(handles=[Patch(facecolor='#eeeeee', label='No conductor below probe')],
              loc='upper left', fontsize=8)
    fig.colorbar(heatmap, ax=ax, label='Probe z minus conductor surface z (mm)')
    output = CASE_DIR / 'z_distance_heatmap.png'
    fig.savefig(output, dpi=200)
    plt.close(fig)
    print(f'Grid: {z_grid.shape}; distance range: {low:.6f}–{high:.6f} mm')
    print(f'Saved: {output}')


if __name__ == '__main__':
    main()
