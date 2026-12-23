# Ansys-data-pipeline

Automates Bz (z-component of the magnetic flux density) data generation for a chip model in
Ansys Electronics Desktop (Maxwell 3D) through PyAEDT: open a project, find the chip's parts,
solve one design or a list of board sections in place, and export the Bz image above the board.

Requires a local AEDT install (2025.1) on Windows or Linux. Install the Python side with
`pip install -r requirements.txt`.

## Architecture

Two layers with a one-way dependency: the AEDT layer reads and writes the design; the chip
layer is plain data and logic and never talks to AEDT.

```
main.py                    runs what configs.py's "Run" section says; wires everything together
AnsysSession/              AEDT layer (the only code that imports PyAEDT)
  Session.py               open/close AEDT, active design, snapshot, save
  DesignReader.py          reads the design in bulk into a DesignSnapshot
  ModelEditor.py           every change to AEDT (move, copy, delete, properties, save, ...)
  Report.py                full project report (Session.get_session_info())
  Action/                  steps run in a design (AnsysAction / AnsysProcedure)
    AnalysisActions/
      Analysis.py          BzAnalysis: solve a setup
      Exports/             common Export action and dimensional exporters
        Export.py          public superclass imports; BaseExport.py owns the lifecycle
        Dimensions.py      public imports for dimensional superclasses
        TwoDimensionExport.py  shared 2D masks, NPZ writing and optional JSON
        TwoDimensionFieldExport.py  Ansys field planes and extrema summaries
        FieldExport.py     field-acquisition behavior shared by 2D and 3D
        ThreeDimensionExport.py  XYZ volume grids
        BzExport.py, JExport.py  plane / surface-following field sampling
        ZExport.py         conductor-surface geometry labels
      BzProcedure.py       BzAnalysis then BzExport
      CheckValidity.py     AEDT's Validation Check
    PurgeHistory.py        flatten modeling history of explicitly named objects
    SetTerminalPositions.py  place VCC/GND by their pin-count variables (PinCount, PinCountGND)
    MoveComponent.py, MoveCurrentConnectors.py
    SelectAndAnalyseWorkflow/  RootAnalysis: solve listed sections in place, one active board at a time
Chips/                     chip layer (pure Python, no AEDT)
  DesignSnapshot.py        one design, read at one moment
  Components/              Component (+ Solid/Sheet/Line), Material, Boundary
  Chip.py, Terminal.py     finds GND/VCC, the two spheres and the boards
  ChipSection.py           a chip with one board: the section analysed
  Generators/              FeasibleChipSectionGenerator (base), FileSectionGenerator (CSV),
                           SectionCandidate (a ChipSection + its VCC/GND positions)
  Positions/               Position (grid cell), position pairs, PositionSampler
configs.py                 all defaults (setup, grid step, scan height, names, ...)
tests/                     chip-layer tests on plain data
```

Rules of thumb:
- **Read** through `session.snapshot` (read once, kept until `session.refresh()`).
- **Change** the design only through `session`'s methods or an action (actions take the `session`),
  then call `session.refresh()` before reading again.
- **Actions** return `SUCCESS` (0) or `FAILURE` (1) with `action.error`; an `AnsysProcedure`
  runs its actions in order and stops at the first failure (`procedure.failed`).

Run the tests (no AEDT needed): `python -m unittest discover tests`

Field exporters are imported from `AnsysSession.Action.AnalysisActions.Exports`.
The common `Export` action owns result/error handling. `TwoDimensionExport` owns
2D array/mask validation and staged NPZ serialization, with optional JSON metadata.
`BzExport` and surface-following `JExport` inherit `TwoDimensionFieldExport`,
which inherits `TwoDimensionExport` and adds native field acquisition and scalar-image
summaries. `ZExport` inherits `TwoDimensionExport` directly, reuses the same writer,
and retains its geometry-based sampling on the associated field exports' exact XY axes.
Field acquisition, spacing/bounds validation, and stale NPZ cleanup are shared by
`TwoDimensionFieldExport` and `ThreeDimensionExport` through `FieldExportMixin`.
Geometry exports do not request a named field expression or a solution from AEDT.

