# পুচুর উল্টা বুঝ — অন্য agent-কে দেওয়ার handoff instruction

তৈরি: 2026-12-15 (Tanvir-এর জন্য IKri)
অবস্থা: v16 শেষ, fix loop OFF, audio OFF, posting PAUSED — Tanvir না বললে কোনোটাই আবার শুরু হবে না।

## 1. কোথায় কী আছে
- Code repo: https://github.com/tanvirnextzen-web/ai-video-tools
  - Cartoon code `cartoon/` folder-এ। v16 পর্যন্ত push হয়েছে, commit `7ba6388` (165 file)।
  - Local repo এখন একটাই: `~/workspace/video-tools` (git repo, branch main)।
    Local commit `c4fd96b` আছে, Tanvir-এর নির্দেশে এখনো push হয়নি — push করার আগে Tanvir-এর অনুমতি লাগবে।
    বাইরে থেকে change এলে `git pull` দিয়ে নেওয়া যাবে।
  - আগে পড়তে হবে: `cartoon/ROADMAP.md`, `cartoon/DEFINITIONS.md`, `cartoon/IMPROVEMENTS.md`
- Assets: `cartoon-assets-library.zip` (115 MB, 432 file) — পুরো `cartoon/assets-library/`
  - characters 48, parts 73, parts-v2 31, candidates 41, expressions 30, face-v2 25,
    mouths 26, mouthless 29, props 29, backgrounds 16, effects 7, eyes 6,
    pose-library 6, sfx 39, clips 2, contact sheet 3, README.md 1
  - সতর্কতা: zip-এ পুরনো `svg-rig` (11) আর `mesh-rig` (8) আছে — SVG rig Tanvir + Gemini
    দুজনেই reject করেছে, ওটা ব্যবহার করা যাবে না। `candidates` pose এখনো lock হয়নি।
- Pilot video: `cartoon/episodes/pilot-synfig/pilot-v16.mp4` — 60s, 1280×720, 24fps,
  silent track only (audio যোগ করা হয়নি), publish/post করা হয়নি।

## 2. কী বানাতে চাই — requirement ও target
- Series: **পুচুর উল্টা বুঝ** — শিমুলপাড়া গ্রাম, আরিফ + পুচু (বিড়াল)।
  পুচু idiom আক্ষরিকভাবে উল্টা বোঝে, আরিফ শেখায়/রাগে।
  Catchphrase: “সোজাসুজি বুঝলে কি আর পুচু হতাম?!”
- Unique style, কারো copy না। Comedy first — হাসির হতেই হবে।
- Target audience: Bangladeshi parents 25–44 + kids 5–12।
- সব Bangladeshi Bangla — dialogue, subtitle, title, caption, Page name।
  TTS-এর জন্য সংখ্যা Bangla শব্দে।
- FB episode 50–55s vertical 9:16; YouTube landscape 16:9, আলাদা edit + thumbnail।
- Locked 9 character (পুচু, আরিফ, মা, ভুলু, রাসেল, মিতু, রহিম দাদু, করিম চাচা, মিনি),
  locked background/prop/branding — approval ছাড়া change করা যাবে না।
  মিনি শুধু মাঝে মাঝে surprise guest, সব video-তে না।
- Model sheet format: Tanvir-এর দেওয়া demo হুবহু copy, নিজের creativity না।
  আগে দেখাতে হবে, Tanvir বললে তবেই lock + পুরনো reference replace।
  শুধু যেটা নাম করে বলবে সেটাই change, বাকি as-is।
- Story formula: hook প্রথম 2–3s, want vs obstacle, rule of three (escalating),
  visual gag আগে dialogue পরে, প্রতি line 5–8 শব্দ, max 2–3 character frame-এ,
  max 2 speaking, তৃতীয়জন react করবে (statue না), moral lecture না, tag punchline শেষে।
  A/B vote ending নেই। প্রতি episode-এ hidden paw-print।
- Real movement চাই — static image নাড়ানো মনে হলে চলবে না।
  অন্য AI-র উপর নির্ভর না করে, নিজে চালানো যায় এমন tech দিয়ে বানাতে হবে।
- Quality target: প্রথমে Gemini visual score 90+, পরে Tanvir target 98 করেছে।
  বর্তমান: **78/100 plateau** (v11–v16: 78, 76, 77, 77, 78, 78)।

