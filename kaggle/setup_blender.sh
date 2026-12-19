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
#
# Faster repeat sessions: set CARTOON_CACHE to a folder that survives the session
# (Colab: a Google Drive folder; Kaggle: a private Dataset, read-only is fine).
# Downloads (Blender, Node, NVIDIA GL libs, apt packages) are then copied from it
# instead of fetched again, and stored there the first time. Checksums are still
# verified on every run. See kaggle/colab_fast_setup.md.
set -euo pipefail

CACHE="${CARTOON_CACHE:-}"
cache_writable() { [ -n "$CACHE" ] && mkdir -p "$CACHE/dl" 2>/dev/null && [ -w "$CACHE/dl" ]; }
# fetch URL FILE: copy from the cache when there, else download (and keep a copy)
fetch() {
  local url="$1" out="$2" name
  name="$(basename "$out")"
  if [ -n "$CACHE" ] && [ -s "$CACHE/dl/$name" ]; then
    echo "   (cache) $name"
    cp "$CACHE/dl/$name" "$out"
    return 0
  fi
  curl -fsSL -o "$out" "$url" || return 1
  if cache_writable; then cp "$out" "$CACHE/dl/$name" || true; fi
}

BLENDER_SERIES="${BLENDER_SERIES:-4.5}"
BLENDER_VERSION="${BLENDER_VERSION:-4.5.9}"     # LTS, same version as the Home PC route
DEST="${BLENDER_DEST:-/opt/blender}"
BASE="https://download.blender.org/release/Blender${BLENDER_SERIES}"
TARBALL="blender-${BLENDER_VERSION}-linux-x64.tar.xz"
WORK="$(mktemp -d)"

echo "== system libs Blender needs headless =="
if command -v apt-get >/dev/null 2>&1; then
  SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
  PKGS="libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 \
    libgl1 libegl1 libglu1-mesa xz-utils xvfb ffmpeg zip fonts-noto-core"
  APT_OPTS=""
  if cache_writable; then mkdir -p "$CACHE/apt/partial" && APT_OPTS="-o Dir::Cache::archives=$CACHE/apt"; fi
  if dpkg -s $PKGS >/dev/null 2>&1; then
    echo "   already installed"
  # with cached .deb files, try without the slow 'apt-get update' first
  elif ! { [ -n "$APT_OPTS" ] && ls "$CACHE"/apt/*.deb >/dev/null 2>&1 && \
           $SUDO apt-get install -y -qq --no-install-recommends $APT_OPTS $PKGS >/dev/null 2>&1; }; then
    $SUDO apt-get update -qq
    $SUDO apt-get install -y -qq --no-install-recommends $APT_OPTS $PKGS >/dev/null
  fi
fi

if [ -x "$DEST/blender" ] && "$DEST/blender" --version 2>/dev/null | grep -q "$BLENDER_VERSION"; then
  echo "== Blender $BLENDER_VERSION already installed at $DEST =="
else
  echo "== download $TARBALL =="
  fetch "$BASE/$TARBALL" "$WORK/$TARBALL"
  fetch "$BASE/blender-${BLENDER_VERSION}.sha256" "$WORK/blender-${BLENDER_VERSION}.sha256"
  cp "$WORK/blender-${BLENDER_VERSION}.sha256" "$WORK/sums.sha256"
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
  fetch "https://nodejs.org/dist/v${NODE_VERSION}/$NT" "$WORK/$NT"
  fetch "https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt" "$WORK/node-v${NODE_VERSION}.sums"
  (cd "$WORK" && awk -v f="$NT" '$2==f {print $1 "  " f; n++} END {exit n?0:1}' "node-v${NODE_VERSION}.sums" | sha256sum -c -)
  rm -rf /opt/node && mkdir -p /opt/node
  tar -xJf "$WORK/$NT" -C /opt/node --strip-components=1
  ln -sf /opt/node/bin/node /usr/local/bin/node
fi
node --version

# NVIDIA OpenGL/EGL for Eevee. Kaggle mounts only the CUDA part of the driver, so
# Blender finds Mesa's EGL and renders on the CPU ("llvmpipe", ~25 s/frame). Extract
# the GL/EGL user-space libraries of the EXACT running driver version from NVIDIA's
# official installer (no kernel module, nothing else installed) and register the
# EGL vendor file. Non-fatal: if anything fails, rendering still works on llvmpipe.
nvidia_egl() {
  command -v nvidia-smi >/dev/null 2>&1 || { echo "no nvidia-smi: CPU session, skip"; return 0; }
  local DRV GL=/opt/nvidia-gl RUN X
  DRV="$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -n1 | tr -d ' ')"
  echo "driver $DRV"
  if ! ldconfig -p | grep -q 'libEGL_nvidia.so.0'; then
    RUN="NVIDIA-Linux-x86_64-${DRV}.run"
    fetch "https://us.download.nvidia.com/tesla/${DRV}/${RUN}" "$WORK/$RUN" \
      || fetch "https://us.download.nvidia.com/XFree86/Linux-x86_64/${DRV}/${RUN}" "$WORK/$RUN" \
      || { echo "driver $DRV installer not found on download.nvidia.com"; return 1; }
    sh "$WORK/$RUN" --check || return 1           # installer's own integrity check
    (cd "$WORK" && sh "$RUN" -x >/dev/null) || return 1
    X="$WORK/NVIDIA-Linux-x86_64-${DRV}"
    mkdir -p "$GL"
    for l in libEGL_nvidia libGLESv2_nvidia libGLESv1_CM_nvidia libGLX_nvidia libnvidia-eglcore \
             libnvidia-glcore libnvidia-glsi libnvidia-tls libnvidia-gpucomp libnvidia-glvkspirv; do
      [ -f "$X/$l.so.$DRV" ] && cp "$X/$l.so.$DRV" "$GL/"
    done
    ln -sf "libEGL_nvidia.so.$DRV" "$GL/libEGL_nvidia.so.0"
    ln -sf "libGLESv2_nvidia.so.$DRV" "$GL/libGLESv2_nvidia.so.2"
    ln -sf "libGLESv1_CM_nvidia.so.$DRV" "$GL/libGLESv1_CM_nvidia.so.1"
    ln -sf "libGLX_nvidia.so.$DRV" "$GL/libGLX_nvidia.so.0"
    echo "$GL" > /etc/ld.so.conf.d/zz-nvidia-gl.conf
    ldconfig
    rm -rf "$X" "$WORK/$RUN"
  fi
  mkdir -p /usr/share/glvnd/egl_vendor.d
  [ -f /usr/share/glvnd/egl_vendor.d/10_nvidia.json ] || \
    printf '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}\n' \
      > /usr/share/glvnd/egl_vendor.d/10_nvidia.json
  ldconfig -p | grep -q 'libEGL_nvidia.so.0' && echo "NVIDIA EGL ready"
}
echo "== NVIDIA EGL for Eevee =="
nvidia_egl || echo "WARN: NVIDIA EGL setup failed; Eevee will render on the CPU (llvmpipe)"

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
