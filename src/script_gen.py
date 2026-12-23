import json
import os
from google import genai


def generate_script(product_title: str, price_text: str, notes: str, affiliate_link: str) -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    prompt = f"""
Buatkan naskah video Shopee Affiliate pendek (15-25 detik) dalam Bahasa Indonesia yang natural dan persuasif.
Data produk:
- Nama: {product_title}
- Perkiraan harga: {price_text}
- Catatan/keunggulan: {notes}
- Link: {affiliate_link}

Balas HANYA dengan JSON valid tanpa markdown fence, struktur:
{{
  "hook": "kalimat pembuka max 10 kata",
  "body": "2-3 kalimat keunggulan dan solusi masalah pembeli",
  "cta": "ajakan singkat cek keranjang kuning",
  "caption": "caption pendek + 5 hashtag relevan"
}}
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    raw = (response.text or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    data = json.loads(raw)
    voice_text = f"{data['hook']}. {data['body']} {data['cta']}"
    return {
        "hook": data["hook"],
        "body": data["body"],
        "cta": data["cta"],
        "voice_text": voice_text,
        "caption": data["caption"],
    }
