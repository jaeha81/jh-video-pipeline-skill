import json, math, os, subprocess
import re
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from server.db import DATA_DIR

W, H, FPS = 1920, 1080, 30
VENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS)]  # 중간 조각: 다시 압축되므로 손실을 줄인다
FINAL_VENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]
AENC = ["-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]
FILL = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
SUB_STYLE = "FontName=Malgun Gothic,FontSize=22,Bold=1,BorderStyle=3,OutlineColour=&H80000000,BackColour=&H80000000,Outline=6,Shadow=0,MarginV=40,PrimaryColour=&H00FFFFFF"
LOGO_PATH = Path(__file__).resolve().parents[2] / "assets" / "logo.png"
LONG_SUBTITLE_LIMIT = 22
BAND_SUBTITLE_LIMIT = 24  # 한 줄 띠 자막의 최대 글자 수
CLIP_WORKERS = 6
VOICE_GAIN_DB = 1.8  # raise the narration to the target loudness
MUSIC_VOLUME = 0.15
SFX_RATE = 48000


def ff(args, cwd, timeout=1800):
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], cwd=cwd, check=True, capture_output=True, text=True, timeout=timeout)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("ffmpeg 렌더 실패: " + (exc.stderr or "")[-300:]) from exc
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise RuntimeError("ffmpeg 렌더 실패(시간 초과 또는 실행 불가)") from exc


def probe_seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(path)], capture_output=True, text=True, check=True, timeout=30).stdout
    return float(out.strip())


def clip(item, seconds, out, cwd):
    """소재 1개 → 소리 없는 1080p 조각. 영상은 반복·자르기, 사진은 느린 줌."""
    if item["kind"] == "card":
        try:
            from skills.motion.run import render_card
            scene = item.get("scene")
            if scene and scene.get("file"):
                scene = {**scene, "file": str(cwd / scene["file"])}
            render_card(item.get("text", ""), seconds, cwd / out, scene, item.get("cues"))
            item["card_render"] = "motion"
            return
        except Exception as exc:
            # 조용히 바꾸면 품질이 떨어진 걸 아무도 모른다 — 이유를 남겨 결과·화면 경고로 올린다.
            item["card_render"] = "static"
            item["card_error"] = f"{type(exc).__name__}: {exc}"[:200]
        text = cwd / (out + ".txt")
        text.parent.mkdir(parents=True, exist_ok=True)
        text.write_bytes(wrap_title(item.get("text", "")).encode("utf-8"))  # \r\n 이면 drawtext 가 빈 줄을 그린다
        title = f"drawtext=fontfile='C\:/Windows/Fonts/malgunbd.ttf':textfile='{out}.txt':fontsize=96:fontcolor=white:box=1:boxcolor=black@0.45:boxborderw=30:x=(w-text_w)/2:y=(h-text_h)/2-80"
        # Text cards must not reuse footage that may already contain large text.
        ff(["-f", "lavfi", "-i", f"color=c=#14161c:s={W}x{H}:r={FPS}", "-t", f"{seconds:.3f}", "-vf", title, "-an", *VENC, out], cwd)
    elif item["kind"] == "video":
        ff(["-stream_loop", "-1", "-i", item["file"], "-t", f"{seconds:.3f}", "-vf", FILL, "-an", *VENC, out], cwd)
    else:
        frames = math.ceil(seconds * FPS)
        zoom = f"scale={W * 3 // 2}:{H * 3 // 2}:force_original_aspect_ratio=increase,crop={W * 3 // 2}:{H * 3 // 2},zoompan=z='min(zoom+0.0006,1.15)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},setsar=1"
        ff(["-i", item["file"], "-vf", zoom, "-frames:v", str(frames), "-an", *VENC, out], cwd)


def clip_job(job):
    """다른 프로세스에서 조각 하나를 만들고, 결과 표시만 돌려준다."""
    item, seconds, out, cwd = job
    clip(item, seconds, out, cwd)
    return {key: item[key] for key in ("card_render", "card_error") if key in item}


