#!/usr/bin/env bash
# run_all_tests.sh: run every 3D test in ONE Kaggle GPU session (EXPERIMENTS ONLY).
#
# Usage (notebook cell, from the repo root, after setup_blender.sh):
#   !bash kaggle/run_all_tests.sh
# Options (env vars):
#   OUT=/kaggle/working/out_soft  where results go (Colab: /content/out_soft)
#   PILOT=reel                reel = pilot Reel cut at test quality | skip | both
#   PILOT_SAMPLES=8           Eevee samples for the pilot render
#   CARTOON_QUALITY=draft     speed preset: draft | normal (default) | final (blender/README.md)
#   STYLE=toon                render the old cel look instead of the default soft film
#                             look; results go to out/ (soft: out_soft/) to compare both
#   ONLY="puchu cast"         run only these stages
#                             (gl models puchu clip anatomy cast set dialogue pilot)
#                             anatomy = Puchu's anatomy build (UPGRADE-SOFT P7): sheets + 5 s clip
#   CARTOON_DENSITY=0.5       ground-cover scatter amount (default from the quality preset)
#   CARTOON_ASSETS=/kaggle/input/<dataset>/assets3d   hand-made models (blender/MODEL-SPEC.md);
#                             when present they replace the procedural cast everywhere
#
# Also runs on Google Colab (T4): results then go under /content.
# Each stage writes OUT/logs/<stage>.log. A failing stage is recorded and the script
# moves on to the next one. OUT/SUMMARY.md lists PASS/FAIL for every stage, with times
# and the last error lines. At the end everything except raw frames is zipped to
# /kaggle/working/outputs_<style>.zip. DOWNLOAD IT before stopping the session (backup rule).
# Never posts or uploads anything. Kaggle = experiments only, never Page production.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
STYLE="${STYLE:-soft}"
export CARTOON_STYLE="$STYLE"            # read by blender/common.py
if [ -d /kaggle/working ]; then BASE=/kaggle/working; elif [ -d /content ]; then BASE=/content; else BASE="$ROOT/renders"; fi
if [ "$STYLE" = soft ]; then OUT="${OUT:-$BASE/out_soft}"; else OUT="${OUT:-$BASE/out}"; fi
PILOT="${PILOT:-reel}"
PILOT_SAMPLES="${PILOT_SAMPLES:-8}"
ONLY="${ONLY:-gl models puchu clip anatomy cast set dialogue pilot}"
FONTS="/usr/share/fonts/truetype/noto"
BL_REAL="$(command -v blender || echo /opt/blender/blender)"
mkdir -p "$OUT/logs"
SUM="$OUT/SUMMARY.md"
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1

want() { [[ " $ONLY " == *" $1 "* ]]; }

{
  echo "# 3D test run: $(date -u '+%Y-%m-%d %H:%M UTC')"
  echo
  echo "- style: $STYLE"
  echo "- commit: $(git rev-parse --short HEAD 2>/dev/null || echo '?') ($(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?'))"
  echo "- blender: $("$BL_REAL" --version 2>/dev/null | head -n1)"
  echo "- gpu: $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | paste -sd, - || echo none)"
  echo "- node: $(node --version 2>/dev/null || echo MISSING) | ffmpeg: $(ffmpeg -version 2>/dev/null | head -n1 | cut -d' ' -f3)"
  echo
  echo "| stage | result | seconds | check |"
  echo "|---|---|---|---|"
} > "$SUM"
FAILS=()

# stage NAME EXPECTED_FILE CMD... : runs CMD, PASS only if exit 0 AND the file exists
stage() {
  local name="$1" expect="$2"; shift 2
  local log="$OUT/logs/$name.log" t0=$SECONDS rc res
  echo "== [$name] $(date -u +%H:%M:%S) =="
  "$@" > "$log" 2>&1; rc=$?
  if [ $rc -eq 0 ] && { [ -z "$expect" ] || [ -s "$expect" ]; }; then res=PASS; else res=FAIL; [[ $name == gl_* ]] || FAILS+=("$name"); fi
  echo "| $name | $res | $((SECONDS - t0)) | ${expect#$OUT/} (exit $rc) |" >> "$SUM"
  echo "   -> $res (exit $rc, $((SECONDS - t0)) s)"
  if [ $res = FAIL ]; then
    { echo; echo "<details><summary>$name: last error lines</summary>"; echo; echo '```';
      grep -iE "error|traceback|exception|fail" "$log" | tail -n 15; echo '---'; tail -n 25 "$log";
      echo '```'; echo "</details>"; echo; } >> "$OUT/ERRORS.md"
  fi
}

