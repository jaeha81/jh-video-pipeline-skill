import asyncio, json, os, re, subprocess
from pathlib import Path
from server.db import DATA_DIR

VOICE = "ko-KR-HyunsuMultilingualNeural"
PRONUNCIATIONS = json.loads((Path(__file__).with_name("pronounce.json")).read_text(encoding="utf-8"))
UNIT_TERMS = {"GB", "MB", "GHz", "kg", "cm", "mm", "km"}


def apply_pronunciation(text) -> str:
    """Replace only standalone dictionary terms in text sent to the TTS provider."""
    for source, spoken in sorted(PRONUNCIATIONS.items(), key=lambda item: len(item[0]), reverse=True):
        if source == "%":
            text = text.replace(source, spoken)
        elif source in UNIT_TERMS:
            text = re.sub(rf"(?<![A-Za-z_]){re.escape(source)}(?![A-Za-z_])", spoken, text)
        else:
            text = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(source)}(?![A-Za-z0-9_])", spoken, text)
    return text


def subtitle_text(spoken_text, source_text) -> str:
    """Keep captions sourced from the unmodified script, never from TTS text."""
    if spoken_text == apply_pronunciation(source_text):
        return source_text
    for source_sentence in re.findall(r"[^.!?]+(?:[.!?]+|$)", source_text):
        if spoken_text == apply_pronunciation(source_sentence):
            return source_sentence
    for source, spoken in sorted(PRONUNCIATIONS.items(), key=lambda item: len(item[1]), reverse=True):
        spoken_text = spoken_text.replace(spoken, source)
    return spoken_text


def probe_seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(path)], capture_output=True, text=True, check=True, timeout=30).stdout
    return float(out.strip())


async def synthesize(text, path):
    import edge_tts
    spoken_text = apply_pronunciation(text)
    cues = []
    with open(path, "wb") as f:
        async for chunk in edge_tts.Communicate(spoken_text, VOICE, boundary="SentenceBoundary").stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "SentenceBoundary":
                start = chunk["offset"] / 1e7
                cues.append({"start": start, "end": start + chunk["duration"] / 1e7, "text": subtitle_text(chunk["text"], text)})
    return cues


def run(ctx, report):
    root = DATA_DIR / "projects" / str(ctx["id"]); paragraphs = json.loads((root / "script.json").read_text(encoding="utf-8")); items = []
    if os.getenv("STUDIO_FAKE") == "1":
        items = [{"n": p["n"], "file": f"narr_{p['n']:02d}.mp3", "duration_s": len(p["text"]) / 5.1, "cues": []} for p in paragraphs]
    else:
        for i, p in enumerate(paragraphs):
            report(int(i * 90 / len(paragraphs)), f"문단 {i + 1}/{len(paragraphs)} 음성 생성")
            name = f"narr_{p['n']:02d}.mp3"
            try:
                cues = asyncio.run(synthesize(p["text"], root / name))
            except Exception as exc:
                raise RuntimeError(f"Edge TTS 음성 생성에 실패했습니다(문단 {p['n']}).") from exc
            items.append({"n": p["n"], "file": name, "duration_s": probe_seconds(root / name), "cues": cues})
    (root / "narration.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8"); report(100, "나레이션 완료")
    return {"count": len(items), "total_s": round(sum(x["duration_s"] for x in items), 1), "provider": "edge"}
