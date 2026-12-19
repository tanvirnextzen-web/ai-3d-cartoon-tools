#!/usr/bin/env bash
# setup_triposg.sh — TripoSG (image -> 3D shape) in a Colab/Kaggle GPU session, RMBG-free.
#
# Usage (notebook cell):   !bash kaggle/setup_triposg.sh
#   TRIPOSG_DIR     where to clone (default /content/TripoSG on Colab, /kaggle/temp/TripoSG on Kaggle)
#   TRIPOSG_COMMIT  pin a commit; else the one recorded in the cache, else the newest
#   TRIPOSG_PINS    package versions TripoSG works with (default below; Muse-tested pair)
#   CARTOON_CACHE   folder that survives the session (Google Drive / Kaggle Dataset):
#                   pip downloads, model weights and the pinned commit are kept there,
#                   so later sessions skip most downloads. See kaggle/colab_fast_setup.md.
#
# Licences: TripoSG is MIT (checked below on every run). BRIA RMBG-1.4 is non-commercial,
# so patch_triposg_no_rmbg.py stops TripoSG from downloading or loading it; give TripoSG
# an RGBA picture from prep_rgba.py. Experiments only (plan rule 2).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
CACHE="${CARTOON_CACHE:-}"
# Colab first: some Colab images also have a /kaggle folder
if [ -d /content ]; then DEF_DIR=/content/TripoSG
elif [ -d /kaggle ]; then DEF_DIR=/kaggle/temp/TripoSG
else DEF_DIR="$HOME/TripoSG"; fi
DIR="${TRIPOSG_DIR:-$DEF_DIR}"
WRITABLE=0
if [ -n "$CACHE" ] && mkdir -p "$CACHE" 2>/dev/null && [ -w "$CACHE" ]; then WRITABLE=1; fi

echo "== TripoSG code =="
if [ ! -d "$DIR/.git" ]; then
  git clone -q https://github.com/VAST-AI-Research/TripoSG.git "$DIR"
fi
COMMIT="${TRIPOSG_COMMIT:-}"
if [ -z "$COMMIT" ] && [ -n "$CACHE" ] && [ -s "$CACHE/triposg_commit.txt" ]; then
  COMMIT="$(cat "$CACHE/triposg_commit.txt")"
fi
if [ -n "$COMMIT" ]; then
  git -C "$DIR" fetch -q origin "$COMMIT" 2>/dev/null || true
  git -C "$DIR" checkout -q "$COMMIT"
fi
COMMIT="$(git -C "$DIR" rev-parse HEAD)"
echo "   commit $COMMIT   (write this in the report)"
[ "$WRITABLE" = 1 ] && echo "$COMMIT" > "$CACHE/triposg_commit.txt"

head -n 1 "$DIR/LICENSE" | grep -q "MIT License" \
  || { echo "STOP: TripoSG LICENSE is no longer MIT. Read $DIR/LICENSE and tell Tanvir."; exit 1; }
echo "   licence: MIT"

echo "== python packages =="
if [ -n "$CACHE" ]; then
  if [ "$WRITABLE" = 1 ]; then export PIP_CACHE_DIR="$CACHE/pip"; mkdir -p "$PIP_CACHE_DIR"
  else export PIP_FIND_LINKS="$CACHE/pip-wheels"; fi
fi
# TripoSG pins numpy==1.22.3, which has no wheel for Colab's Python and fails to build:
# keep the session's own numpy (and torch, not listed). diso compiles a CUDA extension
# against the installed torch, so it is built without pip's isolated build env.
# Newer diffusers dropped diffusers.models.normalization.LayerNorm, which TripoSG imports:
# pin the pair that worked in Muse's own run. pip picks matching versions of the rest.
PINS="${TRIPOSG_PINS:-diffusers==0.32.2 transformers==4.49.0}"
REQ="$(mktemp)"; CON="$(mktemp)"
sed 's/#.*//' "$DIR/requirements.txt" | grep -v -E '^\s*(numpy|diso)\b' | grep -v -E '^\s*$' > "$REQ"
printf '%s\n' $PINS > "$CON"
echo "   pins: $PINS"
pip install -q -r "$REQ" -c "$CON"
rm -f "$CON"
pip install -q --no-build-isolation diso
rm -f "$REQ"
python - <<'PY'
import importlib
for m in ("numpy", "torch", "diso", "pymeshlab", "trimesh", "diffusers", "transformers", "peft"):
    mod = importlib.import_module(m)
    print(f"   {m} {getattr(mod, '__version__', 'ok')}")
from diffusers.models.normalization import FP32LayerNorm, LayerNorm  # noqa: F401  (TripoSG needs these)
import torch
assert torch.cuda.is_available(), "no CUDA GPU in this session"
PY

echo "== model weights =="
mkdir -p "$DIR/pretrained_weights"
if [ -n "$CACHE" ]; then
  if [ "$WRITABLE" = 1 ]; then
    mkdir -p "$CACHE/triposg_weights"
    # weights live in the cache; TripoSG finds them through this link and skips the download
    if [ ! -L "$DIR/pretrained_weights/TripoSG" ]; then
      rm -rf "$DIR/pretrained_weights/TripoSG"
      ln -s "$CACHE/triposg_weights" "$DIR/pretrained_weights/TripoSG"
    fi
  elif [ -d "$CACHE/triposg_weights" ]; then  # read-only cache (Kaggle Dataset): copy
    [ -d "$DIR/pretrained_weights/TripoSG" ] || cp -r "$CACHE/triposg_weights" "$DIR/pretrained_weights/TripoSG"
  fi
fi

echo "== RMBG off =="
python "$HERE/patch_triposg_no_rmbg.py" "$DIR"
rm -rf "$DIR/pretrained_weights/RMBG-1.4"

command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,memory.total --format=csv || echo "no GPU?"
cat <<EOF

TripoSG is in: $DIR
Ready. Next (kaggle/triposg_notes.md):
  python $HERE/prep_rgba.py front.png front_rgba.png
  cd $DIR && python -m scripts.inference_triposg --image-input front_rgba.png --output-path arif_triposg.glb --seed 42
The first run downloads the weights (into the cache when CARTOON_CACHE is set).
EOF
