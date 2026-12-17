# V39 pilot — agent instruction (Tanvir, 2026-12-17)

Target: Gemini visual score 100/100, real fixes only (no gaming of the reviewer).
Scope: pilot-deform v39 = v38 scene + approved new art + the remaining code fixes.

## 0. শুরুতে (বাধ্যতামূলক)
1. `cd ~/workspace/video-tools && git pull --ff-only`
2. যাচাই করো `git log --oneline -5`-এ commit **5f74c96 "Fix v38 deform regressions…"** আছে কিনা।
   না থাকলে থামো, Tanvir-কে বলো আগে ওই commit push করতে। ওটা ছাড়া v39 শুরু করবে না।
3. Local uncommitted change থাকলে pull-এর আগে Tanvir-কে জানাও; force/reset করবে না।
4. পড়ো: `cartoon/IMPROVEMENTS.md` (শেষ অংশ "2026-12-17 v38 Gemini…"),
   `cartoon/synfig/README.md` ("Deform-rig actors" + "Rules learned the hard way (v38)"),
   `cartoon/assets-library/candidates/GEMINI-ART-REQUEST.md`, `cartoon/AGENT-HANDOFF.md`।
5. `cd cartoon && python -m pytest tools/tests -q` — সব pass হতে হবে (367+)।

## 1. কঠিন নিয়ম (Tanvir)
- Locked character/background/prop/branding বদলাবে না। নিজের creativity না।
- **নতুন art (Gemini-র) Tanvir lock না করা পর্যন্ত v39-এ ব্যবহার না।** আগে দেখাও, Tanvir "lock" বললে তবেই।
- Posting না। Audio OFF (Tanvir বললে তবেই)। Render InstaBox-এ, md5 মিলিয়ে download।
- Test + frame-check pass না করে video দেবে না। যা verify হয়নি তা done বলবে না।
- Code দিয়ে art বানানো/কাটা/হাত-পা transplant করা বন্ধ (make-v30…v38 redraw, make-arif-walk-opp ধরনের)।
  ওই পথে v38-এ ভাঙা পা + seam এসেছে। Art লাগলে Gemini → Tanvir lock।

## 2. v38-এর engine fix — উল্টাবে না
- Drawing swap = switch-layer hard cut, squash/stretch beat-এ। **Crossfade/dissolve কখনো না**
  (v38-এ ghost double exposure + 1-frame tall open-mouth flash দিয়েছিল)।
- Bone capsule সব opaque pixel ঢাকবে। `deform_autorig.cover_art` hand-tuned rig-এর ফাঁক নিজে ঢাকে
  এবং warning দেয় — warning এলে bone ঠিক জায়গায় বসাও, capsule সরু করে art বাদ দেবে না।
- Viseme mouth sprite শুধু front-facing drawing-এ। Side/run drawing-এ নিজের আঁকা মুখ।
- আরিফ front arm limit ±5/6° (`limits_why` দেখো)। বড় gesture = drawing swap বা আলাদা arm art।
- "missing art, dropped" warning = asset sync বাকি, ঠিক করো (rig-এ ভুল path রেখো না)।

## 3. যা code দিয়ে হবে না → Gemini art (priority অনুযায়ী)
Chat: https://gemini.google.com/app/473a328b7a9d75b3 — `GEMINI-ART-REQUEST.md` হুবহু মেনে
(MASTER একবার, তারপর প্রতি sheet আলাদা message, magenta #FF00FF background, কোনো লেখা না,
reference হিসেবে locked model sheet + `<char>-front.png` attach)। Save:
`cartoon/assets-library/candidates/gemini-art/<char>/<char>-S<n>.png`।

| # | Art | কেন (Gemini v38 point) |
|---|---|---|
| 1 | Arif S3 + extra item: **fall / knocked-down pose**, full body, দুই পা-জুতা পুরো, uncropped | Fall 39.5–41s garbled leg + seam (rig 78, polish 78) |
| 2 | Arif S3 + Puchu S3 (8 expression, uncropped; Puchu item 9 = happy wave with tail) | Expression 81, Puchu tail |
| 3 | Arif + Puchu S2 mouth kit (front A–H,X + 3/4 row) | Run open-mouth overlap, side lip-sync |
| 4 | Arif S5 walk/run 8-frame true opposite stride | `walk-opp` code-made art বাদ দিতে |
| 5 | Arif S4 separate arms/hands | Gesture without shirt pull, arm acting |
| 6 | Puchu S5, S4 (tail/ears) | Run snapping, secondary lag |
| 7 | বাকি 7 চরিত্র (একই ক্রমে) | পরের episode-এর জন্য |

