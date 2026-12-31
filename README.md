# CRAM Generator

A tool for **From the Depths** that builds CRAM cannon “tetris” layouts and exports them as ready-to-load `.blueprint` files.

The goal of the search is to get as many **compactor points** as possible (the number of compactor–packer connections) while meeting all the conditions you set.

## Features

- Square, circular or fully custom volumes, built layer by layer or imported from the game.
- Any number of independent sections (one network per cannon).
- Symmetry: mirroring and 90° / 180° rotation.
- Hard separation: sections share no compactors.
- Equal physical compactor count in every section.
- Chamber boosters: set the gauge of each section from 1000 to 2000 mm.
- Section outlets on any face of the volume.
- Export to `.blueprint`.
- Dark and light themes.

## Download and run

1. Download the zip from **Releases**.
2. Extract the whole folder.
3. Run `CRAM Generator.exe`.

No Python or compiler is needed. If Windows SmartScreen warns about an unknown publisher, click **More info → Run anyway**.

## Quick start

1. Enter **X**, **Y** and **Z**.
2. Choose the shape, symmetry and number of sections.
3. Click **Find** and wait for the search to finish.
4. Check the layers in the preview.
5. Click **Export .blueprint** and save the file to your game’s `Constructables` folder.
6. Load it in the game. The cannons themselves are not included: attach them at the section outlets.

## Main window

### Size and shape

| Control | What it does |
|---|---|
| **X**, **Y** | Width and depth of the volume in blocks. Must be at least 2. |
| **Z (layers)** | Height in blocks. Must be at least 2. |
| **Shape** | `Square` fills the whole box, `Circle` fills a cylinder, `Custom` uses your own shape. |
| **Shape editor…** | Opens the block-by-block editor. |
| **Import .blueprint…** | Uses a construction saved in the game as the volume. |
| **Symmetry** | `None`, `Mirror X`, `Mirror Y`, `Mirror X + Y`, `Rotate 180°`, `Rotate 90°`. |

### Sections and search

| Control | What it does |
|---|---|
| **Sections** | Number of independent connector networks (cannons). |
| **Max difference between sections** | Allowed difference in compactor points. `0` means exactly equal. |
| **Iterations** | Length of the search. More iterations take longer and usually give better results. |
| **Gauge per section, mm** | One value for all sections (`1600`), or one per section (`2000,1500`). From 1000 to 2000 in steps of 50. |

### Options

| Option | What it does |
|---|---|
| **Hard separation between sections** | No compactor is shared between sections, and packers cannot be claimed by another section’s connectors. Needs 2 or more sections. |
| **Equal compactor count per section** | Every section gets the same number of compactor blocks. Needs hard separation. Surplus compactors are removed. |
| **Connector in the center of the top layer** | Forces a connector in the center of the top layer. Only for 1 section. For even sizes all central cells are used. |
| **Use outlet pattern** | Makes every face marked in the outlet editor a mandatory outlet. |
| **Edit outlets…** | Opens the outlet editor. |

### Buttons

| Button | What it does |
|---|---|
| **Find** | Starts the search. |
| **Stop** | Stops the search and keeps the best layout found so far. |
| **Export .blueprint** | Saves the result. Available once a layout is found. |
| **☀ Light theme** | Switches between the dark and light themes. |

The progress bar and status line show the current iteration and the best score.

## Reading the preview

- **Gray** blocks are packers. Arrows point to their compactor faces.
- **Compactor** blocks show their number of points.
- **Colored** blocks are connectors, one color per section. With several sections, arrows show open faces.
- **Orange** blocks are chamber boosters.
- A **magenta inner outline** marks a mandatory outlet cell.

## Section outlets

Without an outlet pattern, every section exits **upward through the top layer**.

To place outlets yourself:

1. Click **Edit outlets…**
2. Choose a **Projection**: `Top`, `Bottom`, `Front (nose)`, `Back`, `Left` or `Right`.
3. In **Paint**, choose a section, or `Erase`.
4. Click cells.
5. Click **Apply Pattern** (or press `Ctrl+Enter`).

