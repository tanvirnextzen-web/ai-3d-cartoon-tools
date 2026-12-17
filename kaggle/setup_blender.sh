#!/usr/bin/env bash
# setup_blender.sh — install headless Blender in a Kaggle GPU session (EXPERIMENTS ONLY).
#
# Kaggle terms: personal, non-commercial; server farming = abuse. Use for render
# speed / ML experiments only, never for regular Page production renders.
# TPU sessions cannot run Blender. GPU session = 2x T4, ~30 h/week quota, and the
# session disk is wiped on close: download outputs + push code before you stop.
#
# Usage (notebook cell):   !bash kaggle/setup_blender.sh
# Then:                    !/opt/blender/blender --version
#
# Installs to /opt/blender (NOT /kaggle/working, which is saved as notebook
# output and would bloat it). Verifies the official SHA-256 before unpacking.
# No telemetry: Blender runs with --offline-mode and --factory-startup.
set -euo pipefail

BLENDER_SERIES="${BLENDER_SERIES:-4.5}"
BLENDER_VERSION="${BLENDER_VERSION:-4.5.9}"     # LTS, same version as the Home PC route
DEST="${BLENDER_DEST:-/opt/blender}"
BASE="https://download.blender.org/release/Blender${BLENDER_SERIES}"
TARBALL="blender-${BLENDER_VERSION}-linux-x64.tar.xz"
WORK="$(mktemp -d)"

echo "== system libs Blender needs headless =="
if command -v apt-get >/dev/null 2>&1; then
  SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
  $SUDO apt-get update -qq
  $SUDO apt-get install -y -qq --no-install-recommends \
    libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 \
    libgl1 libegl1 libglu1-mesa xz-utils xvfb ffmpeg zip fonts-noto-core >/dev/null
fi

if [ -x "$DEST/blender" ] && "$DEST/blender" --version 2>/dev/null | grep -q "$BLENDER_VERSION"; then
  echo "== Blender $BLENDER_VERSION already installed at $DEST =="
else
  echo "== download $TARBALL =="
  curl -fsSL -o "$WORK/$TARBALL" "$BASE/$TARBALL"
  curl -fsSL -o "$WORK/sums.sha256" "$BASE/blender-${BLENDER_VERSION}.sha256"
  echo "== verify sha256 =="
  (cd "$WORK" && tr -d '\r' < sums.sha256 \
     | awk -v f="$TARBALL" '$2==f || $2==("*" f) {print $1 "  " f; n++} END {exit n?0:1}' \
     | sha256sum -c -)
  echo "== unpack to $DEST =="
  rm -rf "$DEST"
  mkdir -p "$DEST"
  tar -xJf "$WORK/$TARBALL" -C "$DEST" --strip-components=1
fi

# Node >= 18 for cartoon/tools/gen-audio.mjs (uses node: imports; Ubuntu's apt node is too old)
NODE_VERSION="${NODE_VERSION:-20.18.1}"
if ! command -v node >/dev/null 2>&1 || [ "$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)" -lt 18 ]; then
  echo "== install Node $NODE_VERSION =="
  NT="node-v${NODE_VERSION}-linux-x64.tar.xz"
  curl -fsSL -o "$WORK/$NT" "https://nodejs.org/dist/v${NODE_VERSION}/$NT"
  curl -fsSL -o "$WORK/node.sums" "https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt"
  (cd "$WORK" && awk -v f="$NT" '$2==f {print $1 "  " f; n++} END {exit n?0:1}' node.sums | sha256sum -c -)
  rm -rf /opt/node && mkdir -p /opt/node
  tar -xJf "$WORK/$NT" -C /opt/node --strip-components=1
  ln -sf /opt/node/bin/node /usr/local/bin/node
fi
node --version

rm -rf "$WORK"
ln -sf "$DEST/blender" /usr/local/bin/blender 2>/dev/null || true

echo "== blender --version =="
"$DEST/blender" --version | head -n 2

echo "== GPU (informational) =="
command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,memory.total --format=csv || echo "no nvidia-smi (CPU/TPU session?)"

cat <<'EOF'

Next (see kaggle/notebook_notes.md):
  # Eevee needs an OpenGL/EGL context. Try plain background first:
  blender -b --factory-startup --offline-mode --python-exit-code 1 -P blender/common.py -- --out /kaggle/working/test_frame.png
  # If Eevee fails to get a GPU context, retry under a virtual display:
  xvfb-run -a -s "-screen 0 1280x1280x24" blender -b --factory-startup --offline-mode --python-exit-code 1 -P blender/common.py -- --out /kaggle/working/test_frame.png
EOF