## 3. Reference — engine কোন cartoon-এর মতো হবে
- **Tom & Jerry / Oggy** — smooth slapstick, visual gag, chase, proper movement
- **Motu Patlu / Gopal Bhar** — desi comedy timing, character-এর flaw থেকে গল্প
- **Samima Sraboni / Sifat Cartoon Store** — Bangla audience-এর হাসি, relatable daily life
- **ChuChuTV Bangla / Chotoonz** — kids-friendly clear acting, বড় expression
- **Make Joke Of** — hook, escalation, tag punchline
মানে: TV cartoon-এর মতো smooth animation + Bangla comedy-র হাসি,
কিন্তু character/world সম্পূর্ণ নিজস্ব।

## 4. Pipeline ও machine
- Pipeline: Synfig rig (`cartoon/synfig/`) + Remotion engine (`cartoon/engine/`)
  + baked timeline (single source)। নতুন episode = নতুন script + shot list;
  engine-এ fix করলে সব future episode সেটা inherit করে।
- Voice (audio এখন OFF, Tanvir বললে তবেই): Google AI Studio
  `gemini-2.5-pro-preview-tts`, per-character single-speaker —
  Puchu=Zephyr, Arif=Puck, Ma=Sulafat, Rasel=Fenrir, Karim Chacha=Orus।
- IKri-র server (VM): প্রায় 1.5 CPU, 6 GB RAM, GPU নেই — ধীর।
  এখানে ছোট কাজ, QA, subtitle, script/prep হয়।
- InstaBox: 4 vCPU, 8 GB RAM, 20 GB disk — VM-এর চেয়ে প্রায় 4–6 গুণ দ্রুত।
  Full render এখানে হয়। সতর্কতা: disk প্রায় 97% full (719 MB free) — render-এর আগে clean লাগবে।
- Parallel ব্যবহার: InstaBox-এ full render চলার সময় VM-এ frame-check, test,
  পরের কাজের prep। Render শেষে download করে md5 মিলিয়ে যাচাই।
- Frame-check + test pass না করে video দেওয়া যাবে না।

## 5. Gemini v16 score breakdown (78/100, visual only)
- Rig/joints: 75
- Motion: 77
- Expressions: 75
- Props: 77
- Shadows: 76
- Composition/camera: 82
- Polish: 78

Gemini-র ranked সমস্যা (নিজের পাওয়া সমস্যার সাথে মেলানোর জন্য):
- High: independent secondary lag নেই (কান/লেজ/চুল parent-এর সাথেই নড়ে);
  fall-এ দুই হাত মাটিতে planted না, right arm বাঁকা/উপরে (0:40–0:41.75)
- High: mid-scene prop spawn — stone 0:17, ball 0:40.5 হঠাৎ আসে
- Medium-High: part/seam glitch — collar gap 0:03, extra/floating paw-tail 0:04–0:05,
  লম্বা face/mouth 0:10, oversized eyes fall-এ
- Medium: শান্ত মুহূর্তেও toothy grin; parallax প্রায় নেই বললেই চলে
- Gemini-র verdict: deform claim সত্যিকারের deforming rig হিসেবে পড়ে না,
  cutout pose-swap/tilt মনে হয়। 78 plateau-র একমাত্র blocker: true multi-part/
  deforming rig + pose set (proper limb bend, independent secondary, grounded fall)।
- খেয়াল রাখতে হবে: Gemini প্রায় 1–2 fps sample করে দেখে, তাই timestamp/score
  এক AI reviewer-এর বিচার — claim validate করে নিতে হবে, blindly follow করা যাবে না।

## 6. কঠিন নিয়ম
- Posting approval ছাড়া না। এখন posting PAUSED।
- Audio generate/add করা যাবে না — আগে video fix, Tanvir বললে তবেই audio।
- Fix loop v16-এর পর OFF — Tanvir-এর নতুন go-ahead ছাড়া v17 শুরু না।
- Project code কোনো third party-তে data পাঠাবে না; telemetry/tracking off রাখতে হবে।
- Bangla subtitle শুধু Remotion/HyperFrames দিয়ে, ffmpeg drawtext দিয়ে না (conjunct ভাঙে)।
- যা verify হয়নি তা success/done বলে report করা যাবে না।
