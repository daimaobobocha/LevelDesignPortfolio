# Kitchen patrol

Both `LVL_LevelBuild` and `LVL_LevelBuild_Graybox` contain an instance of the existing `BP_Enemy_v2`, labelled `Enemy - Kitchen Route 0-1-2-3-4`, in `Gameplay/Enemies`, tagged `LivingRoomPatrol`.

The enemy starts in the kitchen at `BP_Action0`, visits `BP_Action1 -> BP_Action2 -> BP_Action3 -> BP_Action4`, waits one second at each point, then disappears. The user explicitly requested keeping `BP_Action0` and `BP_Action4` at the same position. Reaching point 4 is therefore the return to the kitchen. This route runs once, not in a loop.

The main map's five user-placed point transforms were retained. Graybox's existing points were aligned and missing points 0/4 added, preserving unrelated actors and each map's materials. Enemy starting position: `(448, 1244, 296)` (point 0 plus capsule height).

Slots `Moving Point_1/2/3/4` reference the local level actors; `3?` and `4?` are enabled, `Station?` disabled. The shared Blueprint has an opt-in `bDisappearAtFourthPoint` (default false, enabled only on these two route instances). After the existing fourth-point success/state guard, this sets `bPatrolRouteFinished`, sets `PatrolIndex` to 4, waits `Wait_4`, then destroys the enemy. Finished enemies skip `UpdateAI` during that final wait. Other enemies retain the original looping behavior, and existing detection/chase/attack graphs are unchanged. Runtime uses normal Blueprint nodes; the C++ generator is editor-only.

| Point | Position (cm) |
| --- | --- |
| BP_Action0 | 448, 1244, 200 |
| BP_Action1 | 955, 519, 200 |
| BP_Action2 | 1474, 303, 200 |
| BP_Action3 | 1527, 944, 200 |
| BP_Action4 | 448, 1244, 200 |

## Sofa exterior, point 1 to point 2

The two maps also contain invisible BP_Action guides `Patrol 1-2 Sofa Outer A` at `(800, 120, 200)` and `Patrol 1-2 Sofa Outer B` at `(1590, 120, 200)`. These route the enemy along the backs of the sofas instead of the coffee-table side. The original points 0-4, furniture and collision/navigation geometry remain in place.

`BP_Enemy_v2.SofaDetourA/B` optionally reference these local actors. In `Patrol2`, `SofaDetourStage` selects A, B, then the original point 2. Successful guide arrivals immediately enable the next move without a one-second stop. Failed moves retain the same target and use the existing retry behavior. The stage resets after arriving at point 1, so looping enemies can also use this option. If either guide reference is absent, the original point-2 path is used. Existing chase-state success guards remain in place. This optional detour uses a 30 cm AI MoveTo acceptance radius (including the approach to point 2); enemies without both guide references keep 50 cm. This avoids an overly early stop when approaching point 2 from behind the sofa.

Configuration and saved-map reload verification: `%TEMP%/RE01_SofaDetour_613qwasa/report.json`. Pre-change backups: `%TEMP%/RE01_SofaDetourBackup_20261225_142810`. The shared Blueprint compiled with zero errors/warnings.

Final detour tests passed in both maps: main `%TEMP%/RE01_EnemyPatrolVideo_xrm632pv/recording.json`, Graybox `%TEMP%/RE01_EnemyPatrolVideo_10s8det1/recording.json`. Both guides were reached within 29 cm; point 2 within 57 cm. Sampled movement between the two guides stayed at Y=121..149 cm, behind the sofas, instead of the previous coffee-table-side path at Y≈705 cm. Both maps completed points 1/2/3/4 and despawned; total observation time including final hold was 27 seconds.

## Validation

- `configure_kitchen_patrol.py` saved and reloaded both maps, verified all four local waypoint references, and compared unrelated actor transforms and mesh materials before/after. Configuration report: `%TEMP%/RE01_KitchenPatrol_v6at6fba/report.json`. Pre-change Blueprint/map backups: `%TEMP%/RE01_KitchenPatrolBackup_20261225_141716`.
- The Blueprint compiled with zero errors/warnings. `record_enemy_patrol.py` checks arrival order `1, 2, 3, 4`, each within 75 cm horizontally, final wait, and actual actor destruction. The existing AI MoveTo acceptance radius is 50 cm; observation occurs after the AI callback, so measured distances can differ slightly.
- Initial main-map probe passed: `%TEMP%/RE01_EnemyPatrolVideo_6jg7tbcd/recording.json`. Reached points at approximately 5.03, 11.20, 15.33 and 22.67 seconds; disappeared at 23.63 seconds in the kitchen. No door or navigation geometry changes were needed.
- Final main recording passed: `%TEMP%/RE01_EnemyPatrolVideo_vuu956bd/recording.json`. Graybox passed the same route, arrival distances and destruction checks: `%TEMP%/RE01_EnemyPatrolVideo_3idy5b30/recording.json`. Both finished in 24.63 simulation seconds including the final empty-scene hold.
- For filming only, a temporary collision-aware camera follows the enemy and temporary numbered markers show the points. The player remains outside at spawn to avoid interrupting patrol with detection. The enemy is never teleported during the test. These camera/marker actors are not saved to either map.
- This verifies uninterrupted patrol navigation; it does not constitute a new full chase/combat playthrough.

