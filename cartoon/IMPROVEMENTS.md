# Cartoon pipeline — daily improvement log
Rule (Tanvir, 2026-12-13): improve the video-making code a little every day, make it more dynamic/reusable. One small verified improvement per day during episode prep; log it here; never break the day's episode for a refactor.

## Backlog (pick top feasible each day)
1. Shared character/action library: extract Arif/Puchu/Mini/Ma rigs + walk/run/jump/laugh/surprise actions into reusable module with props (position, facing, emotion, mouth).
2. Side-profile walk cycle (3/4 view) so travel reads better than front-facing.
3. Head-only dip/bend rig (neck pivot) — Ep1 flaw.
4. Elbow/knee bends for arms/legs; pointing, carrying, holding props.
5. Scene library: pond bank, courtyard done; add tea stall (banyan), school field, haat, river ghat, mango grove; day/sunset/night/rain variants.
6. Remaining cast rigs: Rahim Dadu, Mitu, Rasel, Karim Chacha, Bhulu.
7. Camera: pan following character, punch zoom, shake on splash/fall.
8. Particles: splash droplets, dust puffs on landing, leaves, rain.
9. Expression set: angry, cry-laugh, dizzy stars, heart eyes, sweat drop, question mark pop.
10. Faster render: cache static background layers, reduce overdraw; measure before/after.
11. Script-to-scene config: episode defined in JSON (lines, staging, actions) so new episodes need less new code.
12. Audio: more SFX synth presets (boing, slide whistle, drum sting), music variation per mood.

## Log
- 2026-12-13: Ep2 — real-travel walk tracks (no walking-in-place), Ma rig + courtyard scene added, ear-to-belly/trap/splash actions. Backlog created.

## Self-review loop (Tanvir, 2026-12-13)
Review every finished episode myself before making the next; learn from mistakes; grow the learning log. Tanvir's feedback counts as review findings too.
Checklist per episode (extract frames at hook, each action, punchline, intro; listen/check audio):
- Hook in first 3s clear and funny? On-screen text correct Bangla, not clipped?
- Walking/running really travels, feet contact ground, no sliding/in-place?
- Every action reads correctly (contact points: ear/hand/prop/water)? No whole-body substitutes?
- Expressions match dialogue; lip-sync timing; subtitle karaoke timing + spelling?
- Character design matches locked sheet; sizes consistent; no overlap/clipping through props?
- Scene depth/parallax, lighting/time-of-day consistent; hidden paw-print visible but subtle?
- Music/SFX levels vs dialogue; loudnorm; no clipping; intro identical branding?
- Comedy beat every 10-15s; moral light, not lectured; duration 50-55s?
Write findings under Lessons with episode + fix applied in next episode. A repeated mistake = top priority fix.

## Lessons
- Ep1 (2026-12-13): Puchu walking-in-place; head dunk was whole-body tilt. Fix in Ep2: constant-speed travel tracks + displacement frame-check; head-dip neck pivot still backlog.
- Ep2 (2026-12-13): travel verified; Ma walk path short (~96px) — stage longer entry paths; basket trap reads as dome — draw trap clearer (visible rim/string) next use.

## UI roadmap (Tanvir 2026-12-13: "aste aste etar UI o make korio")
- v1: dashboard — episode list, script view, cast library, render status
- v2: script editor (dialogue lines, character/voice pick), preview stills
- v3: render queue + progress, publish buttons (FB/YouTube)
- v4: scene/action picker from library, timeline staging

## Comedy lessons (2026-12-13 research, full: COMEDY-RESEARCH.md)
- Tanvir: hasi asche na. Root cause: ekta joke, escalation nai, Arif teacher/moral lecture, stakes nai, predictable.
- Formula: chaoa-vs-badha engine, rule of three escalation, gag every 5-7s (50s e 7-9 joke, 3min e 25-35), tag punch ending, moral bad/ek line.
- Puchu flaw: petuk+overconfident; Arif flaw: buddhiman sajte giye fese; Rasel protipokkho, Bhulu chase.
- Voice emotion + SFX prottek action e; title proshno+stakes, thumbnail boro mukh 3 word.
- FB intro 5s -> 2s/logo; hook e result na dekhiye bipod dekhao.
