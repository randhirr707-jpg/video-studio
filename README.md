# Video Studio

Programmatic video generation & rendering workspace designed to run across **GitHub Codespaces**, **GitHub Actions**, **Google Colab**, and **local Android/Linux terminals**.

## Architecture

- [`app/`](app/README.md) — Python + Pillow + FFmpeg video renderer with multi-engine TTS (`edge-tts`, `gtts`, `gemini`).
- [`web/`](web/README.md) — Remotion (React + TypeScript) template for high-end motion graphics in cloud environments (Codespaces / GitHub Actions / Colab).
- [`env/`](env/README.md) — Cloud & local environment setup scripts.
- [`.devcontainer/devcontainer.json`](.devcontainer/devcontainer.json) — Automated GitHub Codespaces setup.
- [`.github/workflows/render.yml`](.github/workflows/render.yml) — Automated cloud rendering via GitHub Actions.
- [`colab_video_studio.ipynb`](colab_video_studio.ipynb) — One-click Google Colab notebook.

## Quick Start

### 1. Python + FFmpeg + TTS Video Render
```bash
python app/render_short.py --config app/sample_reel.json --output output/demo.mp4
```

### 2. Google Colab
Open `colab_video_studio.ipynb` directly in Google Colab from GitHub and click **Run all**.

### 3. GitHub Codespaces / Actions
- **Codespaces:** Launch a Codespace on this repo; `.devcontainer/devcontainer.json` automatically installs `ffmpeg`, `python`, `node`, and Python dependencies.
- **Actions:** Trigger the `Render Video` workflow manually or via `gh workflow run render.yml`.
