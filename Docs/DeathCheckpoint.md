# House checkpoints

Both `/Game/LVL_LevelBuild` and `/Game/LVL_LevelBuild_Graybox` use the same checkpoint logic. The first snapshot is taken at the car. Each `BP_CheckpointTrigger` replaces it once when the player reaches that trigger. Returning to a used trigger cannot overwrite the latest snapshot.

Choose Return to checkpoint or press R or Enter on the death screen. `UCheckpointSession` holds the snapshot across a reload of the current map. `UHouseInteractionSubsystem` restores the player and level before resuming play. This clears pending interactions and timers from the failed attempt. Starting a new game or quitting discards the snapshot.

The snapshot includes pickups, flashlight permission, keys and locks, opened doors, map discovery, the safe code and lock, the toolbox and fuse, upstairs power, the fence cover, clues and encounter progress. The player returns at full health. An active chase restarts from the saved enemy transform. Animation frames and timer offsets are not saved.

Run `Tools/DeathCheckpoint/test_checkpoint_triggers.py` in UE PIE for both levels (add `-YardGraybox` for the graybox). Repeat each with `-ReversePoints`. The test covers the starting snapshot, both trigger orders, repeated retries, changes on either side of a save and revisiting a used checkpoint.

## Original cylinder demo (historical)

Implemented identically in `/Game/LVL_LevelBuild` and `/Game/LVL_LevelBuild_Graybox`, preserving each map's art and other actors.

The user subsequently requested removal of the demo cylinder. Both placed cylinder instances have now been removed and the saved maps reloaded to verify zero remaining hazards, one start checkpoint per map, and unchanged transforms/classes/labels for every other actor. The death UI, checkpoint logic, and reusable cylinder Blueprint asset remain. The placement and contact tests below describe the original demo; the current maps no longer contain that test cylinder.

- `/Game/Gameplay/Checkpoint/BP_DeathCylinder`: red cylinder, 75 cm diameter and 180 cm tall. Its mesh overlaps Pawns; ActorBeginOverlap compares OtherActor with the local player and applies lethal damage through the existing damage event.
- `/Game/Gameplay/Checkpoint/BP_CheckpointStart`: first checkpoint at the placed player's original transform, location `(-430, 1030, 196)`, with a small green floor marker. Guards against repeated death and manages respawn.
- `/Game/UI/Death/WBP_DeathScreen`: YOU DIED, return to checkpoint, quit. Enter/R returns; other keys are consumed. Gameplay pauses while the screen is visible.
- Existing `BP_ShooterCharacter.Die` now looks for this checkpoint. In these two maps it uses the new flow; maps without the checkpoint retain the previous death sequence. The character class, parent, and unrelated graph connections are preserved.

The test cylinder is 3 m ahead of the initial player, at `(-430, 730, 190)`, under `Gameplay/Hazards` in both Outliners. It can be moved or duplicated in the editor; apply equivalent changes to both maps. Keep one start checkpoint per map. The checkpoint actor's transform is the respawn transform, so its origin is at the player's capsule center, not at floor height.

Respawn keeps the same pawn and world. Health returns to Max HP, velocity clears, walking resumes, control rotation resets to the checkpoint, and mouse capture returns to gameplay. Inventory, flashlight ownership, exploration, and world progress are retained. This is an in-session checkpoint, not a disk SaveGame or full level reset.

All new runtime behavior is editable Blueprint/UMG. C++ changes are confined to the existing editor authoring/inspection plugin, which generates standard engine nodes. No runtime dependency on that plugin was added.

### Original demo verification

- `RE01Editor Win64 Development` build succeeded with existing API deprecation/compiler-version warnings.
- Final compilation of the checkpoint, cylinder, death widget, and existing player Blueprint: zero errors and warnings.
- Both maps saved with zero map-check errors/warnings.
- Disposable PIE tested both maps: real cylinder overlap, zero health, paused visible death UI, disabled movement, blocked pause/map shortcuts, duplicate-death guard, Enter and R respawn, correct position/full health, retained pawn/inventory, resumed walking/mouse capture, survival beyond the original five-second destruction delay, second death/respawn, and working pause menu afterward. 29 checks passed per map.
- A rendered PIE run also passed and produced `Saved/DeathCheckpoint/cylinder_at_start.png` and `death_screen.png`; both were visually inspected. Rendering still logs the existing level matrix errors, and loading still warns about the pre-existing missing `WBP_DoorPrompt` reference. No Blueprint runtime access errors were observed in these tests.
- Reports: `Saved/DeathCheckpoint/test_LVL_LevelBuild.json`, `test_LVL_LevelBuild_Graybox.json`, and `test_LVL_LevelBuild.render.json`.
- Test source: `Tools/DeathCheckpoint/test_death_checkpoint.py`. It changes only disposable PIE state, never saves test positions to the maps.
- Original maps and player asset backed up under `Saved/DeathCheckpoint/Backup_20261219_121154` before writing.

The demo cylinder is absent from both maps. No additional editor configuration is required.

## Zero-key death shortcut

The shared `BP_ShooterCharacter` now has a top-row `0` (`Zero`) keyboard event whose `Pressed` pin calls its existing `Die` event. It consumes this gameplay key and does not execute while paused. The existing checkpoint guard handles repeated death, death UI and Enter/R respawn. No runtime C++ or map instance changes are needed; both house maps use this player Blueprint. Numpad 0 has not been bound.

Start/pause menus and the safe's paused `0000` input remain usable. The editor-only `-run=MapBlueprintAuthoring -DeathShortcut` command adds only these nodes, refuses to overwrite an unrelated Zero binding, and compiles/saves only the player Blueprint. It does not regenerate checkpoints, the death UI or the removed hazard.

`Tools/DeathCheckpoint/check_death_shortcut.py` validates player-controller Zero input, two death/respawn cycles, paused UI isolation and entering `0000` without triggering death and then unlocking the safe with the session birthday code. It uses the safe's current transform so user layout edits are preserved. Reports and death-screen captures are written outside the repository under `%TEMP%/RE01_DeathShortcutCheck_*`. The original player asset backup is `%TEMP%/RE01_DeathShortcut_20261225_134448/`.

Player Blueprint compilation completed with zero errors/warnings. Final PIE verification passed 27 checks per map: main report `%TEMP%/RE01_DeathShortcutCheck_dyi_s3km/report.json`, graybox report `%TEMP%/RE01_DeathShortcutCheck_gpvdu4op/report.json`.
