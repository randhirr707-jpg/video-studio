# Environment Setup (`env/`)

Contains bootstrap scripts to prepare cloud and local machines for video rendering and YouTube video analysis.

## Files
- `setup_cloud.sh`: Installs system dependencies (`ffmpeg`, fonts, optional Chromium libs + `unzip`), Python libraries (`pillow`, `numpy`, `edge-tts`, `gtts`, `google-genai`, `yt-dlp[default]`, `youtube-transcript-api`, `faster-whisper`), symlinks `yt-dlp` / `youtube_transcript_api` to `/usr/local/bin`, and configures `--js-runtimes node` in `~/.config/yt-dlp/config`.

## Usage
```bash
bash env/setup_cloud.sh
```
Optional flags:
- `--with-remotion`: Also installs Remotion dependencies in `web/`, HyperFrames CLI (`hyperframes`), and headless Chromium shells/prerequisites.
- `--with-hyperframes`: Installs HyperFrames CLI (`hyperframes`) and headless Chromium prerequisites without `web/` npm packages.
