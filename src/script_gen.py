from __future__ import annotations

import json
import os
import re
from typing import Any
from urllib import error, request


DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")


def _strip_prices(text: str) -> str:
    """Bersihkan sisa nominal harga jika model sempat kelepasan menulisnya."""
    cleaned = re.sub(r"(?i)\b(?:rp\.?|idr)\s*\d[\d.,]*(?:\s*(?:rb|ribu|jt|juta|k))?\b", "", text)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned


def _fallback_script(title: str, notes: str, affiliate_link: str) -> dict[str, str]:
    clean_title = title.strip() or "Produk Pilihan"
    clean_notes = notes.strip()

    if clean_notes:
        voice_text = (
            f"Lagi cari {clean_title}? Yang ini menarik karena {clean_notes}. "
            "Cek detail dan keranjang kuningnya sebelum kehabisan."
        )
        veo_prompt = (
            f"Clean vertical product showcase of {clean_title}, highlighting {clean_notes}. "
            "Smooth slow camera push-in, soft natural studio lighting, realistic textures, "
            "no text, no watermarks, no price tags."
        )
    else:
        voice_text = (
            f"Lagi cari {clean_title}? Cek detail lengkapnya lewat keranjang kuning "
            "biar makin yakin sebelum checkout."
        )
        veo_prompt = (
            f"Clean vertical product showcase of {clean_title}. "
            "Smooth slow orbit camera, soft natural lighting, realistic materials, "
            "no text, no watermarks, no price tags."
        )

    caption_lines = [clean_title]
    if clean_notes:
        caption_lines.append(f"Catatan: {clean_notes}")
    caption_lines.append("Produk ada di keranjang kuning.")
    if affiliate_link.strip():
        caption_lines.append(f"Link: {affiliate_link.strip()}")

    return {
        "voice_text": voice_text,
        "caption": "\n".join(caption_lines),
        "veo_prompt": veo_prompt,
    }


def _extract_json_object(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL).strip()
    match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not match:
        raise ValueError("Response Gemini bukan JSON valid")
    return json.loads(match.group(0))


def generate_script(
    title: str,
    notes: str = "",
    affiliate_link: str = "",
    api_key: str | None = None,
    model: str | None = None,
) -> dict[str, str]:
    key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    model_name = (model or DEFAULT_MODEL).strip()
    clean_title = title.strip() or "Produk Pilihan"
    clean_notes = notes.strip()
    clean_link = affiliate_link.strip()

    if not key:
        return _fallback_script(clean_title, clean_notes, clean_link)

    notes_block = clean_notes if clean_notes else "(tidak ada catatan tambahan; jangan mengarang spesifikasi palsu)"
    prompt = (
        "Kamu adalah copywriter video pendek vertikal (9:16) untuk Shopee Video.\n"
        "ATURAN WAJIB:\n"
        "1. JANGAN PERNAH menyebutkan harga, diskon, nominal rupiah, 'Rp', 'rb', atau 'ribu' di mana pun.\n"
        "2. Pakai catatan produk HANYA jika ada; jika kosong, fokus ke manfaat umum yang wajar dari nama produk.\n"
        "3. Arahkan penonton ke keranjang kuning secara natural.\n"
        "4. 'veo_prompt' harus dalam bahasa Inggris, mendeskripsikan gerakan kamera & pencahayaan produk, "
        "tanpa teks/watermark/label harga di layar.\n\n"
        f"Nama produk: {clean_title}\n"
        f"Catatan opsional: {notes_block}\n\n"
        "Balas HANYA dalam JSON valid dengan key: voice_text, caption, veo_prompt."
    )

    url = f"[https://generativelanguage.googleapis.com/v1beta/models/](https://generativelanguage.googleapis.com/v1beta/models/){model_name}:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.6},
    }

    req = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text_out = (
            body["candidates"][0]["content"]["parts"][0]["text"]
        )
        parsed = _extract_json_object(text_out)

        voice_text = _strip_prices(str(parsed.get("voice_text", "")))
        caption = _strip_prices(str(parsed.get("caption", "")))
        veo_prompt = str(parsed.get("veo_prompt", "")).strip()

        if not voice_text or not caption:
            return _fallback_script(clean_title, clean_notes, clean_link)

        if clean_link and clean_link not in caption:
            caption = f"{caption}\nLink: {clean_link}"

        if not veo_prompt:
            veo_prompt = _fallback_script(clean_title, clean_notes, clean_link)["veo_prompt"]

        return {
            "voice_text": voice_text,
            "caption": caption,
            "veo_prompt": veo_prompt,
        }
    except (error.URLError, KeyError, IndexError, ValueError, TimeoutError):
        return _fallback_script(clean_title, clean_notes, clean_link)
