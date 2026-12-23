from __future__ import annotations

import argparse
import asyncio
import os
import urllib.request
from pathlib import Path

import edge_tts

from src.script_gen import generate_script
from src.video_maker import build_vertical_video


def _download_images(image_urls: list[str], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for idx, url in enumerate(image_urls):
        clean_url = url.strip()
        if not clean_url:
            continue
        dest = out_dir / f"product_{idx:02d}.jpg"
        req = urllib.request.Request(
            clean_url,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            dest.write_bytes(resp.read())
        paths.append(dest)
    return paths


async def _synthesize_voice(text: str, out_mp3: Path, voice: str = "id-ID-GadisNeural") -> Path:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(out_mp3))
    return out_mp3


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pipeline video Shopee Affiliate (tanpa harga)")
    parser.add_argument("--title", required=True, help="Nama produk")
    parser.add_argument("--notes", default="", help="Catatan/keunggulan opsional")
    parser.add_argument("--link", default="", help="Link affiliate milikmu apa adanya")
    parser.add_argument("--images", default="", help="Daftar URL gambar dipisah koma")
    parser.add_argument("--out-dir", default="build_out", help="Folder output")
    parser.add_argument("--bgm", default="", help="Path opsional file BGM mp3")
    parser.add_argument("--subtitle", default="", help="Path opsional file subtitle .ass")
    parser.add_argument("--voice", default=os.getenv("TTS_VOICE", "id-ID-GadisNeural"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Unduh foto produk
    urls = [u for u in args.images.split(",") if u.strip()]
    image_paths = _download_images(urls, out_dir / "images")
    if not image_paths:
        raise ValueError("Tidak ada gambar valid yang berhasil diunduh")

    # 2. Generate naskah, caption, dan veo_prompt (tanpa harga)
    script = generate_script(
        title=args.title,
        notes=args.notes,
        affiliate_link=args.link,
    )

    # 3. Render suara TTS
    audio_path = out_dir / "voice.mp3"
    asyncio.run(_synthesize_voice(script["voice_text"], audio_path, voice=args.voice))

    # 4. Klip Veo opsional (kosongkan dulu agar fallback ke motion shot FFmpeg)
    veo_clips: list[Path] | None = None

    # 5. Bangun video vertikal 9:16 tanpa banner harga
    final_mp4 = out_dir / "final_video.mp4"
    bgm_path = Path(args.bgm) if args.bgm and Path(args.bgm).exists() else None
    subtitle_path = Path(args.subtitle) if args.subtitle and Path(args.subtitle).exists() else None

    build_vertical_video(
        image_paths=image_paths,
        audio_path=audio_path,
        out_mp4=final_mp4,
        subtitle_path=subtitle_path,
        bgm_path=bgm_path,
        clip_paths=veo_clips,
    )

    # 6. Simpan caption siap kirim ke Telegram / upload manual
    caption_file = out_dir / "caption.txt"
    caption_file.write_text(script["caption"], encoding="utf-8")

    print(f"DONE: {final_mp4}")
    print(f"CAPTION: {caption_file}")


if __name__ == "__main__":
    main()
