# 3D episode script and timeline schema

Two JSON files drive a 3D episode:

1. `episodes/<ep>/script.json`: written by hand. It is the story.
2. `timeline.json`: written by `pipeline/build_timeline.py` from the script, the
   real audio, and the 2D shot-list. `blender/animate.py` reads it and keys the scene.

You edit the script only. Each build regenerates the timeline.

## 1. script.json

```json
{
  "title": "কান খাড়া রাখো!",
  "idiom": "কান খাড়া রাখা = মন দিয়ে শোনা",
  "fps": 24,
  "bg": "bg-uthan",
  "voices": {"puchu": "Zephyr", "arif": "Puck", "ma": "Sulafat"},
  "lines": [ ... ]
}
```

Each item in `lines` is one of two things:

- A **spoken line**: it has `text`.
- An **action beat**: `text` is `""` and `actionDur` is in seconds. Nobody speaks, and the actions play out.

| field | meaning |
|---|---|
| `speaker` | `puchu arif mitu ma rasel rahim-dadu karim-chacha bhulu mini` (aliases: `dadu`, `karim`, `chacha`) |
| `text` | Bangla line. It also becomes the karaoke subtitle. |
| `emotion` | Sets the face: `happy excited laughing proud teasing sad crying scared shocked surprised confused angry frustrated calm explaining curious dizzy neutral`. Without an `action`, some emotions add a gesture of their own (`laughing` adds laugh, `scared` adds scared_jump, `excited` adds happy_jump, …). |
| `action` | One gesture by the speaker for the whole line (see the list below). |
| `actions` | A list of `{who, type, at, …}`. `at` is in seconds from the line start. Movement types take `to: [x, y]` (metres, relative to the spot) and optionally `heading` (degrees). |
| `enter` / `exit` | `"left"` or `"right"`: the speaker (or `enter_who` / `exit_who`) walks in before the line, or walks out at the end of it. |
| `reactions` | `{who: emotion}`: the faces of the listeners during this line. |
| `to` | Who the speaker looks at. |
| `cast` | Who is in the scene. Only needed on the first line of a scene. Characters who speak or act are added automatically. |
| `bg` | Changes the place, which starts a new scene: `bg-uthan` (yard), `bg-pukur` (pond), `bg-chadokan` (tea stall), `bg-rasta` (path). |
| `shot` | Force the camera: `wide medium two_shot closeup`. |
| `hook` | Pop-up question text over the cold open. |
| `punchline` | `true`: adds a 3-frame hit-stop and a camera punch-in. |
| `shout` | `true`: big shaking subtitle style. |
| `outro` | `true`: the end scene (Puchu + Mini + Arif in the yard) with the title card and paw prints. |
| `only` | `"reel"` or `"yt"`: the line exists in that cut only. Use it so the YouTube cut can run longer. |
| `file` | The WAV name in `audio-src/` for this line (optional; see gen-audio rules). |
| `gapAfter`, `actionDur` | Pause after the line, and the length of an action beat (2D shot-list fields). |

**Gestures:** `wave point shrug nod shake_head laugh facepalm think clap hands_up talk
bark hold_ears wag shiver look_around jump scared_jump happy_jump`.

- The biped-only gestures (`shrug facepalm think clap hands_up talk`) are skipped for the animals.
- `wag` is for the animals only.

**Movement:** `enter exit walk_to turn`.

- Walks travel over the ground; feet are matched to body speed, with no walking in place.
- Mini hops instead of walking.

## 2. timeline.json (generated)

| key | content |
|---|---|
| `version fps duration cut title series set` | Header fields. `cut` is `reel` (720x1280) or `yt` (1280x720). |
| `scenes[]` | `{start, end, spot, cast[], blocking{who: [x, y, heading]}, outro}`. Actors jump to their `blocking` positions at the start of each scene. |
| `lines[]` | `{index, speaker, text, start, duration, emotion, punchline, hook, outro, shout, to, reactions, file, visemes}`. `visemes` is one Rhubarb letter (`A`–`H`, `X` = closed) per frame. |
| `beats[]` | `{index, start, duration}`: the action beats with no speech. |
| `actions[]` | `{who, type, start, duration, …}`. All times are absolute seconds. |
| `shots[]` | `{start, duration, type, subjects[]}`: camera cuts. |
| `hitstops[]` | `{start, frames}`: the animation freezes for these frames on punchlines. |
| `hooks[]` | `{text, start, duration}`: cold-open pop-up text. |
| `outro_tail` | Seconds of outro after the last line. |
| `warnings[]` | Problems found while building, for example estimated mouths or a Reel shorter than 50 s. QC copies them into its report. |

Where the mouth timing comes from, best source first:

1. Rhubarb cues (`<wav>.rhubarb.json`).
2. The audio envelope from gen-audio (`envelopes.json`), thresholds X<0.08≤B<0.35≤C<0.70≤D.
3. A text-length estimate, which adds a warning.
