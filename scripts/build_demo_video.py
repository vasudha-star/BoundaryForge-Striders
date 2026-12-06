"""Build a Full HD 1080p BoundaryForge hackathon demo video with neural voice-over and burned-in subtitles."""
from __future__ import annotations

import asyncio
import math
import re
import subprocess
import tempfile
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHOT_DIR = ROOT / "FINAL_SUBMISSION" / "screenshots"
TMPL_DIR = ROOT / "FINAL_SUBMISSION" / "template_media"
OUT_DIR = ROOT / "STRIDERS_SUBMIT_NOW"

VOICE = "en-US-AndrewNeural"
FPS = 30
W, H = 1920, 1080


SCENES = [
    {
        "id": "01_intro",
        "kind": "title",
        "label": "Innodata AI Hackathon 2026 · Team Striders",
        "lines": [
            (
                "Welcome to BoundaryForge, built by Team Striders — Madugula Vasudha and Phanisri Yemineni —",
                "for the Innodata AI Hackathon 2026 Coding Task Factory track.",
            ),
        ],
    },
    {
        "id": "02_overview",
        "kind": "shot",
        "image": "overview_16_9.png",
        "label": "01 · Overview Command Center",
        "lines": [
            (
                "Conventional coding benchmarks write a solution patch first and extract biased tests afterward.",
                "BoundaryForge uses an Oracle-First grammar on Pallets Click 8.5.1, accepting 5 out of 5 feature tasks and 10 out of 10 Harbor Docker trials.",
            ),
        ],
    },
    {
        "id": "03_repo",
        "kind": "shot",
        "image": "repository_explorer.png",
        "label": "02 · Repository Grounding",
        "lines": [
            (
                "In Repository Explorer, BoundaryForge connects cleanly to Pallets Click 8.5.1 at its pinned commit,",
                "preserving all 2,357 native pytest regression tests untouched alongside our legacy Toolz and NetworkX adapters.",
            ),
        ],
    },
    {
        "id": "04_factory",
        "kind": "shot",
        "image": "task_factory.png",
        "label": "03 · Task Synthesis Factory",
        "lines": [
            (
                "In Task Factory, deterministic Python AST analysis probes Click internals to synthesize five distinct CLI tasks:",
                "exclusive option groups, group aliases, hidden-if predicates, bounded prompt retries, and canonical choice aliases.",
            ),
        ],
    },
    {
        "id": "05_oracle",
        "kind": "shot",
        "image": "oracle_studio_16_9.png",
        "label": "04 · Oracle Studio (Independent Witnesses)",
        "lines": [
            (
                "In Oracle Studio, specifications compile into core behavior, preservation, and cross-option interactions before candidate code exists.",
                "Both valid reference and alternative implementations pass equally with zero test leakage.",
            ),
        ],
    },
    {
        "id": "06_harbor",
        "kind": "shot",
        "image": "validation_lab_16_9.png",
        "label": "05 · Harbor v0.25.0 Container Matrix",
        "lines": [
            (
                "In Validation Lab, every benchmark runs inside isolated Harbor v0.25.0 Linux Docker containers.",
                "All five tasks score zero point zero on baseline containers and one point zero on verified Oracle solutions.",
            ),
        ],
    },
    {
        "id": "07_mutants",
        "kind": "shot",
        "image": "validation_lab_replay.png",
        "label": "06 · Semantic Fault Gate (20/20 Rejected)",
        "lines": [
            (
                "Before admission, each task rejects four semantic fault classes — missing, partial, changed defaults, and broken interactions —",
                "catching all 20 out of 20 synthetic defects during local isolated verification.",
            ),
        ],
    },
    {
        "id": "08_analytics",
        "kind": "shot",
        "image": "research_analytics_16_9.png",
        "label": "07 · Official & Preliminary Analytics",
        "lines": [
            (
                "Research Analytics separates official Click and Harbor evidence from our preliminary 24-mutant ablation,",
                "where BoundaryForge detected 24 out of 24 defects compared to zero with native regression alone.",
            ),
        ],
    },
    {
        "id": "09_library_close",
        "kind": "closing",
        "image": "task_library.png",
        "label": "08 · Standardized Harbor Packages & Release",
        "lines": [
            (
                "Task Library exposes every Harbor container file ready for automated evaluation.",
                "BoundaryForge — generate with precision, evaluate with evidence. Thank you from Team Striders!",
            ),
        ],
    },
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def ff_duration(ffmpeg_exe: str, media_path: Path) -> float:
    res = subprocess.run([ffmpeg_exe, "-i", str(media_path)], capture_output=True, text=True, check=False)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", res.stderr)
    if not m:
        raise RuntimeError(f"Could not parse duration for {media_path}: {res.stderr}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def overlay_label_and_subtitle(base_img: Image.Image, label: str, subtitle: str) -> Image.Image:
    im = base_img.convert("RGBA")
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    f_badge = load_font(22, bold=True)
    f_sub = load_font(30, bold=True)

    # Top-right subtle scene badge
    bw = int(draw.textlength(label, font=f_badge)) + 36
    bx1 = W - 32
    bx0 = bx1 - bw
    draw.rounded_rectangle([bx0, 22, bx1, 66], radius=22, fill=(15, 23, 42, 210), outline=(121, 80, 217, 220), width=2)
    draw.text((bx0 + 18, 31), label, font=f_badge, fill=(248, 250, 252, 255))

    # Bottom centered crisp subtitle pill
    lines = wrap_text(draw, subtitle, f_sub, max_w=1560)
    line_h = 40
    box_h = len(lines) * line_h + 26
    max_lw = max((int(draw.textlength(ln, font=f_sub)) for ln in lines), default=400)
    sx0 = (W - (max_lw + 64)) // 2
    sx1 = sx0 + max_lw + 64
    sy1 = H - 30
    sy0 = sy1 - box_h
    draw.rounded_rectangle([sx0, sy0, sx1, sy1], radius=16, fill=(12, 16, 32, 222), outline=(148, 163, 184, 90), width=1)

    y = sy0 + 13
    for ln in lines:
        lw = int(draw.textlength(ln, font=f_sub))
        draw.text(((W - lw) // 2, y), ln, font=f_sub, fill=(255, 255, 255, 255))
        y += line_h

    return Image.alpha_composite(im, overlay).convert("RGB")


def make_title_frame() -> Image.Image:
    bg_path = TMPL_DIR / "image2.png"
    im = Image.open(bg_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(im)
    f_lbl = load_font(34, bold=True)
    f_sub = load_font(28, bold=False)
    f_meta = load_font(24, bold=True)

    draw.text((110, 625), "BoundaryForge — Oracle-First Coding Task Factory", font=f_lbl, fill=(15, 23, 42))
    draw.text((110, 678), "Team Striders  ·  Madugula Vasudha (Leader) & Phanisri Yemineni", font=f_sub, fill=(51, 65, 85))
    draw.text((110, 728), "Pallets Click 8.5.1 (cf19179e8e)   ·   Harbor v0.25.0   ·   10/10 Docker Trials", font=f_meta, fill=(30, 64, 175))
    return im


def make_closing_frame() -> Image.Image:
    bg_path = TMPL_DIR / "image3.png"
    im = Image.open(bg_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(im)
    f_line = load_font(26, bold=True)
    f_url = load_font(22, bold=False)
    draw.text((168, 868), "Team Striders  ·  Madugula Vasudha & Phanisri Yemineni", font=f_line, fill=(255, 255, 255))
    draw.text((168, 908), "github.com/vasudha-star/BoundaryForge-Striders", font=f_url, fill=(226, 232, 240))
    return im


def load_shot(name: str) -> Image.Image:
    p = SHOT_DIR / name
    im = Image.open(p).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    return im


def format_srt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h = ms // 3_600_000
    ms %= 3_600_000
    m = ms // 60_000
    ms %= 60_000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


async def synth_clips(work: Path, ffmpeg_exe: str) -> list[dict]:
    records = []
    for scene in SCENES:
        sub_clips = []
        for idx, (text_a, text_b) in enumerate(scene["lines"]):
            # Split into 2 clean timed subtitle chunks per scene so subtitles read naturally
            for part_idx, chunk in enumerate([text_a, text_b]):
                mp3 = work / f"{scene['id']}_{idx}_{part_idx}.mp3"
                comm = edge_tts.Communicate(chunk, VOICE, rate="+4%")
                await comm.save(str(mp3))
                dur = ff_duration(ffmpeg_exe, mp3)
                sub_clips.append({"audio": mp3, "text": chunk, "dur": dur})
        records.append({"scene": scene, "parts": sub_clips})
    return records


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    out_mp4 = OUT_DIR / "BoundaryForge_Team_Striders_Demo.mp4"
    out_srt = OUT_DIR / "BoundaryForge_Team_Striders_Demo.srt"

    with tempfile.TemporaryDirectory(prefix="bf_video_") as tmp:
        work = Path(tmp)
        records = asyncio.run(synth_clips(work, ffmpeg_exe))

        concat_audio_list = work / "audio_list.txt"
        concat_video_list = work / "video_list.txt"
        audio_entries = []
        video_entries = []
        srt_blocks = []
        srt_idx = 1
        t_cursor = 0.0

        for rec in records:
            sc = rec["scene"]
            kind = sc["kind"]

            if kind == "title":
                base_a = make_title_frame()
                base_b = load_shot("overview_16_9.png")
            elif kind == "closing":
                base_a = load_shot(sc["image"])
                base_b = make_closing_frame()
            else:
                base_a = load_shot(sc["image"])
                base_b = base_a

            for p_idx, part in enumerate(rec["parts"]):
                frame_img = overlay_label_and_subtitle(base_a if p_idx == 0 else base_b, sc["label"], part["text"])
                png_path = work / f"{sc['id']}_p{p_idx}.png"
                frame_img.save(png_path, format="PNG")

                # Add tiny 0.35s natural breathing pause at end of each phrase
                pad_dur = part["dur"] + 0.35
                seg_mp4 = work / f"{sc['id']}_p{p_idx}.mp4"
                seg_wav = work / f"{sc['id']}_p{p_idx}.wav"

                subprocess.run(
                    [ffmpeg_exe, "-y", "-i", str(part["audio"]), "-af", f"apad=pad_dur=0.35", "-ar", "48000", "-ac", "2", str(seg_wav)],
                    check=True, capture_output=True,
                )
                exact_dur = ff_duration(ffmpeg_exe, seg_wav)
                subprocess.run(
                    [ffmpeg_exe, "-y", "-loop", "1", "-i", str(png_path), "-t", f"{exact_dur:.3f}",
                     "-vf", f"scale={W}:{H},format=yuv420p", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(seg_mp4)],
                    check=True, capture_output=True,
                )

                audio_entries.append(f"file '{seg_wav.as_posix()}'")
                video_entries.append(f"file '{seg_mp4.as_posix()}'")
                srt_blocks.append(f"{srt_idx}\n{format_srt_ts(t_cursor)} --> {format_srt_ts(t_cursor + exact_dur)}\n{part['text']}\n")
                srt_idx += 1
                t_cursor += exact_dur

        concat_audio_list.write_text("\n".join(audio_entries), encoding="utf-8")
        concat_video_list.write_text("\n".join(video_entries), encoding="utf-8")
        out_srt.write_text("\n".join(srt_blocks), encoding="utf-8")

        full_wav = work / "full_audio.wav"
        full_vid = work / "full_video.mp4"
        subprocess.run([ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_audio_list), "-c", "copy", str(full_wav)], check=True, capture_output=True)
        subprocess.run([ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_video_list), "-c", "copy", str(full_vid)], check=True, capture_output=True)
        subprocess.run(
            [ffmpeg_exe, "-y", "-i", str(full_vid), "-i", str(full_wav),
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4)],
            check=True, capture_output=True,
        )
        print(f"Created MP4: {out_mp4} ({out_mp4.stat().st_size:,} bytes, duration={t_cursor:.1f}s)")
        print(f"Created SRT: {out_srt} ({out_srt.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