Set `DEFAULT_X_STEP = 0.030`, `DEFAULT_Y_STEP = 0.030`, and `DEFAULT_Z_STEP = 0.010`
in `configs.py`. A fixed-plane 2D export sends `(x_step, y_step, 0)` to AEDT;
surface-following J uses those X/Y steps to generate a batch of XYZ points. A 3D export sends
all three positive steps over the object's bounding volume. `main.py` forwards the
XY settings to both field procedures and validates all three axes before connecting.
Common masking and serialization belong to `TwoDimensionExport`; native field-file
loading and extrema metadata belong to `TwoDimensionFieldExport`. `JExport` declares
its nonnegative magnitude constraint; `BzExport` adds its absolute-peak summary through
`super().write_result()`. Z's JSON/NPZ paths, array keys, and field-file associations
are preserved. The legacy `save_z_record` function delegates to the common serializer.
Python callers can override `x_step`, `y_step`, and (for 3D) `z_step`; the older
`step=<number>` argument still explicitly sets equal X/Y spacing. Position helpers
accept either a scalar step or an `(x_step, y_step)` pair. The former
`DEFAULT_GRID_STEP` macro has been replaced by these axis settings.

## Snapshot cells and connector movement

`scripts/sync_sphere_moves.py --port <existing AEDT port>` reads only the configured project's
configured design (`DESIGN = None` uses its active design). `--apply` adds a fixed base correction
and copies each terminal's pin-driven Move to its matching sphere, verifies the geometry, and saves
that project. Histories and results are recorded under `Result/Movement/`.

`python scripts/export_snapshot_grid.py` exports the measured `L4L3_Separate87` bottom snapshot
using that recorded movement mapping. `SNAPSHOT_GRID_STEP` is the physical cell size; connector
centers use the actual design pitches. The existing design has 0.798 mm X pitch, 0.800 mm Y pitch,
and an existing GND base offset of one X column relative to VCC. The requested 0.798 mm square
cells therefore leave 0.002 mm between rows. `DEFAULT_X_STEP` and `DEFAULT_Y_STEP`
control field sampling independently of that connector pitch.

The grid stays fixed in model coordinates when the snapshot is cropped. Background, board and
final crop offsets are retained; pixel boundaries are projected and rounded in the original image
before translating them into a crop. The exporter does not resize the source or cells. Native cells
may differ by a pixel because of raster rounding; uniform cells use white padding only.
The ZIP in `Result/Grid/L4L3_Separate87_pin_aligned_0p798mm.zip` includes a native-scale overview,
both forms of the cells, and CSV/JSON records of physical centers, crop offsets and pin mappings.
Cells extending beyond the 20-by-20 pin array are flagged rather than assigned an invalid pin count.

## Tutorial: automatic Bz analysis

### Current-density magnitude

The virtual probe uses one chip-wide reference: `BOARD_SURFACE_Z = 1.93002286`
in model units (mm for this chip). `DEFAULT_SCAN_HEIGHT = 0.060` is the probe's
height above that surface. Every Bz case therefore samples at `z = 1.99002286 mm`,
independent of the selected conductor's height. The reference excludes pins and spheres.

`ResolveProbeGeometry`, an `AnsysAction`, reads only the selected conductor's z
bounds through `Session.z_bounds()` and `DesignReader`. Its legacy J-plane values
are retained for archived/Bz metadata; surface-following J uses a per-pixel height map.
The same immutable probe geometry feeds the field exporters
and the `ZExport` action. Existing CAD changes remain in `ModelEditor`.

After a successful Bz or J export, Z labels are written to
`DEFAULT_OUTPUT_DIR/Z/<project>/<design>/<board>/<case>/z.json` and `z.npz`.
They contain the fixed surface, probe height and absolute z, conductor bounds,
probe-to-conductor-top distance, model units, pin counts, and associated field paths.
Legacy/Bz records also contain scalar current-plane metadata; surface-following J/Z
records instead contain per-pixel sample heights and distances (schema version 3).
The NPZ uses numeric/string arrays and loads with `allow_pickle=False`.
Schema version 2 additionally exports `x`, `y`, `conductor_surface_z[ny,nx]`,
`probe_to_surface_z[ny,nx]`, and a boolean `valid[ny,nx]` mask. The distance is
`probe_z - conductor_surface_z` at each physical XY sample. Empty areas and holes
have `valid=False` and NaN in both surface arrays; they are never filled with zero.
`probe_to_surface_z` is the spatial Z label. The older scalar `probe_to_current_z`
appears only in legacy/Bz metadata and describes a legacy plane, not the local conductor surface.