Every section needs at least one outlet, and every marked face becomes mandatory. Projections show only the outermost cell visible from that side.

**Apply selected symmetry automatically** mirrors or rotates your marks. **Clear all** removes them and **Cancel** closes the editor without saving.

## Shape editor

Set **X**, **Y**, **Z** first, then click **Shape editor…**

| Control | What it does |
|---|---|
| **Place block** / **Remove** | Paint or erase. The right mouse button always erases. |
| **Brush size** | From 1 to 4 blocks. |
| **Apply selected symmetry automatically** | Mirrors or rotates what you paint. Locked on when a symmetry is selected. |
| **Projection** | Edit slices from the top (X–Y), front (X–Z) or side (Y–Z). |
| **◀ ▶** and slider | Move between slices. |
| **Layer strip** | Click a layer thumbnail to open it in the top view. |
| **Fill slice** / **Clear slice** / **Invert slice** | Act on the current slice. |
| **Extrude to all** | Copies the current slice through the whole volume. |
| **Fill all** / **Clear all** | Act on the whole volume. |
| **Undo** / **Redo** | `Ctrl+Z` / `Ctrl+Y`. |
| **Start from preset** → **Load preset** | Box, Cylinder, Cone, Pyramid, Sphere, Diamond, Cross or Tube. |
| **Use this shape** | Applies the shape (`Ctrl+Enter`). |
| **Cancel** | Closes without saving (`Esc`). |

## Importing a shape from the game

Build the shape in the game, save it, then click **Import .blueprint…**

> **Use aluminium (alloy) blocks.** 1 m blocks and 2 m, 3 m, 4 m beams are supported. Beams of other materials are imported as a single cell.

| Setting | What it does |
|---|---|
| **Up axis** | Which axis of the blueprint points up. |
| **Rotate around up axis** | 0°, 90°, 180° or 270°. |
| **Mirror horizontally** | Flips the shape. |
| **Volume extraction** | `All blocks`, `Outer shell only` or `Solid (fill interior)`. |
| **Size** | `Use blueprint size`, `Fit to current box` or `Center in current box`. |
| **Downscale rule** | How to merge cells when shrinking: `Any block`, `Half filled` or `Fully filled`. |
| **Symmetry repair** | `Union (grow)`, `Intersection (shrink)` or `Keep as is`. |
| **Block types** | Click a type to include or exclude it. **All types** and **None** switch all at once. |
| **Choose another file…** | Loads a different blueprint. |
| **Use as shape** | Sets the result as the `Custom` shape. You can still edit it in the shape editor. |

The volume is limited to 200,000 cells.

## Rules and tips

- `Rotate 90°` requires X = Y.
- With symmetry, the number of sections must be 1 or even.
- Sections that are symmetric copies of each other need the same gauge.
- A custom shape must match the selected symmetry.
- Without an outlet pattern, every section needs room in the top layer.
- Each +50 mm of gauge is one chamber booster, up to 20 per section.

## If no layout is found

The search is random (simulated annealing), so results differ between runs and are not guaranteed to be optimal.

Try more iterations, a second run, a larger volume, a larger allowed difference, or fewer conditions. Many sections combined with hard separation, boosters or 90° rotation are the hardest cases.

Always test an exported layout in the game: a game update may change how blocks connect.

## Building from source

Requirements:

- Windows 10/11
- Python 3.10 or newer with Tkinter
- MSYS2 UCRT64 with GCC

Install GCC in the **MSYS2 UCRT64** terminal:

```bash
pacman -Syu
pacman -S --needed mingw-w64-ucrt-x86_64-gcc
```

**Run from source:** double-click `run_windows.bat`. The C++ core is compiled on the first launch and again when `cram_core.cpp` changes.

**Build the `.exe`:** run `build.bat`. The result is in `dist\CRAM Generator`; distribute the whole folder.

| File | Purpose |
|---|---|
| `cram_generator.py` | Interface and `.blueprint` export |
| `cram_blueprint.py` | Shape import from `.blueprint` |
| `cram_core.cpp` | Search engine |
| `run_windows.bat` | Run from source |
| `build.bat` | Build a standalone version |
