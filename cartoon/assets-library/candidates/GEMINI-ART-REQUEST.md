# Gemini art request — production kit for all 9 characters

## Tanvir-এর জন্য: কীভাবে ব্যবহার করবে

1. Gemini chat খোলো, তারপর নিচের **MASTER** message-টা হুবহু paste করে পাঠাও। এটা প্রথমে একবারই পাঠাতে হবে।
2. এরপর প্রতিটা চরিত্রের জন্য:
   - ওই চরিত্রের **দুইটা reference ছবি attach** করো:
     - locked model sheet: `characters/profile/<char>/model-sheet.webp`, VM-এ আছে
     - locked front ছবি: `cartoon/assets-library/characters/<char>-front.png`
   - তারপর **SHEET S1 … S5** message গুলো একটা একটা করে পাঠাও। প্রতিবার `<CHAR>` আর `<NOTES>` বদলে নিও, নিচের চরিত্র table দেখে।
   - একটা message-এ একটাই sheet চাইবে। সব একসাথে চাইলে quality নেমে যায়।
3. চরিত্রের ক্রম: পুচু → আরিফ → রাসেল → মা → ভুলু → করিম চাচা → মিতু → রহিম দাদু → মিনি।
4. Download করা ছবি রাখবে এই folder-এ:
   `cartoon/assets-library/candidates/gemini-art/<char>/<char>-S1.png` (S2, S3, S4, S5 একইভাবে)
5. কোনো ছবি ভুল এলে, মানে design বদলে গেছে, কাটা পড়েছে, বা লেখা যোগ হয়েছে, তাহলে নিচের **FIX** message দিয়ে শুধু ওই sheet আবার চাও।
6. সব ছবি আসলে আমাকে বলো। আমি এগুলো যাচাই করব:
   - background পরিষ্কারভাবে কাটা যায় কিনা
   - মাপ, রং আর line locked ছবির সাথে মিলছে কিনা
   - কোনো অংশ কাটা পড়েছে কিনা

   তারপর locked ছবির পাশাপাশি তুলনার sheet দেখাব। তুমি lock করলে তবেই engine-এ ব্যবহার করব। Lock-এর আগে কিছুই ব্যবহার হবে না।

Background কেন magenta: এগুলো production-এর জন্য কাটার sheet, model sheet না। Cream background-এ কাটা যায় না, কারণ ভুলুর বুক, মিনির গা আর দাদুর পাঞ্জাবি cream বা সাদা। চরিত্রগুলোর কোথাও খাঁটি magenta নেই, তাই magenta কাটা সহজ।

---

## MASTER (send once, first)

```
You are helping me produce animation assets for my 2D cartoon series "Puchur Ulta Bujh" (Bangladeshi village comedy). The characters are LOCKED: their design is final and approved.

For every image I ask for, follow these rules exactly:

1. COPY THE REFERENCE, DO NOT REDESIGN. Match the attached reference images exactly: proportions, head-to-body ratio, outline thickness and colour, colours, the soft shading style, clothes, patterns, accessories. Do not add, remove or "improve" anything. No new accessories, no new colours, no different art style.
2. BACKGROUND: one flat solid magenta (#FF00FF) over the whole image. No gradient, no floor, no ground shadow, no drop shadow, no texture, no frame, no panels, no grid lines.
3. NO TEXT anywhere in the image: no titles, labels, numbers, arrows or watermarks. Tell me the order of the items in your text reply instead.
4. LAYOUT: items in a clean grid, left to right then top to bottom, with wide magenta gaps between them. No item may touch another item or the image edge. Nothing cropped: every item complete, with all of its outline visible.
5. SAME SCALE: every item in one sheet is drawn at the same scale as the character in the reference. Full-body items all have the same height.
6. Highest resolution you can give. Keep the character's own shading inside the character only.

Reply "ready" and wait. I will send one sheet request at a time.
```

---

## SHEET S1 — face kit