# --- 1. GL context. Try, in order: NVIDIA EGL (GPU), default EGL, xvfb (always CPU).
# The first that renders AND is not llvmpipe wins; else the first that renders at all.
# A wrapper script keeps the choice for every later stage.
BL=/usr/local/bin/blender-run
BARGS=(-b --factory-startup --offline-mode --python-exit-code 1)
NV_JSON=/usr/share/glvnd/egl_vendor.d/10_nvidia.json
wrap() { printf '#!/usr/bin/env bash\n%bexec %s"%s" "$@"\n' "$1" "$2" "$BL_REAL" > "$BL"; chmod +x "$BL"; }
renderer() { grep -o 'gpu=.*  engine' "$OUT/logs/$1.log" 2>/dev/null | sed 's/gpu=//; s/  engine//' | tail -n1; }
if want gl || [ ! -x "$BL" ]; then
  CHOSEN=""; FALLBACK=""
  for mode in gl_nvidia gl_default gl_xvfb; do
    case $mode in
      gl_nvidia) [ -f "$NV_JSON" ] || continue
                 wrap "export __EGL_VENDOR_LIBRARY_FILENAMES=$NV_JSON\n" "" ;;
      gl_default) wrap "" "" ;;
      gl_xvfb)   wrap "" 'xvfb-run -a -s "-screen 0 1920x1920x24" ' ;;
    esac
    rm -f "$OUT/test_frame.png"
    stage "$mode" "$OUT/test_frame.png" "$BL" "${BARGS[@]}" -P blender/common.py -- --out "$OUT/test_frame.png"
    R="$(renderer "$mode")"
    echo "   renderer: ${R:-?}"
    [ -s "$OUT/test_frame.png" ] || continue
    [ -z "$FALLBACK" ] && FALLBACK="$mode" && cp "$BL" "$BL.fallback"
    if ! echo "$R" | grep -qi 'llvmpipe\|softpipe\|swrast'; then CHOSEN="$mode"; break; fi
  done
  if [ -z "$CHOSEN" ] && [ -n "$FALLBACK" ]; then cp "$BL.fallback" "$BL"; CHOSEN="$FALLBACK (CPU)"; fi
  [ -z "$CHOSEN" ] && FAILS+=("gl(no mode rendered)")
  R="$(renderer "${CHOSEN%% *}")"
  {
    echo "- blender wrapper: $CHOSEN"
    echo "- **renderer: ${R:-unknown}**"
    echo "$R" | grep -qi 'llvmpipe\|softpipe\|swrast' && \
      echo "- **WARNING: Eevee is on the CPU (software GL), not the T4.** Times are not GPU times. Send logs/gl_*.log."
  } >> "$SUM.head"
fi

