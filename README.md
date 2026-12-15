# Video Tools — পুচুর উল্টা বুঝ Cartoon Pipeline

Code-based Bangla cartoon studio: Synfig rigs (locked drawings bent by bones, `cartoon/synfig/`) composited in a Remotion engine (`cartoon/engine/`), per-line Bangla TTS with amplitude-envelope lip-sync, synthesized music/SFX, karaoke Bangla subtitles, FFmpeg mixing.

## Layout
- `cartoon/` — main series pipeline (episodes, characters, IMPROVEMENTS.md)
- `cartoon-tv-test/` — TV 2D style test
- `sample/` — subtitle/Whisper timing sample
- `chrome-webgl.sh` — headless Chrome wrapper for WebGL rendering

## Setup
```bash
npm install
```
Requires Node.js, FFmpeg, and a Bangla TTS CLI. Rendered videos, audio and images are not committed; they are generated locally.

## Dashboard UI (v1, read-only)
```bash
node ui/server.mjs   # → http://localhost:4317
```
Episode list with durations, script view + video playback, cast library, improvements/backlog. Render/publish buttons are placeholders for later versions.
