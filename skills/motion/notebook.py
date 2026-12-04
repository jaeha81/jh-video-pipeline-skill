"""현장 수첩 장면 그리기: 틀은 고정하고 안쪽만 바꾼다. 요소는 음성 시각에 맞춰 나온다.
칸 글자의 「글자@말」은 그 말이 들릴 때 글자를 띄우라는 표시다."""
import math
import re
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 30
PAPER, INK, GOLD = (242, 235, 221), (20, 18, 14), (212, 175, 55)
PANEL, MUTE = (231, 221, 201), (128, 119, 103)
X0, X1, Y0, Y1 = 70, 1850, 112, 874  # 내용이 바뀌는 칸. 나머지는 고정 틀과 자막 띠
CX, CY, ZW, ZH = (X0 + X1) // 2, (Y0 + Y1) // 2, X1 - X0, Y1 - Y0
SANS = "C:/Windows/Fonts/malgunbd.ttf"
SERIF = "C:/Windows/Fonts/NotoSerifKR-VF.ttf"
OPEN_S = 1.25  # 장 표지가 덮는 시간
HOLD_S = 1.6  # 칸이 화면에 남아야 하는 최소 시간
SPREAD = .012  # 큰 글 글자 사이가 초당 벌어지는 비율
EXIT_S = 0  # 내용이 사라지는 시간(0 = 바로 다음 장면, 빈 프레임 없음)
AW = 980  # 그림 장면의 그림 폭
MEASURE = ImageDraw.Draw(Image.new("RGB", (1, 1)))


def plain(text):
    return re.sub(r"[\W_]", "", str(text))


def split_cell(value):
    text, _, anchor = str(value).partition("@")
    return text.strip(), anchor.strip()


@lru_cache(maxsize=256)
def face(size, kind="sans"):
    if kind == "sans":
        return ImageFont.truetype(SANS, size)
    loaded = ImageFont.truetype(SERIF, size)
    loaded.set_variation_by_axes([900])
    return loaded


def fit_size(text, width, top, kind="sans", low=28):
    for size in range(top, low, -4):
        if MEASURE.textlength(text, font=face(size, kind)) <= width:
            return size
    return low


@lru_cache(maxsize=1024)
def text_sprite(text, size, fill, kind="sans"):
    font, pad = face(size, kind), 10
    box = MEASURE.textbbox((0, 0), text, font=font)
    image = Image.new("RGBA", (box[2] - box[0] + pad * 2, box[3] - box[1] + pad * 2), (*fill, 0))
    ImageDraw.Draw(image).text((pad - box[0], pad - box[1]), text, font=font, fill=fill)
    return image


@lru_cache(maxsize=256)
def panel(w, h, fill=PANEL, line=None, stroke=5, radius=26, dash=False):
    """모서리가 깨지지 않게 2배로 그려 줄인다."""
    w, h = int(w), int(h)
    image = Image.new("RGBA", (w * 2, h * 2), (*PAPER, 0))
    draw = ImageDraw.Draw(image)
    box = (stroke, stroke, w * 2 - stroke - 1, h * 2 - stroke - 1)
    if not dash:
        draw.rounded_rectangle(box, radius * 2, fill=fill, outline=line, width=stroke * 2 if line else 0)
    else:
        step = 44
        draw.rounded_rectangle(box, radius * 2, fill=fill)
        for x in range(box[0] + radius * 2, box[2] - radius * 2, step * 2):
            draw.rectangle((x, box[1], x + step, box[1] + stroke * 2), fill=line)
            draw.rectangle((x, box[3] - stroke * 2, x + step, box[3]), fill=line)
        for y in range(box[1] + radius * 2, box[3] - radius * 2, step * 2):
            draw.rectangle((box[0], y, box[0] + stroke * 2, y + step), fill=line)
            draw.rectangle((box[2] - stroke * 2, y, box[2], y + step), fill=line)
    return image.resize((w, h), Image.LANCZOS)


def sprite_of(w, h, paint):
    image = Image.new("RGBA", (int(w) * 2, int(h) * 2), (*PAPER, 0))
    paint(ImageDraw.Draw(image), 2)
    return image.resize((int(w), int(h)), Image.LANCZOS)


def arrow(length, color=INK, thick=10):
    def paint(draw, k):
        y = 30 * k
        draw.rectangle((0, y - thick * k / 2, (length - 30) * k, y + thick * k / 2), fill=color)
        draw.polygon(((length - 44) * k, y - 26 * k, length * k, y, (length - 44) * k, y + 26 * k), fill=color)
    return sprite_of(length, 60, paint)


def mark_sprite(kind, size, color):
    def paint(draw, k):
        s, t = size * k, int(size * .16 * k)
        if kind == "x":
            draw.line((s * .15, s * .15, s * .85, s * .85), fill=color, width=t)
            draw.line((s * .85, s * .15, s * .15, s * .85), fill=color, width=t)
        else:
            draw.line((s * .1, s * .55, s * .4, s * .85, s * .92, s * .18), fill=color, width=t, joint="curve")
    return sprite_of(size, size, paint)


def ease(p):
    p = min(1.0, max(0.0, p))
    return 1 - (1 - p) ** 3


def speech_clock(cues):
    """말의 글자마다 들리는 시각을 잡아, 어구가 들리는 시각을 돌려주는 함수를 만든다."""
    spoken, marks = "", []
    for cue in cues or []:
        body = plain(cue["text"])
        spoken += body
        marks += [cue["start"] + (cue["end"] - cue["start"]) * n / max(1, len(body)) for n in range(len(body))]

    def at(phrase):
        found = spoken.find(plain(phrase)) if phrase else -1
        return marks[found] if found >= 0 else None
    return at


class Element:
    def __init__(self, image, x, y, t, fx, d, drift=0, shift=None):
        self.image, self.x, self.y, self.t, self.fx, self.d = image, int(x), int(y), t, fx, d
        self.drift, self.shift = drift, shift  # 초당 옆으로 흐르는 양, (시각, 옮길 거리)

    def posed(self, p):
        """p(0~1) 시점의 그림과 놓을 자리."""
        image, x, y = self.image, self.x, self.y
        q = ease(p)
        if self.fx == "wipe":
            return image.crop((0, 0, max(1, int(image.width * q)), image.height)), x, y
        if self.fx == "wipeup":
            top = int(image.height * (1 - q))
            return image.crop((0, top, image.width, image.height)), x, y + top
        if self.fx == "rise":
            y += (1 - q) * 34
            if q < .75:
                image = image.filter(ImageFilter.GaussianBlur((1 - q) * 5))
        elif self.fx == "drop":
            y -= (1 - q) * 70
        elif self.fx == "slide":
            x += (1 - q) * 220
        elif self.fx == "pop":
            scale = .86 + .14 * q + .05 * math.sin(q * math.pi)
            size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
            x, y = x + (image.width - size[0]) / 2, y + (image.height - size[1]) / 2
            image = image.resize(size, Image.BILINEAR)
        elif self.fx == "tilt":
            image = image.rotate(-2.4 * (1 - q), resample=Image.BICUBIC, expand=False)
            y += (1 - q) * 18
        if q < 1:
            alpha = image.getchannel("A").point(lambda v, q=q: int(v * q))
            image = image.copy()
            image.putalpha(alpha)
        return image, int(x), int(y)


class Stage:
    def __init__(self, cues, seconds, start=.06):
        self.at, self.seconds, self.start = speech_clock(cues), seconds, start
        self.items, self.live, self.top = [], [], []

    def add(self, image, x, y, t, fx="rise", d=.34, drift=0):
        self.items.append(Element(image, x, y, t, fx, d, drift))

    def center(self, image, cx, cy, t, fx="rise", d=.34):
        self.add(image, cx - image.width / 2, cy - image.height / 2, t, fx, d)

    def times(self, cells):
        """칸마다 나올 시각. 표시가 없는 칸은 앞뒤 사이에 고르게 놓는다."""
        wanted = [self.at(split_cell(c)[1]) for c in cells]
        last_time = self.seconds * .6
        latest = self.seconds - HOLD_S if self.seconds > 3.2 else self.seconds * .45
        out, prev = [], self.start
        for n, value in enumerate(wanted):
            if value is None:
                nxt = next((v for v in wanted[n + 1:] if v is not None), last_time)
                gap = sum(1 for _ in range(n, len(wanted))) + 1
                value = prev + max(.25, (nxt - prev) / gap)
            value = self.start if n == 0 else min(max(value - .08, prev + .14), max(self.start + .14 * n, latest))  # 첫 칸은 장면과 함께 나와 빈 화면이 없다
            out.append(value); prev = value
        return out


def title_line(stage, value, t=None):
    """왼쪽 위 제목. 내용이 시작할 y 를 돌려준다."""
    text, _ = split_cell(value or "")
    if not text:
        return Y0
    t = stage.start if t is None else t
    image = text_sprite(text, fit_size(text, ZW - 20, 116, "serif"), INK, "serif")
    stage.add(image, X0 + 10, Y0 + 22, t - .05, "wipe", .04)  # 맨 위 장 표시와 띄우고, 글자는 장면과 함께 통째로 나온다(반쯤 잘린 글자·유령 글자 없음)
    stage.add(panel(min(image.width, 240), 12, GOLD, None, 0, 5), X0 + 20, Y0 + 22 + image.height, t + .12, "wipe")
    return Y0 + image.height + 70


def spell(stage, text, size, fill, kind, cx, y, t, fx="rise"):
    """큰 글을 한 자씩 띄운다. 자리는 줄 전체로 재서 글자 사이가 안 변한다."""
    font = face(size, kind)
    left = cx - MEASURE.textlength(text, font=font) / 2
    for n, char in enumerate(text):
        if char != " ":
            image = text_sprite(char, size, fill, kind)
            box = MEASURE.textbbox((0, 0), char, font=font)
            x = left + MEASURE.textlength(text[:n], font=font) + box[0] - 10
            stage.add(image, x, y + box[1] - 10, t + n * .045, fx, .3, (x + image.width / 2 - cx) * SPREAD)