`SampleConductorSurface`, an `AnsysAction`, reads only the selected board through
`Session.surface_triangles()` and `DesignReader`. AEDT exports that object's
triangulated surface, whose coordinates are checked against its CAD bounds.
`Chips.SurfaceRaster` finds the highest vertical triangle intersection below the
fixed probe at each exported field coordinate. Overlapping conductor surfaces use
the nearest upper surface. Pins, spheres and other boards are excluded. Curved
surfaces and hole boundaries inherit AEDT's tessellation approximation; raster
resolution follows the field export's `DEFAULT_X_STEP` and `DEFAULT_Y_STEP`, without resizing.
Associated Bz and J exports must have exactly matching XY axes.

For `L4L3_Separate87`, the saved VCC317/GND376 case has 23,655 valid and 33,963
masked samples on a 297-by-194 grid; surface distances range from approximately
0.060 to 0.460 mm. This archived case used a J plane at approximately 1.70502286 mm, with a
separate scalar probe-to-J-plane distance of 0.285 mm.
Run `plot_z.py` in VS Code to plot the saved surface map with empty areas in gray.
`refresh_z_surface.py` refreshes this example's Z map from the configured project
without solving or changing pins/model flags; saved excitation labels are retained.

Probe geometry is validated before temporary root isolation. Missing/non-finite
references, invalid probe heights, and a probe below the active conductor top
are rejected. JSON and NPZ outputs are staged through temporary files.
Earlier exports retain their original probe-plane definitions; they are not relabelled.

For a GUI run from VS Code, open `run_j_gui.py` and choose **Run Python File** with
the project's `.venv` interpreter, or select **J analysis (AEDT GUI)** and press F5.
The board and pin pool are editable at the top of that file. It uses the configured
project/design and default solver settings, reuses that project's session when
available, and leaves AEDT open. Results go to a new `Result/J_GUI_<timestamp>/J/`
folder on each run. A genuinely headless existing session must be closed before
the runner can open a graphical session for the same project.

Set `FIELD_QUANTITY = "J"` to export `|J|` instead of Bz. J uses the same setup,
solver settings and independent XY steps; `J_SURFACE_OFFSET = 0.005` places each
sample just inside the selected conductor's local upper surface. Bz's scan height above the
board is not used for J, since conduction current density must be sampled inside
the conductor. Maxwell provides the [Mag_J current-density quantity](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v251/en/Subsystems/Maxwell/Content/Maxwell/PlottingStandardFieldQuantities.htm).

For section runs, a pin pool such as `Sphere_positions = 317 376 399` generates
all three pairs through `AllCombinationSampler.sample_pair_batch` with its default
batch size: VCC/GND 317/376, 317/399, and 376/399. Critical terminals, spheres and
background remain active throughout root selection; original flags and pins are
restored after the cases. No design is copied.

J outputs go under `Result/J/` (or `DEFAULT_OUTPUT_DIR/J/`): raw `.fld` files and
compressed `.npz` files containing `x`, `y`, `j[ny,nx]`, variable-height `z_sample`,
coordinate `units`, `field_units="A/m^2"`, `quantity="|J|"`, and `solution`.
`valid`/`surface_valid` identify the conductor footprint, `sample_valid` identifies safe interior
points, and `j_valid` identifies finite field values. Empty pixels remain on the full XY grid.
Missing samples remain NaN; negative or entirely undefined magnitude exports fail validation.
`run_j_sections(session, settings)` and `JProcedure` expose the same workflow from Python.

### From main.py

`python main.py` takes no options: set everything in the "Run" section of `configs.py`, then run it.

```python
DEFAULT_INPUT_PATH = "path/to/chip.aedt"
RUN_MODE = "analyse"    # solve and export Bz above the board (CORES = 8, SOLVE = False to reuse the solution)
RUN_MODE = "sections"   # solve each section in place: SECTIONS_FILE = "to_test.txt", DESIGN = "Maxwell3DDesign3"
```

The settings are checked before AEDT starts. `SHOW_DESKTOP` opens the AEDT GUI. `SECTIONS_FILE` accepts the CSV format below or one instruction per line:

```text
board = L4L3_Separate87 Sphere_positions = 399 258
```

The first pin is VCC, the second GND. Board names must match the project exactly.
All instructions are checked before anything changes. Every object is then taken out of the model
except the background, GND, VCC and the spheres, each case swaps in its board and sets the pin
variables, and the original model flags and pin values come back at the end, also after a failure.
The project is saved once, after that restore. Each case's exports and `result.json` go to
`RootSections/case_<n>_VCC<pin>_GND<pin>/` under `configs.DEFAULT_OUTPUT_DIR`.
With `SHOW_DESKTOP`, the desktop and project remain open for inspection after Python releases its session.

