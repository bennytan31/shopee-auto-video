import json
import os
from google import genai


def generate_script(title: str, price: str, notes: str, link: str) -> dict:
    api_key = os.environ["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)

    prompt = f"""
Buatkan naskah video pendek Shopee Affiliate berbahasa Indonesia yang natural, singkat, dan persuasif (durasi baca sekitar 25-35 detik).
Produk: {title}
Harga: {price}
Catatan keunggulan: {notes}
Link: {link}

Balas HANYA dalam JSON valid dengan format:
{{
  "voice_text": "teks narasi untuk voice over tanpa emoji",
  "caption": "caption singkat untuk upload video + 3-5 hashtag relevan"
}}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )

    raw = (response.text or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.startswith("json"):
            raw = raw[4:].strip()

    try:
        data = json.loads(raw)
        voice_text = str(data.get("voice_text", "")).strip()
        caption = str(data.get("caption", "")).strip()
    except Exception:
        voice_text = f"Rekomendasi {title}. Harga {price}. {notes}. Cek keranjang kuning sekarang."
        caption = f"{title} - {price}\n{notes}\n#shopeehaul #racunshopee #rekomendasi"

    if not voice_text:
        voice_text = f"Rekomendasi {title}. {notes}."
    if not caption:
        caption = f"{title} - {price}\n#shopeehaul #racunshopee"

    return {"voice_text": voice_text, "caption": caption}
