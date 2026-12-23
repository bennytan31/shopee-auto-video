from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg gagal: {proc.stderr[-400:]}")


def _make_motion_clip(image_path: Path, out_mp4: Path, duration: float = 4.0, index: int = 0) -> None:
    zoom_dir = "in" if index % 2 == 0 else "out"
    zoom_expr = (
        "min(zoom+0.0008,1.12)" if zoom_dir == "in" else "if(eq(on,1),1.12,max(zoom-0.0008,1.0))"
    )
    fps = 30
    frames = int(duration * fps)

    vf = (
        f"scale=1080:1920:force_original_aspect_ratio=decrease,"
        f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"zoompan=z='{zoom_expr}':d={frames}:s=1080x1920:fps={fps},"
        f"format=yuv420p"
    )
    _run_ffmpeg([
        "-loop", "1",
        "-i", str(image_path),
        "-vf", vf,
        "-t", f"{duration:.2f}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-an",
        str(out_mp4),
    ])


def _escape_ass_path(path: Path) -> str:
    return str(path).replace("\\", "/").replace(":", "\\:")


def build_vertical_video(
    image_paths: list[Path],
    audio_path: Path,
    out_mp4: Path,
    subtitle_path: Path | None = None,
    bgm_path: Path | None = None,
    clip_paths: list[Path] | None = None,
    duration_per_shot: float = 4.0,
) -> Path:
    """
    Bangun video vertikal 9:16 (1080x1920) tanpa banner/teks harga.
    - Pakai klip eksternal (mis. Veo) jika tersedia di clip_paths.
    - Kekurangannya otomatis diisi motion shot FFmpeg dari image_paths.
    """
    if not image_paths and not clip_paths:
        raise ValueError("Butuh minimal satu gambar atau klip video")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    provided_clips = [p for p in (clip_paths or []) if p.exists()]

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        shots: list[Path] = []

        # 1. Masukkan klip siap pakai (mis. hasil Veo) yang sudah dinormalisasi
        for idx, clip in enumerate(provided_clips):
            norm_clip = tmp / f"clip_{idx:02d}.mp4"
            _run_ffmpeg([
                "-i", str(clip),
                "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,fps=30,format=yuv420p",
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "23",
                "-an",
                str(norm_clip),
            ])
            shots.append(norm_clip)

        # 2. Isi sisa slot dengan motion shot dari foto produk (tanpa teks harga)
        if not shots and image_paths:
            for idx, img in enumerate(image_paths[:3]):
                shot_path = tmp / f"motion_{idx:02d}.mp4"
                _make_motion_clip(img, shot_path, duration=duration_per_shot, index=idx)
                shots.append(shot_path)

        # 3. Gabung semua shot menjadi satu video dasar
        concat_list = tmp / "shots.txt"
        concat_list.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in shots) + "\n",
            encoding="utf-8",
        )
        base_video = tmp / "base_video.mp4"
        _run_ffmpeg([
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_list),
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-pix_fmt", "yuv420p",
            str(base_video),
        ])

        # 4. Subtitle opsional (tanpa drawtext harga)
        video_for_mux = base_video
        if subtitle_path and subtitle_path.exists():
            sub_video = tmp / "subbed.mp4"
            sub_filter = f"ass='{_escape_ass_path(subtitle_path)}'"
            _run_ffmpeg([
                "-i", str(base_video),
                "-vf", sub_filter,
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "23",
                "-pix_fmt", "yuv420p",
                str(sub_video),
            ])
            video_for_mux = sub_video

        # 5. Campur audio narasi (+ BGM opsional)
        if bgm_path and bgm_path.exists():
            _run_ffmpeg([
                "-i", str(video_for_mux),
                "-i", str(audio_path),
                "-stream_loop", "-1",
                "-i", str(bgm_path),
                "-filter_complex",
                "[1:a]volume=1.0[voice];[2:a]volume=0.18[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v:0",
                "-map", "[aout]",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                "-shortest",
                str(out_mp4),
            ])
        else:
            _run_ffmpeg([
                "-i", str(video_for_mux),
                "-i", str(audio_path),
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                "-shortest",
                str(out_mp4),
            ])

    return out_mp4