```
Character: <CHAR>. <NOTES>
Make SHEET S1, the FACE KIT, all items front view, at the face size of the attached front reference:
1. The front head with an EMPTY FACE: same head, hair, ears and nose, but the eyes, eyebrows and mouth are removed and filled with the plain skin or fur colour and shading.
2. Eyes as a pair, each set drawn separately: (a) open, neutral (b) half-closed (c) fully closed, lid line (d) wide open, shocked (e) happy, curved closed "^ ^" (f) angry, upper lids lowered (g) sad, outer corners drooping (h) looking left (i) looking right.
3. Eyebrows as a pair, each set drawn separately: (a) neutral (b) raised (c) angry, inner ends down (d) sad, inner ends up (e) one raised, confused. If the character has no eyebrows in the reference, skip this row.
List the item order in your reply.
```

## SHEET S2 — mouth kit (lip-sync)

```
Character: <CHAR>. <NOTES>
Make SHEET S2, the MOUTH KIT for lip-sync. Front view, each mouth drawn alone (no face around it) at exactly the mouth size of the attached front reference, same lip and tongue colours, same outline:
A: closed, lips pressed (M, B, P)
B: slightly open, teeth almost together (K, S, T, EE)
C: open, relaxed (EH, AE)
D: wide open (AA), tongue visible
E: rounded, medium open (AO, ER)
F: small round pucker (OO, W)
G: upper teeth on lower lip (F, V)
H: open with tongue tip up behind teeth (L)
X: resting closed mouth, relaxed (silence)
Also give the same nine mouths in 3/4 view, facing right, as a second row.
List the item order in your reply.
```

## SHEET S3 — full-body expressions

```
Character: <CHAR>. <NOTES>
Make SHEET S3, FULL-BODY EXPRESSIONS, front view, same pose base as the attached front reference, whole body visible from the top of the head (or ears) to the feet, nothing cropped, all the same height:
1 neutral, 2 happy, 3 laughing, 4 angry, 5 shocked, 6 confused, 7 sad, 8 scared.
The face and body language change for each emotion (arms and posture may move); the design, clothes and colours stay exactly the same. Arms must stay fully visible and not cut by the image edge.
List the item order in your reply.
```

## SHEET S4 — turnaround heads + separate body parts (for the rig)

Human (Arif, Rasel, Ma, Mitu, Rahim Dadu, Karim Chacha):
```
Character: <CHAR>. <NOTES>
Make SHEET S4, RIG PARTS. Each part is drawn COMPLETE and SEPARATE, as if it were cut out with the hidden part also drawn: where a part joins another, extend it with a rounded end so the two can overlap without a gap. Same scale as the attached front reference.
Row 1, heads (neutral face, with hair): front, three-quarter facing left, three-quarter facing right, profile facing left, profile facing right.
Row 2, torso with clothes and neck stub, NO arms, NO head, NO legs: front, three-quarter right, profile right.
Row 3, arms with sleeves, separate pieces: left upper arm, left forearm, right upper arm, right forearm.
Row 4, hands, both left and right: open palm, pointing finger, fist, gripping (holding a cup-sized object, without the object).
Row 5, legs with clothes and shoes, separate pieces: left thigh, left shin with foot, right thigh, right shin with foot; plus each foot alone in profile.
List the item order in your reply.
```

Animal (Puchu, Bhulu, Mini):
```
Character: <CHAR>. <NOTES>
Make SHEET S4, RIG PARTS. Each part is drawn COMPLETE and SEPARATE, as if it were cut out with the hidden part also drawn: where a part joins another, extend it with a rounded end so the two can overlap without a gap. Same scale as the attached front reference.
Row 1, heads (neutral face): front, three-quarter facing left, three-quarter facing right, profile facing left, profile facing right.
Row 2, body: front body (chest and belly, no head, no legs, no tail) and side body facing right (no head, no legs, no tail).
Row 3, ears separately (left, right; for front view and for side view).
Row 4, legs separately: front-left, front-right, back-left, back-right, each with its paw, in side view; plus front paws in front view (open, raised waving, fist-like curled).
Row 5, tail separately: straight, S-curved, curled up, tucked down.
List the item order in your reply.
```