def concat(parts, out, cwd, list_name):
    (cwd / list_name).write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    ff(["-f", "concat", "-safe", "0", "-i", list_name, "-c", "copy", out], cwd)


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_subtitle_entries(entries, limit=LONG_SUBTITLE_LIMIT, max_lines=2):
    """Split each narration cue into word-wrapped lines of at most max_lines, preserving cue time."""
    pieces = []
    for start, end, text in entries:
        lines = (wrap_title(text, limit) if max_lines == 1 else wrap_subtitle(text, limit)).splitlines()
        groups = [lines[index:index + max_lines] for index in range(0, len(lines), max_lines)] or [[]]
        weights = [max(1, len(" ".join(group))) for group in groups]
        total = sum(weights)
        cursor = start
        for index, (group, weight) in enumerate(zip(groups, weights)):
            next_cursor = end if index == len(groups) - 1 else cursor + (end - start) * weight / total
            pieces.append((cursor, next_cursor, "\n".join(group)))
            cursor = next_cursor
    # 나레이션 문장 시각이 0.05초씩 겹치면 libass 가 두 자막을 위로 쌓아 글씨가 겹쳐 보인다.
    pieces.sort(key=lambda piece: piece[0])
    for index in range(len(pieces) - 1):
        start, end, text = pieces[index]
        pieces[index] = (start, min(end, pieces[index + 1][0]), text)
    return [piece for piece in pieces if piece[1] > piece[0]]


