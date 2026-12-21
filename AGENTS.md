# Project conventions

- User requires all future project changes to be synchronized across `/Game/LVL_LevelBuild` and `/Game/LVL_LevelBuild_Graybox`. Apply equivalent layout and gameplay changes to both and verify both. Preserve each map's existing material/art presentation; do not replace one entire map with the other.
- Shared Blueprint/asset changes should be checked in both maps. Report any synchronization blocker explicitly.
- Demo videos and recording intermediates (frames, capture logs) must be saved outside the repository, even if a repository folder is gitignored. Deliver recordings in chat when supported; otherwise link to the external file and state the attachment limitation.
