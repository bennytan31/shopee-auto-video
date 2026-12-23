import os
import time
from pathlib import Path
import requests


def send_video_package(video_path: Path, caption: str, affiliate_link: str) -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"].strip()
    chat_id = os.environ["TELEGRAM_CHAT_ID"].strip()
    url = f"https://api.telegram.org/bot{token}/sendVideo"

    message = (
        f"{caption}\n\nLink Affiliate:\n{affiliate_link}\n\n"
        "Catatan: Aktifkan label AI jika diperlukan saat upload."
    )[:1024]

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            with open(video_path, "rb") as vid:
                resp = requests.post(
                    url,
                    data={
                        "chat_id": chat_id,
                        "caption": message,
                        "supports_streaming": "true",
                    },
                    files={"video": (video_path.name, vid, "video/mp4")},
                    timeout=180,
                )
            if not resp.ok:
                raise RuntimeError(f"Telegram API {resp.status_code}: {resp.text}")
            return
        except Exception as err:
            last_err = err
            if attempt < 3:
                time.sleep(5 * attempt)

    raise RuntimeError(f"Gagal kirim video ke Telegram setelah 3x percobaan: {last_err}")
