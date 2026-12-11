"""Programmatic scene-based MP4 video renderer using Pillow + FFmpeg + TTS."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from tts import get_audio_duration, synthesize_tts

FONT_CANDIDATES = [
    # Ubuntu / Debian / Colab / Codespaces
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    # Android / Termux / AGY prefix
    "/data/user/0/com.agy/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/data/user/0/com.agy/files/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/system/fonts/Roboto-Bold.ttf",
    "/system/fonts/Roboto-Regular.ttf",
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Find an available TrueType font across Linux cloud and Android paths."""
    prefix = os.environ.get("PREFIX", "")
    extra = [
        f"{prefix}/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else f"{prefix}/share/fonts/TTF/DejaVuSans.ttf",
        f"{prefix}/share/fonts/dejavu/DejaVuSans-Bold.ttf" if bold else f"{prefix}/share/fonts/dejavu/DejaVuSans.ttf",
    ]
    for path_str in extra + FONT_CANDIDATES:
        if path_str and Path(path_str).is_file():
            try:
                return ImageFont.truetype(path_str, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert #RRGGBB hex string into an RGB tuple."""
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def nvenc_is_usable() -> bool:
    """Return True if an NVIDIA GPU is available and FFmpeg h264_nvenc works."""
    if not shutil.which("nvidia-smi"):
        return False
    probe = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=64x64:d=0.1",
            "-c:v",
            "h264_nvenc",
            "-f",
            "null",
            "-",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return probe.returncode == 0


def resolve_video_encoder(mode: str = "auto") -> str:
    """Resolve video encoder ('h264_nvenc' or 'libx264') from requested mode."""
    if mode == "cpu":
        return "libx264"
    if mode == "nvenc":
        if not nvenc_is_usable():
            raise RuntimeError("Requested --encoder nvenc, but h264_nvenc is not available on this machine.")
        return "h264_nvenc"
    return "h264_nvenc" if nvenc_is_usable() else "libx264"


def create_gradient_bg(width: int, height: int, top_hex: str, bottom_hex: str) -> Image.Image:
    """Create a vertical linear gradient background image efficiently."""
    top = hex_to_rgb(top_hex)
    bot = hex_to_rgb(bottom_hex)
    strip = Image.new("RGB", (1, height))
    pixels = strip.load()
    for y in range(height):
        t = y / max(height - 1, 1)
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        pixels[0, y] = (r, g, b)
    return strip.resize((width, height), Image.Resampling.BILINEAR)


def render_scene_card(
    scene: dict,
    index: int,
    total_scenes: int,
    width: int,
    height: int,
    out_png: Path,
) -> Path:
    """Render a clean, high-contrast slide card PNG for a single scene."""
    bg_top = scene.get("bg_top", "#0F172A")
    bg_bottom = scene.get("bg_bottom", "#1E1B4B")
    accent = hex_to_rgb(scene.get("accent", "#38BDF8"))

    img = create_gradient_bg(width, height, bg_top, bg_bottom)
    draw = ImageDraw.Draw(img)

    is_vertical = height > width
    pad_x = int(width * 0.09)
    content_w = width - 2 * pad_x

    badge_font = load_font(int(width * (0.034 if is_vertical else 0.02)), bold=True)
    title_font = load_font(int(width * (0.072 if is_vertical else 0.046)), bold=True)
    body_font = load_font(int(width * (0.044 if is_vertical else 0.028)), bold=False)

    # Top progress segments
    seg_gap = 12
    seg_w = (content_w - seg_gap * (total_scenes - 1)) // max(total_scenes, 1)
    bar_y = int(height * 0.06)
    for i in range(total_scenes):
        x0 = pad_x + i * (seg_w + seg_gap)
        color = accent if i <= index else (71, 85, 105)
        draw.rounded_rectangle([x0, bar_y, x0 + seg_w, bar_y + 10], radius=5, fill=color)

    # Center card container
    card_top = int(height * (0.20 if is_vertical else 0.18))
    card_bottom = int(height * (0.78 if is_vertical else 0.82))
    draw.rounded_rectangle(
        [pad_x - 20, card_top, width - pad_x + 20, card_bottom],
        radius=36,
        fill=(15, 23, 42),
        outline=accent,
        width=4,
    )

    cursor_y = card_top + int(height * 0.05)

    # Optional badge
    badge = scene.get("badge", f"PART {index + 1}/{total_scenes}")
    draw.text((pad_x + 16, cursor_y), badge.upper(), font=badge_font, fill=accent)
    cursor_y += int(height * 0.06)

    # Title wrapped
    title = scene.get("title", "")
    title_wrap = 18 if is_vertical else 30
    for line in textwrap.wrap(title, width=title_wrap):
        draw.text((pad_x + 16, cursor_y), line, font=title_font, fill=(248, 250, 252))
        cursor_y += int(width * (0.09 if is_vertical else 0.058))

    cursor_y += int(height * 0.03)

    # Body wrapped
    body = scene.get("body", "")
    body_wrap = 28 if is_vertical else 48
    for line in textwrap.wrap(body, width=body_wrap):
        draw.text((pad_x + 16, cursor_y), line, font=body_font, fill=(203, 213, 225))
        cursor_y += int(width * (0.062 if is_vertical else 0.04))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)
    return out_png