`PurgeHistory(session, names).act()` (from `AnsysSession.Action.PurgeHistory`), followed by
`session.refresh()`, freezes the named objects' current geometry and removes their editable
history, including expression-driven placement.

Design switching/duplication includes a scoped compatibility guard for PyAEDT 1.0.1:
its internal `AedtAPI` connection metadata is stored locally so activation of a newly
pasted design does not trigger a remote `GetPropNames` lookup. Actual AEDT property
writes retain their normal behavior, and the guard is removed after each operation.

Set `DEFAULT_GND`, `DEFAULT_VCC`, `DEFAULT_SPEHRE` and `BOARD` in `configs.py` when the automatic part detection
doesn't match your model. Results go to `Bz/` under `configs.DEFAULT_OUTPUT_DIR`:
`<project>_<design>_<setup>_Bz.fld` (raw AEDT export) and `.npz` (`x`, `y`, `bz[ny, nx]` in tesla).

### From Python, in an opened session

```python
from AnsysSession.Action.AnalysisActions.BzProcedure import BzProcedure
from AnsysSession.Session import Session
from Chips import ChipSection

session = Session("path/to/chip.aedt")              # opens AEDT without the GUI
try:
    snapshot = session.snapshot                      # the design as plain data
    chip = ChipSection(snapshot.components, board="ChipBoard", units=snapshot.units)  # one board
    chip.print()

    # Solve Setup1, export Bz 0.06 above the board on a 0.03 grid, then save once.
    result = BzProcedure(session, chip.board, setup="Setup1", cores=8).run()
    session.save()
    print(result["npz file"], result["peak |Bz| (T)"])
finally:
    session.release()                                # closes AEDT
```

To generate data for several chip sections, list them in a CSV file (one row per section;
`vcc_pin`/`gnd_pin` are pin counts such as `126` or cell labels such as `G7`) and run `RUN_MODE = "sections"`:

```
board,vcc_pin,gnd_pin
Board1,126,166
Board2,G7,I9
```

Load an exported image with `numpy.load(result["npz file"])`.

## Pakcages
The **ansysSession** package deals with abstracted interaction directly with the ansys aedt session

The **chips** package deals with the inner data processing of chips, including position selection and candidate generationt that does not require aedt to intervene

The **MField** Data deals with data augmentation after the data is already generated


### Surface-following J and shared Z exports

`JProcedure` solves once, then runs `SampleSurfaceFollowing`, `JExport`, and `ZExport`.
Both exporters inherit from `TwoDimensionExport`; J retains the common field-acquisition,
validation, statistics, and compressed-array serialization in `TwoDimensionFieldExport`.
The mesh and field reads go through `Session` and `DesignReader`; calculator-expression
creation and solving stay in `ModelEditor`.

The sampler exports only the named conductor's tessellated surface once. Each XY grid
position is intersected vertically with its triangles. The highest intersection supplies
`conductor_surface_z`; paired intersections identify the local occupied interval below it.
J is evaluated at `z_sample = conductor_surface_z - actual_offset`, where
`actual_offset = min(J_SURFACE_OFFSET, local_thickness/4)`. Open/ambiguous columns and
points on vertical boundary faces are excluded. This samples volume current density just
inside the upper conductor surface; it is not a maximum-through-thickness projection.
Tessellation accuracy still limits the reconstructed surface and sample positions.

`J_SURFACE_OFFSET = 0.005` is a configurable initial offset in model units, independent
of `DEFAULT_Z_STEP`. X/Y steps retain their configured spacing and global origin at the
named object's bounding-box minimum; no raster resizing or XY cropping is performed.
`J_PLANE_FRACTION` is retained for compatibility with legacy geometry records, but no
longer selects the surface-following J height. The fixed probe remains at
`BOARD_SURFACE_Z + DEFAULT_SCAN_HEIGHT`.

J NPZ and Z NPZ share `conductor_surface_z`, `z_sample`, `actual_offset`, and masks.
`probe_to_surface_z = probe_z - conductor_surface_z` is geometric distance;
`probe_to_sample_z = probe_z - z_sample` includes the small inward offset. Neither is
labelled as a peak-current height. Z reuses the shared sampler without a second mesh
export. Z-only/Bz workflows continue to use the existing highest-surface probing logic.
Surface-following records omit the obsolete scalar `current_z` and scalar `z` fields.

