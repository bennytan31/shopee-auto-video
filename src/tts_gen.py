import asyncio
import edge_tts


async def _synthesize(text: str, mp3_path: str, srt_path: str, voice: str) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice)
    submaker = edge_tts.SubMaker()

    with open(mp3_path, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                submaker.feed(chunk)

    srt_content = submaker.get_srt()
    with open(srt_path, "w", encoding="utf-8") as srt_file:
        srt_file.write(srt_content)


def generate_voice_and_srt(
    text: str,
    mp3_path: str = "output.mp3",
    srt_path: str = "output.srt",
    voice: str = "id-ID-GadisNeural",
) -> tuple[str, str]:
    asyncio.run(_synthesize(text, mp3_path, srt_path, voice))
    return mp3_path, srt_path
