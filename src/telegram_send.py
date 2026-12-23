import os
from pathlib import Path
import requests


def send_video_package(video_path: Path, caption: str, affiliate_link: str) -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    url = f"https://api.telegram.org/bot{token}/sendVideo"

    message = f"{caption}\n\nLink Affiliate:\n{affiliate_link}\n\nCatatan: Aktifkan label AI jika diperlukan saat upload."
    with open(video_path, "rb") as vid:
        resp = requests.post(
            url,
            data={"chat_id": chat_id, "caption": message[:1024], "supports_streaming": "true"},
            files={"video": (video_path.name, vid, "video/mp4")},
            timeout=120,
        )
    resp.raise_for_status()