To run the configured root-design comparison for board 87, VCC399/GND258:

```powershell
.venv/Scripts/python.exe -B scripts/test_surface_offsets.py
.venv/Scripts/python.exe -B scripts/plot_surface_offsets.py Result/SurfaceFollowing87_<run>
```

The integration runner compares 0.005 and 0.0025 model-unit offsets using one solve and
one mesh export, writes J and Z for each offset in a unique run folder, and verifies the
restored pin expressions and model flags using fresh CAD reads. `comparison.json`
records sensitivity on common finite pixels. Similar results support offset stability;
they do not establish mesh convergence or measurement accuracy.


### Generate Bz, current-density magnitude and Z from to_test.txt

Open `run_all_fields.py` in VS Code and choose **Run Python File**, or select
**All fields (to_test.txt)** in Run and Debug. From the project folder:

```powershell
.venv/Scripts/python.exe -B run_all_fields.py
```

The runner reads `to_test.txt` beside the script, validates its instruction rows,
and saves an input snapshot in a unique `Result/AllFields_<run>/` folder. It uses
only `DEFAULT_INPUT_PATH` and `DESIGN` from `configs.py`. `SHOW_DESKTOP` controls
the GUI; setup, cores, probe reference/height, X/Y spacing, and J surface offset
also come from the config. Each pin combination is solved once, even if the
standalone config has `SOLVE=False`, to generate fields for its current terminals.
The existing `FileSectionGenerator`/`AllCombinationSampler` generates unordered
pairs per instruction row; separate rows for the same board retain separate pools.
The present input contains 11 instruction rows and expands to 151 cases.

`AllFieldsProcedure(AnsysProcedure)` runs one setup solve, Bz export, the shared
surface sampler, J export, then Z export. J uses the Bz export's actual XY axes,
checking the configured origin and spacing, so all three maps align exactly.
J remains the pointwise volume-current magnitude sampled just inside the upper
surface. Z saves both probe-to-surface and probe-to-sample distances and masks.

Output layout:

```text
Result/AllFields_<run>/
  input.txt
  result.json
  cases/original_state.json
  cases/case_<n>_VCC<a>_GND<b>/Bz/*.fld, *.npz
  cases/case_<n>_VCC<a>_GND<b>/J/*.fld, *.pts, *.npz
  cases/case_<n>_VCC<a>_GND<b>/result.json
  Z/<project>/<design>/<board>/<case>/z.json, z.npz
```

Root selection preserves critical terminals, spheres and background. The runner
restores and verifies original model flags and pin expressions, including after a
caught interruption, and saves the configured project after restoration. The
configured desktop stays open for reuse after Python disconnects. A failed case
stops the batch and records its error and recovery status in the run report.


### Load matching J/Z/Bz cases with PyTorch

`MFieldData.ChipDataset.ChipDataset` subclasses `torch.utils.data.Dataset`.
Pass an all-fields run folder, its `cases` folder, a single case folder, or the
whole `Result` folder. Discovery indexes complete successful per-case manifests;
failed and incomplete cases are excluded. A successful case with a missing export
raises an error. File associations, board/design/pins, coordinate units and exact
XY axes are checked when loading; equal filenames in separate runs are not paired.
Relocated runs prefer their local copies over stale saved absolute paths.

```python
from torch.utils.data import DataLoader
from MFieldData.ChipDataset import ChipDataset

dataset = ChipDataset("Result", fill_value=0.0)
sample = dataset[0]
j, z, bz = sample["j"], sample["z"], sample["bz"]  # each [1, H, W]
valid = sample["valid"]  # common finite J/Z/Bz pixels; boolean [1, H, W]
loader = DataLoader(dataset, batch_size=4, shuffle=True, collate_fn=list)
```

Arrays are loaded lazily through `AnalysisData`, `MFieldData`, `JFieldData` and
`ZData`; the field classes share `FieldData` NPZ validation. Files load with
`allow_pickle=False`. Maps default to float32 CPU tensors; `x` and `y` remain
float64 coordinate tensors. Bz retains its sign and all fields retain their
physical units. No resizing, normalization or spatial augmentation is applied.

