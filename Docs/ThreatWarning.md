# Enemy arrival warning and chase prompt

Implemented as shared, editable Blueprint runtime logic. The C++ plugin only authors the assets offline.

- `BP_Enemy_v2` hides the placed patrol and disables movement and collision at BeginPlay. With `bSpawnWarningEnabled` and `bWaitForBathroomExit` enabled, the actor tagged `LivingRoomPatrol` waits silently for the first crossing from bathroom 105 to living room 103. The player center must pass from the bathroom side to the living-room side of `BP_Door_C_4` at (619, 151, 310). The two 180 cm strips span the 140 cm doorway on the ground floor. If the doorway moves, update both strip centers in the shared Event Graph.
- The first outward crossing ends the doorway check and records `KitchenEncounterStart` in gameplay seconds. The patrol checks the player's feet against kitchen 101 each frame for up to 30 seconds. Both maps currently use center (320, 1080, 294.995) and half extents (279.9, 379.9, 194.995). Update the shared `101 Kitchen` box in the enemy graph if those bounds change.
- At 25 seconds, `bSpawnWarningPending` starts the 5 s HIDE warning. At 30 seconds the enemy restores visibility, collision and walking and starts the kitchen patrol. Entry before reveal permanently cancels this encounter by destroying the dormant patrol, including during HIDE. Returning to the bathroom or leaving the kitchen never restarts it. Pausing freezes the countdown. A fresh level load resets it.
- The editor commandlet option `-BathroomExitEncounter` installs this gate after `-ThreatWarning`. Run `Tools/DeathCheckpoint/test_bathroom_exit.py` from each saved map, adding `-KitchenGray` for the graybox. The default test covers actual movement, E interactions, re-crossing, the 25/30 s deadlines and natural RUN. Repeat with `-KitchenEarly` and `-KitchenLate` for entry before and during HIDE. Isolated chase and audio demos skip the doorway wait only in their unsaved PIE setup.
- `/Game/Gameplay/Threat/BP_ThreatWarningManager`: one manager in each house map. Aggregates pending enemies and enemies that have chased. `bThreatRunLatched` records that an enemy has chased; its live actor continues to count until destroyed, even if current AI state changes. RUN has priority over HIDE. Player death immediately clears the prompt and stops warning audio.
- `/Game/UI/Threat/WBP_ThreatPrompt`: upper-center white bold text with dark outline/shadow. Noninteractive, no focus/input-mode changes, below menus/map/death overlays. HIDE is shown during the pending window. RUN appears upon chase and stays until the last recorded live threat disappears. Text opacity decreases linearly over 0.8 seconds afterward. HIDE also fades when the warning ends without a chase.
- `/Game/SFX/EnemyFootsteps/S_EnemyArrivalWarning` plays ten alternating project footstep samples over five seconds. This non-spatial cue pauses with the game and ends on reveal. After that, only moving foot contacts generate positional footsteps. Stationary observation stays quiet.

Both `/Game/LVL_LevelBuild` and `/Game/LVL_LevelBuild_Graybox` were saved/reloaded with the manager. All pre-existing actor transforms/materials were compared and preserved. Placement report/map backups: `C:/Users/Administrator/AppData/Local/Temp/RE01_ThreatWarningPlacement_zcwvft10/`. Enemy backup: `C:/Users/Administrator/AppData/Local/Temp/RE01_ThreatWarningBackup_20261225_175250/`.

Authoring: `GenerateThreatWarning.inl`, commandlet `-ThreatWarning`; audio preparation/import and placement scripts are in `Tools/DeathCheckpoint/`.

## Verification

Blueprints compiled with zero errors/warnings. Fresh PIE checks passed in both maps:

- Hidden, stationary, noncolliding enemy during warning; HIDE visible, audio component playing.
- Appearance after 5.024 seconds (main) / 5.014 seconds (Graybox); warning stops, normal enemy behavior starts.
- HIDE fades without detection; natural detection switches to RUN.
- RUN remains fully visible through six seconds without line of sight and while the actor exists. Test freezes AI updates before deliberately destroying the enemy to isolate the UI lifetime from the separate ten-second chase timer.
- After actor destruction, intermediate opacity approximately 0.542, then zero by 0.95 seconds. Screenshots inspected.
- Death during warning clears audio/UI while paused. Checkpoint respawn resumes the remaining warning without stale RUN.

Reports/screenshots/audio (all outside repository):

- Main: `C:/Users/Administrator/AppData/Local/Temp/RE01_ThreatWarningTest_2eba95a9/`
- Graybox: `C:/Users/Administrator/AppData/Local/Temp/RE01_ThreatWarningTest_skw92xb5/`
- Death/respawn: `C:/Users/Administrator/AppData/Local/Temp/RE01_ThreatWarningTest_p6e5r9ee/`

Actual warning-bus PCM analysis measured RMS 0.0282 and peak 0.302, all ten steps present, and zero output after appearance. No clipping. Validation is signal/level analysis, not a subjective listening review. Multiple-enemy aggregation is implemented but was not separately playtested. This change does not resolve the previously observed kitchen-door navigation stall or rebuild the Downloads package.
