"""Multi-engine Text-to-Speech (TTS) helper for Video Studio."""

from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path


def get_audio_duration(audio_path: Path) -> float:
    """Return duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


async def _run_edge_tts(text: str, voice: str, out_path: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(out_path))


def synthesize_tts(
    text: str,
    out_path: Path,
    engine: str = "edge",
    voice: str | None = None,
    lang: str = "en",
) -> Path:
    """Generate speech audio at out_path using the selected TTS engine."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    engine = engine.lower().strip()

    if engine == "edge":
        selected_voice = voice or "en-IN-NeerjaNeural"
        try:
            asyncio.run(_run_edge_tts(text, selected_voice, out_path))
            return out_path
        except Exception as exc:
            print(f"[warn] edge-tts failed ({exc}); falling back to gTTS.")
            from gtts import gTTS

            gTTS(text=text, lang=lang).save(str(out_path))
            return out_path

    if engine == "gtts":
        from gtts import gTTS

        tts = gTTS(text=text, lang=lang)
        tts.save(str(out_path))
        return out_path

    if engine == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY environment variable is required for --tts gemini."
            )
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        selected_voice = voice or "Kore"
        response = client.models.generate_content(
            model="gemini-3.8-flash-tts",
            contents=text,
            config=types.GenerateContentConfig(
                response_mime_type="audio/mp3",
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=selected_voice
                        )
                    )
                ),
            ),
        )
        for part in response.candidates[0].content.parts:
            if getattr(part, "inline_data", None):
                out_path.write_bytes(part.inline_data.data)
                return out_path
        raise RuntimeError("Gemini TTS response contained no audio inline_data.")

    raise ValueError(f"Unsupported TTS engine: {engine}")