Z defaults to `probe_to_surface_z`. For current surface-following exports, select
`z_key="probe_to_sample_z"` to load the distance to the actual J evaluation points.
Each sample includes `j_valid`, `z_valid`, `bz_valid`, their intersection `valid`,
case identity, pins, coordinate units, source manifest and `j_sampling_mode`.
The latter distinguishes archived fixed-plane J data from surface-following data;
select one run folder when a consistent generation configuration is required.

Without `fill_value`, invalid values remain NaN. `fill_value=0.0` supplies finite
training tensors while retaining masks; it never modifies the saved NPZ files.
An optional `transform` receives the entire sample dictionary for coordinated
transforms. Standard PyTorch `Subset`, `random_split` and `DataLoader` work directly.
For equal image sizes, default collation gives `[batch, 1, H, W]` tensors. Boards
with different image sizes can use `collate_fn=list` as above, preserving each grid.

### Reuse Z geometry across pin pairs

`RootAnalysis` owns a run-local `SurfaceCache` shared by its field procedures.
The named-board mesh and sampled geometry maps are reused for subsequent pin pairs
on that board, including when the workflow later returns to the same board.
Keys include board identity/bounds, units, exact XY axes, probe z, sampling mode and
inward offset. A changed grid, reference height or offset gets a separate sample;
meshes remain reusable where geometry is unchanged. Separate runs start fresh.
`SampleSurfaceFollowing` and `SampleConductorSurface` inherit common cached mesh
acquisition from `SurfaceMeshAction`. This covers combined, J-only and Bz-only runs.

J and Bz are still solved/exported for every pin pair. Z arrays are computed once
per board/configuration, then saved with each case's current pin metadata and
field associations, keeping dataset matching intact. Sampling cache tests verify
that three pin pairs on one board use three solves and three J/Bz exports but only
one mesh acquisition and one surface-following geometry calculation.


### Rotation augmentation

`RotationDataset` is a PyTorch `Dataset` wrapper that exposes the original plus
90°, 180° and 270° variants: four samples per original case, generated lazily.
It works with `ChipDataset`, `Subset` and standard `DataLoader`:

```python
from MFieldData.ChipDataset import ChipDataset
from MFieldData.Augmentation import RotationDataset
from torch.utils.data import DataLoader, random_split

base = ChipDataset("Result", fill_value=0.0)
train, validation = random_split(base, [0.8, 0.2])  # split original cases first
train = RotationDataset(train)
loader = DataLoader(train, batch_size=4, shuffle=True, collate_fn=list)
```

Splitting original cases before expansion keeps rotated copies of a case in the
same partition. A 90° or 270° turn swaps H and W, so `collate_fn=list` preserves
rectangular sizes. Same-shaped samples can use default collation. Custom distinct
angles are supported, for example `RotationDataset(base, angles=(0,180))`.

`RotationAugmentation(angle)` implements exact quarter-turn permutations using
PyTorch/NumPy, without interpolation, resizing or value scaling. Positive angles
are counterclockwise in physical XY about the sampled grid's centre. Because
rows increase with physical Y, this uses the opposite array-turn sign to an image
whose rows increase downwards. X/Y axes remain increasing; quarter-turns swap their
spacing and dimensions, including anisotropic or nonuniform spacing.

J magnitude, Z and Bz are rotated together with every validity mask. J magnitude
and Z are scalar quantities; Bz keeps its sign under these in-plane rotations.
NaNs, units, tensor dtypes, source identity and original VCC/GND labels are retained.
`rotation_degrees` records the cumulative angle, and tensor samples also include
`rotation_center`. Source NPZ files are never changed and no Ansys solve is needed.
The wrapper produces independent contiguous map tensors for each variant.

For one fixed rotation, use the existing dataset transform hook:

```python
from MFieldData.Augmentation import RotationAugmentation, AugmentGenerator
rotation = RotationAugmentation(90)
rotated = ChipDataset("Result", transform=rotation.augment_individual_data)
variants = AugmentGenerator().augment_with_function(base[0])  # three sample dicts
```

The existing field-object architecture is also implemented:
`AugmentGenerator().augment_with_function(analysis_data)` returns three complete
`AnalysisData` objects. Its shared base augmentation preserves `MFieldData`,
`JFieldData` and `ZData` types and the chosen Z key. `AnalysisData` supports both
case-based loading and `AnalysisData(bz_field, j_field, z_field)` construction;
`get()` returns those three field objects. Original NPZ fields are read once to
generate the three in-memory variants.
