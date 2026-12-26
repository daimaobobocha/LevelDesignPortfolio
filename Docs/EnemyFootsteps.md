# Enemy footsteps

`BP_Enemy_v2` now plays positional single footsteps from locomotion animation notifications. The shared enemy Blueprint/animation Blueprint apply to both house maps without changing their layout, materials or patrol route.

- Reuses `/Game/SFX/Enemy_walk`: two mono excerpts, 0.26 and 0.29 seconds, are stored in `/Game/SFX/EnemyFootsteps`. The original recording is unchanged.
- `BP_AN_EnemyFootstep` calls the owning enemy's `PlayEnemyFootstep(FootBone)` function. It filters owners to `BP_Enemy_v2`.
- Enemy-only copies of the walk/jog clips and `BS_EnemyFootsteps` live in `/Game/Gameplay/EnemyFootsteps`. `ABP_Enemy` references this blendspace; player/shared original locomotion assets are unchanged.
- Notify positions were measured from foot bone component-space height sampled at 60 Hz. Closely spaced same-foot threshold crossings were merged to avoid heel-roll duplicates. The blendspace uses highest-weighted-animation notifications, and a 0.18-second per-enemy debounce prevents overlap during blending.
- Only animation contacts from grounded, living enemies moving horizontally above 20 cm/s trigger positional steps. Appearance and AI state changes never trigger a step. The last contact decays naturally when the enemy stops, including during Observe. Sounds attach to `foot_l`/`foot_r`, pause with the game and stop on destruction.
- `EnemyFootstepVolume` defaults to 1.25. Left/right samples and small pitch variation (0.96–1.04) reduce repetition. `SA_EnemyFootsteps` uses a 650 cm inner radius, 1500 cm linear falloff and visibility-channel occlusion (volume 0.85, low-pass 5500 Hz).
- Both samples route through `SMX_EnemyFootsteps`, allowing enemy-footstep mixing and isolated audio verification without including existing room ambience.
- Existing `AlwaysTickPose` animation policy is retained so notifications can run when the enemy is outside the camera view.

The runtime is Blueprint/animation assets. `GenerateEnemyFootsteps.inl` and related Python tools are editor authoring and testing tools only. Backups of the original enemy/animation Blueprints are outside the repository at `%TEMP%/RE01_EnemyFootstepsBackup_20261225_144156`.

## Validation

`record_living_room_chase_start.py` captures the warning, positional steps, chase and game mix separately. It checks for walking and chase contacts, a stationary observation interval and no new contacts while stopped.

The enemy Blueprint, notify Blueprint and enemy animation Blueprint compiled with zero errors/warnings. Independent-process reload verified the enemy blendspace references the copied movement clips, which retain their footstep notifications.

Final PIE validation passed in both maps: 52 actual footstep triggers and 105 stationary audio checks per map, complete patrol including sofa detour and despawn. The isolated 27.67-second recordings contain audible footsteps; pause and post-despawn windows both measured zero RMS. Walking was exercised end to end; jog clips have notifications installed but running was not separately playtested.

Reports and audio remain outside the repository:
- `LVL_LevelBuild`: `C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyPatrolVideo_oqn1zmfc/`
- `LVL_LevelBuild_Graybox`: `C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyPatrolVideo_b1rfio4r/`

Each folder contains `recording.json`, `audio_analysis.json` and `EnemyFootsteps.wav`. The recording test temporarily disables submix auto-disable to preserve silence in the capture timeline; this is not saved to the asset. Normal gameplay retains submix auto-disable.

`record_enemy_patrol.py -PatrolValidateOnly -FootstepAudioTest` observes real animation notifications and playing audio components, rejects footsteps while stationary, checks silence after footstep tails during route stops, pauses/resumes during walking, completes the full sofa-detour route, and records actual UE footstep-submix output outside the repository. The recording is checked separately for nonzero audio, pause silence and silence after enemy despawn. The test listener follows the temporary camera, and the process uses `-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0` so offscreen editor focus does not mute the capture. System volume and saved game audio configuration are unchanged.
