import argparse
from pathlib import Path

from src.script_gen import generate_script
from src.tts_gen import generate_voice_and_srt
from src.video_maker import build_vertical_video, download_images
from src.telegram_send import send_video_package


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--price", default="Cek di keranjang")
    parser.add_argument("--notes", default="Kualitas bagus, harga terjangkau")
    parser.add_argument("--link", required=True)
    parser.add_argument("--images", required=True, help="URL dipisah koma")
    parser.add_argument("--voice", default="id-ID-GadisNeural")
    args = parser.parse_args()

    work_dir = Path("build_out")
    work_dir.mkdir(parents=True, exist_ok=True)

    script = generate_script(args.title, args.price, args.notes, args.link)

    mp3_path = work_dir / "voice.mp3"
    srt_path = work_dir / "subs.srt"
    generate_voice_and_srt(script["voice_text"], str(mp3_path), str(srt_path), args.voice)

    image_urls = [u.strip() for u in args.images.split(",") if u.strip()]
    image_paths = download_images(image_urls, work_dir)

    final_mp4 = work_dir / "shopee_video.mp4"
    font_path = Path("assets/font.ttf")
    build_vertical_video(
        image_paths=image_paths,
        mp3_path=mp3_path,
        srt_path=srt_path,
        output_mp4=final_mp4,
        font_path=font_path if font_path.exists() else None,
    )

    send_video_package(final_mp4, script["caption"], args.link)


if __name__ == "__main__":
    main()
