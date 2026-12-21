# Exterior window boards

Both `/Game/LVL_LevelBuild` and `/Game/LVL_LevelBuild_Graybox` now have boards at all 13 exterior window openings (4 on floor one and 9 on floor two). Three existing boarded windows were preserved; ten windows received three boards each, adding 30 static mesh actors per map.

The three shared assets in `/Game/Architecture/WindowBoards` reproduce the polygon geometry and material of the existing `Box Brush344`–`Box Brush346` boards. Newly placed actors are under `Exterior Window Boards` in the Outliner and carry stable `WindowBoards_` tags. Existing map-specific finishes remain unchanged.

`BoardExteriorWindows.inl` implements the editor-only `-BoardWindows` commandlet operation. Re-running skips existing tagged boards. `Tools/Windows/verify_window_boards.py` reloads both maps and verifies 30 new actors per map, the nine original board brushes, nonempty meshes, BlockAll collision profiles, and identical new board assets/transforms across both maps. Results are in `Saved/WindowBoards/verification.json`. Unlit editor renders in that directory show the added three-board silhouettes; these are not manual gameplay tests. The renderer emitted a matrix ensure during offscreen capture; structural verification passed, but the automated six-view capture did not produce all six files.

Pre-change maps are backed up in `Saved/WindowBoards/Backup_20261218_210226`.

All future changes must be synchronized across these two maps, as recorded in root `AGENTS.md`.
