import math, re, subprocess, time, uuid
from pathlib import Path

from skills.motion.notebook import ARTS, FORMS, Scene, split_cell

W, H, FPS = 1920, 1080, 30
VENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS)]
CELL_MAX = 11  # 화면 글자 한 칸의 최대 글자 수
LINE_MAX = 16  # 제목·보조 한 줄·대화·자막 띠 칸의 최대 글자 수
COPY_RUN = 12  # 컷 문장과 이만큼 이어서 같으면 베낀 것으로 본다
RENDER_LIMIT_S = 300
RELATION_FORMS = {"대비": ("compare", "bars"), "비유": ("compare", "keyword", "hub", "layers"), "순서": ("steps", "flow", "terminal", "layers", "chat"),
                  "고리": ("loop",), "모음": ("stack", "phone"), "구조": ("hub",), "인과": ("flow",), "숫자": ("keyword", "bars"), "강조": ("keyword", "phone")}


def plain(text):
    """글자와 숫자만 남긴다. 띄어쓰기·문장부호가 달라도 같은 말로 본다."""
    return re.sub(r"[\W_]", "", str(text))


def said(cell):
    """대화 칸 「나: 말」에서 말만 꺼낸다."""
    return cell.split(":", 1)[-1]


def scene_cells(scene):
    """(글자, 최대 길이) 목록. 글자 뒤 @어구는 등장 시각 표시라 뺀다."""
    kind, cells = scene["type"], []
    if scene.get("title") is not None:
        cells.append((scene["title"], LINE_MAX))
    if scene.get("sub") is not None:
        cells.append((scene["sub"], LINE_MAX))
    if scene.get("caption") is not None:
        cells.append((scene["caption"], LINE_MAX))
    for key in ("word", "center", "end", "base"):
        if key in scene:
            cells.append((scene[key], CELL_MAX))
    for key in ("left", "right"):
        side = scene.get(key)
        if side:
            cells += [(x, CELL_MAX) for x in (side["label"], *side.get("items", []), *([side["empty"]] if "empty" in side else []))]
    cells += [(said(x), LINE_MAX if kind == "chat" else CELL_MAX) for x in scene.get("items", [])]
    cells += [(x, LINE_MAX) for x in scene.get("lines", [])]
    cells += [(x, CELL_MAX) for x in scene.get("notes", []) if x]
    cells += [(x, CELL_MAX) for x in scene.get("toggles", [])]
    cells += [(row["label"], CELL_MAX) for row in scene.get("rows", [])]
    return [(split_cell(text)[0], limit) for text, limit in cells]


def cell_ok(text, limit=CELL_MAX):
    text = text.strip().removeprefix("$").strip()
    return bool(plain(text)) and len(text) <= limit


def copy_length(scene, sentence):
    """화면 글자 전체가 컷 문장과 이어서 같은 가장 긴 글자 수."""
    shown, spoken = plain("".join(x for x, _ in scene_cells(scene))), plain(sentence)
    best, row = 0, [0] * (len(spoken) + 1)
    for char in shown:
        row = [0] + [row[n] + 1 if char == other else 0 for n, other in enumerate(spoken)]
        best = max(best, *row)
    return best


def scene_problem(scene, sentence=""):
    """설계된 장면을 쓰면 안 되는 이유. 쓸 수 있으면 빈 문자열."""
    if not valid_scene(scene):
        return "틀 모양이 틀렸거나, 빈 칸이 있거나, 칸이 11자를 넘었다"
    if "relation" in scene and scene["type"] not in RELATION_FORMS.get(str(scene["relation"]), ()):
        return "관계와 틀이 맞지 않는다"
    if copy_length(scene, sentence) >= COPY_RUN:
        return "컷 문장을 12자 이상 이어서 옮겼다"
    spoken = {plain(x) for x in re.split(r"[.?!]", str(sentence))} - {""}
    if spoken & {plain(x) for x, _ in scene_cells(scene)}:
        return "자막과 같은 문장을 그대로 썼다"
    return ""


def short_word(text):
    """문장을 통째로 찍지 않는다: 첫 구절의 앞 낱말을 11자 안에서만 남긴다."""
    clause = next((x.strip() for x in re.split(r"[.,?!…「」]", str(text)) if plain(x)), "")
    word = ""
    for part in clause.split():
        if len(f"{word} {part}".strip()) > CELL_MAX:
            break
        word = f"{word} {part}".strip()
    return word or clause[:CELL_MAX] or "핵심 내용"


