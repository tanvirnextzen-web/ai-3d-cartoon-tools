# Pilot 3D episode: "কান খাড়া রাখো!"

Idiom: কান খাড়া রাখা means "listen carefully, stay alert". Puchu takes it literally: he pulls
his ears straight up toward the sky.

**Posting is paused.** This folder produces files only.

## Build it (Home PC / InstaBox, not the laptop)

1. Put the real AI Studio WAVs in `episodes/pilot-3d/audio-src/` (gitignored).
   - Voices: Puchu=Zephyr, Arif=Puck, Ma=Sulafat.
   - Bhulu's bark is an SFX.
   - Name the files `001.wav`, `002.wav`, … in script line order. Action beats, the lines with
     `text: ""`, need no WAV.
   - Without WAVs the build still runs on placeholder silence. It is marked "testing only".
2. Dry run (timeline and subtitles only, no Blender):
   ```
   python pipeline/make_episode_3d.py episodes/pilot-3d --skip-render
   ```
3. Full build (both cuts):
   ```
   python pipeline/make_episode_3d.py episodes/pilot-3d --blender "C:/Blender/blender.exe" \
       --fonts-dir "C:/fonts/noto-bengali"
   ```
   - Speed test first: add `--samples 8 --percent 50 --cuts reel`, or set
     `CARTOON_QUALITY=draft` (fewer samples, half size, less grass).
   - Time of day: `"mood": "day" | "golden" | "evening"` at the top of `script.json`
     (default day; fireflies only in evening).
   - Puchu's anatomy build (draft, needs Tanvir's OK): set `CARTOON_PUCHU=anatomy` first.
   - Resume a stopped render: add `--version v001`. Frames that already exist are skipped.
4. Check `build/vNNN/reel/qc-report.md`, `contact-sheet.png`, `muted-pass.md` and
   `GEMINI-REQUEST.md` (paste the request into Gemini by hand).
5. Keep the best version as the fallback:
   ```
   python pipeline/make_episode_3d.py episodes/pilot-3d --promote vNNN
   ```

## What each cut contains

- **reel:** 720x1280, the target is 50–55 s. It has a cold open with a hook, karaoke subtitles,
  and an outro with Mini.
- **yt:** 1280x720. It adds the line marked `"only": "yt"`.

With estimated timing (no real audio yet), the Reel comes out at about 46 s. Real voice WAVs
are usually longer. If the Reel is still under 50 s, lengthen the action beats (`actionDur`)
or add a reaction line. QC flags the length.

## Needs approval before it is final

- Every character model is a draft, Puchu included. Tanvir approves each one from the cast
  sheets first.
- Bhulu's bark sound, and voices for the cast without one (Mitu, Rasel, Dadu, Karim Chacha).
