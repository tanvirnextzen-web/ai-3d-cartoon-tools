# MODEL-SPEC: hand-made Blender character models

This is for whoever models the cast by hand in Blender (IKri). It covers what a model
file must contain so the episode pipeline (animate.py, lip-sync, QC, render) uses it
automatically. Each character's procedural model stays as the fallback.

**Goal look:** smooth, soft, feature-film style. Character identity is LOCKED, so do
not redesign anyone. Colours, outfit, hair and proportions come from the model sheet:
`cartoon/characters/profile/<id>/` (PROFILE.md, front/left/right/back .svg). The big
chibi head stays. Reference pictures shown by Tanvir are for the *rendering style* only.
Never copy stock models, textures or pictures into a model.

Character ids: `puchu arif rahim-dadu mitu ma rasel karim-chacha bhulu mini`.
Kind: Puchu, Bhulu and Mini are `quadruped`; the people are `biped`.

## 1. Workflow
1. Make the template (on the machine with Blender; light, no rendering):
   `blender -b --factory-startup --offline-mode --python-exit-code 1 -P blender/make_model_template.py -- --who arif`
   This writes `assets3d/arif/arif_template.blend`:
   - collection `arif` holds the joint markers `J_*`, already placed on the current model;
   - collection `REFERENCE_arif` holds the current model as a size and pose guide (not rendered).
2. Model in collection `arif`, over the reference. Move every `J_*` marker onto your model's
   joint (section 4). You may delete `REFERENCE_arif` at the end.
3. Save as **`assets3d/arif/arif.blend`**. Pack textures (File > External Data > Pack Resources).
4. Check it: `blender -b ... -P blender/validate_model.py -- --who arif`, and fix every FAIL.
5. Render the approval sheets: `blender -b ... -P blender/cast_sheet.py -- --who arif --out renders/cast_v2`.
   They now show the hand-made model.
6. Tanvir approves, or gives a fix list. Keep each approved file as the fallback
   (`arif_v1_approved.blend`), and never overwrite it to try a bolder change.

`assets3d/` is gitignored: .blend files are large and the repo is public. Back them up
on the Home PC. For Kaggle, upload them as a private Dataset and point `CARTOON_ASSETS`
at its folder.

## 2. Scene rules
- Units: metres, Z up. **The character faces −Y**, so Blender's Front view (numpad 1) shows the face.
  The character's LEFT side (`*_L`) is at **+X**.
- Feet (or paws) stand on z = 0, and the character is centred on x = 0, y ≈ 0.
- Same size as the template reference (Arif ≈ 1.4 m including hair, Puchu ≈ 1.3 m to the ear tips).
- Rest pose:
  - people: standing straight, arms hanging down, relaxed, 10–15° away from the body,
    palms towards the body, legs straight, feet flat;
  - animals: standing on all fours as in the template.
- Apply all object transforms (Ctrl+A → All Transforms) before saving.
- No armature is needed: the pipeline builds its own from the markers and ignores yours.

## 3. Meshes
- **Body:** one smooth, closed mesh (or a few). These are skinned automatically to the
  bones (bone heat). Watertight meshes with no self-overlaps skin best. If you weight-paint
  yourself, name the vertex groups exactly like the bones (section 5); the pipeline then
  uses your weights.
- **Eyes:** one object per eyeball, named `<id>_eye_L` and `<id>_eye_R`.
  - Each is a sphere centred exactly on `J_eye_L` / `J_eye_R`, with iris and pupil on it.
  - The eyeball rotates around that centre to look around.
  - Eyelids belong to the face mesh (see the `blink` shape key), **or** are two shells
    named `<id>_lid_L` / `<id>_lid_R`: spherical caps around the eyeball, saved open, with
    the custom property `lid_open` = the angle (radians) they turn by to close. The
    pipeline then adds lid bones and turns them for blink and the expressions, like the
    procedural people. `import_ai_mesh.py` makes them this way.
