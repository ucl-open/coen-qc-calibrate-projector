# coen-qc-calibrate-projector

Calibrates a Coen Lab dome projector, in two workflows. The gamma (`src\main.bonsai`) shows a ramp of grey levels full screen and reads each one's brightness with the Photodiode on the behavior board's ADC0. app-rig-control fits the ramp into the lookup table that BonVision's `GammaCorrection` reads, where the rig's experiment workflows find it. The mesh mapping (`src\mesh.bonsai`, [below](#mesh-mapping)) has a person put a crosshair on marks in the dome, one at a time, and writes where each one landed.

Run it from app-rig-control's Calibrations page. It is a lib-coen-rigs project under `ExperimentControl`, which the page launches, watches and stops.

**Not yet run on a dome.** It builds, and app-rig-control's fit is tested on synthetic ramps; the first hardware run needs someone at the dome.

## Bonsai Measures, app-rig-control Computes

These workflows drive the display and the board and write the raw ramp or points, nothing more. They have no C# of their own. The lookup or the mesh, its record and the backups are written by app-rig-control's Python (`calibrations.py`, `fit_run` with `write_gamma` or `write_mesh`), with tests, once the run has completed. The lab's rule (Pip, 7 Nov 2026) is that fits and derived files are tested Python, never C# in a workflow.

## What It Takes

- **The Photodiode on the behavior board's ADC0**, facing the screen. The workflow reads `AnalogInput0` (1 kHz, ADC counts). It is the same sensor that watches the sync square on DIPort0 in a session (one device, `DIPort0: { device: Photodiode }` in rig.yml's wiring); DIPort0 says only light or dark, so the gamma reads it on ADC0, which nothing else on the domes uses.
- **The rig's own rig.yml** (`<ConfigRoot>\<RIG>\rig.yml`), read by lib-coen-rigs' `ReadLabRig`. The hardware is the lab's device pieces, as in a session, never a board opened by hand (Pip, 16 Nov 2026): `ReadyGate`, `BehaviorBoard` (`BehaviorBoard-Main`) and `ClockFromBoard` (`SetClock` false: it reads the board's time and sets no clock), each from its rig.yml entry. A calibration has no experiment folder: lib-coen-rigs' `NoExperimentFolder` declares `PathPrefix`, never published, so no piece logs. Ready waits for the board's time (`HarpClockRead`) and the workflow's own stage (ReadyGate's `WorkflowStages`), `CalibrationReady` (the first ADC0 reading).
- **`DisplayDevice`** stays at `First`, the display the lab's dome windows open on: app-rig-control does not pass it. A dome whose projector is not Windows' first display needs it added to calibrations.toml's `[projector.rig]` and to that dome's own launch; a display the machine lacks stops the workflow at Start, naming `RawProjectorDisplay`.
- **`Levels`** (default 80, the width of the lab's lookup tables). Each level shows for a fixed 0.5 s and is read from 0.2 s to 0.45 s after it appears; the period is not a property, so it cannot be set shorter than the read window.

## A Run

1. Put the photodiode on the screen and into the board's ADC0. Keep the room dark.
2. On the Calibrations page, press Projector Gamma's **Calibrate** and give your Lab PIN. The projector goes black: the window is lib's `RawProjectorDisplay`, full screen with no mesh mapping and no gamma correction, so the ramp drives the projector's raw levels.
3. **Ready** once the board's time is read and the photodiode's first reading arrives from ADC0 (a board sending no analog data never gets there). Press **Start Calibration**.
4. After 1 s of black, the levels from black to white, one every 0.5 s (80 levels take about 41 s). The `level` metric is the one shown; the `reading` metric is the last level read and its photodiode mean, `0.513 412.37` (both in one metric, since app-rig-control polls once a second and the level moves on every 0.5 s), which app-rig-control plots as the run goes.
5. **Finished** once every level is written; the `points` metric says how many. app-rig-control then fits the ramp and the page shows the result: the levels, the gamma that fits the ramp (brightness as level to that power), and the dark and white readings. Or why nothing was written.

## What It Writes

The workflow writes `calibration\Projector-GammaRamp.csv` beside rig.yml with CoenRigs.Logging's `CsvWriter`, the lab's logger: columns `level` (0 to 1) and `reading` (the photodiode's mean, ADC counts), one row per level as it is read, replaced each run.

Once the run completes, app-rig-control writes, into the same `calibration\`, where rig.yml's `projector: { meshPath, gammaPath }` points (`gammaPath: calibration/Projector-Gamma.bmp`, `meshPath: calibration/Projector-Mesh.csv`):

- `Projector-Gamma.bmp`: one row, `Levels` pixels wide, 24-bit grey. Pixel *i* is the drive level that gives brightness (*i* + 0.5) / `Levels` of full white, above the dark screen: the input BonVision samples at that pixel's centre (app-rig-control's `lookup_inputs`). Each comes from the measured ramp, interpolated between the two levels around it, never falling, with black and white pinned to 0 and 1.
- `Projector-Gamma.json`: when, who (whoever launched it, by Lab PIN), the machine, and the ramp: each level, its reading and its drive.
- `runs\projector\<run>\`: the run's `Projector-GammaRamp.csv`, moved there as it was at the run's end (kept whether or not it could be fitted), and mirrored to the share's `calibration\runs\projector\` with it.
- `_backups\`: the lookup and record being replaced, as `<stem>_<YYYY-MM-DDTHH-MM-SS>_superseded<ext>` (UTC).

A ramp whose white is no brighter than its black is refused and no lookup is written: the photodiode is not facing the screen or not on ADC0. A run that is stopped is not fitted.

## Mesh Mapping

`src\mesh.bonsai` ports av-dome's hand workflow (`src\MeshMapping\MeshMapping_generate_crosshairs.bonsai`) to the lab's pieces. It records where each of a grid of physical marks in the dome lands on the projector's raw display; app-rig-control's Python turns the points into the 30 by 30 mesh. It has no C# of its own.

**Not yet run on a dome.** It builds, and its key handling, order and rows were run headless with scripted keys, its commands headless with the board and window left out (22 Dec 2026); the first run with a person at the dome is still to come. The first try, on GREEN-DOME-2 (22 Dec 2026), saved nothing: the Calibrations page was open on another machine, so the keys never reached the rig. On 23 Dec 2026 runs on GREEN-DOME-1 and GREEN-DOME-2 stopped after a few saves: the rows the page named were evenly spaced, so they matched no marks, and the people at the dome could not tell where to put the crosshair. The rows are now the marks' own elevations (`ElevationRows`, below), run headless the same day.

- **The hardware** is the gamma's: `ReadyGate`, `BehaviorBoard` and `ClockFromBoard` (`SetClock` false) from rig.yml, and `RawProjectorDisplay` on `DisplayDevice`, with no mesh and no gamma. Nothing reads the board; it is there because the lab's rules give every workflow one clock. **Ready** once the board's time is read and the window draws its first frame (`DisplayReady`).
- **The grid** is the dome's marks. `Azimuths` (default 7) marks in each row, evenly over `AzimuthSpan` (270 degrees, so -135 to 135). The rows are at the elevations `ElevationRows` lists, in degrees, bottom row first, separated by spaces: by default `-22.5 0 15 30 60 82.5`, where the domes' marks are. They are not evenly spaced. That makes 42 points, visited row by row from the bottom, each row from left to right. A dome marked differently needs its own `ElevationRows`: rising, each from -90 to 90, at least three rows and three `Azimuths` (app-rig-control fits no mesh to fewer), a point for decimals. Any other text (commas, rows out of order, a row twice), or an `AzimuthSpan` of 0 or less, stops the workflow at Start with a message saying why, before Ready.
- **Start Calibration** puts a red crosshair at the centre of the projector's image with point 1 as the target. There is one crosshair and no separate centring step: it starts at the centre and is moved onto every mark in turn, starting each mark where the last one was saved. The `target` metric names each target, such as `Point 10 of 42: Azimuth -45°, Elevation 0°`.
- **The keys**: the arrows move the crosshair, 0.005 a press in normalised device coordinates, 0.05 with Shift held, never past the screen's edge; Space saves the point and moves to the next, the crosshair staying where it was; Backspace goes back one point. The keys are read from the whole keyboard (Bonsai's global hook), whichever window has focus, and still reach that window too; app-rig-control's Calibrations page lets no button of its own hold the focus while the run goes, so a Space presses nothing there. The arrows keep av-dome's directions, which suited its projector: Right lowers `x` and Down raises `y`.
- **The commands**: the keys work only at the rig PC's own keyboard, so the same steps are ExperimentControl commands, which app-rig-control's Calibrations page sends from whichever machine it is open on. `Move` takes `dx dy`, two whole numbers with one space between (`-1 0`, `10 0`, `0 -3`): the crosshair moves `dx` times 0.005 in `x` and `dy` times 0.005 in `y`, never past the screen's edge, as that many arrow presses would. The page chooses the direction and Shift's ten, and may add several presses into one `Move`. Any other text (none, decimals, extra spaces, more than 5 digits) is ignored. `Save` is Space and `Back` is Backspace; their text is ignored. Keys and commands can be mixed. Both act only from Start Calibration to the last save: a command sent before is lost, and after Finished the workflow refuses it.
- **Finished** once the last point is saved; the `points` metric says how many points were saved.

It writes `calibration\Projector-MeshPoints.csv` beside rig.yml with CoenRigs.Logging's `CsvWriter`, replaced each run: columns `point` (1 to 42), `x` and `y` (the crosshair, -1 to 1, as av-dome wrote them), `azimuth` and `elevation` (the mark's true azimuth and elevation, degrees: `elevation` is its row's entry in `ElevationRows`). One row is written per Space or `Save`, so a point saved again after Backspace or `Back` has two rows; the last one counts.

Once the run completes, app-rig-control's `write_mesh` interpolates the points to the 30 by 30 `calibration\Projector-Mesh.csv` that rig.yml's `projector.meshPath` names, as av-dome's MeshMapping script did (modified Akima along each elevation, then up each column, y turned over, clipped to the screen), with its record `Projector-Mesh.json`, the mesh it replaces kept in `_backups\`. A run that is not a full grid writes nothing.

## Setup

`scripts\deploy.ps1` (or `.bonsai\Setup.ps1`) installs Bonsai and the packages: it syncs the `.venv` from `uv.lock` (uv must be on PATH), then runs the lab's one Bonsai setup from the coen-rigs it pins, which also removes package folders `Bonsai.config` no longer names. The lab's packages come from lib-coen-rigs; never bump them here by hand.

Check a change without launching Bonsai: `uv run pytest` (`tests\test_workflow.py`, the lab's `workflow_lint` rules, on both workflows) and `scripts\check-workflow.ps1` (lib-coen-rigs' check-workflow, from the coen-rigs this repo pins, on every workflow in `src`; run `.bonsai\Setup.ps1` first).