def form_keyword(stage, scene):
    cells = [scene["word"]] + ([scene["sub"]] if scene.get("sub") else [])
    times = stage.times(cells)
    word = split_cell(scene["word"])[0]
    sub = split_cell(scene["sub"])[0] if scene.get("sub") else ""
    tone = scene.get("tone")
    dark = tone == "ink"
    twin = scene.get("twin")  # 보조 줄도 큰 글로 쓰는 두 줄 문장
    size = fit_size(word, ZW - 180, 300, "serif")
    if twin:
        size = min(size, fit_size(sub, ZW - 180, 300, "serif"))
    fill = PAPER if dark else INK
    backing = {"ink": INK, "gold": GOLD}.get(tone)
    box = MEASURE.textbbox((0, 0), word, font=face(size, "serif"))
    height = box[3]
    small = None if twin or not sub else text_sprite(sub, fit_size(sub, ZW - 200, 92), GOLD if dark else INK)
    total = height + (small.height + 34 if small else 0) + (height + 30 if twin else 0)
    y = CY - total / 2
    if backing:
        stage.add(panel(ZW, ZH, backing, None, 0, 30), X0, Y0, stage.start, "fade", .1)
    else:
        width = MEASURE.textlength(word, font=face(size, "serif")) * (1 + SPREAD * min(stage.seconds, 8))
        stage.add(panel(width, int(height * .32), GOLD, None, 0, 8), CX - width / 2, y + height * .68, times[0] + .16, "wipe", .4)
    spell(stage, word, size, fill, "serif", CX, y, times[0] + (.06 if dark else 0))
    if twin:
        spell(stage, sub, size, fill, "serif", CX, y + height + 30, times[1])
    elif small:
        stage.center(small, CX, y + height + 34 + small.height / 2, times[1])


def side_cells(side):
    return [side["label"], *side.get("items", [])]


def side_parts(stage, side, x, top, width, height, dark, empty):
    """(칸, 머리글, 글자) 그림과 자리. 시각은 부르는 쪽이 정한다."""
    fg, accent = (PAPER, GOLD) if dark else (INK, INK)
    label = split_cell(side["label"])[0]
    head, lx = [], x + 44
    if side.get("mark"):
        head.append((mark_sprite(side["mark"], 80, GOLD if dark else INK), lx, top + 34))
        lx += 100
    head.append((text_sprite(label, fit_size(label, width - 190, 84, "serif"), accent, "serif"), lx, top + 24))
    items = [split_cell(c)[0] for c in side.get("items", [])]
    area, y0 = height - 170, top + 144
    body = []
    if items:
        pitch = area / len(items)
        size = min(min(fit_size(c, width - 110, 190 if len(items) == 1 else 128) for c in items), int(pitch * .78))
        for n, item in enumerate(items):
            image = text_sprite(item, size, fg)
            body.append((image, x + width / 2 - image.width / 2, y0 + pitch * (n + .5) - image.height / 2))
    return head, body, y0 + area / 2


