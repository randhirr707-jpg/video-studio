#!/usr/bin/env bash
set -euo pipefail

WITH_REMOTION=false
for arg in "$@"; do
  case "$arg" in
    --with-remotion) WITH_REMOTION=true ;;
  esac
done

echo "[setup] Installing system packages..."
if command -v apt-get >/dev/null 2>&1; then
  SUDO=""
  if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then
    SUDO="sudo"
  fi
  $SUDO apt-get update -qq
  $SUDO apt-get install -y -qq ffmpeg fonts-dejavu-core fonts-noto-core >/dev/null
  if [ "$WITH_REMOTION" = true ]; then
    $SUDO apt-get install -y -qq libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2t64 || \
    $SUDO apt-get install -y -qq libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2
  fi
fi

echo "[setup] Installing Python video & TTS packages..."
python3 -m pip install --upgrade pip -q
python3 -m pip install -q pillow numpy edge-tts gtts google-genai

if [ "$WITH_REMOTION" = true ] && [ -d "web" ] && command -v npm >/dev/null 2>&1; then
  echo "[setup] Installing Remotion dependencies in web/..."
  (cd web && npm install --no-audit --no-fund)
fi

echo "[setup] Done! Versions:"
ffmpeg -version | head -n 1
python3 --version
if command -v node >/dev/null 2>&1; then
  node -v
fi