def write_srt(entries, path, limit=LONG_SUBTITLE_LIMIT):
    entries = split_subtitle_entries(entries, limit)
    path.write_text("".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{text}\n\n" for i, (a, b, text) in enumerate(entries, 1)), encoding="utf-8")


def wrap_subtitle(text, limit=32):
    """한글은 libass 가 낱말 중간에서 끊으므로, 띄어쓰기 기준으로 limit 자 이하 줄로 미리 나눈다."""
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > limit:
            lines.append(line); line = word
        else:
            line = f"{line} {word}" if line else word
    return "\n".join(lines + [line] if line else lines)


def wrap_title(text: str, limit: int = 18) -> str:
    """Wrap title cards at whitespace only; never split a Korean word or token.
    줄 길이를 고르게 맞춰 「시대」처럼 한 낱말만 남는 줄을 막는다."""
    text = text.strip()
    count = len(wrap_subtitle(text, limit).splitlines())
    if count <= 1:
        return text
    for target in range(math.ceil(len(text) / count), limit + 1):
        wrapped = wrap_subtitle(text, target)
        if len(wrapped.splitlines()) <= count:
            return wrapped
    return wrap_subtitle(text, limit)


def ass_time(t):
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass_subtitles(entries, path, limit=LONG_SUBTITLE_LIMIT, width=W, height=H, font_size=54, margin_v=60, band=False):
    """Write bottom-aligned white subtitles. band=True is one line on a dark strip; otherwise the video filter supplies a gradient."""
    border = "&H000E1214,&H000E1214,-1,0,0,0,100,100,0,0,3,12,0" if band else "&H50000000,&H00000000,-1,0,0,0,100,100,0,0,1,3,1"
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Subtitle,Malgun Gothic,{font_size},&H00DDEBF2,&H000000FF,{border},2,40,40,{margin_v},1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    events = []
    for start, end, text in split_subtitle_entries(entries, limit, 1 if band else 2):
        content = text.replace("\\", "\\\\").replace("\n", r"\N")
        events.append(f"Dialogue: 1,{ass_time(start)},{ass_time(end)},Subtitle,,0,0,0,,{content}")
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def logo_filter(source: str, output: str, x: int, y: int, logo_input: int = 1) -> str:
    """Return the filter segment for a 70% logo image or the JH fallback."""
    if LOGO_PATH.exists():
        return f"[{logo_input}:v]scale=80:-1,format=rgba,colorchannelmixer=aa=0.7[logo];{source}[logo]overlay={x}:{y}:shortest=1{output}"
    return (f"{source}drawtext=fontfile='C\\:/Windows/Fonts/malgunbd.ttf':text='JH':"
            f"fontsize=48:fontcolor=0xD4AF37@0.7:borderw=2:bordercolor=black@0.5:x={x}:y={y}{output}")


def bottom_gradient_filter(source: str, output: str, width=W, height=H) -> str:
    """A full-width bottom 30% transparent-to-70%-black subtitle shadow."""
    shade_h = round(height * 0.30)
    # 그림자는 한 장만 그려 반복하고(geq 는 느리다), shortest=1 로 본 영상과 함께 끝낸다.
    # 끝없는 color 소스를 그냥 겹치면 ffmpeg 가 안 끝나 30분 시간 초과로 렌더가 죽는다.
    return (f"color=c=black:s={width}x{shade_h}:d=1:r=1,format=rgba,"
            "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='178*Y/H',loop=-1:size=1[subtitle_shadow];"
            f"{source}[subtitle_shadow]overlay=0:H-h:shortest=1{output}")


def item_durations(items, duration_s):
    """새 footage의 음성 상대 시각을 클립 길이로 바꾼다."""
    if not items or any("start" not in item for item in items):
        return [duration_s / max(1, len(items))] * len(items)
    ordered = sorted(items, key=lambda item: item["start"])
    return [max(0.05, (ordered[index + 1]["start"] if index + 1 < len(ordered) else duration_s) - item["start"])
            for index, item in enumerate(ordered)]


def sfx_sound(kind):
    """효과음 한 개를 소리 파형으로 만든다."""
    def env(seconds, decay):
        t = np.arange(int(SFX_RATE * seconds)) / SFX_RATE
        return t, np.exp(-t * decay)
    noise = np.random.default_rng(3)
    if kind == "tick":
        t, e = env(.05, 90)
        return np.sin(math.tau * 1700 * t) * e * .5
    if kind == "pop":
        t, e = env(.1, 40)
        return np.sin(math.tau * (420 * t + 2600 * t * t)) * e * .7
    if kind == "thud":
        t, e = env(.26, 16)
        return (np.sin(math.tau * 92 * t) + .25 * noise.normal(size=t.size) * np.exp(-t * 90)) * e
    if kind == "ding":
        t, e = env(.7, 7)
        return (np.sin(math.tau * 880 * t) + .5 * np.sin(math.tau * 1320 * t)) * e * .45
    t, _ = env(.42, 1)  # 장 표지가 쓸고 가는 소리
    raw = np.convolve(noise.normal(size=t.size), np.ones(24) / 24, "same")
    return raw * np.sin(math.pi * t / t[-1]) ** 2 * 3.2


def sfx_track(marks, seconds, path, level=.22):
    """(시각, 종류) 목록을 소리 파일 한 개로 만든다."""
    track = np.zeros(int(SFX_RATE * seconds) + SFX_RATE)
    for at, kind in marks:
        sound, first = sfx_sound(kind), int(at * SFX_RATE)
        track[first:first + sound.size] += sound[:max(0, track.size - first)]
    pcm = (np.clip(track * level, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(SFX_RATE)
        out.writeframes(pcm.tobytes())


def framed_filters(music_input, sfx_input, duration):
    """고정 틀 영상의 마감: 띠 자막만 얹고, 음성·음악·효과음을 목표 음량으로 섞는다."""
    return ("[0:v]subtitles=final.ass[out];"
            f"[0:a]volume={VOICE_GAIN_DB}dB[voice];"
            f"[{music_input}:a]volume={MUSIC_VOLUME},afade=t=in:st=0:d=2,afade=t=out:st={max(0, duration - 3):.3f}:d=3[bgm];"
            f"[voice][bgm][{sfx_input}:a]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.9:level=false[aout]")


def final_filters(music_input=None, duration=0, intro_s=0):
    marked = "[marked]" if intro_s else "[out]"
    visual = f"{bottom_gradient_filter('[0:v]', '[shaded]')};[shaded]subtitles=final.ass[sub];{logo_filter('[sub]', marked, 50, 50)}"
    if intro_s:  # 제목 인트로는 확정된 화면 그대로: 자막 그림자·로고를 그 구간만 원본으로 덮는다
        visual += f";[marked][0:v]overlay=0:0:enable='lt(t,{intro_s:.3f})'[out]"
    if music_input is None:
        return visual
    return (visual + f";[{music_input}:a]volume=0.20,afade=t=in:st=0:d=2,afade=t=out:st={max(0, duration - 3):.3f}:d=3[bgm];"
            "[0:a][bgm]amix=inputs=2:duration=first:normalize=0[aout]")


def story_episode(root):
    path = root / "story.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("episode")
    except (json.JSONDecodeError, OSError):
        return None


def thumbnail_spec(root):
    """Read the optional story thumbnail line without making it mandatory."""
    brief = root / "brief.md"
    if not (root / "story.json").is_file() or not brief.is_file():
        return None, None
    match = re.search(r"^thumbnail:\s*([^|\r\n]+?)\s*\|\s*([^|\r\n]+?)\s*\|\s*([^|\r\n]+?)\s*$", brief.read_text(encoding="utf-8"), re.MULTILINE)
    if not match:
        return None, "썸네일 문구가 없어 만들지 않았습니다."
    episode = story_episode(root)
    if isinstance(episode, bool) or not isinstance(episode, int) or episode < 1:
        return None, "썸네일 회차를 읽지 못해 만들지 않았습니다."
    spec = {"top": match.group(1).strip(), "bottom": match.group(2).strip(), "icon": match.group(3).strip(), "episode": episode}
    evidence = re.search(r"^revenue_evidence:\s*(.+?)\s*$", brief.read_text(encoding="utf-8"), re.MULTILINE)
    if evidence:
        spec["revenue_evidence"] = evidence.group(1)
    return spec, None


def render_story_thumbnail(root):
    spec, warning = thumbnail_spec(root)
    if warning or spec is None:
        return warning
    try:
        from skills.thumbnail.run import render_thumbnail
        render_thumbnail(spec, root / "thumbnail.jpg")
    except Exception as exc:
        return f"썸네일 생성 실패: {exc}"
    return None


def run(ctx, report):
    allowed = ctx["license_status"] == "allowed"
    root = DATA_DIR / "projects" / str(ctx["id"])
    root.mkdir(parents=True, exist_ok=True)
    narration = json.loads((root / "narration.json").read_text(encoding="utf-8"))
    footage = json.loads((root / "footage.json").read_text(encoding="utf-8"))
    use_original = allowed and (root / "source.mp4").exists()
    if os.getenv("STUDIO_FAKE") == "1":
        (root / "final.mp4").write_bytes(b"placeholder")
        blocks = [{"type": "narration", "n": x["n"]} for x in narration]
        if allowed:
            blocks.insert(1, {"type": "original", "n": 1})
        warning = render_story_thumbnail(root)
        return {"duration_s": 545, "min_s": 480, "pass": True, "original_ratio": 0.5 if allowed else 0.0, "blocks": blocks, "output": f"/files/{ctx['id']}/final.mp4", "warnings": [warning] if warning else []}

    work = root / "render"; work.mkdir(exist_ok=True)
    original_budget = float(next((s["result"] or {} for s in ctx["steps"] if s["key"] == "script"), {}).get("original_s", 0)) if use_original else 0
    original_each = original_budget / max(1, len(narration) - 1)
    segments, blocks, subs, cursor, source_pos, original_total = [], [], [], 0.0, 0.0, 0.0
    intro_s = 0
    episode = story_episode(root)
    intro =DATA_DIR / "series_intro" / f"title_ep{episode}.mp4" if episode is not None else None
    if intro and intro.is_file():
        intro_name = "render/series_intro.mp4"
        ff(["-i", str(intro), "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000", "-map", "0:v:0", "-map", "1:a:0",
            "-vf", FILL, *VENC, *AENC, "-shortest", intro_name], root)
        segments.append(intro_name.split("/", 1)[1])
        cursor = intro_s = probe_seconds(root / intro_name)
        blocks.append({"type": "intro", "episode": episode})
    plans, marks = [], []
    for para in narration:
        items = [x for x in footage if x["paragraph"] == para["n"] and (x.get("file") or x.get("kind") == "card")]
        if not items:
            raise RuntimeError(f"문단 {para['n']} 소재가 없습니다.")
        items = sorted(items, key=lambda item: item.get("start", float("inf")))
        durations = item_durations(items, para["duration_s"])
        names = [f"render/c{para['n']:02d}_{j:02d}.mp4" for j in range(len(items))]
        for item, seconds in zip(items, durations):  # 장면이 음성 시각을 알아야 말에 맞춰 나온다
            start = item.get("start", 0)
            item["cues"] = [{**c, "start": c["start"] - start, "end": c["end"] - start} for c in para.get("cues", []) if c["end"] > start and c["start"] < start + seconds]
        plans.append((para, items, durations, names))
    report(5, "장면 그리는 중")
    jobs = [(item, seconds, name, root) for _, items, durations, names in plans for item, seconds, name in zip(items, durations, names)]
    with ProcessPoolExecutor(max_workers=CLIP_WORKERS) as pool:
        for job, done in zip(jobs, pool.map(clip_job, jobs)):
            job[0].update(done)
    for i, (para, items, durations, names) in enumerate(plans):
        report(60 + int(i * 25 / len(plans)), f"문단 {i + 1}/{len(plans)} 합치기")
        concat([name.split("/", 1)[1] for name in names], f"v{para['n']:02d}.mp4", work, f"v{para['n']:02d}.txt")
        seg = f"render/p{para['n']:02d}.mp4"
        ff(["-i", f"render/v{para['n']:02d}.mp4", "-i", para["file"], "-map", "0:v", "-map", "1:a", "-c:v", "copy", *AENC, "-t", f"{para['duration_s']:.3f}", seg], root)
        segments.append(seg.split("/", 1)[1]); blocks.append({"type": "narration", "n": para["n"]})
        subs += [(cursor + c["start"], cursor + c["end"], c["text"]) for c in para.get("cues", [])]
        marks += [(cursor + item.get("start", 0) + mark["at"], mark["kind"]) for item in items for mark in item.get("sfx", [])]
        marks += [(cursor + item.get("start", 0), "whoosh") for item in items if item.get("scene", {}).get("chapter", {}).get("open")]
        cursor += probe_seconds(root / seg)
        if use_original and i < len(narration) - 1 and original_each >= 3:
            o = f"render/o{para['n']:02d}.mp4"
            ff(["-ss", f"{source_pos:.2f}", "-i", "source.mp4", "-t", f"{original_each:.2f}", "-vf", FILL, *VENC, *AENC, o], root)
            source_pos += original_each
            length = probe_seconds(root / o); cursor += length; original_total += length
            segments.append(o.split("/", 1)[1]); blocks.append({"type": "original", "n": para["n"]})
    end_card = root / "end_card.json"
    if end_card.is_file():
        from skills.motion.run import render_card
        scene = json.loads(end_card.read_text(encoding="utf-8"))
        render_card("", scene["seconds"], work / "end_v.mp4", {**scene, "chapter": {"n": len(narration), "name": "", "of": len(narration)}})
        ff(["-i", "render/end_v.mp4", "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000", "-map", "0:v", "-map", "1:a", "-c:v", "copy", *AENC, "-shortest", "render/end.mp4"], root)
        segments.append("end.mp4"); blocks.append({"type": "end"})
    report(88, "이어 붙이기")
    concat(segments, "joined.mp4", work, "joined.txt")
    write_srt(subs, root / "final.srt", limit=BAND_SUBTITLE_LIMIT)
    write_ass_subtitles(subs, root / "final.ass", limit=BAND_SUBTITLE_LIMIT, font_size=72, margin_v=50, band=True)  # 폰에서도 읽히게 키움
    report(92, "자막 입히기")
    total_s = probe_seconds(work / "joined.mp4")
    sfx_track(marks, total_s, work / "sfx.wav")
    music = Path(__file__).resolve().parents[2] / "assets" / "music" / "bgm.m4a"
    if (root / "brief.md").is_file() and music.is_file():
        ff(["-i", "render/joined.mp4", "-stream_loop", "-1", "-i", str(music), "-i", "render/sfx.wav", "-filter_complex", framed_filters(1, 2, total_s),
            "-map", "[out]", "-map", "[aout]", *FINAL_VENC, *AENC, "final.mp4"], root)
    else:
        ff(["-i", "render/joined.mp4", "-vf", "subtitles=final.ass", *FINAL_VENC, "-c:a", "copy", "final.mp4"], root)
    duration = round(probe_seconds(root / "final.mp4"), 1)
    cards = {kind: sum(x.get("card_render") == kind for x in footage) for kind in ("motion", "static")}
    warnings = card_warnings(footage)
    thumbnail_warning = render_story_thumbnail(root)
    if thumbnail_warning:
        warnings.append(thumbnail_warning)
    report(100, "출력 검증 완료" + (" · ⚠ " + warnings[0] if warnings else ""))
    return {"duration_s": duration, "min_s": 480, "pass": duration >= 480, "original_ratio": round(original_total / duration, 2) if duration else 0.0,
            "blocks": blocks, "output": f"/files/{ctx['id']}/final.mp4", "subtitles": f"/files/{ctx['id']}/final.srt",
            "cards": cards, "warnings": warnings}


def card_warnings(footage):
    """모션 렌더가 실패해 정지 카드로 바뀐 장면을 사람이 읽는 경고로 만든다."""
    failed = [x for x in footage if x.get("card_render") == "static"]
    if not failed:
        return []
    total = sum(1 for x in footage if x.get("card_render"))
    return [f"자막카드 {len(failed)}/{total}장이 모션 렌더 실패로 정지 카드가 됐습니다 — 첫 원인: {failed[0].get('card_error', '알 수 없음')}"]