All captures, intermediate frames, recording logs and the silent MP4 stay outside the repository. `encode_patrol_video.py` exports the main recording at 30 FPS using Blender, then decodes the resulting MP4 to verify its frame count and preview images.

Current demo with the sofa detour: `%TEMP%/RE01_EnemyPatrolVideo_xrm632pv/Kitchen_Enemy_Route.mp4` (811 frames, approximately 27.03 seconds). The prior direct route video is retained outside the repository at `%TEMP%/RE01_EnemyPatrolVideo_vuu956bd/Kitchen_Enemy_Route.mp4`.

## Follow and fixed-camera audio demos

`record_enemy_patrol.py -PatrolDemo` records real-time gameplay with the actual enemy footstep submix, without the validation-only pause or debug waypoint markers. Add `-PatrolFixedCamera` for the static living-room view at `(1650, 70, 430)`, looking toward `(1100, 700, 270)` with 100-degree FOV. Camera/listener overrides are temporary and no map assets are saved. Both recordings use the main art map; gameplay assets and the previously tested Graybox route remain unchanged.

The encoder resamples timestamped captured frames to a 30 FPS MP4, includes recorded audio as AAC, verifies decoded video frames and nonzero decoded audio, and checks that every fixed-camera position/rotation is identical. These are variable-frame-rate recording observations, so a notification may be observed after movement has already stopped in the same frame; the stricter fixed-timestep footstep checks remain enabled in validation mode.

Latest complete route captures, including both outer-sofa guides and kitchen despawn:
- Follow: `C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyPatrolVideo_mi7oigrc/Enemy_Follow_Camera.mp4`
- Fixed: `C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyPatrolVideo_2kabpi3a/Enemy_Fixed_Camera.mp4`

Each external directory also contains route reports, audio, source frames and encoding verification. No video or recording intermediate is stored in the repository.

## Despawn after losing the player

Current override: the later chase-tuning request changed the shared lost-sight threshold to **10 seconds**. Main/Graybox measured 10.007/10.033 seconds; see `Docs/ChaseAudio.md` for current reports. The following paragraph and five-second test reports describe the original implementation.

`BP_Enemy_v2.bDisappearWhenChaseLost` is an instance-editable Boolean, default false. It is enabled only on the tagged kitchen-route enemy in both house maps. In `MainChase`, the existing `Now - LastSeenTime >= 5` true branch now checks this option: enabled sets `bPatrolRouteFinished` and destroys the enemy; disabled continues the original return-to-patrol/pass logic. Detection, the 1.5-second observation period, attacks and the five-second grace period are unchanged. Seeing the player again refreshes the existing timestamp. An AI MoveTo failure/abort alone does not despawn the enemy, so stopping to attack cannot accidentally remove it.

The change is authored as Blueprint nodes by `GenerateChaseDespawn.inl`; no runtime C++ behavior was introduced. `configure_chase_despawn.py` saved/reloaded each map and confirmed actor transforms/materials were unchanged. Configuration/backups: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseDespawnConfig_j4zi3xhv/`.

`test_chase_despawn.py` exercised natural detection and chase, attack-stop survival, a two-second target loss, reacquisition, then sustained target loss in PIE. Test-only player relocation and invulnerability were not saved. All checks passed:
- Main: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseDespawnTest_3whx562h/report.json`, despawn 5.00 seconds after last detection.
- Graybox: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseDespawnTest_mrvmhqze/report.json`, despawn 5.03 seconds after last detection.

Normal-patrol regression also passed in both saved maps: all points 1-4 and both outer-sofa guides reached, then kitchen despawn at 26.00 seconds. Reports: `C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyPatrolVideo_bnxttzne/recording.json` (main) and `C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyPatrolVideo_4835qsd3/recording.json` (Graybox).
