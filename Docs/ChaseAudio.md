# Chase audio feedback

## Current tuning and extended escape recording

The latest user-requested tuning changes `MainChase`'s lost-sight comparison from 5 to **10 seconds**, and shared `ChaseVolume` from 0.18 to **1.0** (about +14.9 dB). Seeing the player again still resets `LastSeenTime`. Contact/attack instant death remains active. `GenerateChaseTuning.inl` modifies these shared Blueprints; both saved maps inherit the new audio default. No map geometry, materials, door logic or system volume was changed. The original implementation notes below describe the earlier settings.

`record_chase_loop.py` stages the existing player in the kitchen before PIE, then uses normal movement and E input through kitchen -> back hall -> bathroom -> living room. There are no runtime teleports, forced enemy states, damage disabling or speed overrides. The final capture contains 12.36 seconds with chase audio active, and 16.47 seconds of video including detection and audio fade-out.

- Video and all recording intermediates: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseLoopDemo_ybyie254/Extended_Chase_Demo.mp4`
- Main-map measured lost-sight timeout: 10.007 seconds. `chase_audio_verification.json` confirms chase RMS 0.02207, master RMS during chase 0.02655, chase/master correlation 0.865, decoded MP4 peak 0.377 (no clipping). This verifies signal presence/level, not a subjective listening review.
- Graybox lifecycle/audio verification: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioTest_ramu9qma/`. Measured timeout 10.033 seconds. Sustained 14-second loop, pause/resume, surviving a six-second loss, reacquisition resetting the timer, final despawn and audio silence all passed. Audio RMS 0.02187; silence before chase, during pause and after fade-out.
- Backup of the shared Blueprints before tuning: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseTuningBackup_20261225_170928`.

Known recording limitation: the player traversed all four spaces, but the enemy paused/stalled at the kitchen-to-hall threshold before chasing ended. Enemy capsule radius is 34 cm, so the initial suspicion of an oversized capsule was not supported. The door/navigation issue has not been repaired; this video must not be described as proof that the enemy traverses the entire route. Failed takes and their reports also remain outside the repository.

## Original implementation and earlier validation

Both house maps contain exactly one `/Game/Gameplay/ChaseAudio/BP_ChaseAudioManager`. It plays a restrained, non-musical tension loop while at least one living `BP_Enemy_v2` is in Chase state. Patrol and Observe are silent. The existing five-second lost-target grace period remains audible because the enemy is still chasing; when the last chaser leaves Chase or disappears, the sound fades out over 0.7 seconds. Entering Chase fades in over 0.35 seconds.

Three original Sound-generated effect stems are imported under `/Game/SFX/Chase`: a dry urgent heartbeat, low air-pressure rumble, and restrained rusty-metal scraping. `S_ChaseTensionLoop` combines these into an 11.7-second loop with a 0.3-second overlapping seam. They contain no requested melody, speech, or external music. Original WAVs and matching continuation files are preserved outside the repository at `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioSources_20261225/`; the imported assets retain their source audio. `prepare_chase_audio.py` preserves those originals and produces the edited loops. Mix peak is below 0.47; no limiting/clipping was required.

The manager uses one persistent, non-spatial AudioComponent, default `ChaseVolume=0.18`, rather than one audio loop per enemy. It aggregates chasing enemies at most ten times per real-time second, so multiple chasers do not stack the ambience and one enemy stopping cannot silence another. No chase/patrol/attack logic is changed. The manager also checks player health while paused and stops its sound on death. Normal game pause pauses this non-UI sound. The component is destroyed with its owner on level exit. Re-entry during fade-out restores the existing component volume instead of layering another loop.

Runtime behavior is entirely Blueprint. `GenerateChaseAudio.inl` is an editor-only authoring tool. Layout/material-preserving placement and reload verification for both maps: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioPlacement_zp1e0_x_/report.json`.

`test_chase_audio.py` records the isolated `SMX_ChaseTension` output outside the repository while exercising actual AI detection/chase and audio components. The test temporarily disables submix auto-disable to retain silent intervals in the recording, and overrides unfocused process volume without changing saved settings or system volume. `analyze_chase_audio.py` checks audible chase output, continuity beyond a full loop, and silence before chase, during pause, and after fade-out/death. A `-ChaseAudioDeath` variant exercises the actual player death event and checks that the manager stops even while the death screen pauses gameplay.

All final lifecycle and PCM audio checks passed in both maps. The manager Blueprint compiled with zero errors and warnings. Fourteen seconds of continuous chase crossed a complete loop with no silent half-second windows. Actual chase-bus RMS was approximately 0.00393; patrol, pause and post-despawn windows measured zero. Death tests also verified stopped AudioComponents while paused and zero recorded output afterward.

- Main lifecycle: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioTest_jjddslox/`
- Graybox lifecycle: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioTest_pftuy1e0/`
- Main death: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioTest_o0a86pu3/`
- Graybox death: `C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioTest_hxq59zvx/`

Each folder contains the gameplay report, isolated recording and numerical audio analysis. Tests covered the existing single enemy; multi-enemy aggregation is implemented but was not separately playtested. Auditory review was unavailable in this session, so validation covers decoded audio levels, silence, continuity and gameplay timing rather than subjective sound quality.

## First-person gameplay recording

`record_chase_player.py` uses a temporary living-room placement of the existing player before PIE, then normal movement input and the real player E input stack throughout the capture. It does not teleport the player during recording, disable damage/collision, force enemy state, or save either map. The player naturally entered chase, lost 50 HP (500 to 450), opened both escape doors and reached the hall. Chase audio activated at 4.70 seconds; the enemy despawned around 15.16 seconds and the ambience faded out.

Verified 18.4-second MP4 with the real master game audio: `C:/Users/Administrator/AppData/Local/Temp/RE01_PlayerChaseDemo_sqh7ft0z/FirstPerson_ChaseDemo.mp4`. Its frames, WAV, report and encoding checks are in the same external directory. The clip is a staged living-room start, not a full playthrough from the original outside spawn; captions are added for the demo and are not game UI.
