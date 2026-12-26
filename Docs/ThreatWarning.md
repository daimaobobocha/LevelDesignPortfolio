# Enemy arrival warning and chase prompt

Implemented as shared, editable Blueprint runtime logic. The C++ plugin only authors the assets offline.

- `BP_Enemy_v2` hides the placed patrol and disables movement and collision at BeginPlay. With `bSpawnWarningEnabled` and `bWaitForBathroomExit` enabled, the actor tagged `LivingRoomPatrol` waits silently for the first crossing from bathroom 105 to living room 103. The player center must pass from the bathroom side to the living-room side of `BP_Door_C_4` at (619, 151, 310). The two 180 cm strips span the 140 cm doorway on the ground floor. If the doorway moves, update both strip centers in the shared Event Graph.
- The 0.05 s position check ends permanently on crossing. After 3 gameplay seconds, `bSpawnWarningPending` starts the 5 s warning. Neither returning to the bathroom nor crossing again resets the delay. At about 8 s the enemy becomes visible, restores collision and walking, clears pending and starts the kitchen route. Pausing freezes both delays. A fresh level load resets the encounter.
- The editor commandlet option `-BathroomExitEncounter` installs this gate after `-ThreatWarning`. Run `Tools/DeathCheckpoint/test_bathroom_exit.py` in both maps to exercise the saved start, E interactions, waiting inside the bathroom, re-crossing, HIDE, kitchen appearance and natural RUN. Isolated chase and audio demos skip the doorway wait only in their unsaved PIE setup.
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
