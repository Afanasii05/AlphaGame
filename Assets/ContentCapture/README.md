# ContentCapture (editor-only)

Vertical 9:16 clips for Shorts / Reels / TikTok, written straight into the shortforge media library
(`Desktop/NotiteClaude/ContentCreation/ContentPipeline/assets/clips/unity`).

- Open: **Tools > Shorts Capture (9:16)** → Play → **Arată cadrul 9:16** → **F9** (Game view) start/stop.
- Camera: follow the game camera (centre crop, FOV ×), orbit a target (boss turntable), or a fixed Scene-view pose.
- `Time.captureFramerate` locks the game clock to the output fps: the clip is smooth even if the laptop is slow.
- Encoding: raw frames piped to FFmpeg (libx264, CRF 16); no game audio (voice + music are added by shortforge).
- No packages added, nothing in player builds (`#if UNITY_EDITOR`). Delete the folder to remove it.