- **Rigid pieces** (hair clumps that shouldn't bend, glasses, cap, walking stick, cup):
  add the custom property `bone` = the bone name (e.g. `head`, `hand_R`). The piece
  then follows that bone rigidly.
- **Budget:** about 60k triangles per character (Eevee speed); subdivision modifiers are allowed.
- **Materials:** your own, made in Blender (Principled BSDF: soft skin with a little
  subsurface, fur with sheen, glossy eyes). No ink outline.

## 4. Joint markers (empties named exactly like this)
Put each marker at the **centre of the joint**, inside the mesh.

**biped:**
| marker | place |
|---|---|
| `J_hips` | pelvis centre, at hip-joint height |
| `J_neck` | base of the skull, where the head turns |
| `J_head_top` | top of the skull (under the hair) |
| `J_mouth` | centre of the closed mouth, on the skin surface |
| `J_eye_L`, `J_eye_R` | eyeball centres |
| `J_shoulder_*`, `J_elbow_*`, `J_wrist_*` | arm joints |
| `J_hand_tip_*` | middle fingertip (optional) |
| `J_hip_*`, `J_knee_*`, `J_ankle_*` | leg joints |
| `J_toe_*` | toe tip, on the ground |

**quadruped:**
| marker | place |
|---|---|
| `J_body` | chest/belly centre |
| `J_neck` | base of the skull |
| `J_head_top` | top of the skull |
| `J_mouth` | centre of the closed mouth, on the surface |
| `J_eye_L`, `J_eye_R` | eyeball centres |
| `J_leg_FL/FR/BL/BR` | shoulder and hip joints |
| `J_knee_FL/FR/BL/BR` | knees and elbows |
| `J_ankle_FL/FR/BL/BR` | bottom of the paw |
| `J_ear_*`, `J_ear_tip_*` | ear base and tip (optional; gives ear acting) |
| `J_tail_0` … `J_tail_4` | 5 points from the tail root to the tip (optional; gives tail acting) |

## 5. Bones the pipeline builds (for weight painting or `bone`)
- **biped:** `root, hips, spine, head, eye_L/R, arm_L/R, forearm_L/R, hand_L/R, leg_L/R, shin_L/R, foot_L/R`
- **quadruped:** `root, body, head, eye_L/R, ear_L/R, tail_1..4, leg_FL/FR/BL/BR, shin_FL/FR/BL/BR`

`root` and the eye bones don't deform the body.

## 6. Shape keys (on the face/body mesh, names exact, all 0 → 1)
Brows and the mouth can be separate meshes; any mesh carrying a key with one of these
names is driven by it.

**Expressions** (whole face: brows, eyelids, cheeks, mouth corners). People need all
five; the animals need the first four (`angry` optional):

| key | look |
|---|---|
| `happy` | smile, cheeks up, eyes a little narrowed but open |
| `sad` | inner brows up, upper lids half down, mouth corners down |
| `scared` | brows up and together, eyes wide, mouth tense and a little open |
| `surprised` | brows high, eyes wide, small round open mouth |
| `angry` | brows down and in, mouth tight |

**Blink:** `blink`, with both eyes fully closed: the lids follow the eyeball and the
lash line shows. Alternatively use `blink_L` + `blink_R`, or the eyelid shells of section 3.

**Lip-sync** (Rhubarb mouth shapes; rest = all zero):

| key | sound | shape |
|---|---|---|
| `mouth_A` | M B P | lips pressed closed |
| `mouth_B` | most consonants, EE | slightly open, teeth close |
| `mouth_C` | EH, AE | open |
| `mouth_D` | AA | wide open |
| `mouth_E` | AO, ER | slightly rounded, open |
| `mouth_F` | UW, OW, W | small puckered round |
| `mouth_G` | F, V | upper teeth on the lower lip |
| `mouth_H` | L | open, tongue up behind the teeth |

Keys are added together, so test the combinations: `happy` + `mouth_D`, `sad` + `mouth_C`,
and `blink` + `happy` must still look right.

Eye direction needs no key: the eyeballs rotate.

## 7. What validate_model.py checks
It checks:
- collection name;
- all required markers;
- all required shape keys;
- feet on z = 0;
- height 0.4–2.4 m;
- facing −Y;
- left at +X;
- applied scale;
- packed images;
- that the rig builds;
- that every skinned vertex is moved by some bone;
- stress poses (arms up, walk, head turn): skin that tears or crushes is reported with the
  bones where it happens (WARN).

When a mesh has no weights of its own, the pipeline uses Blender's automatic weights and
tidies them: for people the head moves as one piece above the neck (no cheek pulled by an
arm), at most 4 bones per vertex, tiny weights dropped. Weight paint by hand to override.

FAIL means it must be fixed; WARN means it should be.

## 8. AI image-to-3D route (alternative to modelling by hand)
`blender/import_ai_mesh.py` turns an AI shape (TripoSG .glb, made from one front picture)
into a model file that follows this spec: colours, eyes, eyelid shells, brows+mouth with all
shape keys and the joint markers come from the procedural model of the same character, lined
up part by part. Steps, licences and tuning: `kaggle/triposg_notes.md`. People only for now.
