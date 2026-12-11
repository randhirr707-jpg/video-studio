#!/usr/bin/env bash
set -euo pipefail

# Automatic Codespace disk cleanup & auto-offload helper for Video Studio.
# Usage:
#   cs-clean               # Auto-offload lingering heavy files to gdrive + clean temp/caches
#   cs-clean --temp-only   # Clean temp/caches only (skip output/ auto-offload)
#   cs-clean --deep        # Also purge ML model caches (~/.cache/huggingface, whisper, torch)

WORKSPACE="${AGY_CS_WORKSPACE:-/workspaces/video-studio}"
GDRIVE_ROOT="${AGY_CS_GDRIVE:-gdrive:VideoStudio}"
TEMP_ONLY=false
DEEP_CLEAN=false

for arg in "$@"; do
  case "$arg" in
    --temp-only) TEMP_ONLY=true ;;
    --deep) DEEP_CLEAN=true ;;
  esac
done

# 1. Auto-offload lingering heavy media/archives in output/ (or workspace root) straight to Google Drive
if [ "$TEMP_ONLY" = false ] && command -v rclone >/dev/null 2>&1; then
  if [ -d "${WORKSPACE}/output" ]; then
    HAS_OUTPUT_FILES=$(find "${WORKSPACE}/output" -type f 2>/dev/null | head -n 1 || true)
    if [ -n "$HAS_OUTPUT_FILES" ]; then
      echo "[clean] Auto-offloading lingering output/ files to ${GDRIVE_ROOT}/auto_offload/..."
      rclone move "${WORKSPACE}/output" "${GDRIVE_ROOT}/auto_offload" --delete-empty-src-dirs -q || true
      mkdir -p "${WORKSPACE}/output"
    fi
  fi

  # Offload any stray heavy media files sitting directly in workspace root
  while IFS= read -r -d '' heavy_file; do
    echo "[clean] Auto-offloading stray heavy file $(basename "$heavy_file") -> ${GDRIVE_ROOT}/auto_offload/..."
    rclone move "$heavy_file" "${GDRIVE_ROOT}/auto_offload" -q || true
  done < <(find "$WORKSPACE" -maxdepth 1 -type f \( \
    -iname "*.mp4" -o -iname "*.mov" -o -iname "*.mkv" -o -iname "*.webm" -o -iname "*.avi" \
    -o -iname "*.wav" -o -iname "*.mp3" -o -iname "*.m4a" -o -iname "*.zip" -o -iname "*.tar.gz" \
  \) -print0 2>/dev/null || true)
fi

# 2. Remove Python/Node/FFmpeg temporary junk inside workspace
if [ -d "$WORKSPACE" ]; then
  find "$WORKSPACE" -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".mypy_cache" \) -exec rm -rf {} + 2>/dev/null || true
  find "$WORKSPACE" -type f \( -name "*.pyc" -o -name "*.pyo" -o -name "concat_list.txt" -o -name "*.tmp" -o -name "*.part" -o -name "*.ytdl" \) -delete 2>/dev/null || true
fi

# 3. Remove render & download temp directories/files in /tmp
rm -rf /tmp/video_studio_* /tmp/yt_* /tmp/pip-* /tmp/npm-* /tmp/tsx-* /tmp/v8-compile-cache* 2>/dev/null || true
find /tmp -maxdepth 2 -type f -mmin +30 \( \
  -iname "*.mp4" -o -iname "*.mov" -o -iname "*.mkv" -o -iname "*.webm" -o -iname "*.avi" \
  -o -iname "*.wav" -o -iname "*.mp3" -o -iname "*.m4a" \
  -o -iname "*.png" -o -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.webp" \
  -o -iname "*.zip" -o -iname "*.tar*" -o -iname "*.part" -o -iname "*.ytdl" \
  -o -iname "*.vtt" -o -iname "*.srt" \
\) -delete 2>/dev/null || true

# 4. Prune unused package & thumbnail caches (keeps ~/.config intact)
rm -rf "${HOME}/.cache/pip" \
       "${HOME}/.cache/npm" \
       "${HOME}/.cache/yarn" \
       "${HOME}/.cache/pnpm" \
       "${HOME}/.cache/yt-dlp" \
       "${HOME}/.cache/thumbnails" \
       "${HOME}/.cache/huggingface/hub/.locks" 2>/dev/null || true
find "${HOME}/.cache/huggingface" -type f -name "*.incomplete" -delete 2>/dev/null || true

# 5. Deep cache purge if explicitly requested OR if free disk drops below 5 GB
AVAIL_KB=$(df -k --output=avail /workspaces 2>/dev/null | tail -n 1 | tr -d ' ' || echo 99999999)
if [ "$DEEP_CLEAN" = true ] || [ "${AVAIL_KB:-99999999}" -lt 5242880 ]; then
  echo "[clean] Deep-cleaning ML caches (free=${AVAIL_KB} KB)..."
  rm -rf "${HOME}/.cache/huggingface" "${HOME}/.cache/whisper" "${HOME}/.cache/torch" 2>/dev/null || true
fi

echo "[clean] Codespace disk status:"
df -h / /workspaces /tmp | awk 'NR==1 || NR>1 {printf "  %-18s %6s used / %6s avail (%s)\n", $6, $3, $4, $5}'