def form_compare(stage, scene):
    top = title_line(stage, scene.get("title"))
    left, right = scene["left"], scene["right"]
    empty = right.get("empty")
    cells = [*left.get("items", []), *right.get("items", []), *([empty] if empty else [])]
    times = stage.times(cells)
    width, height = (ZW - 30) // 2, Y1 - top
    count = len(left.get("items", []))
    rest = times[count:]
    heard = stage.at(split_cell(right["label"])[1])
    split = min([rest[0], *([heard] if heard else [])]) if rest else stage.start
    right_x = X0 + width + 30
    head, body, _ = side_parts(stage, left, X0, top, width, height, False, False)
    if split - stage.start < .5:
        split = stage.start
    span = CX - (X0 + width / 2) if split > stage.start else 0

    def frame_left(canvas, draw, t):  # 왼쪽 칸이 줄어들며 자리를 내준다
        if t >= stage.start:
            w = width + (ZW - width) * (1 - ease((t - split) / .35)) if span else width
            box = panel(int(w) // 4 * 4, height, PAPER, INK, 5, 26)
            canvas.paste(box, (X0, top), box)
    stage.live.append(frame_left)
    for image, x, y in head:
        stage.top.append(Element(image, x, y, stage.start + .05, "rise", .3))
    for n, (image, x, y) in enumerate(body):
        stage.top.append(Element(image, x, y, times[n], "pop" if count == 1 else "rise", .3, 0, (split, span)))
    head, body, middle = side_parts(stage, right, right_x, top, width, height, not empty, empty)
    box = panel(width, height, PAPER if empty else INK, MUTE if empty else None, 5, 26, bool(empty))
    stage.top.append(Element(box, right_x, top, split, "slide", .35))
    for image, x, y in head:
        stage.top.append(Element(image, x, y, split, "slide", .35))
    for n, (image, x, y) in enumerate(body):
        stage.top.append(Element(image, x, y, max(rest[n], split + .1 * n), "slide" if n == 0 else "rise", .35))
    if empty:
        text = split_cell(empty)[0]
        image = text_sprite(text, fit_size(text, width - 120, 110), MUTE)
        stage.top.append(Element(image, right_x + width / 2 - image.width / 2, middle - image.height / 2, times[-1], "pop", .3))


def form_steps(stage, scene):
    top = title_line(stage, scene.get("title"))
    cells = scene["items"]
    times = stage.times(cells)
    gap, count = 20, len(cells)
    row = min(190, (Y1 - top - gap * (count - 1)) / count)
    y0 = top + (Y1 - top - row * count - gap * (count - 1)) / 2
    texts = [split_cell(x)[0] for x in cells]
    size = min(min(fit_size(x, ZW - 260, 104) for x in texts), int(row * .62))
    ys = [y0 + n * (row + gap) for n in range(count)]
    for n, text in enumerate(texts):
        stage.add(panel(ZW, row, PANEL, None, 0, 22), X0, ys[n], times[n], "wipe", .3)
        chip = panel(row * .68, row * .68, INK, None, 0, int(row * .34))
        stage.center(chip, X0 + 80, ys[n] + row / 2, times[n] + .05, "pop")
        stage.center(text_sprite(str(n + 1), int(row * .36), PAPER), X0 + 80, ys[n] + row / 2, times[n] + .08, "pop")
        image = text_sprite(text, size, INK)
        stage.add(image, X0 + 170, ys[n] + row / 2 - image.height / 2, times[n] + .1)

    def bar(canvas, draw, t):  # 금색 막대가 지금 말하는 줄로 옮겨 간다
        n = max([k for k in range(count) if times[k] <= t], default=-1)
        if n < 0:
            return
        y = ys[n] if n == 0 else ys[n - 1] + (ys[n] - ys[n - 1]) * ease((t - times[n]) / .25)
        draw.rectangle((X0 - 14, y, X0 - 2, y + row), fill=GOLD)
    stage.live.append(bar)


def form_flow(stage, scene):
    top = title_line(stage, scene.get("title"))
    cells = scene["items"]
    times = stage.times(cells)
    count, gap = len(cells), 110
    width = (ZW - gap * (count - 1)) / count
    height = min(430, Y1 - top - 30)
    y = top + (Y1 - top - height) / 2
    texts = [split_cell(x)[0] for x in cells]
    size = min(fit_size(x, width - 60, 118) for x in texts)
    xs = [X0 + n * (width + gap) for n in range(count)]
    for n, text in enumerate(texts):
        dark = n == count - 1
        stage.add(panel(width, height, INK if dark else PANEL, None if dark else INK, 5, 26), xs[n], y, times[n], "pop", .3)
        stage.center(text_sprite(text, size, GOLD if dark else INK), xs[n] + width / 2, y + height / 2, times[n] + .08)
        if n:
            stage.add(arrow(gap - 14), xs[n] - gap + 7, y + height / 2 - 30, times[n] - .1, "wipe", .24)

    def runner(canvas, draw, t):  # 금색 점이 마지막으로 이어진 화살표를 따라 달린다
        reached = sum(1 for k in times if k <= t)
        if reached < 2:
            return
        x = xs[reached - 1] - gap + 10 + (gap - 50) * ((t * 1.1) % 1)
        draw.ellipse((x - 13, y + height / 2 - 13, x + 13, y + height / 2 + 13), fill=GOLD)
    stage.live.append(runner)


def side_title(stage, value, width=700, t=None, x=X0 + 10, color=INK):
    text, _ = split_cell(value)
    t = stage.start if t is None else t
    words, lines, line = text.split(), [], ""
    size = 150
    while size > 60:
        lines, line = [], ""
        for word in words:
            trial = f"{line} {word}".strip()
            if line and MEASURE.textlength(trial, font=face(size, "serif")) > width:
                lines.append(line); line = word
            else:
                line = trial
        lines.append(line)
        if max(MEASURE.textlength(x, font=face(size, "serif")) for x in lines) <= width and len(lines) <= 3:
            break
        size -= 6
    pitch = int(size * 1.28)
    y = CY - pitch * len(lines) / 2
    for n, part in enumerate(lines):
        stage.add(text_sprite(part, size, color, "serif"), x, y + n * pitch, t - .05, "wipe", .04)  # 장면과 함께 통째로 나온다(유령 글자 없음)
    stage.add(panel(180, 14, GOLD, None, 0, 6), x + 8, y + pitch * len(lines) + 16, t + .2, "wipe")


def form_loop(stage, scene):
    cells = scene["items"]
    times = stage.times(cells)
    side_title(stage, scene["title"])
    cx, cy, r = 1320, CY, 280
    count = len(cells)
    ring = sprite_of(2 * r + 20, 2 * r + 20, lambda d, k: d.ellipse((10 * k, 10 * k, (2 * r + 10) * k, (2 * r + 10) * k), outline=INK, width=9 * k))
    stage.center(ring, cx, cy, times[0], "fade", .3)
    angles = [-math.pi / 2 + n * math.tau / count for n in range(count)]
    size = min(fit_size(split_cell(x)[0], 380, 76) for x in cells)
    for n, cell in enumerate(cells):
        text = text_sprite(split_cell(cell)[0], size, PAPER)
        box = panel(text.width + 64, text.height + 44, INK, None, 0, 24)
        x, y = cx + math.cos(angles[n]) * r, cy + math.sin(angles[n]) * r
        x = min(X1 - box.width / 2, x)
        stage.center(box, x, y, times[n], "pop", .3)
        stage.center(text, x, y, times[n] + .05, "pop", .3)

    def orbit(canvas, draw, t):
        a = -math.pi / 2 + t * 1.5
        if any(abs((a - b + math.pi) % math.tau - math.pi) < .38 for b in angles):  # 칸 글자 위로는 안 지나간다
            return
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        draw.ellipse((x - 22, y - 22, x + 22, y + 22), fill=GOLD, outline=INK, width=4)
    stage.live.insert(0, orbit)


def form_terminal(stage, scene):
    lines = scene["lines"]
    title = split_cell(scene.get("title") or "")
    times = stage.times(lines)
    stage.add(panel(ZW, ZH, INK, None, 0, 24), X0, Y0, stage.start, "fade", .22)
    for n, color in enumerate((PAPER, GOLD, MUTE)):
        stage.add(panel(26, 26, color, None, 0, 13), X0 + 34 + n * 44, Y0 + 28, stage.start)
    if title[0]:
        stage.add(text_sprite(title[0], 48, PAPER), X0 + 190, Y0 + 12, stage.times([scene["title"]])[0])
    texts = [split_cell(x)[0] for x in lines]
    area_top = Y0 + 110
    pitch = min(190, (Y1 - area_top - 30) / len(texts))
    size = min(min(fit_size(x, ZW - 200, 132) for x in texts), int(pitch * .74))
    y0 = area_top + (Y1 - area_top - 30 - pitch * len(texts)) / 2
    ends = []
    for n, text in enumerate(texts):
        image = text_sprite(text, size, GOLD if text.startswith("$") else PAPER)
        y = y0 + n * pitch + (pitch - image.height) / 2
        stage.add(image, X0 + 80, y, times[n], "wipe", min(.9, max(.25, len(text) * .06)))
        ends.append((X0 + 80 + image.width + 14, y + 10, image.height - 20))

    def cursor(canvas, draw, t):
        n = max([k for k in range(len(times)) if times[k] <= t], default=0)
        spent = min(1, ease((t - times[n]) / min(.9, max(.25, len(texts[n]) * .06)))) if t >= times[n] else 0
        x = X0 + 90 + (ends[n][0] - X0 - 90) * spent
        if int(t * 2.4) % 2 == 0 or spent < 1:
            draw.rectangle((x, ends[n][1], x + size * .42, ends[n][1] + ends[n][2]), fill=GOLD)
    stage.live.append(cursor)


def form_chat(stage, scene):
    cells = scene["items"]
    times = stage.times(cells)
    top = title_line(stage, scene.get("title"))
    parts = [split_cell(x)[0].split(":", 1) for x in cells]
    size = min(fit_size(p[1].strip(), 1280, 100) for p in parts)
    gap, tag = 24, 40
    row = (Y1 - top - gap * (len(parts) - 1)) / len(parts)
    size = min(size, int((row - 40) * .62))
    total = 0
    sprites = []
    for who, said in parts:
        me = who.strip() == "나"
        text = text_sprite(said.strip(), size, PAPER if me else INK)
        box = panel(max(1320, text.width + 96), min(row, 190, max(text.height + 70, 150)), INK if me else PANEL, None if me else INK, 4, 34)
        sprites.append((who.strip(), me, text, box)); total += box.height
    y = top + (Y1 - top - total - gap * (len(parts) - 1)) / 2
    for n, (who, me, text, box) in enumerate(sprites):
        name = text_sprite(who, 44, MUTE)
        if me:
            x = X1 - box.width
            stage.add(name, x - name.width - 18, y + box.height / 2 - name.height / 2, times[n])
        else:
            stage.add(name, X0, y + box.height / 2 - name.height / 2, times[n])
            x = X0 + 130
        stage.add(box, x, y, times[n], "pop", .28)
        stage.center(text, x + box.width / 2, y + box.height / 2, times[n] + .05, "pop", .28)
        y += box.height + gap


def form_stack(stage, scene):
    cells = scene["items"]
    times = stage.times(cells)
    side_title(stage, scene["title"], 640)
    count = len(cells)
    height = min(170, (ZH - 20) / count - 14)
    width = 1020
    size = min(min(fit_size(split_cell(x)[0], width - 110, 96) for x in cells), int(height * .6))
    floor = Y1 - (ZH - count * (height + 14)) / 2  # 칸이 적어도 가운데에 쌓는다
    for n, cell in enumerate(cells):  # 아래에서 위로 쌓인다
        tilt = (-1.3, 1.1, -.7, 1.4, -1.0)[n % 5]
        y = floor - (n + 1) * (height + 14) + 6
        card = panel(width, height, INK if n == count - 1 else PANEL, None if n == count - 1 else INK, 4, 16).copy()
        text = text_sprite(split_cell(cell)[0], size, GOLD if n == count - 1 else INK)
        card.alpha_composite(text, (int(width / 2 - text.width / 2), int(height / 2 - text.height / 2)))
        card = card.rotate(tilt, resample=Image.BICUBIC, expand=True)
        stage.add(card, X1 - card.width + 6, y - (card.height - height) / 2, times[n], "drop", .3)


def form_hub(stage, scene):
    cells = scene["items"]
    center = split_cell(scene["center"])
    end = scene.get("end")
    all_times = stage.times([scene["center"], *cells, *([end] if end else [])])
    times = all_times[1:1 + len(cells)]
    empty = scene.get("empty")
    cx, cy, r = (860 if end else CX), CY + (20 if scene.get("title") else 0), 195
    top = title_line(stage, scene.get("title"))
    count = len(cells)
    if empty:
        count_side = [(-1, -1), (1, -1), (-1, 1), (1, 1), (-1, 0), (1, 0)]
        spots = [(cx + a * 650, cy + b * 250) for a, b in count_side[:count]]
    elif end:
        spots = [(X0 + 215, top + 90 + n * (Y1 - top - 180) / max(1, count - 1)) for n in range(count)]
    else:
        spots = [(cx + (-600 if n % 2 == 0 else 600), top + 130 + (n // 2) * 260) for n in range(count)]
    size = min(fit_size(split_cell(x)[0], 380, 84) for x in cells)
    notes = scene.get("notes", [""] * count)
    for n, cell in enumerate(cells):
        x, y = spots[n]

        def spoke(draw, k, x=x, y=y):
            draw.line(((x - min(x, cx) + 10) * k, (y - min(y, cy) + 10) * k, (cx - min(x, cx) + 10) * k, (cy - min(y, cy) + 10) * k), fill=MUTE if empty else INK, width=7 * k)
        line = sprite_of(abs(x - cx) + 20, abs(y - cy) + 20, spoke)
        stage.add(line, min(x, cx) - 10, min(y, cy) - 10, times[n] - .05, "fade", .22)
        text = text_sprite(split_cell(cell)[0], size, MUTE if empty else INK)
        box = panel(max(430, text.width + 60), 160, PAPER if empty else PANEL, MUTE if empty else INK, 5, 22, bool(empty))
        stage.center(box, x, y, times[n], "pop", .28)
        stage.center(text, x, y - (26 if notes[n] else 0), times[n] + .05, "pop", .28)
        if notes[n]:
            when = stage.at(split_cell(notes[n])[1]) or times[n]
            stage.center(text_sprite(split_cell(notes[n])[0], 44, MUTE), x, y + 44, min(when, stage.seconds - HOLD_S), "rise")
    disc = panel(r * 2, r * 2, INK, None, 0, r)
    stage.center(disc, cx, cy, all_times[0], "pop", .32)
    word = text_sprite(center[0], fit_size(center[0], r * 2 - 40, 100, "serif"), PAPER, "serif")
    stage.center(word, cx, cy, all_times[0] + .06, "pop", .32)
    if end:
        when = all_times[-1]
        stage.center(panel(310, 240, PAPER, MUTE, 5, 24, True), X1 - 155, cy, stage.start, "fade", .2)  # 끝 자리를 처음부터 잡아 둔다
        stage.add(arrow(int(X1 - 330 - cx - r - 20)), cx + r + 10, cy - 30, when - .2, "wipe", .3)
        text = text_sprite(split_cell(end)[0], fit_size(split_cell(end)[0], 250, 110, "serif"), INK, "serif")
        stage.center(panel(310, 240, GOLD, None, 0, 24), X1 - 155, cy, when, "pop", .3)
        stage.center(text, X1 - 155, cy, when + .06, "pop", .3)

    def pulses(canvas, draw, t):
        for n, (x, y) in enumerate(spots):
            if times[n] > t:
                continue
            length = math.hypot(x - cx, y - cy)
            first, last = (r + 16) / length, 1 - 240 / length  # 원과 칸 사이 선 위로만 달린다
            p = first + (last - first) * ((t * .7 + n * .29) % 1)
            px, py = cx + (x - cx) * p, cy + (y - cy) * p
            draw.ellipse((px - 13, py - 13, px + 13, py + 13), fill=GOLD)

    def baton(canvas, draw, t):  # 빈 무대에서 혼자 흔드는 지휘봉
        a = -math.pi / 2 + .5 * math.sin(t * 3.2)
        draw.line((cx, cy - r + 4, cx + math.cos(a) * 150, cy - r + 4 + math.sin(a) * 150), fill=GOLD, width=12)
    stage.live.append(baton if empty else pulses)


def form_phone(stage, scene):
    lines = scene.get("lines", [])
    toggles = scene.get("toggles", [])
    word = scene["word"]
    sub = scene.get("sub")
    px, py, pw, ph = X0 + 10, Y0 + 6, 640, ZH - 12
    times = stage.times([*lines, *toggles, *([sub] if sub else [])]) if lines or toggles or sub else []
    device = panel(pw, ph, PAPER, INK, 12, 54).copy()
    device.alpha_composite(text_sprite("메모", 60, MUTE), (56, 40))
    ImageDraw.Draw(device).rectangle((56, 124, pw - 56, 130), fill=MUTE)
    stage.add(device, px, py, stage.start, "fade", .22)
    y = py + 150
    texts = [split_cell(x)[0] for x in lines]
    if texts:
        size = min(fit_size(x, pw - 120, 84) for x in texts)
        for n, text in enumerate(texts):
            image = text_sprite(text, size, INK)
            stage.add(image, px + 56, y, times[n], "wipe", .45)
            y += int(size * 1.6)
    states = []
    for n, cell in enumerate(toggles):
        t = times[len(lines) + n]
        stage.add(text_sprite(split_cell(cell)[0], 84, INK), px + 56, y + 8, stage.start + .1 * n)
        states.append((px + pw - 200, y + 20, t, n))
        y += 190

    def switches(canvas, draw, t):
        if t < stage.start + .1:
            return
        for x, sy, when, n in states:
            flips = max(0, int((t - when) / 1.3) + 1) if t >= when else 0  # 누를 때마다 켜지고 꺼진다
            on = (flips + n) % 2
            draw.rounded_rectangle((x, sy, x + 124, sy + 68), 34, fill=GOLD if on > .5 else MUTE)
            draw.ellipse((x + 6 + on * 56, sy + 6, x + 62 + on * 56, sy + 62), fill=PAPER)
    if toggles:
        stage.live.append(switches)
    right, width = (px + pw + X1) / 2 + 20, X1 - px - pw - 90
    big_text = split_cell(word)[0]
    big = text_sprite(big_text, fit_size(big_text, width, 170, "serif"), INK, "serif")
    small = text_sprite(split_cell(sub)[0], fit_size(split_cell(sub)[0], width, 80), INK) if sub else None
    total = big.height + (small.height + 30 if small else 0)
    y = CY - total / 2
    when = stage.start
    stage.add(panel(big.width - 10, int(big.height * .32), GOLD, None, 0, 8), right - big.width / 2 + 5, y + big.height * .64, when + .1, "wipe", .4)
    stage.center(big, right, y + big.height / 2, when)
    if small:
        stage.center(small, right, y + big.height + 30 + small.height / 2, times[-1])


def form_layers(stage, scene):
    cells = scene["items"]
    base = scene.get("base")
    times = stage.times([*cells, *([base] if base else [])])
    side_title(stage, scene["title"], 620)
    left, width = 790, X1 - 790
    size = min(fit_size(split_cell(x)[0], width - 120, 104) for x in cells)
    if base:
        height, gap = 150, 22
        y = Y0 + 6
        for n, cell in enumerate(cells):
            stage.add(panel(width, height, PANEL, INK, 5, 16), left, y, times[n], "drop", .3)
            stage.center(text_sprite(split_cell(cell)[0], size, INK), left + width / 2, y + height / 2, times[n] + .06)
            y += height + gap
        hole = Y1 - y
        stage.add(panel(width, hole, INK, None, 0, 16), left, y, times[-1], "wipeup", .3)
        text = split_cell(base)[0]
        stage.center(text_sprite(text, fit_size(text, width - 120, 96), GOLD), left + width / 2, y + hole / 2, times[-1] + .1, "pop")
        return
    count = len(cells)
    height = (ZH - 16 * (count - 1)) / count
    for n, cell in enumerate(cells):  # 기초부터 위로 올린다
        y = Y1 - (n + 1) * height - n * 16
        dark = n == 0
        stage.add(panel(width, height, INK if dark else PANEL, None if dark else INK, 5, 14), left, y, times[n], "wipeup", .3)
        stage.center(text_sprite(split_cell(cell)[0], size, GOLD if dark else INK), left + width / 2, y + height / 2, times[n] + .1)


def form_bars(stage, scene):
    top = title_line(stage, scene.get("title"))
    rows = scene["rows"]
    times = stage.times([r["label"] for r in rows])
    height = (Y1 - top - 40) / len(rows)
    for n, row in enumerate(rows):
        y = top + 20 + n * height
        label = split_cell(row["label"])[0]
        stage.add(text_sprite(label, fit_size(label, ZW, 76), INK), X0, y, times[n])
        track_y, track_h = y + 104, height - 140
        stage.add(panel(ZW, track_h, PANEL, None, 0, 18), X0, track_y, times[n], "fade", .2)
        if row["value"]:
            stage.add(panel(ZW * row["value"] / 100, track_h, INK, None, 0, 18), X0, track_y, times[n] + .1, "wipe", .9)
        else:
            stage.add(panel(26, track_h, GOLD, None, 0, 10), X0, track_y, times[n] + .1, "pop")
            zero = text_sprite("0", min(120, int(track_h * .85)), INK, "serif")
            stage.center(zero, X0 + 100, track_y + track_h / 2, times[n] + .14, "pop")


def form_clip(stage, scene):
    window = panel(ZW, ZH, INK, None, 0, 26).getchannel("A")
    capture = cv2.VideoCapture(scene["file"])
    rate = (capture.get(cv2.CAP_PROP_FPS) or FPS) / FPS
    state = {"pos": 0.0, "read": -1, "frame": None}

    def grab():
        while state["read"] < int(state["pos"]):
            ok, frame = capture.read()
            if not ok:
                capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                state["pos"], state["read"] = 0.0, -1
                ok, frame = capture.read()
                if not ok:
                    break
            state["read"] += 1
            state["frame"] = frame
        state["pos"] += rate
        frame = state["frame"]
        h, w = frame.shape[:2]
        k = max(ZW / w, ZH / h)
        frame = cv2.resize(frame, (math.ceil(w * k), math.ceil(h * k)), interpolation=cv2.INTER_LINEAR)
        y, x = (frame.shape[0] - ZH) // 2, (frame.shape[1] - ZW) // 2
        return Image.fromarray(cv2.cvtColor(frame[y:y + ZH, x:x + ZW], cv2.COLOR_BGR2RGB))

    def show(canvas, draw, t):
        if t >= stage.start - .7:  # 장 표지가 덮기 전엔 실사가 비치지 않게 한다
            canvas.paste(grab(), (X0, Y0), window)
    stage.live.append(show)
    caption = scene.get("caption")
    if caption:
        text = text_sprite(split_cell(caption)[0], fit_size(split_cell(caption)[0], ZW - 200, 92), PAPER)
        time = stage.start
        chip = panel(text.width + 80, text.height + 44, INK, None, 0, 18)
        y = Y1 - chip.height - 34
        stage.top += [Element(chip, X0 + 34, y, time, "pop", .3), Element(text, X0 + 74, y + 22, time + .05, "pop", .3)]


def art_layer(paint, t):
    """선이 안 깨지게 2배로 그려 줄인 그림판(오른쪽 칸 크기)."""
    image = Image.new("RGBA", (AW * 2, ZH * 2), (*PAPER, 0))
    paint(ImageDraw.Draw(image), t)
    return image.reduce(2)


def art_dig(stage, scene):
    """설계도 없이 여기저기 판다: 2초마다 새 자리로 옮겨 또 파고, 구덩이마다 「어디까지?」를 모른다.
    넓은 칸에 맞게 납작한 띠(980x380)에 그린다."""
    s0 = stage.start
    spots = (160, 430, 700)
    starts = [s0 + .2 + n * 2.0 for n in range(3)]

    def paint(d, t):
        pen = Pen(d)
        g = 170  # 땅 높이
        pen.rect((0, g + 8, 980, 380), fill=PANEL)
        pen.rect((0, g, 980, g + 12), fill=INK)
        wob = math.sin(t * 3) * 5
        pen.round((790, 6 + wob, 970, 112 + wob), 14, fill=PAPER, outline=INK, width=7)
        pen.text((880, 38 + wob), "설계도", 34, INK)
        pen.text((880, 84 + wob), "없음", 34, MUTE)
        cur = max([n for n, s in enumerate(starts) if t >= s], default=0)
        depth = 30
        for n, x in enumerate(spots):
            if t < starts[n]:
                continue
            end = starts[n + 1] if n + 1 < len(starts) else 1e9
            depth = min(190, 30 + 80 * (min(t, end) - starts[n]))
            pen.poly([(x - 110, g + 10), (x + 110, g + 10), (x + 70, g + 10 + depth), (x - 70, g + 10 + depth)], INK)
            pile = depth * .25
            pen.poly([(x + 112, g), (x + 150, g - pile), (x + 188, g)], MUTE)
            pen.text((x, g + 22 + depth / 2), "?", 60 if n == cur else 44, GOLD if n == cur else MUTE, "serif")
        x0 = spots[max(0, cur - 1)] - 100
        xd = x0 + (spots[cur] - 100 - x0) * ease((t - starts[cur]) / .4)
        step = abs(math.sin(t * 9)) * 8 if t - starts[cur] < .4 and cur else 0
        pen.round((xd - 26, g - 110 - step, xd + 26, g - step), 20, fill=INK)
        pen.oval((xd - 22, g - 160 - step, xd + 22, g - 116 - step), fill=INK)
        swing = math.sin(t * 7)
        bx, by = xd + 96 + swing * 10, g + 20 + min(depth, 120) * .6 - abs(swing) * 30
        pen.line([(xd + 18, g - 80), (bx, by)], GOLD, 10)
        pen.poly([(bx - 22, by), (bx + 22, by), (bx, by + 34)], GOLD)
        x = spots[cur]
        for n in range(3):
            p = (t * 1.6 + n * .33) % 1
            cx, cy = x + 30 + p * 100, g - math.sin(p * math.pi) * 80
            pen.oval((cx - 12, cy - 12, cx + 12, cy + 12), fill=MUTE, outline=INK, width=7)
    return paint


def art_night(stage, scene):
    def paint(d, t):
        d.rounded_rectangle((10, 10, AW * 2 - 10, ZH * 2 - 10), 50, fill=INK)
        for n in range(16):
            x, y = (n * 397) % (AW * 2 - 120) + 60, (n * 211) % 700 + 50
            size = 5 + 4 * (1 + math.sin(t * 3 + n))
            d.ellipse((x - size, y - size, x + size, y + size), fill=PAPER)
        p = (t / max(stage.seconds, 1)) * .8 + .1
        mx, my = 200 + p * (AW * 2 - 400), 560 - math.sin(p * math.pi) * 420
        d.ellipse((mx - 92, my - 92, mx + 92, my + 92), fill=GOLD)
        d.rounded_rectangle((430, 860, AW * 2 - 430, 1240), 24, fill=PANEL)
        d.rectangle((460, 890, AW * 2 - 460, 1210), fill=INK)
        for n in range(4):
            w = 200 + (n * 170 + t * 260) % 700
            d.rectangle((500, 925 + n * 66, 500 + min(w, AW * 2 - 1010), 950 + n * 66), fill=PAPER if n % 2 else GOLD)
        d.rectangle((AW - 50, 1240, AW + 50, 1340), fill=PANEL)
        d.rounded_rectangle((AW - 260, 1340, AW + 260, 1380), 12, fill=PANEL)
    return paint


def art_toolbox(stage, scene):
    beats = stage.times(scene["items"])

    def tool(d, kind, x, y, color):
        if kind == 0:  # 망치
            d.line((x, y, x, y + 330), fill=color, width=30); d.rectangle((x - 90, y - 50, x + 90, y + 40), fill=color)
        elif kind == 1:  # 드라이버
            d.line((x, y, x, y + 200), fill=color, width=16); d.rounded_rectangle((x - 34, y + 170, x + 34, y + 340), 24, fill=color)
        elif kind == 2:  # 스패너
            d.line((x, y + 60, x, y + 340), fill=color, width=30); d.arc((x - 80, y - 60, x + 80, y + 100), 120, 60, fill=color, width=34)
        else:  # 자
            d.rectangle((x - 40, y - 30, x + 40, y + 340), fill=color)
            for n in range(6):
                d.line((x - 40, y + n * 60, x - 6, y + n * 60), fill=PAPER, width=8)

    def paint(d, t):
        top = 780
        for n, when in enumerate(beats):
            if t < when:
                continue
            p = ease((t - when) / .35)
            x = 460 + n * 260
            tool(d, n % 4, x, 40 + (top - 330) * p + (60 if n % 2 else 0), GOLD if n == max(k for k, b in enumerate(beats) if b <= t) else INK)
        d.polygon(((180, top + 60), (AW * 2 - 180, top + 60), (AW * 2 - 260, 1390), (260, 1390)), fill=INK)
        d.rectangle((140, top + 20, AW * 2 - 140, top + 90), fill=INK)
        d.rounded_rectangle((AW - 110, top + 130, AW + 110, top + 190), 18, fill=GOLD)
    return paint


def art_sprout(stage, scene):
    beats = stage.times(scene["items"])

    def paint(d, t):
        soil = 1040
        d.rounded_rectangle((60, soil, AW * 2 - 60, ZH * 2 - 30), 40, fill=INK)
        d.ellipse((AW - 60, soil + 90, AW + 60, soil + 190), fill=GOLD)
        if t >= beats[1]:
            for n in range(9):
                p = (t * 1.3 + n * .11) % 1
                x, y = AW - 240 + n * 60, 110 + p * (soil - 120)
                d.line((x, y, x, y + 34), fill=MUTE, width=12)
        grown = ease((t - beats[1]) / 2.4) * .35 + ease((t - beats[2]) / 1.4) * .65
        if grown > 0:
            tip = soil + 90 - grown * 720
            d.line((AW, soil + 100, AW, tip), fill=INK, width=24)
            for side in (-1, 1):
                leaf = grown * 230
                d.ellipse((AW + (side > 0) * 0 - (side < 0) * leaf * 1.5, tip - leaf * .3, AW + (side > 0) * leaf * 1.5, tip + leaf * .5), fill=GOLD if side > 0 else INK)
    return paint


def art_pile(stage, scene):
    def paint(d, t):
        d.rectangle((60, 1370, AW * 2 - 60, 1384), fill=INK)
        sheets = min(26, 2 + int(t * 8))
        for n in range(sheets):
            y, shift = 1340 - n * 46, ((n * 53) % 90) - 45
            d.rounded_rectangle((160 + shift, y - 30, 900 + shift, y + 20), 8, fill=GOLD if n == sheets - 1 else PANEL, outline=INK, width=6)
        d.rounded_rectangle((1040, 1140, AW * 2 - 110, 1350), 14, outline=MUTE, width=8)
        d.line((1100, 1245, AW * 2 - 170, 1245), fill=MUTE, width=8)
    return paint


class Pen:
    """1배 좌표로 그리면 2배 그림판에 맞춰 그린다(선·글자 두께도 같이 키운다)."""

    def __init__(self, draw, k=2):
        self.draw, self.k = draw, k

    def _box(self, box):
        return [v * self.k for v in box]

    def _pts(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def rect(self, box, fill=None, outline=None, width=0):
        self.draw.rectangle(self._box(box), fill=fill, outline=outline, width=int(width * self.k))

    def round(self, box, radius, fill=None, outline=None, width=0):
        self.draw.rounded_rectangle(self._box(box), int(radius * self.k), fill=fill, outline=outline, width=int(width * self.k))

    def oval(self, box, fill=None, outline=None, width=0):
        self.draw.ellipse(self._box(box), fill=fill, outline=outline, width=int(width * self.k))

    def poly(self, pts, fill):
        self.draw.polygon(self._pts(pts), fill=fill)

    def line(self, pts, fill, width):
        self.draw.line(self._pts(pts), fill=fill, width=int(width * self.k), joint="curve")

    def text(self, xy, value, size, fill, kind="sans", anchor="mm"):
        self.draw.text((xy[0] * self.k, xy[1] * self.k), value, font=face(int(size * self.k), kind), fill=fill, anchor=anchor)


def star(pen, x, y, r, fill):
    pen.poly([(x, y - r), (x + r * .25, y - r * .25), (x + r, y), (x + r * .25, y + r * .25), (x, y + r), (x - r * .25, y + r * .25), (x - r, y), (x - r * .25, y - r * .25)], fill)


def tlen(value, size, kind="sans"):
    """Pen(1배) 크기로 잰 글자 폭."""
    return MEASURE.textlength(value, font=face(int(size * 2), kind)) / 2


def chip(pen, box, value, size, fill, color, kind="sans", line=None):
    pen.round(box, 22, fill=fill, outline=line, width=8 if line else 0)
    pen.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), value, size, color, kind)


def art_bricks(stage, scene):
    """1문단 1컷: 벽돌 19장이 한 장씩 쌓이며 연차가 1년→19년으로 오르고, 벽 앞에 노트북이 올라와 AI에게 부탁이 한 줄씩 적힌다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    asks = ("만들어 줘", "이것도", "저것도")

    def paint(d, t):
        pen = Pen(d)
        laid = 0
        for k in range(19):
            when = s0 + .1 + k * .1
            if t < when:
                continue
            laid += 1
            row, col = divmod(k, 4)
            x = 20 + col * 224 + (48 if row % 2 else 0)
            y = 638 - row * 98 - (1 - ease((t - when) / .25)) * 180
            pen.rect((x, y, x + 214, y + 90), fill=GOLD if k == 18 else PANEL, outline=INK, width=8)
        pen.rect((0, 730, 980, 744), fill=INK)
        pen.round((20, 30, 330, 190), 30, fill=INK)
        pen.text((175, 110), f"{max(1, laid)}년", 104, GOLD, "serif")
        b = beats[0]
        if t < b:
            return
        off = (1 - ease((t - b) / .45)) * 520
        pen.round((300, 210 + off, 940, 600 + off), 26, fill=INK)
        pen.round((330, 240 + off, 910, 570 + off), 12, fill=PANEL)
        pen.round((250, 600 + off, 980, 644 + off), 14, fill=INK)
        chip(pen, (350, 256 + off, 470, 318 + off), "AI", 44, GOLD, INK, "serif")
        last = 300
        for n, ask in enumerate(asks):
            when = b + .7 + n * .7
            if t < when:
                continue
            p = ease((t - when) / .3)
            y = 360 + n * 66 + off
            w = tlen(ask, 44) + 50
            x = 360 + (1 - p) * 60
            pen.round((x, y - 28, x + w, y + 28), 24, fill=PAPER, outline=INK, width=7)
            pen.text((x + 25, y), ask, 44, INK, anchor="lm")
            last = y
        if int(t * 2.4) % 2 == 0:
            pen.rect((870, last - 26, 884, last + 26), fill=GOLD)
    return paint


def art_editor(stage, scene):
    """1문단 2컷: 화면을 꽉 채운 빈 편집창. 커서가 줄을 훑어도 짠 줄이 없고, 큰 「0줄」이 떨어진 뒤 GPT 탭이 열린다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    tab_at = max(beats[0] + 1.6, s0 + 3.4)

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=PANEL, outline=INK, width=10)
        pen.round((20, 20, 960, 120), 30, fill=INK)
        pen.rect((20, 90, 960, 120), fill=INK)
        chip(pen, (50, 40, 300, 104), "새 파일", 40, PANEL, INK)
        tab = ease((t - tab_at) / .4)
        if tab > 0:
            x = 330 + (1 - tab) * 400
            chip(pen, (x, 40, x + 220, 104), "GPT", 44, GOLD, INK, "serif")
        row = int((t - s0) * 2.5) % 9
        y = 170 + row * 62
        pen.rect((156, y - 28, 940, y + 28), fill=PAPER)
        for n in range(9):
            pen.text((90, 170 + n * 62), str(n + 1), 40, INK if n == row else MUTE)
        pen.rect((140, 140, 148, 720), fill=MUTE)
        if int(t * 2.4) % 2 == 0:
            pen.rect((172, y - 26, 186, y + 26), fill=INK)
        if t >= beats[0]:
            p = ease((t - beats[0]) / .35)
            dy = (1 - p) * -260
            pen.text((480, 390 + dy), "0", 400, INK, "serif")
            pen.text((730, 470 + dy), "줄", 150, INK, "serif")
            if t >= beats[0] + .5:
                chip(pen, (300, 624, 780, 712), "한 줄도 없음", 52, INK, GOLD)
    return paint


def art_ask(stage, scene):
    """1문단 3컷: 달력이 3월→4월로 넘어가고(2025년 4월), 화면이 옆으로 밀려 GPT 앞에서 고개 숙여 부탁하는 사람이 나온다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    tear = s0 + .9
    move = min(max(s0 + 1.8, beats[1] - .7), stage.seconds - 1.6)
    asks = ("만들어 줘", "이것도 해 줘", "부탁해요")

    def paint(d, t):
        pen = Pen(d)
        ox = -980 * ease((t - move) / .6)
        if ox > -980:
            pen.round((150 + ox, 70, 830 + ox, 720), 30, fill=PANEL, outline=INK, width=10)
            pen.round((150 + ox, 70, 830 + ox, 230), 30, fill=INK)
            pen.rect((150 + ox, 190, 830 + ox, 230), fill=INK)
            pen.text((490 + ox, 150), "2025년", 84, GOLD, "serif")
            for x in (260, 490, 720):
                pen.round((x - 18 + ox, 40, x + 18 + ox, 110), 18, fill=MUTE, outline=INK, width=7)
            pen.text((490 + ox, 470), "4월", 230, INK, "serif")
            fall = ease((t - tear) / .55)
            if fall < 1:
                dy = fall * 640
                pen.rect((158 + ox, 232 + dy, 822 + ox, 712 + dy), fill=PAPER, outline=INK, width=8)
                pen.text((490 + ox, 470 + dy), "3월", 230, MUTE, "serif")
        dx = ox + 980
        if dx >= 980:
            return
        pen.round((420 + dx, 60, 960 + dx, 580), 26, fill=INK)
        pen.text((690 + dx, 120), "GPT", 64, GOLD, "serif")
        for n in range(4):
            w = 400 * ease((t - beats[1] - .4 - n * .35) / .5)
            if w > 0:
                pen.rect((470 + dx, 200 + n * 84, 470 + dx + w, 232 + n * 84), fill=PANEL)
        bow = 46 * abs(math.sin((t - beats[1]) * 4)) if t >= beats[1] else 0
        pen.round((90 + dx, 410, 330 + dx, 650), 50, fill=INK)
        pen.oval((144 + dx + bow * .6, 270 + bow, 276 + dx + bow * .6, 402 + bow), fill=INK)
        pen.rect((20 + dx, 650, 960 + dx, 672), fill=INK)
        for n, ask in enumerate(asks):
            when = beats[1] + n * .55
            if t < when:
                continue
            p = ease((t - when) / .3)
            x, y = 30 + dx - (1 - p) * 60, 30 + n * 80
            pen.round((x, y, x + tlen(ask, 44) + 50, y + 66), 30, fill=PAPER, outline=INK, width=7)
            pen.text((x + 25, y + 33), ask, 44, INK, anchor="lm")
    return paint


def art_burst(stage, scene):
    """1문단 4컷: 견적서·공정표 요청이 아래에서 GPT로 빨려 들어가고, 「쫙」에 코드 종이가 수십 장 쏟아져 쌓인다."""
    beats = stage.times(scene["items"])
    labels = [split_cell(x)[0] for x in scene["items"]]
    spots = [(40 + (n * 211) % 780, 592 - (n // 7) * 46 - (n * 37) % 20) for n in range(42)]
    drops = [beats[0] + .9 + n * .06 for n in range(8)] + [beats[1] + .9 + n * .06 for n in range(8)] + [beats[2] + n * .035 for n in range(26)]

    def paint(d, t):
        pen = Pen(d)
        shake = 6 * math.sin(t * 50) if any(0 <= t - (b + .9) < .3 for b in beats[:2]) else 0
        mx = 490 + shake
        pen.round((mx - 210, 20, mx + 210, 200), 34, fill=INK)
        pen.text((mx, 105), "GPT", 84, GOLD, "serif")
        pen.rect((mx - 130, 196, mx + 130, 240), fill=INK)
        for n in range(2):
            b = beats[n]
            if t < b:
                continue
            p = ease((t - b - .3) / .6)
            if p >= 1:
                continue
            sx = 250 if n == 0 else 730
            cx, cy, s = sx + (490 - sx) * p, 620 + (300 - 620) * p, 1 - .25 * p
            w, h = 300 * s, 120 * s
            pen.round((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 20, fill=PANEL, outline=INK, width=8)
            pen.text((cx, cy), labels[n], 60 * s, INK)
        b2, out = beats[2], 0
        if b2 <= t < b2 + .4:
            for a in range(7):
                ang = math.pi * (.15 + .7 * a / 6)
                r0, r1 = 60, 60 + 140 * ease((t - b2) / .25)
                pen.line([(490 + math.cos(ang) * r0, 240 + math.sin(ang) * r0), (490 + math.cos(ang) * r1, 240 + math.sin(ang) * r1)], GOLD, 10)
        for n, (lx, ly) in enumerate(spots):
            r = drops[n]
            if t < r:
                continue
            out += 1
            q = min(1, (t - r) / .5)
            x, y = 430 + (lx - 430) * ease(q), 230 + (ly - 230) * q * q
            pen.rect((x, y, x + 120, y + 150), fill=GOLD if n % 9 == 0 else PANEL, outline=INK, width=7)
            for j in range(3):
                pen.rect((x + 20, y + 34 + j * 34, x + 100, y + 46 + j * 34), fill=MUTE)
        if not out:
            return
        pen.round((20, 20, 260, 200), 26, fill=INK)
        pen.text((140, 70), labels[2], 40, PAPER)
        pen.text((140, 145), f"×{out}", 72, GOLD, "serif")
    return paint


def art_where(stage, scene):
    """1문단 5컷: 코드 종이를 들고 프로젝트 칸 여섯 개를 차례로 대 본다(?). 「알려」에 GPT가 「여기!」 화살표, 「그대로」 그 자리에 붙인다."""
    beats = stage.times(scene["items"])
    names = ("화면", "서버", "설정", "버튼", "주소", "저장")
    slots = [(175 + 315 * (n % 3), 420 + 200 * (n // 3)) for n in range(6)]
    order, goal = (0, 4, 2, 3, 5, 1), 4
    tries = [beats[0] + i * .8 for i in range(6) if beats[0] + i * .8 < beats[1] - .2]

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 290, 960, 742), 30, fill=PANEL, outline=INK, width=10)
        chip(pen, (40, 250, 360, 320), "내 프로젝트", 40, INK, GOLD)
        now = [i for i, w in enumerate(tries) if t >= w]
        for n, (cx, cy) in enumerate(slots):
            pen.round((cx - 130, cy - 75, cx + 130, cy + 75), 18, fill=PAPER, outline=MUTE, width=8)
            pen.text((cx, cy + 10), names[n], 44, MUTE)
        for i in now[:-1] if t < beats[1] else now:
            cx, cy = slots[order[i]]
            if order[i] != goal or t < beats[2]:
                pen.text((cx + 98, cy - 44), "?", 48, INK, "serif")
        x, y = 490.0, 110.0
        for i, when in enumerate(tries):
            p = ease((t - when) / .35)
            if p <= 0:
                break
            tx, ty = slots[order[i]]
            x, y = x + (tx - x) * p, y + (ty - 110 - y) * p
        placed = ease((t - beats[2]) / .5)
        if placed > 0:
            gx, gy = slots[goal]
            x, y = x + (gx - x) * placed, y + (gy - y) * placed
        if placed < 1:
            y += math.sin(t * 6) * 8
        pen.round((x - 100, y - 75, x + 100, y + 75), 16, fill=GOLD, outline=INK, width=8)
        pen.text((x, y - 38), "코드", 40, INK)
        for j in range(3):
            pen.rect((x - 66, y - 6 + j * 24, x + 66, y + 6 + j * 24), fill=INK)
        if t < beats[1]:
            pen.text((x + 140, y - 40), "?", 96, INK, "serif")
        if t >= beats[1]:
            gx, gy = slots[goal]
            p = ease((t - beats[1]) / .4)
            sx, sy = 760, 150
            ex, ey = sx + (gx + 60 - sx) * p, sy + (gy - 80 - sy) * p
            pen.line([(sx, sy), (ex, ey)], INK, 14)
            if p >= 1:
                ang = math.atan2(ey - sy, ex - sx)
                pen.poly([(ex + math.cos(ang) * 30, ey + math.sin(ang) * 30), (ex + math.cos(ang + 2.3) * 34, ey + math.sin(ang + 2.3) * 34), (ex + math.cos(ang - 2.3) * 34, ey + math.sin(ang - 2.3) * 34)], INK)
            chip(pen, (660, 30, 950, 150), "여기!", 60, GOLD, INK, line=INK)
        if t >= beats[2] + .6:
            chip(pen, (20, 40, 400, 140), "그대로 붙임", 48, INK, GOLD)
    return paint


def art_retry(stage, scene):
    """1문단 6컷: 대화창에 「이거 왜 안 돼요?」→답→「안 됨」이 끝없이 같은 순서로 올라가고, 위 숫자가 몇 번째인지 센다."""
    beats = stage.times(scene["items"])
    step = .5
    t0 = beats[0] - 2 * step

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=PANEL, outline=INK, width=10)
        shown = max(1, int((t - t0) / step) + 1)
        p = ease(((t - t0) - (shown - 1) * step) / .25) if t >= t0 else 1
        for k in range(shown):
            bottom = 722 - (shown - 1 - k) * 130 + (1 - p) * 130
            top = bottom - 110
            if bottom < 150 or (shown - 1 - k >= 4 and p >= 1):
                continue
            kind = k % 3
            if kind == 0:
                pen.round((400, top, 940, bottom), 30, fill=GOLD)
                pen.text((670, top + 55), "이거 왜 안 돼요?", 48, INK)
            elif kind == 1:
                pen.round((40, top, 560, bottom), 30, fill=PAPER, outline=INK, width=7)
                pen.text((300, top + 55), "이렇게 해 보세요", 46, INK)
            else:
                pen.round((40, top, 420, bottom), 30, fill=INK)
                pen.line([(90, top + 30), (140, top + 80)], GOLD, 12)
                pen.line([(140, top + 30), (90, top + 80)], GOLD, 12)
                pen.text((290, top + 55), "안 됨", 52, PAPER)
        pen.round((20, 20, 960, 140), 30, fill=INK)
        pen.rect((20, 100, 960, 140), fill=INK)
        pen.text((490, 80), f"같은 질문 {(shown + 2) // 3}번째", 56, GOLD, "serif")
    return paint


def art_build(stage, scene):
    """1문단 7컷: 위에서는 크레인으로 집을 쌓는 「공사」. 「공사」에 줄이 그어지고 카메라가 땅속으로 내려가 깊어지는 구덩이와 삽질하는 사람을 비춘다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        cam = ease((t - beats[1]) / .6)
        oy = -420 * cam
        g = 480 + oy
        pen.rect((0, g + 14, 980, 1200 + oy), fill=PANEL)
        for x in range(60, 980, 150):
            pen.line([(x, g + 70), (x - 40, g + 110)], MUTE, 8)
        pen.line([(820, g), (820, 60 + oy)], INK, 14)
        pen.line([(560, 70 + oy), (950, 70 + oy)], INK, 14)
        sway = math.sin(t * 3) * 14
        pen.line([(640, 70 + oy), (640 + sway, 200 + oy)], INK, 7)
        pen.rect((570 + sway, 200 + oy, 710 + sway, 286 + oy), fill=GOLD, outline=INK, width=8)
        for k in range(min(6, int((t - s0) / .3) + 1)):
            x, y = 240 + (k % 2) * 150, g - 90 - (k // 2) * 96
            pen.rect((x, y, x + 140, y + 86), fill=PANEL, outline=INK, width=8)
        if t >= beats[0]:
            pen.round((40, 40 + oy, 280, 150 + oy), 24, fill=PANEL, outline=INK, width=8)
            pen.text((160, 95 + oy), "공사", 70, INK, "serif")
            strike = ease((t - beats[1] + .25) / .25)
            if strike > 0:
                pen.line([(50, 95 + oy), (50 + 220 * strike, 95 + oy)], INK, 16)
        depth = 120 + 380 * ease((t - beats[1]) / 2.6)
        pen.poly([(300, g + 14), (680, g + 14), (630, g + 14 + depth), (350, g + 14 + depth)], INK)
        pile = 40 + 80 * ease((t - beats[1]) / 2.6)
        pen.poly([(700, g), (810, g - pile), (940, g)], MUTE)
        pen.rect((0, g, 980, g + 14), fill=INK)
        feet = g + 14 + depth
        pen.round((455, feet - 130, 525, feet), 26, fill=GOLD)
        pen.oval((462, feet - 194, 518, feet - 138), fill=GOLD)
        swing = math.sin(t * 6)
        bx, by = 590 + swing * 26, feet - 20 - abs(swing) * 50
        pen.line([(515, feet - 100), (bx, by)], GOLD, 12)
        pen.poly([(bx - 24, by), (bx + 28, by + 6), (bx + 4, by + 46)], GOLD)
        for n in range(4):
            p = (t * 1.3 + n * .25) % 1
            x, y = 560 + p * 220, g - math.sin(p * math.pi) * 140
            pen.oval((x - 14, y - 14, x + 14, y + 14), fill=MUTE, outline=INK, width=7)
        if t >= beats[1] + .5:
            chip(pen, (30, g + 60, 290, g + 160), "땅 파기", 64, GOLD, INK, "serif")
        q = ease((t - beats[1] - 1.5) / .5)
        if q > 0:
            pen.line([(760, g + 60), (760, g + 60 + 360 * q)], INK, 12)
            pen.poly([(736, g + 60 + 360 * q), (784, g + 60 + 360 * q), (760, g + 100 + 360 * q)], INK)
            pen.text((850, g + 250), "?", 96, INK, "serif")
    return paint


def art_steps(stage, scene):
    """1문단 9컷: 질문 → 따라 함 → 조금씩, 계단을 한 칸씩 오른다."""
    beats = stage.times(scene["items"])
    labels = [split_cell(x)[0] for x in scene["items"]]
    tops = [600 - k * 160 for k in range(3)]
    xs = [60 + k * 300 for k in range(3)]

    def paint(d, t):
        pen = Pen(d)
        for k in range(3):
            if t < beats[k] - .3:
                continue
            top = 700 - (700 - tops[k]) * ease((t - beats[k] + .3) / .5)
            pen.rect((xs[k], top, xs[k] + 290, 700), fill=GOLD if k == 2 else PANEL, outline=INK, width=6)
            pen.text((xs[k] + 145, top + 70), labels[k], 60, INK)
        reached = [k for k in range(3) if t >= beats[k]]
        if reached:
            k = reached[-1]
            p = ease((t - beats[k]) / .45)
            here = (xs[k] + 145, tops[k] - 40)
            prev = (xs[k - 1] + 145, tops[k - 1] - 40) if k else here
            x = prev[0] + (here[0] - prev[0]) * p
            y = prev[1] + (here[1] - prev[1]) * p - abs(math.sin(t * 5)) * 16
            pen.oval((x - 26, y - 26, x + 26, y + 26), fill=GOLD, outline=INK, width=4)
    return paint


def art_memo(stage, scene):
    """수첩에 그때 메모가 연필로 한 줄씩 적히고, 줄마다 여백에 낙서가 붙는다(? 세 개 → 동그라미 → ?/! 말풍선 → 한 칸씩 오르는 계단)."""
    beats = stage.times(scene["items"])
    labels = [split_cell(x)[0] for x in scene["items"]]
    ends = [*beats[1:], stage.seconds]
    s0 = stage.start
    rows = [180 + k * 150 for k in range(len(labels))]
    font = face(192, "sans")
    took = [max(.4, min(1.3, ends[k] - beats[k] - .3)) for k in range(len(labels))]
    done = [beats[k] + took[k] for k in range(len(labels))]

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 40, 960, 742), 24, fill=PANEL, outline=INK, width=10)
        for x in range(90, 960, 110):
            pen.oval((x - 16, 20, x + 16, 60), fill=PAPER, outline=INK, width=7)
        for k, y in enumerate(rows):
            pen.rect((50, y + 58, 50 + 880 * ease((t - s0 - .3 - k * .5) / .45), y + 66), fill=MUTE)
        if t >= s0 + 2.2:
            pen.text((880, 92), "얼마 전", 40, MUTE)
        tip = (700, rows[0])
        for k, label in enumerate(labels):
            if t < beats[k]:
                continue
            p = min(1, (t - beats[k]) / took[k])
            shown = label[:max(1, math.ceil(len(label) * p))]
            y = rows[k]
            width = d.textlength(shown, font=font) / 2
            if k == len(labels) - 1:
                pen.rect((56, y - 46, 56 + (width + 30) * ease((t - done[k]) / .5), y + 50), fill=GOLD)
            d.text((140, y * 2), shown, font=font, fill=INK, anchor="lm")
            tip = (70 + width + 10, y)
        if t >= done[0]:
            for n, (x, y) in enumerate(((740, 185), (820, 215), (900, 178))):
                s = ease((t - done[0] - n * .25) / .25)
                if s > 0:
                    pen.text((x, y), "?", int(64 * (.6 + .4 * s)), GOLD if n == 1 else INK, "serif")
        if len(labels) > 1 and t >= done[1]:
            w1 = d.textlength(labels[1], font=font) / 2
            q = ease((t - done[1]) / .6)
            d.arc(pen._box((40, rows[1] - 78, 110 + w1, rows[1] + 78)), -90, -90 + 360 * q, fill=GOLD, width=18)
        if len(labels) > 2 and t >= done[2]:
            y = rows[2]
            pen.round((700, y - 70, 940, y + 56), 40, fill=PAPER, outline=INK, width=8)
            pen.poly([(730, y + 50), (760, y + 50), (716, y + 90)], INK)
            pen.text((820, y - 6), "?" if int((t - done[2]) / .6) % 2 == 0 else "!", 76, INK, "serif")
        if len(labels) > 3 and t >= done[3]:
            for i in range(4):
                if t >= done[3] + i * .7:
                    pen.rect((700 + i * 60, 700 - (i + 1) * 38, 760 + i * 60, 700), fill=GOLD, outline=INK, width=7)
        wig = math.sin(t * 12) * 6
        x, y = tip
        pen.line([(x + 14, y + 26 + wig), (x + 90, y - 60 + wig)], GOLD, 20)
        pen.poly([(x, y + 44 + wig), (x + 6, y + 18 + wig), (x + 24, y + 34 + wig)], INK)
    return paint


def art_stamp(stage, scene):
    """1문단 10컷: 메모 문장 카드에 금테·별(미화)이 날아와 붙었다가 「없는」에 우수수 떨어지고, 「진짜」 도장이 쾅 찍힌다."""
    beats = stage.times(scene["items"])
    deco = ((110, 170), (870, 170), (90, 600), (890, 600), (300, 640), (680, 160))

    def paint(d, t):
        pen = Pen(d)
        b0, b1, b2 = beats
        fall = 900 * max(0, t - b1) ** 2 * 2 if t >= b1 else 0
        if t >= b0 and fall < 900:
            p = ease((t - b0) / .4)
            pen.round((110, 200 - (1 - p) * 60 + fall, 870, 560 + (1 - p) * 60 + fall), 40, outline=GOLD, width=22)
        pen.round((150, 230, 830, 530), 30, fill=PANEL, outline=INK, width=10)
        pen.text((490, 380), "「조금씩 알아갔다」", 64, INK, "serif")
        if t >= b0:
            for n, (x, y) in enumerate(deco):
                p = ease((t - b0 - .1 * n) / .4)
                sx, sy = x + (x - 490) * (1 - p) * .8, y + (y - 380) * (1 - p) * .8 + fall * (1 + .2 * n)
                if p > 0 and sy < 900:
                    star(pen, sx, sy, 50 * (.8 + .2 * math.sin(t * 6 + n)), GOLD)
        if b0 <= t < b1:
            chip(pen, (370, 40, 610, 140), "미화", 60, GOLD, INK)
        elif t >= b1:
            chip(pen, (320, 40, 660, 140), "미화 없음", 56, INK, PAPER)
        q = ease((t - b2 - 1.0) / .5)
        if q > 0:
            pen.rect((210, 430, 210 + 560 * q, 446), fill=GOLD)
        if t >= b2:
            s = 1 + .8 * (1 - ease((t - b2) / .25))
            r = 120 * s
            pen.oval((700 - r, 570 - r, 700 + r, 570 + r), outline=INK, width=16)
            pen.text((700, 570), "진짜", int(76 * s), INK, "serif")
            if .25 <= t - b2 < .7:
                for a in range(8):
                    ang = a * math.pi / 4 + .3
                    pen.line([(700 + math.cos(ang) * 150, 570 + math.sin(ang) * 150), (700 + math.cos(ang) * 200, 570 + math.sin(ang) * 200)], GOLD, 10)
    return paint


def art_two(stage, scene):
    """1문단 11컷: 왼쪽 현장엔 안전모 쓴 「19년」 사람이 벽돌 옆에 크게 서 있고, 「화면 앞」에 같은 사람이 오른쪽에 앉으면 배지가 19→1로 줄어 「첫날 신입」이 된다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def body(pen, x, base, h, badge, helmet):
        pen.round((x - 95, base - h, x + 95, base), 44, fill=INK, outline=PAPER, width=8)
        head = base - h - 16
        pen.oval((x - 62, head - 124, x + 62, head), fill=INK, outline=PAPER, width=8)
        if helmet:
            pen.draw.chord(pen._box((x - 76, head - 150, x + 76, head - 30)), 180, 360, fill=GOLD, outline=INK, width=14)
            pen.rect((x - 96, head - 96, x + 96, head - 80), fill=GOLD)
        w = max(80, tlen(badge, 40) / 2 + 20)
        pen.round((x - w, base - h + 50, x + w, base - h + 130), 20, fill=GOLD)
        pen.text((x, base - h + 90), badge, 40 if len(badge) > 3 else 52, INK)

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 20, 490, 742), fill=PANEL)
        pen.rect((490, 20, 960, 742), fill=INK)
        chip(pen, (40, 40, 240, 120), "현장", 52, INK, GOLD)
        rows = min(10, int((t - s0) / .18) + 1)
        for r in range(rows):
            pen.rect((340, 700 - (r + 1) * 56, 470, 700 - r * 56 - 4), fill=GOLD if r == rows - 1 else PAPER, outline=INK, width=7)
        body(pen, 175, 700, 300, "19년", True)
        swing = math.sin(t * 6) * 20
        pen.line([(250, 470), (300, 420 + swing)], INK, 14)
        pen.rect((280, 396 + swing, 330, 430 + swing), fill=GOLD)
        pen.rect((740, 230, 950, 410), fill=PANEL)
        pen.rect((760, 250, 930, 390), fill=PAPER)
        if int(t * 2.4) % 2 == 0:
            pen.rect((780, 270, 796, 300), fill=GOLD)
        pen.rect((830, 410, 860, 470), fill=PANEL)
        pen.rect((500, 560, 960, 580), fill=PANEL)
        if t < beats[1]:
            return
        chip(pen, (700, 40, 940, 120), "화면 앞", 52, GOLD, INK)
        mv = ease((t - beats[1]) / .6)
        x, base = 620, 580 + (1 - mv) * 260
        pen.rect((x - 70, 580, x + 70, 600), fill=PANEL)
        pen.rect((x - 10, 600, x + 10, 700), fill=PANEL)
        n = 19 - round(18 * ease((t - beats[1] - .3) / 1.2))
        body(pen, x, base, 220, "첫날 신입" if t >= beats[2] else f"{n}년", False)
        if t >= beats[2] + .5:
            pen.text((850, 190 + math.sin(t * 5) * 8), "?", 72, GOLD, "serif")
    return paint


ARTS = {"dig": art_dig, "night": art_night, "toolbox": art_toolbox, "sprout": art_sprout, "pile": art_pile, "memo": art_memo, "bricks": art_bricks, "editor": art_editor, "ask": art_ask, "burst": art_burst, "where": art_where, "retry": art_retry, "build": art_build, "steps": art_steps, "stamp": art_stamp, "two": art_two}


def art_bounds(paint, seconds):
    """장면 내내 그림이 차지하는 범위."""
    boxes = [art_layer(paint, seconds * k / 8).getchannel("A").getbbox() for k in range(1, 9)]
    boxes = [b for b in boxes if b]
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)) if boxes else (0, 0, AW, ZH)


def form_picture(stage, scene):
    layout = scene.get("layout", "side")  # side: 그림 오른쪽, flip: 그림 왼쪽, wide: 제목 위 그림 전체, low: 그림 위 제목 아래, dark: 까만 판 위
    if layout == "wide":
        top = title_line(stage, scene["title"])
        x, y, w, h = X0, top, ZW, Y1 - top
    elif layout == "low":
        text, _ = split_cell(scene["title"])
        image = text_sprite(text, fit_size(text, ZW - 200, 120, "serif"), PAPER, "serif")
        stage.add(panel(ZW, image.height + 40, INK, None, 0, 26), X0, Y1 - image.height - 40, -1, "wipe", .01)
        stage.add(image, X0 + 60, Y1 - image.height - 26, stage.start - .05, "wipe", .04)
        stage.add(panel(16, image.height - 10, GOLD, None, 0, 6), X0 + 26, Y1 - image.height - 15, stage.start, "wipeup", .25)
        x, y, w, h = X0, Y0, ZW, ZH - image.height - 60
    elif layout == "dark":
        stage.add(panel(ZW + 40, ZH + 16, INK, None, 0, 30), X0 - 20, Y0 - 8, -1, "wipe", .01)
        stage.add(panel(ZW - 700, ZH - 60, PAPER, None, 0, 30), X0 + 690, Y0 + 30, -1, "wipe", .01)
        side_title(stage, scene["title"], 600, x=X0 + 40, color=PAPER)
        x, y, w, h = X0 + 710, Y0 + 50, ZW - 740, ZH - 100
    else:
        side_title(stage, scene["title"], 640, x=X1 - 650 if layout == "flip" else X0 + 10)
        x, y, w, h = (X0 if layout == "flip" else X0 + 690), Y0, ZW - 690, ZH
    paint = ARTS[scene["art"]](stage, scene)
    box = art_bounds(paint, stage.seconds)
    bw, bh = box[2] - box[0], box[3] - box[1]
    scale = min(w * .96 / bw, h * .96 / bh, 3.0)  # 작은 그림도 칸을 채우게 키운다
    size = (int(bw * scale), int(bh * scale))
    spot = (int(x + (w - size[0]) / 2), int(y + (h - size[1]) / 2))
    beats = stage.times(scene["items"]) if scene.get("items") else []

    def show(canvas, draw, t):
        if t < stage.start:
            return
        # 등장 뒤 멈추지 않게: 들어올 때 커지며 자리 잡고, 계속 숨 쉬듯 떠 있고, 말 박자마다 한 번 튄다
        grow = .9 + .1 * ease(min(1, (t - stage.start) / .4))
        punch = sum(.05 * math.sin(math.pi * (t - b) / .3) for b in beats if 0 <= t - b < .3)
        k = grow * (1 + .015 * math.sin(t * 2.1) + punch)
        layer = art_layer(paint, t).crop(box)
        layer = layer.resize((max(1, int(size[0] * k)), max(1, int(size[1] * k))), Image.BICUBIC)
        dx, dy = 12 * math.sin(t * 1.7), 8 * math.sin(t * 2.3 + 1)
        canvas.paste(layer, (int(spot[0] + (size[0] - layer.width) / 2 + dx), int(spot[1] + (size[1] - layer.height) / 2 + dy)), layer)
    stage.live.append(show)


def form_parcel(stage, scene):
    top = title_line(stage, scene.get("title"))
    cells = scene["items"]
    times = stage.times(cells)
    cy = (top + Y1) / 2 + 110
    xs = [X0 + 230 + n * (ZW - 460) / (len(cells) - 1) for n in range(len(cells))]
    stage.add(panel(ZW - 440, 12, INK, None, 0, 6), X0 + 220, cy + 120, stage.start, "wipe", .5)
    for n, cell in enumerate(cells):
        text = text_sprite(split_cell(cell)[0], 96, GOLD if n == 1 else PAPER, "serif")
        box = panel(max(300, text.width + 70), 180, INK, None, 0, 24)
        stage.center(box, xs[n], cy + 120, times[n], "pop", .28)
        stage.center(text, xs[n], cy + 120, times[n] + .05, "pop", .28)

    def carry(canvas, draw, t):  # 상자가 오류에서 AI까지 계속 나른다
        p = (t * .4) % 1
        legs = len(xs) - 1
        leg, q = min(legs - 1, int(p * legs)), ease((p * legs) % 1 * 1.25)
        x = xs[leg] + (xs[leg + 1] - xs[leg]) * q
        y = cy - 90 - abs(math.sin(q * math.pi)) * 110
        draw.rounded_rectangle((x - 90, y - 90, x + 90, y + 90), 12, fill=PANEL, outline=INK, width=8)
        draw.rectangle((x - 18, y - 88, x + 18, y + 88), fill=GOLD)
    stage.live.append(carry)


def form_end(stage, scene):
    stage.add(panel(ZW, ZH, INK, None, 0, 30), X0, Y0, stage.start, "fade", .3)
    title = text_sprite(scene["title"], fit_size(scene["title"], ZW - 240, 170, "serif"), PAPER, "serif")
    stage.center(title, CX, CY - 200, .25)
    text = text_sprite(scene["next"], fit_size(scene["next"], ZW - 300, 92), GOLD)
    stage.center(text, CX, CY - 10, .7)
    label = text_sprite(scene["action"], 84, INK)
    stage.center(panel(label.width + 120, label.height + 66, GOLD, None, 0, 24), CX, CY + 190, 1.15, "pop")
    stage.center(label, CX, CY + 190, 1.2, "pop")
    mark = text_sprite("JH", 64, GOLD)
    stage.add(mark, X1 - mark.width - 40, Y1 - mark.height - 30, 1.4, "fade")


FORMS = {"keyword": form_keyword, "compare": form_compare, "steps": form_steps, "flow": form_flow, "loop": form_loop, "terminal": form_terminal,
         "chat": form_chat, "stack": form_stack, "hub": form_hub, "phone": form_phone, "layers": form_layers, "bars": form_bars, "clip": form_clip, "picture": form_picture, "parcel": form_parcel, "end": form_end}


@lru_cache(maxsize=16)
def chrome(number, name, total):
    """장이 바뀌어도 자리가 안 변하는 고정 틀."""
    image = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(image)
    for y in range(120, H - 60, 120):  # 수첩 구멍
        draw.ellipse((22, y, 44, y + 22), fill=PANEL, outline=MUTE, width=2)
    draw.rounded_rectangle((70, 26, 136, 88), 12, fill=INK)
    draw.text((103, 56), "JH", font=face(34), fill=GOLD, anchor="mm")
    if name:
        draw.text((156, 57), f"{number}장  {name}", font=face(40), fill=INK, anchor="lm")
    for n in range(total):
        x = X1 - (total - n) * 62
        draw.rounded_rectangle((x, 50, x + 48, 62), 6, fill=GOLD if n + 1 == number else (INK if n + 1 < number else PANEL))
    return image


@lru_cache(maxsize=1)
def grain():
    noise = np.random.default_rng(7).normal(0, .9, (H, W, 1))
    return noise.astype(np.float32)


def open_sheet(number, name, t=0.0):
    """장 표지. 통째로 바로 나오고 바로 사라진다(반쯤 잘린 판이 안 남게). 안의 글자만 천천히 흐른다."""
    gold = number % 2 == 0  # 짝수 장은 금색 판으로 바꿔 장 표지가 매번 같아 보이지 않게
    image = Image.new("RGB", (ZW, ZH), GOLD if gold else INK)
    draw = ImageDraw.Draw(image)
    q, r = ease(min(1, t / .5)), ease(min(1, t / OPEN_S))
    big = face(int(420 * (1.25 - .25 * q)), "serif")
    draw.text((150 + 70 * r, ZH / 2), str(number), font=big, fill=PAPER if gold else GOLD, anchor="lm")
    size = fit_size(name, ZW - 660, 170, "serif")
    draw.text((620 - 90 * q, ZH / 2), name, font=face(size, "serif"), fill=INK if gold else PAPER, anchor="lm")
    draw.rectangle((530, ZH / 2 + 120, 530 + int(520 * r), ZH / 2 + 136), fill=INK if gold else GOLD)
    return np.asarray(image)


class Scene:
    """장면 하나를 초마다 그린다. 지나간 요소는 바탕에 굳혀 다시 안 그린다."""

    def __init__(self, scene, seconds, cues=None):
        chapter = scene.get("chapter") or {}
        self.number, self.name, self.total = chapter.get("n", 0), chapter.get("name", ""), chapter.get("of", 8)
        self.opening = bool(chapter.get("open"))
        self.seconds, self.push = seconds, int(seconds * 30) % 2 == 0
        stage = Stage(cues, seconds, OPEN_S - .3 if chapter.get("open") else 0)  # 첫 프레임부터 내용이 있어 빈 화면이 없다
        FORMS[scene["type"]](stage, scene)
        self.pending, self.live, self.top = stage.items, stage.live, stage.top
        self.settled = chrome(self.number, self.name, self.total).copy()
        self.base = np.asarray(chrome(self.number, self.name, self.total)).copy()

    def draw_elements(self, canvas, items, t):
        for item in items:
            if t >= item.t:
                image, x, y = item.posed((t - item.t) / item.d)
                x += int(item.drift * (t - item.t))
                if item.shift:
                    x -= int(item.shift[1] * ease((t - item.shift[0]) / .35)) if t > item.shift[0] else 0
                    x += int(item.shift[1])
                canvas.paste(image, (x, y), image)

    def frame(self, t):
        while self.pending and t >= self.pending[0].t + self.pending[0].d and not self.pending[0].drift:  # 앞에서부터 순서대로만 굳혀 겹침 순서를 지킨다
            item = self.pending.pop(0)
            self.settled.paste(item.image, (item.x, item.y), item.image)
        canvas = self.settled.copy()
        self.draw_elements(canvas, self.pending, t)
        draw = ImageDraw.Draw(canvas)
        for paint in self.live:
            paint(canvas, draw, t)
        self.draw_elements(canvas, self.top, t)
        out = np.asarray(canvas).copy()
        zone = out[Y0 - 8:Y1 + 8, X0 - 20:X1 + 20]
        amount, part = min(.07, .012 * self.seconds), t / self.seconds
        scale = 1 - amount * ((1 - part) if self.push else part)  # 천천히 다가가거나 물러난다. 1 을 안 넘어 내용이 안 잘린다
        h, w = zone.shape[:2]
        matrix = np.float32([[scale, 0, (1 - scale) * w / 2], [0, scale, (1 - scale) * h / 2]])
        zone = cv2.warpAffine(np.ascontiguousarray(zone), matrix, (w, h), flags=cv2.INTER_LINEAR, borderValue=PAPER)
        left = self.seconds - t
        if left < EXIT_S:
            zone = (zone * (left / EXIT_S) + np.array(PAPER, np.float32) * (1 - left / EXIT_S)).astype(np.uint8)
        out[Y0 - 8:Y1 + 8, X0 - 20:X1 + 20] = zone
        if self.opening and t < OPEN_S:
            out[Y0:Y1, X0:X1] = open_sheet(self.number, self.name, t)
        return np.clip(out + grain(), 0, 255).astype(np.uint8)


def _load_arts():
    """장(문단)별 그림은 skills/motion/arts/p*.py 에 나눠 둔다. 파일마다 ARTS 사전을 둔다."""
    import importlib
    import pkgutil
    from skills.motion import arts
    for m in pkgutil.iter_modules(arts.__path__):
        ARTS.update(importlib.import_module(f"skills.motion.arts.{m.name}").ARTS)


_load_arts()