def build_scene_clip(
    image_path: Path,
    audio_path: Path | None,
    duration: float,
    fps: int,
    threads: int,
    preset: str,
    encoder: str,
    out_mp4: Path,
) -> Path:
    """Encode a single scene PNG + optional audio into an H.264 MP4 clip."""
    fade_d = min(0.35, duration / 4.0)
    vf = (
        f"fps={fps},"
        f"fade=t=in:st=0:d={fade_d:.2f},"
        f"fade=t=out:st={max(duration - fade_d, 0):.2f}:d={fade_d:.2f},"
        "format=yuv420p"
    )
    cmd = ["ffmpeg", "-y", "-loop", "1", "-t", f"{duration:.3f}", "-i", str(image_path)]
    if audio_path and audio_path.exists():
        cmd += ["-i", str(audio_path), "-c:a", "aac", "-b:a", "128k", "-shortest"]
    else:
        cmd += [
            "-f",
            "lavfi",
            "-t",
            f"{duration:.3f}",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-c:a",
            "aac",
            "-shortest",
        ]

    cmd += ["-vf", vf]
    if encoder == "h264_nvenc":
        cmd += ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "21", "-b:v", "0"]
    else:
        cmd += ["-c:v", "libx264", "-preset", preset, "-crf", "21", "-threads", str(threads)]

    cmd += [
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    return out_mp4


def concat_clips(clips: list[Path], out_mp4: Path) -> Path:
    """Concatenate rendered scene clips without re-encoding."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    list_file = out_mp4.parent / "concat_list.txt"
    list_file.write_text(
        "\n".join(f"file '{clip.resolve()}'" for clip in clips) + "\n",
        encoding="utf-8",
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    try:
        subprocess.run(cmd, check=True)
    finally:
        list_file.unlink(missing_ok=True)
    return out_mp4


def render_from_config(
    config_path: Path,
    output_path: Path,
    tts_override: str | None = None,
    voice_override: str | None = None,
    threads: int = 4,
    preset: str = "veryfast",
    encoder_mode: str = "auto",
) -> Path:
    """Render full video project from JSON config."""
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    width = int(cfg.get("width", 1080))
    height = int(cfg.get("height", 1920))
    fps = int(cfg.get("fps", 30))
    tts_engine = tts_override or cfg.get("tts_engine", "edge")
    default_voice = voice_override or cfg.get("voice")
    lang = cfg.get("lang", "en")
    scenes = cfg.get("scenes", [])
    if not scenes:
        raise ValueError("Config must include at least one scene in 'scenes'.")

    encoder = resolve_video_encoder(encoder_mode)
    print(f"[render] Using video encoder: {encoder}")

    work_dir = Path(tempfile.mkdtemp(prefix="video_studio_"))
    clips: list[Path] = []
    try:
        for idx, scene in enumerate(scenes):
            png_path = work_dir / f"scene_{idx:02d}.png"
            render_scene_card(scene, idx, len(scenes), width, height, png_path)

            audio_path: Path | None = None
            narration = scene.get("narration", "").strip()
            if narration and tts_engine != "none":
                audio_path = work_dir / f"scene_{idx:02d}.mp3"
                synthesize_tts(
                    text=narration,
                    out_path=audio_path,
                    engine=tts_engine,
                    voice=scene.get("voice") or default_voice,
                    lang=scene.get("lang") or lang,
                )
                duration = get_audio_duration(audio_path) + float(scene.get("pad_seconds", 0.4))
            else:
                duration = float(scene.get("duration", 3.5))

            clip_path = work_dir / f"clip_{idx:02d}.mp4"
            build_scene_clip(png_path, audio_path, duration, fps, threads, preset, encoder, clip_path)
            clips.append(clip_path)

        concat_clips(clips, output_path)
        return output_path
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render programmatic MP4 video from JSON.")
    parser.add_argument("--config", required=True, type=Path, help="Scene JSON path")
    parser.add_argument("--output", default=Path("output/video.mp4"), type=Path, help="Output MP4 path")
    parser.add_argument("--tts", choices=["edge", "gtts", "gemini", "none"], default=None)
    parser.add_argument("--voice", default=None, help="Override TTS voice")
    parser.add_argument("--threads", type=int, default=4, help="FFmpeg threads (4 is mobile-safe)")
    parser.add_argument("--preset", default="veryfast", help="FFmpeg x264 preset")
    parser.add_argument(
        "--encoder",
        choices=["auto", "nvenc", "cpu"],
        default="auto",
        help="Video encoder: auto (uses h264_nvenc on GPU if available), nvenc, or cpu (libx264)",
    )
    args = parser.parse_args()

    out = render_from_config(
        config_path=args.config,
        output_path=args.output,
        tts_override=args.tts,
        voice_override=args.voice,
        threads=args.threads,
        preset=args.preset,
        encoder_mode=args.encoder,
    )
    print(f"Rendered video saved to: {out}")


if __name__ == "__main__":
    main()
