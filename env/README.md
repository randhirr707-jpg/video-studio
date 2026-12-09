# Environment Setup (`env/`)

Contains bootstrap scripts to prepare cloud and local machines for video rendering.

## Files
- `setup_cloud.sh`: Installs system dependencies (`ffmpeg`, fonts, optional Chromium libs) and Python libraries (`pillow`, `numpy`, `edge-tts`, `gtts`, `google-genai`) on Ubuntu/Debian cloud environments (GitHub Codespaces, GitHub Actions, Google Colab).

## Usage
```bash
bash env/setup_cloud.sh
```
Optional flags:
- `--with-remotion`: Also installs Node dependencies and headless Chromium prerequisites inside `web/`.