def keyword_scene(card, sentence=""):
    """설계가 끝내 실패한 컷의 대체 장면. 핵심문구가 쓸 만하면 그것, 아니면 짧은 핵심어."""
    scene = {"type": "keyword", "word": str(card).strip()}
    return {"type": "keyword", "word": short_word(card or sentence)} if scene_problem(scene, sentence) else scene


def strings(value, low, high):
    return isinstance(value, list) and low <= len(value) <= high and all(isinstance(x, str) for x in value)


def valid_side(side):
    if not isinstance(side, dict) or not isinstance(side.get("label"), str):
        return False
    return strings(side.get("items", []), 0 if "empty" in side else 1, 4) and isinstance(side.get("empty", ""), str)


def valid_shape(scene, kind):
    if kind == "keyword":
        return isinstance(scene.get("word"), str) and isinstance(scene.get("sub", "x"), str)
    if not isinstance(scene.get("title", ""), str):
        return False
    if kind == "terminal":
        return strings(scene.get("lines"), 1, 5)
    if kind == "steps":
        return strings(scene.get("items"), 2, 5)
    if kind == "flow":
        return strings(scene.get("items"), 2, 4)
    if kind == "compare":
        return valid_side(scene.get("left")) and valid_side(scene.get("right"))
    if kind == "loop":
        return isinstance(scene.get("title"), str) and strings(scene.get("items"), 3, 4)
    if kind == "chat":
        return strings(scene.get("items"), 1, 4) and all(":" in x for x in scene["items"])
    if kind == "stack":
        return isinstance(scene.get("title"), str) and strings(scene.get("items"), 2, 5)
    if kind == "hub":
        return isinstance(scene.get("center"), str) and strings(scene.get("items"), 2, 6)
    if kind == "phone":
        return isinstance(scene.get("word"), str) and strings(scene.get("lines", []), 0, 5) and strings(scene.get("toggles", []), 0, 2)
    if kind == "layers":
        return isinstance(scene.get("title"), str) and strings(scene.get("items"), 2, 4)
    if kind == "picture":
        return isinstance(scene.get("title"), str) and scene.get("art") in ARTS and strings(scene.get("items", []), 0, 8)  # 그림 장면 items 는 말 박자 표시뿐이라 칸 수 제한이 없다
    if kind == "parcel":
        return strings(scene.get("items"), 2, 4)
    if kind == "bars":
        rows = scene.get("rows")
        return isinstance(rows, list) and 2 <= len(rows) <= 3 and all(isinstance(r, dict) and isinstance(r.get("label"), str) and isinstance(r.get("value"), (int, float)) for r in rows)
    return False


def valid_scene(scene):
    if not isinstance(scene, dict) or scene.get("type") not in FORMS:
        return False
    kind = scene["type"]
    if kind == "clip":
        return isinstance(scene.get("file"), str)
    if kind == "end":
        return all(isinstance(scene.get(k), str) for k in ("title", "next", "action"))
    return valid_shape(scene, kind) and all(cell_ok(text, limit) for text, limit in scene_cells(scene))


def render_card(text: str, seconds: float, out: Path, scene=None, cues=None) -> None:
    if seconds < .5 or seconds > 120:
        raise ValueError("card duration must be between 0.5 and 120 seconds")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames = math.ceil(seconds * FPS)
    painter = Scene(scene if valid_scene(scene) else keyword_scene("", text), seconds, cues)
    temp = out.with_name(f".{out.stem}-{uuid.uuid4().hex}.part.mp4")
    started = time.monotonic()
    proc = None
    try:
        proc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0", "-an", *VENC, "-movflags", "+faststart", str(temp)],
                                stdin=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for frame in range(frames):
            if time.monotonic() - started > RENDER_LIMIT_S:
                raise TimeoutError("motion card rendering exceeded the time limit")
            proc.stdin.write(painter.frame(frame / FPS).tobytes())
        proc.stdin.close()
        remaining = max(1, RENDER_LIMIT_S - (time.monotonic() - started))
        if proc.wait(timeout=remaining) != 0:
            raise RuntimeError("ffmpeg motion card rendering failed")
        temp.replace(out)
    except Exception:
        if proc and proc.poll() is None:
            proc.kill(); proc.wait(timeout=10)
        temp.unlink(missing_ok=True)
        raise
    finally:
        if proc and proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