প্রতিটা sheet-এর QA (Tanvir-কে দেখানোর আগে):
- magenta key করে cutout; locked front-এর পাশে একই scale-এ comparison sheet
- রং, line, অনুপাত মেলে; কোনো অংশ কাটা না; লেখা নেই; design বদলায়নি
- ভুল হলে `GEMINI-ART-REQUEST.md`-এর FIX message দিয়ে শুধু ওই sheet আবার

তারপর Tanvir-কে comparison sheet পাঠাও, lock-এর অপেক্ষা করো। অপেক্ষার সময় section 4-এর code কাজ চালাও।
Lock হলে: locked জায়গায় copy (expressions/, characters/, mouths/ বা নতুন parts folder),
`characters/CAST-LOCKED.md` + `IMPROVEMENTS.md`-এ lock note।

## 4. যা code দিয়ে হবে → নিজে করো (test সহ)
1. **নতুন locked art engine-এ:** `deform-rigs.json` `_cast`-এ views/expressions/cycles যোগ;
   autorig bone দেবে, coverage test pass করবে। Mouth kit → `mouths/<char>-A..H,X.png` + `mouths/anchors.json`;
   3/4 mouths → side drawing-এ mouth slot (তখন side lip-sync চালু)। Fall drawing → rig-এর `fall`।
2. **Separate-arm layer (S4 lock হলে):** body drawing-এর উপর আলাদা arm image, নিজের bone-এ,
   shoulder-এ overlap; arm-এর নিচের অংশ body art-এ আঁকা থাকতে হবে (S4 torso without arms)। Test: coverage, no gap at shoulder at ±60°।
3. **Secondary lag:** hair/ears/tail parent-এর পরে 2–4 frame delay + overshoot (follow-through), সব চরিত্রে।
4. **একসাথে দুই মুখ খোলা না:** speaking window overlap validator (দুই speaker একই সময়ে flap করবে না);
   run-এ Puchu-র baked open mouth → mouth kit lock হলে mouthless move drawing + closed mouth।
5. **Framing:** Remotion shot-এ পা/জুতা frame-এর নিচে কাটা না (fall 39–41s Med-CU), কাউকে অর্ধেক কাটা না —
   পুরো রাখো বা পুরো বাদ। Shot-list validator-এ rule + test।
6. **Hard rule tests:** swap frame ±2-এ কোনো double exposure নেই (frame diff test); coverage; mouth slot front-only।

## 5. Render + নিজের frame-check (Gemini-র আগে)
- InstaBox-এ full 1440 frame, **1280×720**, 24fps (v38 ছিল 960×540 — preview না, full res)। md5 মিলিয়ে নামাও।
- Ghost scan: প্রতিটা frame vs আগের/পরের frame-এর গড় — mix হলে fail (v38-এ 30.04s, 39.33s ধরা পড়েছিল)।
- প্রতিটা drawing swap-এর ±3 frame, fall 38.5–42s, run 8–12.5s **24fps-এ** contact sheet করে নিজে দেখো
  (Gemini 1fps দেখে, sub-second ভুল ধরে না)।
- Checklist: seam/gap, বাদ পড়া অংশ (হাত/পা/জুতা/চুল), শুধু speaker-এর মুখ খোলা, পলক, জামা টানা, জুতা frame-এ কাটা, prop হঠাৎ আসা।
- একটাও fail হলে Gemini-তে পাঠাবে না, আগে ঠিক করো।

## 6. Gemini scoring
- নতুন chat; upload `pilot-deform-v39.mp4` + `pilot-deform-v38.mp4` (diff-এর জন্য)।
- `GEMINI-V39-REQUEST.md` লেখো: কী বদলেছে, timestamp, "check 6+ frames/second around every drawing swap
  and 38.5–42 s, 8–12.5 s", "do not count unverified items", "designs are approved, judge animation only"।
- Gemini-র প্রতিটা claim frame দেখে যাচাই করো তারপর ঠিক করো (Gemini আগে ভুল "no blink" বলেছিল,
  আবার ghost ধরেনি)। Score বাড়াতে reviewer-কে বিভ্রান্ত করবে না।

## 7. Tanvir-কে report
Score + breakdown, কী ঠিক হলো (evidence ছবি/timestamp), কোন art lock-এর অপেক্ষায়, কী বাকি, test count।
Commit করো; push-এর আগে Tanvir-এর অনুমতি নাও।
