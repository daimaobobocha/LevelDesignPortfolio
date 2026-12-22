# Key aiming prompt

Aiming at a collectible key displays its name above `Press E`. Both maps use the same `RefreshNamedKeyPrompt` Blueprint function on each of `BP_Key` and `BP_Door_WithKey`.

| KeyIndex / DoorIndex | Pickup | Locked door, both faces |
| --- | --- | --- |
| 1 | Storage Room Key | Requires Storage Room Key |
| 2 | Garage Key | Requires Garage Key |

The door shows the requirement on approach and after denied attempts. Unlocking restores `press e to open`, including when a denial timer is still running. Unassigned door IDs retain their generic feedback. The editor commandlet option `-run=MapBlueprintAuthoring -NamedKeyPrompts -EnablePlugins=MapBlueprintAuthoring` adds the functions to the original Blueprints. Run `Tools/DoorPrompt/test_named_keys.py` in PIE on each map, adding `-NamedGraybox` for the graybox. It moves the test player, enters the safe combination and collects both keys through player input.

The former cube is now `/Game/Gameplay/Keys/SM_BrassKey`: a flat brass key with a hollow, beveled ring, shaft, and distinct teeth. Both placed keys in both maps inherit the same shared Blueprint mesh. The original `Cube` component name is retained for existing references; its geometry scale is normalized and center is at local Z=40.7 so its bottom sits just above the garage cabinet. The visual replacement preserved KeyIndex, actor positions and interaction graphs; the later garage ID correction is described below. The editor-only `GenerateKeyVisual` command authors the mesh and material.

## Garage key isolation

Both maps reserve ID **2** for garage entrance `BP_Door_WithKey_C_1` at `(1921, -275, 200)` and the existing garage key `BP_Key_C_1`, now inside the living-room safe. They previously shared ID 0 with five unrelated locked doors, so one pickup unlocked all six. Other door IDs remain unchanged, and the study key/door pair still uses ID 1. The ordinary front entrance `BP_Door2_C_1` has no DoorIndex and retains its existing behavior.

`Tools/DeathCheckpoint/isolate_garage_key.py` backs up each map, updates only the two instance properties, saves both independently, and reopens them to check the exclusive pairing. `Tools/DoorPrompt/test_garage_key_isolation.py` runs focused PIE in both maps: reject IDs 0/1 at the garage, actually aim at and collect the saved garage key with E, open the garage with E, then press E at all five remaining ID 0 doors and verify they stay locked with `Key required`. It also checks the existing ID 1 unlock event. Reports are under `Saved/GarageKeyIsolation`; this is not a fresh full-route playthrough.

`tune_key_material.py` adjusts the brass material for readability in dark rooms and replaces the two graybox key instances' old grid-material overrides with that material. Other map surfaces keep their existing materials. Current actor placements are preserved, including the existing different upstairs-key locations between the two maps.

Visual-update verification: `test_key_visual.py` checks both existing keys at their saved positions in each map, captures the actual PIE viewport outside the repository, sends E via the player input stack, verifies matching KeyIndex unlocking, and opens the corresponding locked door. Each map passes 10 checks; reports and instance verification are under `Saved/KeyVisual`. This focused test relocates the player in disposable PIE. An additional full-route attempt passed in graybox; the main-map attempt stopped before the keys because the previously scripted flashlight approach is now beyond range of its current placement. This visual update does not claim a new full-route pass for the main map.

`RefreshKeyPrompt` runs every 0.03 seconds. A Visibility line trace runs from the player camera along its forward direction for 150 cm, ignoring the player but not the key. The prompt is visible only when the first blocking hit belongs to this key. Distance is measured to the visible key surface. The key mesh blocks Visibility so it can be targeted; existing physical collision and overlap pickup logic remain in place. Walls and doors occlude the prompt.

Keys now require E while aimed at within the same 150 cm visibility trace. Only the focused key enables input, with priority 10; other keys disable input so door interactions remain available. Pressed E performs a fresh trace, then sets `KeyCollected`, hides the prompt and disables key input before running the original KeyIndex unlock chain. The existing 0.2-second destruction delay is retained. ActorBeginOverlap no longer starts collection, and the collected guard prevents repeated activation.

The runtime implementation is in the existing `BP_Key` Blueprint and uses stock Unreal nodes. `GenerateKeyInteraction` in the editor-only authoring plugin performs the graph edit; no new runtime C++ class is required.

The garage key now requires its referenced safe to be unlocked (`bRequiresSafeUnlock`, `RequiredSafe`). `RefreshSafePickupPermission` runs before the existing ray check, so both the prompt and the fresh E-press validation enforce the prerequisite. Missing safe references deny pickup when the prerequisite is enabled; unrelated keys retain the original behavior. The key is attached to the safe in the storage room on the main map and in the living room on the graybox map. Current end-to-end coverage is `Tools/DeathCheckpoint/test_safe_garage_key.py`; older cabinet-pickup reports above describe the previous layout.

Both `LVL_LevelBuild` and `LVL_LevelBuild_Graybox` use this shared Blueprint. `Tools/DoorPrompt/test_key_prompt.py` checks aiming, facing, near/far distance including 149/151 cm surface boundaries, obstruction, and targets behind the player. `test_key_interaction.py` sends E through the player input stack and checks invalid aim/range/obstruction, no automatic touch pickup, successful collection, and matching-key-only unlocking. These isolated checks relocate temporary PIE instances; no test placements are saved.

`Tools/DeathCheckpoint/test_start_to_garage.py` separately follows the real route from a fresh game without teleporting or forcing unlocks, picks up both keys with E, and enters the garage. See `Docs/StartToGarageTest.md` for actual progression results.
