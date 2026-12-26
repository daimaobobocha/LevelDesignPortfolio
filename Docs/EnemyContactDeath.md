# Enemy contact death and HUD

Later tuning: the subsequent chase-video request increased the lost-sight threshold to 10 seconds and chase audio volume to 1.0. Instant death and hidden health HUD remain unchanged; see `Docs/ChaseAudio.md` for current timing/audio checks.

Shared runtime Blueprint changes:

- `BP_Enemy_v2`: the existing close-range attack now calls the player's existing `Die` event instead of applying 25 damage. Attack range and timing remain unchanged. Actor `ReceiveHit` also casts `Other` to `BP_ShooterCharacter` and calls `Die` when enemy Health > 0, so physical capsule contact is lethal without waiting for the AI attack timer.
- Both `UI_ShooterBulletCounter` assets: `LifeBar` and its dedicated `SizeBox_46` frame are Collapsed. Internal player HP, the health-update interface, checkpoint reset, crosshair and score remain intact.
- The five-second lost-target timeout is unchanged. Death still uses `BP_CheckpointStart.HandleDeath`; its guard prevents repeated death screens. Chase audio stops through its existing player-health check.

The editor-only `-EnemyContactDeath` authoring command installs editable Blueprint nodes. Runtime assets do not depend on the authoring plugin. It is idempotent. Backup before this change: `C:/Users/Administrator/AppData/Local/Temp/RE01_ContactDeathBackup_20261225_162444`.

Validation completed in fresh PIE sessions in both maps with `Tools/DeathCheckpoint/test_enemy_contact_death.py`:

- Runtime health bar and border hidden; gameplay screenshot inspected.
- Natural enemy detection/chase: player HP transitions directly 500 -> 0, game pauses, death widget appears, chase-audio active flag clears.
- Respawn restores internal HP and game movement mode through the existing checkpoint flow; health HUD stays hidden.
- Disable the enemy UpdateAI timer, separate the capsules (player stays alive), then sweep the player capsule into the enemy: immediate death. This verifies contact independently of the attack branch.
- Second respawn succeeds.

Reports and screenshots are outside the repository:

- Main: `C:/Users/Administrator/AppData/Local/Temp/RE01_ContactDeathTest_h5th9j3e/report.json`
- Graybox: `C:/Users/Administrator/AppData/Local/Temp/RE01_ContactDeathTest_q5fdcgq6/report.json`

Both reports passed. No map files were rewritten; both use the modified shared Blueprints and retain their existing presentation. Tests use transient placements only. No packaged executable was rebuilt for this change.