## SHEET S5 — walk / run cycle (side view)

Human:
```
Character: <CHAR>. <NOTES>
Make SHEET S5, WALK CYCLE, side view facing RIGHT, full body, nothing cropped, all the same height, the same scale as the attached reference, matching the attached side view.
8 frames of one complete walk cycle with a true opposite-leg stride:
1 contact (right foot forward, heel down), 2 down, 3 passing, 4 up, 5 contact (left foot forward, heel down), 6 down, 7 passing, 8 up.
Arms swing opposite to the legs. Keep the same design, clothes and colours in every frame.
List the item order in your reply.
```

Animal:
```
Character: <CHAR>. <NOTES>
Make SHEET S5, LOCOMOTION, side view facing RIGHT, full body including the whole tail, nothing cropped, same scale as the attached reference, matching the attached side view.
Row 1: 4-frame WALK cycle (diagonal legs move together).
Row 2: 4-frame RUN cycle (gallop: gather, push off, stretch in the air, land).
Row 3: sitting side view, and a jump at its highest point.
Keep the same design, colours and tail in every frame.
List the item order in your reply.
```

## FIX (if an image is wrong)

```
This sheet does not follow the rules: <what is wrong, e.g. the shirt colour changed / item 3 is cropped / there is text / the background is not flat magenta>. Make the same sheet again and fix only that. Copy the attached reference exactly.
```

---

## Character table: what to put in `<CHAR>` and `<NOTES>`

| Order | `<CHAR>` | `<NOTES>` (paste as is) | Folder |
|---|---|---|---|
| 1 | Puchu | Orange tabby cat, white chest and white tail tip, green eyes, pink nose and inner ears. Cartoon cat with no separate eyebrows. EXTRA for S3: add a 9th item, the happy pose waving one paw WITH THE TAIL VISIBLE behind the body, the same tail as in the front reference. | `gemini-art/puchu/` |
| 2 | Arif | 9-year-old boy, curly brown hair, coral T-shirt with yellow stripes, navy shorts, white socks, blue sneakers. | `gemini-art/arif/` |
| 3 | Rasel | 10-year-old boy, backwards cap, green shirt, mischievous grin. | `gemini-art/rasel/` |
| 4 | Ma | Arif's mother, hair in a bun, teal saree with gold border. | `gemini-art/ma/` |
| 5 | Bhulu | Brown village dog, red collar, floppy ears, cream chest and paws. | `gemini-art/bhulu/` |
| 6 | Karim Chacha | Tea-stall owner, green checked shirt, red gamchha on the shoulder, lungi, moustache. | `gemini-art/karim-chacha/` |
| 7 | Mitu | 7-year-old girl, two braids with pink ribbons, yellow frock. | `gemini-art/mitu/` |
| 8 | Rahim Dadu | Elderly man, white beard, round glasses, white panjabi, lungi, walking stick (draw the stick as its own separate item in S4). | `gemini-art/rahim-dadu/` |
| 9 | Mini | Chubby white rabbit, light red eyes, light pink inner ears. | `gemini-art/mini/` |

For the animals, use the **Animal** versions of S4 and S5.

## Engine use (what each sheet unlocks)

- **S1 + S2:** expressions change smoothly, and lip-sync works for all 9 characters. Today only 4 characters have lip-sync, and expression changes are whole-drawing swaps.
- **S3:** uncropped expression drawings. Today Arif's happy, laughing and shocked, and Puchu's angry, confused, shocked and laughing are cropped, so the engine falls back to the front drawing.
- **S4:** heads that turn to 3/4 and profile, and arms that bend freely. Today Arif's front arm is clamped to ±6°.
- **S5:** a true walk with an opposite-leg stride, plus a run and a jump.
- **Puchu S3 item 9:** the happy pose with the tail.
