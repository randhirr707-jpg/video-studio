# Video Renderer App (`app/`)

Python + Pillow + FFmpeg programmatic video generator with multi-engine TTS support.

## Files
- `tts.py` — Generates speech audio (`.mp3` / `.wav`) via `edge-tts`, `gtts`, or `gemini` (`google-genai`).
- `render_short.py` — Renders scene-based `9:16` or `16:9` MP4 videos from a JSON config with synced audio, typography cards, progress bar, and fade transitions.
- `sample_reel.json` — Example 3-scene vertical Reel configuration.

## Usage
```bash
python app/render_short.py \
  --config app/sample_reel.json \
  --output output/sample_reel.mp4 \
  --tts edge \
  --threads 4
```

### Flags
- `--config`: Path to scene JSON config (required).
- `--output`: Output `.mp4` path (default: `output/video.mp4`).
- `--tts`: Override TTS engine (`edge`, `gtts`, `gemini`, `none`).
- `--voice`: Override TTS voice name (e.g. `hi-IN-SwaraNeural`, `en-IN-NeerjaNeural`, or Gemini voice `Kore`).
- `--threads`: FFmpeg thread count (`4` recommended on mobile, `0` for auto on cloud).
- `--preset`: FFmpeg x264 preset (`veryfast`, `fast`, `medium`).
