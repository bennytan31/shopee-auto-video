import os
import subprocess
from pathlib import Path
import requests


def download_images(image_urls: list[str], work_dir: Path) -> list[Path]:
    paths: list[Path] = []
    headers = {"User-Agent": "Mozilla/5.0"}
    for idx, url in enumerate(image_urls, start=1):
        resp = requests.get(url.strip(), headers=headers, timeout=30)
        resp.raise_for_status()
        out = work_dir / f"img_{idx}.jpg"
        out.write_bytes(resp.content)
        paths.append(out)
    return paths


def get_audio_duration(mp3_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(mp3_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return max(float(out), 5.0)


def build_vertical_video(
    image_paths: list[Path],
    mp3_path: Path,
    srt_path: Path,
    output_mp4: Path,
    font_path: Path | None = None,
) -> Path:
    work_dir = output_mp4.parent
    duration = get_audio_duration(mp3_path)
    per_clip = max(duration / max(len(image_paths), 1), 2.5)
    fps = 30

    clip_files: list[Path] = []
    for i, img in enumerate(image_paths, start=1):
        frames = int(per_clip * fps)
        clip = work_dir / f"clip_{i}.mp4"
        vf = (
            f"scale=1080:1920:force_original_aspect_ratio=decrease,"
            f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#111111,"
            f"zoompan=z='min(zoom+0.0008,1.12)':d={frames}:s=1080x1920:fps={fps},"
            f"format=yuv420p"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-i",
                str(img),
                "-t",
                str(per_clip),
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-an",
                str(clip),
            ],
            check=True,
        )
        clip_files.append(clip)

    concat_list = work_dir / "clips.txt"
    concat_list.write_text(
        "\n".join(f"file '{c.resolve()}'" for c in clip_files),
        encoding="utf-8",
    )

    merged_video = work_dir / "merged.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-t",
            str(duration),
            "-c:v",
            "copy",
            str(merged_video),
        ],
        check=True,
    )

    subtitle_filter = f"subtitles='{srt_path.as_posix()}'"
    if font_path and font_path.exists():
        subtitle_filter = (
            f"subtitles='{srt_path.as_posix()}':fontsdir='{font_path.parent.as_posix()}':"
            f"force_style='FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Alignment=2,MarginV=140'"
        )

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(merged_video),
            "-i",
            str(mp3_path),
            "-vf",
            subtitle_filter,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "22",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ],
        check=True,
    )

    if not os.path.exists(output_mp4):
        raise RuntimeError("Gagal membuat file video akhir.")
    return output_mp4
