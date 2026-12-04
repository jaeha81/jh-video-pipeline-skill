from __future__ import annotations

import json, os, subprocess
from pathlib import Path
from server.db import DATA_DIR
from skills.render.run import LOGO_PATH, bottom_gradient_filter, ff, logo_filter, probe_seconds, write_ass_subtitles, write_srt, wrap_title

FONT = "C\\:/Windows/Fonts/malgunbd.ttf"
SUB_STYLE = "FontName=Malgun Gothic,FontSize=14,Bold=1,BorderStyle=3,OutlineColour=&H80000000,BackColour=&H80000000,Outline=6,Shadow=0,Alignment=2,MarginV=110,PrimaryColour=&H00FFFFFF"


def wrap(text: str, width: int = 14) -> str:
    """제목을 세로 화면 폭에 맞게 두 줄 이내로 나눈다."""
    return wrap_title(text, width)


def run(ctx, report):
    root = DATA_DIR / "projects" / str(ctx["id"])
    narration = json.loads((root / "narration.json").read_text(encoding="utf-8"))
    script = {x["n"]: x for x in json.loads((root / "script.json").read_text(encoding="utf-8"))}
    eligible = [x for x in narration if x.get("duration_s", 0) <= 180][:3]
    outdir = root / "shorts"; outdir.mkdir(exist_ok=True); result = []
    for index, item in enumerate(eligible, 1):
        report(int((index - 1) * 100 / max(1, len(eligible))), f"숏폼 {index}/{len(eligible)} 만드는 중")
        title = (script[item["n"]].get("title", "Short") + " #shorts")[:100]
        name = f"short_{index:02d}"
        if os.getenv("STUDIO_FAKE") == "1":
            (outdir / f"{name}.mp4").write_bytes(b"placeholder"); seconds = round(float(item["duration_s"]), 1)
        else:
            write_srt([(c["start"], c["end"], c["text"]) for c in item.get("cues", [])], outdir / f"{name}.srt", limit=14)
            write_ass_subtitles([(c["start"], c["end"], c["text"]) for c in item.get("cues", [])], outdir / f"{name}.ass",
                                limit=14, width=1080, height=1920, font_size=62, margin_v=260)
            # \r\n 으로 쓰면 drawtext 가 줄 사이에 빈 줄을 하나 더 그린다 → 바이트로 \n 만 쓴다.
            (outdir / f"{name}.txt").write_bytes(wrap(script[item["n"]].get("title", "")).encode("utf-8"))
            vf = ("[0:v]split[bg][fg];[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:10[bg];"
                  "[fg]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[base];")
            vf += (f"{bottom_gradient_filter('[base]', '[shaded]', 1080, 1920)};"
                  f"[shaded]subtitles=shorts/{name}.ass,"
                  f"drawtext=fontfile='{FONT}':textfile=shorts/{name}.txt:fontsize=64:fontcolor=white:line_spacing=14:"
                  "box=1:boxcolor=black@0.55:boxborderw=24:x=(w-text_w)/2:y=230[styled];")
            logo_args = ["-loop", "1", "-i", str(LOGO_PATH)] if LOGO_PATH.exists() else []
            vf += logo_filter("[styled]", "[out]", 60, 90)
            ff(["-i", f"render/p{item['n']:02d}.mp4", *logo_args, "-filter_complex", vf, "-map", "[out]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "160k", f"shorts/{name}.mp4"], root)
            seconds = round(probe_seconds(outdir / f"{name}.mp4"), 1)
        result.append({"n": index, "paragraph": item["n"], "file": f"/files/{ctx['id']}/shorts/{name}.mp4", "duration_s": seconds, "title": title})
    (root / "shorts.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    report(100, "숏폼 완료")
    return result
