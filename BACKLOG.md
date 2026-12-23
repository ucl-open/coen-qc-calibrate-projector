# Backlog

History is in `git log`.

## Open

- Rig check on one dome before relying on the lib window (`RawProjectorDisplay`; ProjectorWindowTests open a window, so CI skips them). Before updating, run Calibrate with the old window and keep `Projector-GammaRamp.csv` and `Projector-Gamma.bmp`. After: black at Start, each level fills the image, Finished; the ramps agree within photodiode noise and the LUTs within 1-2 values; Stop mid-ramp closes the window and exits; `DisplayDevice=Sixth` stops at Start naming `RawProjectorDisplay`.
- Run it on a dome: it builds, and app-rig-control's fit is tested on synthetic ramps; the first run needs someone at the dome.
- Run `src\mesh.bonsai` on GREEN-DOME-1 and compare app-rig-control's `Projector-Mesh.csv` with the hand-made one in use: check the arrow directions, that the crosshair sits on each mark it names, and that Stop mid-run closes the window. Drive it once from the Calibrations page on another machine (`Move`, `Save`, `Back`) and once from the rig's own keyboard.
- The first try on GREEN-DOME-2 (22 Dec 2026) saved no points: the page was open on the control PC, and the keys are read only on the rig PC. Fixed by the `Move`, `Save` and `Back` commands (run headless with the board and window left out, 22 Dec 2026); the page's buttons are app-rig-control's, and the run with a person at the dome is still to do.
- Runs on GREEN-DOME-1 and GREEN-DOME-2 (23 Dec 2026) stopped after a few saves: the named rows were evenly spaced and matched no marks. The rows are now the marks' elevations (`ElevationRows`, default `-22.5 0 15 30 60 82.5`), run headless the same day. Still to do: a full run at a dome, checking that each named target is a mark, and that app-rig-control's fit places each row at its CSV `elevation` (app-rig-control's own change).

## Decided

- The board and clock are lib's pieces, never a board opened by hand (Pip, 16 Nov 2026); no experiment folder (`NoExperimentFolder`); `PortName` is no launch property.
- The mesh keys stay (Bonsai's global hook, checked on GREEN-DOME-2 on 22 Dec 2026 with injected keys) and the commands are added beside them: `Move` (`dx dy`, whole numbers, 0.005 a step; other text ignored), `Save`, `Back`, the contract the Calibrations page sends.
- The mesh rows are the marks' elevations, one text property `ElevationRows` (degrees, bottom row first, spaces between, a point for decimals), read and checked at Start: other text stops the workflow saying why. Commas are refused, so a decimal comma can never pass as two rows. It replaces `Elevations`, `LowerElevation` and `UpperElevation` (23 Dec 2026).
- Bonsai measures, app-rig-control computes: the workflow writes `Projector-GammaRamp.csv` (CoenRigs.Logging `CsvWriter`) and nothing else.

## Not recommended

- `rx:Average` error not named (`src\main.bonsai:278`): naming it needs a lib operator.

## Audit 2026-11-22 (/audit-rigs, pipeline)

Changed (7a0be73): CI runs `scripts\check-workflow.ps1` in place of the C# 5 and parse steps, and the header no longer calls the check private (P6S-L1).

Deferred:

- P3Q-I3: whether the workflow finishes needs a dome run (Finished should arrive about 41 s after Go).

Not changed, do not raise again without new information:

- None in this repo this round.