# --- 1b. Hand-made models (MODEL-SPEC.md): validate every model file that exists
if want models; then
  ADIR="${CARTOON_ASSETS:-$ROOT/assets3d}"
  if ls "$ADIR"/*/*.blend >/dev/null 2>&1; then
    stage models "$OUT/validate" "$BL" "${BARGS[@]}" -P blender/validate_model.py -- --who all --out "$OUT/validate"
  else
    echo "| models | skip | - | no hand-made models in $ADIR (procedural cast used) |" >> "$SUM"
  fi
fi

# --- 2. Puchu approval stills (1.3) and the 5 s clip + sec/frame report (1.4)
want puchu && stage puchu "$OUT/puchu/puchu_turnaround.png" \
  "$BL" "${BARGS[@]}" -P blender/puchu_model.py -- --out "$OUT/puchu"
want clip && stage clip "$OUT/puchu_test/puchu_test.mp4" \
  "$BL" "${BARGS[@]}" -P blender/render_test.py -- --out "$OUT/puchu_test"
# --- 2b. Puchu anatomy build (P7, draft for Tanvir): same stills + clip, chibi stays default
if want anatomy; then
  stage puchu_anatomy "$OUT/puchu_anatomy/puchu_turnaround.png" \
    "$BL" "${BARGS[@]}" -P blender/puchu_model.py -- --puchu anatomy --out "$OUT/puchu_anatomy"
  stage clip_anatomy "$OUT/puchu_anatomy_test/puchu_test.mp4" \
    "$BL" "${BARGS[@]}" -P blender/render_test.py -- --puchu anatomy --out "$OUT/puchu_anatomy_test"
fi

# --- 3. Cast sheets (2.1): one stage per character, so a crash in one doesn't hide the rest
if want cast; then
  for who in arif rahim-dadu mitu ma rasel karim-chacha bhulu mini; do
    stage "cast_$who" "$OUT/cast/$who/turnaround.png" \
      "$BL" "${BARGS[@]}" -P blender/cast_sheet.py -- --who "$who" --out "$OUT/cast"
  done
fi

# --- 4. Shimulpara set stills (2.2)
want set && stage set "$OUT/set/set_sheet.png" \
  "$BL" "${BARGS[@]}" -P blender/sets/shimulpara.py -- --out "$OUT/set"

# --- 5. 15 s two-character dialogue test (2.3), placeholder audio, full pipeline incl. QC
latest() { ls -d "episodes/$1/build"/v* 2>/dev/null | sort | tail -n1; }
keep() {  # copy a build version into OUT without raw frames
  local src="$1" dst="$OUT/episodes/$2"; [ -n "$src" ] || return 0
  rm -rf "$dst"; mkdir -p "$dst"; cp -a "$src/." "$dst/"; find "$dst" -name 'f_*.png' -delete
}
if want dialogue; then
  stage dialogue "" python pipeline/make_episode_3d.py episodes/test-dialogue --cuts yt \
    --blender "$BL" --samples 8 --fonts-dir "$FONTS"
  keep "$(latest test-dialogue)" test-dialogue
  [ -s "$OUT/episodes/test-dialogue/yt/final.mp4" ] || { FAILS+=("dialogue_final"); echo "| dialogue_final | FAIL | - | yt/final.mp4 missing |" >> "$SUM"; }
fi

# --- 6. Pilot (3.1–3.4), at test quality only. Dry run first (timeline + subs), then render.
if want pilot && [ "$PILOT" != skip ]; then
  stage pilot_dry "" python pipeline/make_episode_3d.py episodes/pilot-3d --skip-render --fonts-dir "$FONTS"
  CUTS=reel; [ "$PILOT" = both ] && CUTS=reel,yt
  stage pilot "" python pipeline/make_episode_3d.py episodes/pilot-3d --cuts "$CUTS" \
    --blender "$BL" --samples "$PILOT_SAMPLES" --fonts-dir "$FONTS"
  keep "$(latest pilot-3d)" pilot-3d
  [ -s "$OUT/episodes/pilot-3d/reel/final.mp4" ] || { FAILS+=("pilot_final"); echo "| pilot_final | FAIL | - | reel/final.mp4 missing |" >> "$SUM"; }
fi

# --- 7. Report + backup zip (raw frames left out: they are rebuildable and large)
{
  [ -f "$SUM.head" ] && { echo; echo "## GL / renderer"; cat "$SUM.head"; rm -f "$SUM.head"; }
  echo
  if [ ${#FAILS[@]} -eq 0 ]; then echo "**All stages PASS.** Still look at every sheet/video by eye; PASS only means the file was made."
  else echo "**FAILED: ${FAILS[*]}**. See ERRORS.md and logs/<stage>.log. Send them to the coding agent."; fi
  [ -f "$OUT/puchu_test/report.md" ] && { echo; echo "## Speed (render_test)"; cat "$OUT/puchu_test/report.md"; }
  [ -f "$OUT/puchu_anatomy_test/report.md" ] && { echo; cat "$OUT/puchu_anatomy_test/report.md"; }
  [ -f "$OUT/set/set_stats.txt" ] && { echo; echo "## Set budget (polygons, sec/still)"; echo '```'; cat "$OUT/set/set_stats.txt"; echo '```'; }
} >> "$SUM"
ZIP="outputs_${STYLE}.zip"
cd "$OUT/.." && rm -f "$ZIP" && zip -qr "$ZIP" "$(basename "$OUT")" -x '*/frames/*' '*/f_*.png'
echo
cat "$SUM"
echo
echo "BACKUP: download $(pwd)/$ZIP ($(du -h "$ZIP" | cut -f1)) NOW, then stop the session."
