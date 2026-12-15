
from pathlib import Path
from matplotlib import pyplot as plt
from matplotlib import cm
import numpy as np
DATA_PATH = Path("Result/ZTest_20261113_142832/cases/case_1_VCC317_GND376/L4321_M16_Maxwell3DDesign3_Setup1_Bz.fld")
# 1. Read the four columns, skipping the two header lines.
result = np.loadtxt(DATA_PATH, skiprows=2)
print(result.shape)  # (57618, 4)

# 2. Find the unique coordinates and each sample's grid indices.
x, x_index = np.unique(result[:, 0], return_inverse=True)
y, y_index = np.unique(result[:, 1], return_inverse=True)
z = result[:, 2]
bz = result[:, 3] * 1e6  # Tesla -> microtesla

# 3. Place each value at its corresponding [y, x] position.
grid = np.full((len(y), len(x)), np.nan)
grid[y_index, x_index] = bz
print(grid.shape)  # (297, 194): rows in y, columns in x

# 4. Use equal positive/negative colour limits around zero.
limit = np.nanmax(np.abs(grid))

# 5. Draw the heatmap using the physical coordinates.
fig, ax = plt.subplots(figsize=(6, 8), layout="constrained")
heatmap = ax.pcolormesh(
    x, y, grid,
    shading="nearest",
    cmap="RdBu_r",
    vmin=-limit,
    vmax=limit,
)
ax.set_aspect("equal")
ax.set(
    xlabel="Global x (mm)",
    ylabel="Global y (mm)",
    title=f"Bz at z = {z[0]:.6f} mm",
)
fig.colorbar(heatmap, ax=ax, label="Bz (µT)")

# Save before opening the plotting window.
fig.savefig(DATA_PATH.with_name("my_bz_heatmap.png"), dpi=200)
plt.show()