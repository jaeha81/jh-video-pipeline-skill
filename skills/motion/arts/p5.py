from skills.motion.notebook import GOLD, INK, MUTE, PANEL, PAPER, Pen, chip, ease, face, star
import math


class View(Pen):
    """확대·이동하는 카메라. 그림 좌표 p 가 화면 p*s+o 에 놓인다(선·글자도 s 배)."""

    def __init__(self, draw, s=1.0, ox=0.0, oy=0.0):
        super().__init__(draw, 2 * s)
        self.o = (ox * 2, oy * 2)

    def _box(self, box):
        return [v * self.k + self.o[n % 2] for n, v in enumerate(box)]

    def _pts(self, pts):
        return [(x * self.k + self.o[0], y * self.k + self.o[1]) for x, y in pts]

    def text(self, xy, value, size, fill, kind="sans", anchor="mm"):
        self.draw.text((xy[0] * self.k + self.o[0], xy[1] * self.k + self.o[1]), value,
                       font=face(max(2, int(size * self.k) // 2 * 2), kind), fill=fill, anchor=anchor)


def focus(s, px, py, cx=490, cy=381):
    """그림 점 (px, py) 를 화면 (cx, cy) 에 두는 카메라 오프셋."""
    return cx - px * s, cy - py * s


def heard(stage, phrase, default):
    found = stage.at(phrase)
    return default if found is None else found


def conductor(pen, x, base, h, la, ra, fill=INK, line=None, baton=True):
    """팔 각도(도, 위로 +)를 받아 지휘자를 그린다."""
    w = 84
    for side, a in ((-1, la), (1, ra)):
        r = math.radians(a)
        sx, sy = x + side * (w - 20), base - h + 44
        ex, ey = sx + side * 150 * math.cos(r), sy - 150 * math.sin(r)
        pen.line([(sx, sy), (ex, ey)], line or fill, 34 if line else 26)
        pen.line([(sx, sy), (ex, ey)], fill, 22)
        if side == 1 and baton:
            pen.line([(ex, ey), (ex + 110 * math.cos(r + .35), ey - 110 * math.sin(r + .35))], GOLD, 9)
    pen.round((x - w, base - h, x + w, base), 46, fill=fill, outline=line, width=8 if line else 0)
    pen.oval((x - 60, base - h - 136, x + 60, base - h - 16), fill=fill, outline=line, width=8 if line else 0)


def sheet(pen, box, head, value, size, color=INK, fill=PAPER, lines=0, shown=99):
    """머리띠가 있는 문서 한 장."""
    x0, y0, x1, y1 = box
    pen.round(box, 26, fill=fill, outline=color, width=10)
    pen.round((x0, y0, x1, y0 + head), 26, fill=color)
    pen.rect((x0, y0 + head - 30, x1, y0 + head), fill=color)
    pen.text(((x0 + x1) / 2, y0 + head / 2), value, size, GOLD if color == INK else PAPER, "serif")
    gap = (y1 - y0 - head - 40) / max(1, lines)
    for n in range(min(lines, shown)):
        y = y0 + head + 30 + n * gap
        pen.round((x0 + 40, y, x1 - 40 - (n % 3) * 70, y + 26), 13, fill=PANEL if color == INK else MUTE)


def arrowhead(pen, x, y, dx, dy, fill, r=26):
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    pen.poly([(x + ux * r, y + uy * r), (x - ux * r - uy * r * .8, y - uy * r + ux * r * .8), (x - ux * r + uy * r * .8, y - uy * r - ux * r * .8)], fill)


def chair(pen, x, y, color, w=7):
    pen.rect((x - 40, y - 90, x + 40, y - 20), outline=color, width=w)
    pen.rect((x - 46, y - 20, x + 46, y + 4), outline=color, width=w)
    pen.line([(x - 40, y + 4), (x - 40, y + 60)], color, w)
    pen.line([(x + 40, y + 4), (x + 40, y + 60)], color, w)


def p5_arrive(stage, scene):
    """5장 1컷: 「지휘자 문서」가 위에서 쿵 떨어지고 먼지가 튄 뒤 줄이 한 줄씩 차고, 「등장」에 별이 터지며 왕관이 얹힌다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        land = s0 + .4
        dy = (1 - ease((t - s0) / .4)) * -760
        if t >= beats[1]:
            for n, (x, y, r) in enumerate(((80, 150, 60), (905, 210, 52), (75, 610, 48), (910, 600, 62), (500, 735, 40))):
                p = ease((t - beats[1] - n * .12) / .3)
                if p > 0:
                    star(pen, x, y, r * p * (1 + .12 * math.sin(t * 7 + n)), GOLD)
        sheet(pen, (170, 60 + dy, 810, 720 + dy), 150, "지휘자 문서", 66, lines=6,
              shown=max(0, int((t - land - .25) / .25) + 1) if t > land + .25 else 0)
        if land < t < land + .7:
            q = ease((t - land) / .5)
            for side in (-1, 1):
                for k in range(3):
                    x = 490 + side * (330 + q * (70 + k * 40))
                    pen.line([(x, 720 - k * 40), (x + side * 60, 690 - k * 60)], MUTE, 8)
        if t >= beats[1]:
            p = ease((t - beats[1]) / .3)
            w = 200 * p
            chip(pen, (490 - w, 560, 490 + w, 670), "등장!" if p > .6 else "", 64, INK, GOLD, "serif")
        crown = beats[1] + .7
        if t >= crown:
            cy = 60 - (1 - ease((t - crown) / .35)) * 260
            pen.poly([(380, cy), (380, cy - 90), (430, cy - 40), (490, cy - 110), (550, cy - 40), (600, cy - 90), (600, cy)], GOLD)
            pen.rect((380, cy - 8, 600, cy + 14), fill=INK)
    return paint


def p5_date(stage, scene):
    """5장 2컷: 파일 정보 카드. 날짜 칸 달이 7→8→9월로 넘어가 「가을」이 되며 잎이 떨어지고, 「두 번째」에 카메라가 버전 칸으로 확 다가가 v2 가 커진다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    autumn = max(beats[0] + .9, beats[1] - .5) if beats[1] - beats[0] > 1.2 else beats[0] + .8
    zoom = beats[1]

    def paint(d, t):
        z = ease((t - zoom) / .55)
        s = 1 + .45 * z
        px, py = 490 + 70 * z, 381 + 110 * z
        pen = View(d, s, *focus(s, px, py, 490, 381))
        pen.round((20, 20, 960, 742), 30, fill=PAPER, outline=INK, width=10)
        pen.round((20, 20, 960, 170), 30, fill=INK)
        pen.rect((20, 130, 960, 170), fill=INK)
        pen.round((60, 50, 140, 140), 10, fill=PAPER)
        pen.poly([(110, 50), (140, 80), (110, 80)], GOLD)
        pen.text((170, 95), "지휘자.md", 56, PAPER, anchor="lm")
        pen.text((70, 300), "날짜", 48, MUTE, anchor="lm")
        pen.text((70, 560), "버전", 48, MUTE, anchor="lm")
        pen.line([(60, 430), (920, 430)], PANEL, 8)
        months = ("7월", "8월", "9월")
        k = int((t - s0 - .2) / .28)
        if t < autumn:
            pen.text((560, 300), months[max(0, min(2, k))], 120, INK, "serif")
        else:
            p = ease((t - autumn) / .3)
            chip(pen, (330, 220, 330 + 460 * p, 380), "가을쯤" if p > .7 else "", 88, GOLD, INK, "serif")
            for n in range(6):
                ph = ((t - autumn) * .7 + n / 6) % 1
                x = 250 + n * 120 + 30 * math.sin(t * 3 + n)
                y = 180 + ph * 230
                pen.oval((x - 26, y - 14, x + 26, y + 14), fill=GOLD if n % 2 else MUTE)
        if t < zoom:
            pen.text((560, 560), "v?", 120, MUTE, "serif")
        else:
            p = ease((t - zoom) / .3)
            pen.text((560, 560), "v2", int(120 + 60 * p), INK, "serif")
            if t >= zoom + .7:
                q = ease((t - zoom - .7) / .3)
                chip(pen, (420, 640, 420 + 300 * q, 715), "두 번째" if q > .7 else "", 48, INK, GOLD)
    return paint


def p5_first(stage, scene):
    """5장 3컷: v2 한 장이 들려 옆으로 비키자 그 밑에 깔린 v1 이 드러나고, 화살표가 v1→v2 로 이어지며 「2장」이 쌓인다."""
    beats = stage.times(scene["items"])
    split = max(beats[0] + .5, beats[1] - .5)

    def paint(d, t):
        pen = Pen(d)
        p = ease((t - split) / .55)
        a = (240 - 200 * p, 110 + 90 * p)
        b = (240 + 220 * p, 110 - 90 * p)
        sheet(pen, (a[0], a[1], a[0] + 500, a[1] + 540), 130, "v1", 96, color=MUTE, fill=PANEL, lines=4)
        if t >= beats[1]:
            q = ease((t - beats[1]) / .3)
            chip(pen, (a[0] + 50, a[1] + 400, a[0] + 50 + 400 * q, a[1] + 500), "첫 버전" if q > .7 else "", 56, GOLD, INK)
        lift = 30 * math.sin(math.pi * min(1, max(0, (t - split) / .55)))
        sheet(pen, (b[0], b[1] - lift, b[0] + 500, b[1] + 540 - lift), 130, "v2", 96, lines=5)
        if beats[2] <= t:
            w = ease((t - beats[2]) / .45)
            x1 = 540 + 170 * w
            pen.line([(540, 660), (x1, 660)], INK, 12)
            if w > .3:
                pen.line([(710, 660), (710, 660 - 120 * ease((w - .3) / .7))], INK, 12)
            if w >= 1:
                arrowhead(pen, 710, 520, 0, -1, INK, 30)
        if t >= beats[2] + .8:
            q = ease((t - beats[2] - .8) / .3)
            chip(pen, (780, 600, 780 + 180 * q, 700), "2장" if q > .7 else "", 56, INK, GOLD, "serif")
    return paint


def p5_orchestra(stage, scene):
    """5장 4컷: 설계도 위 지휘대에 지휘자가 내려앉고, 도구 4개가 하나씩 연결되어 「이 일·저 일」을 맡고, 차례로 불이 켜져 음표를 내며 박자 1~4가 돈다.
    「돈이」에 카메라가 오른쪽으로 밀려 돈자루가 나오고 동전이 떨어지며 수익 숫자가 오른다."""
    b = stage.times(scene["items"])
    s0 = stage.start
    land = max(s0 + .9, heard(stage, "가운데에", s0 + 1.5) + .3)
    named = land + 1.1
    boxes = ((30, 40, 290, 180), (690, 40, 950, 180), (30, 580, 290, 720), (690, 580, 950, 720))
    tasks = ((b[2], "이 일", 0), (b[3], "저 일", 1), (b[4], "자기 파트", 2), (b[4] + .6, "자기 파트", 3))
    lit = [b[4] + .2 + n * .6 for n in range(4)]
    roll = heard(stage, "굴러가기만", b[6] + 1.6)

    def paint(d, t):
        pan = ease((t - b[6]) / .8)
        pen = View(d, 1, -600 * pan, 0)
        for x in range(0, 1560, 80):
            pen.line([(x, 0), (x, 762)], PANEL, 7)
        pen.rect((380, 540, 600, 580), fill=INK)
        if t < land:
            pen.oval((360, 180, 620, 540), outline=MUTE, width=10)
            pen.text((490, 380), "?", 120, MUTE, "serif")
        for box in boxes:
            pen.round(box, 26, outline=MUTE, width=8)
        for n, box in enumerate(boxes):
            on = b[1] + n * .4
            if t < on:
                continue
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            q = ease((t - on) / .35)
            pen.line([(490, 380), (490 + (cx - 490) * q, 380 + (cy - 380) * q)], MUTE, 8)
        if t >= land:
            beat = (t - b[5]) * 2 if t >= b[5] else (t - land) * 1.4
            swing = 30 * math.sin(beat * math.pi)
            dy = (1 - ease((t - land + .35) / .35)) * -500
            conductor(pen, 490, 540 + dy, 200, 30 + swing, 40 - swing)
            if t >= named and pan < .5:
                chip(pen, (380, 600, 600, 680), "지휘자", 48, GOLD, INK)
        for n, box in enumerate(boxes):
            on = b[1] + n * .4
            if t < on or (pan > .5 and n % 2 == 0):
                continue
            q = ease((t - on) / .3)
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            hw, hh = (box[2] - box[0]) / 2 * q, (box[3] - box[1]) / 2 * q
            glow = t >= lit[n]
            pulse = 8 * max(0, math.sin((t - b[5]) * 2 * math.pi)) if t >= b[5] else 0
            pen.round((cx - hw - pulse, cy - hh - pulse, cx + hw + pulse, cy + hh + pulse), 26, fill=GOLD if glow else INK)
            if q > .7:
                pen.text((cx, cy), f"도구 {n + 1}", 48, INK if glow else PAPER)
            if glow and t < b[6] + 1:
                for k in range(2):
                    ph = ((t - lit[n]) * .9 + k / 2) % 1
                    nx = cx + 70 * (1 if n % 2 else -1) * ph + 40
                    ny = cy + (1 if cy < 380 else -1) * (60 + ph * 70)
                    pen.oval((nx - 20, ny - 15, nx + 20, ny + 15), fill=INK)
                    pen.line([(nx + 16, ny), (nx + 16, ny - 60)], INK, 7)
        for when, label, n in tasks:
            if t < when or (pan > .5 and n % 2 == 0):
                continue
            box = boxes[n]
            q = ease((t - when) / .3)
            y = box[3] + 20 if n < 2 else box[1] - 90
            w = 115 if len(label) < 4 else 150
            cx = (box[0] + box[2]) / 2
            chip(pen, (cx - w * q, y, cx + w * q, y + 70), label if q > .7 else "", 44, PAPER, INK, line=INK)
        if t >= b[5]:
            k = int((t - b[5]) * 2) % 4 + 1
            chip(pen, (400, 20, 580, 130), str(k), 84, INK, GOLD, "serif")
        if t < b[6]:
            return
        w = ease((t - b[6] - .4) / .5)
        if w > 0:
            pen.line([(970, 380), (970 + 150 * w, 380)], GOLD, 16)
            arrowhead(pen, 970 + 150 * w, 380, 1, 0, GOLD, 30)
        bag = ease((t - b[6] - .6) / .4)
        if bag > 0:
            y = 230 + (1 - bag) * -400
            pen.rect((1240, y, 1340, y + 80), fill=GOLD, outline=INK, width=9)
            pen.oval((1140, y + 60, 1440, y + 420), fill=GOLD, outline=INK, width=10)
            pen.text((1290, y + 250), "₩", 170, INK, "serif")
        for n in range(10):
            when = b[6] + 1.1 + n * .35
            if not when <= t < when + .5 or t > roll + 1.2:
                continue
            q = (t - when) / .5
            x = 1200 + (n * 67) % 180
            pen.oval((x - 30, -40 + q * 300, x + 30, 20 + q * 300), fill=GOLD, outline=INK, width=7)
        if t >= roll:
            spin = (t - roll) * 4
            r = 70
            cx, cy = 1450, 140
            pen.oval((cx - r, cy - r, cx + r, cy + r), outline=INK, width=10)
            for k in range(4):
                a = spin + k * math.pi / 2
                pen.line([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))], INK, 9)
        if t >= b[7]:
            q = ease((t - b[7]) / .3)
            chip(pen, (1120, 650, 1120 + 400 * q, 740), "돈이 돈다" if q > .7 else "", 46, INK, GOLD)
    return paint


def p5_perfect(stage, scene):
    """5장 5컷: 화면 가득한 문서. 「완벽」 도장이 찍히고, 「역할도」에 본문이 네 칸으로 딱딱 갈라지며, 「흐름도」에 화살표가 칸을 잇고 금색 점이 돈다."""
    b = stage.times(scene["items"])
    flow = max(b[2], b[1] + 1.0)
    cells = ((60, 190, 440, 440), (540, 190, 920, 440), (540, 500, 920, 740), (60, 500, 440, 740))

    def paint(d, t):
        pen = Pen(d)
        pen.round((10, 10, 970, 752), 30, fill=PAPER, outline=INK, width=10)
        pen.round((10, 10, 970, 150), 30, fill=INK)
        pen.rect((10, 110, 970, 150), fill=INK)
        pen.text((60, 80), "지휘자 문서", 64, PAPER, "serif", anchor="lm")
        if t < b[1]:
            for n in range(7):
                w = (800 - (n % 3) * 90) * ease((t - n * .12) / .4)
                if w > 30:
                    pen.round((80, 200 + n * 76, 80 + w, 230 + n * 76), 15, fill=PANEL)
        else:
            for n, c in enumerate(cells):
                q = ease((t - b[1] - n * .18) / .3)
                if q <= 0:
                    continue
                cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
                hw, hh = (c[2] - c[0]) / 2 * q, (c[3] - c[1]) / 2 * q
                pen.round((cx - hw, cy - hh, cx + hw, cy + hh), 24, fill=GOLD if n % 2 == 0 else PANEL, outline=INK, width=8)
                if q > .7:
                    pen.text((cx, cy), f"역할 {n + 1}", 56, INK)
        if t >= flow:
            pts = [(440, 315), (540, 315), (730, 440), (730, 500), (540, 620), (440, 620)]
            for n in range(3):
                w = ease((t - flow - n * .2) / .25)
                if w <= 0:
                    continue
                (x0, y0), (x1, y1) = pts[n * 2], pts[n * 2 + 1]
                xe, ye = x0 + (x1 - x0) * w, y0 + (y1 - y0) * w
                pen.line([(x0, y0), (xe, ye)], INK, 12)
                arrowhead(pen, xe, ye, x1 - x0, y1 - y0, INK, 22)
            if t > flow + .7:
                ph = ((t - flow - .7) * .8) % 1
                loop = [(250, 315), (730, 315), (730, 620), (250, 620)]
                seg = int(ph * 4)
                (x0, y0), (x1, y1) = loop[seg], loop[(seg + 1) % 4]
                f = ph * 4 - seg
                pen.oval((x0 + (x1 - x0) * f - 26, y0 + (y1 - y0) * f - 26, x0 + (x1 - x0) * f + 26, y0 + (y1 - y0) * f + 26), fill=INK)
        if t >= b[0] + .9:
            q = ease((t - b[0] - .9) / .3)
            dy = (1 - q) * -120
            chip(pen, (680, 25 + dy, 950, 135 + dy), "완벽", 72, GOLD, INK, "serif")
    return paint


def p5_proud(stage, scene):
    """5장 6컷: 크게 잡은 얼굴이 모니터 속 문서를 들여다본다. 「꽤 오래」에 시계 바늘이 돌며 1→3시간, 창밖에 달이 뜨고, 「흐뭇하게」에 눈이 웃고 볼이 물들며 하트가 오른다."""
    b = stage.times(scene["items"])
    s0 = stage.start
    moon = b[1] + 1.2 if b[2] - b[1] > 1.8 else b[1] + .7

    def paint(d, t):
        pen = Pen(d)
        if t >= moon:
            q = ease((t - moon) / .4)
            y = 40 + (1 - q) * 120
            pen.oval((50, y, 210, y + 160), fill=GOLD)
            pen.oval((100, y - 20, 250, y + 130), fill=PAPER)
        pen.round((470, 30, 960, 390), 26, fill=INK)
        pen.rect((690, 390, 740, 450), fill=INK)
        pen.round((600, 440, 830, 470), 12, fill=INK)
        pen.round((500, 60, 930, 360), 12, fill=PAPER)
        for n in range(4):
            if t >= s0 + .3 + n * .3:
                x, y = 530 + (n % 2) * 205, 90 + (n // 2) * 140
                pen.round((x, y, x + 180, y + 110), 14, fill=GOLD if n % 2 == 0 else PANEL, outline=INK, width=7)
        happy = t >= b[2]
        look = 20 * math.sin(t * 1.6)
        pen.oval((-40, 260, 560, 900), fill=INK)
        if happy:
            q = ease((t - b[2]) / .3)
            pen.oval((90, 560, 190, 620), fill=GOLD)
            pen.oval((380, 560, 480, 620), fill=GOLD)
            for x in (180, 390):
                pen.line([(x - 50, 470), (x, 430 - 20 * q), (x + 50, 470)], PAPER, 16)
            pen.line([(200, 650), (285, 700), (370, 650)], PAPER, 16)
        else:
            for x in (180, 390):
                pen.oval((x - 40 + look, 420, x + 40 + look, 500), fill=PAPER)
                pen.oval((x - 12 + look + 18, 440, x + 18 + look + 18, 480), fill=INK)
            pen.line([(230, 680), (340, 680)], PAPER, 14)
        if t >= b[1]:
            q = ease((t - b[1]) / .3)
            cx, cy, r = 820, 610, 135 * q
            pen.oval((cx - r, cy - r, cx + r, cy + r), fill=PAPER, outline=INK, width=10)
            if q > .7:
                spin = (t - b[1]) * 5
                hours = min(3, 1 + int((t - b[1]) / .8))
                pen.line([(cx, cy - 30), (cx + 95 * math.sin(spin), cy - 30 - 95 * math.cos(spin))], INK, 9)
                pen.line([(cx, cy - 30), (cx + 55 * math.sin(spin / 12), cy - 30 - 55 * math.cos(spin / 12))], GOLD, 12)
                pen.text((cx, cy + 70), f"{hours}시간", 44, INK)
        if happy:
            for n in range(3):
                when = b[2] + .35 + n * .45
                if t < when:
                    continue
                q = min(1, (t - when) / 1.4)
                x, y = 470 + n * 30 + 20 * math.sin(t * 4 + n), 300 - q * 180
                r = 30
                pen.oval((x - r, y - r, x, y), fill=GOLD)
                pen.oval((x, y - r, x + r, y), fill=GOLD)
                pen.poly([(x - r, y - r / 2), (x + r, y - r / 2), (x, y + r)], GOLD)
    return paint


def p5_flaw(stage, scene):
    """5장 7컷: 오케스트라 설계도를 돋보기가 도구·지휘자 차례로 훑어 「OK」를 띄우다가, 「치명적인」에 빈 단원석에서 멈추며 커지고 큰 「!」가 쾅 떨어진다. 「하나」에 「문제 1개」."""
    b = stage.times(scene["items"])
    s0 = stage.start
    stops = [(180, 160), (800, 160), (490, 300)]
    marks = [s0 + .4 + n * (b[1] - s0 - .4) / 3 for n in range(3)]

    def lens_at(t):
        if t >= b[1]:
            return (490, 590), 120 + 50 * ease((t - b[1]) / .4)
        pts = stops + [(490, 590)]
        n = max(0, min(2, int((t - marks[0]) / max(.4, marks[1] - marks[0])))) if t >= marks[0] else -1
        if n < 0:
            return (490, 590), 120
        a, c = pts[n], pts[n + 1]
        f = ease(((t - marks[n]) / max(.4, marks[1] - marks[0]) - .6) / .4) if t >= marks[n] else 0
        return (a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f), 120

    def paint(d, t):
        shake = 10 * math.sin(t * 60) * max(0, 1 - (t - b[1] - .4) / .4) if t > b[1] + .4 else 0
        pen = View(d, 1, shake, 0)
        pen.round((20, 20, 960, 742), 30, fill=PAPER, outline=INK, width=10)
        for n, x in enumerate((70, 690)):
            for k, y in enumerate((60, 230)):
                if (n, k) == (1, 1):
                    continue
                chip(pen, (x, y, x + 220, y + 100), "도구", 44, INK, PAPER)
        conductor(pen, 490, 380, 120, 40, 40)
        chip(pen, (700, 230, 920, 330), "₩", 64, GOLD, INK, "serif")
        pen.round((60, 450, 920, 720), 26, outline=MUTE, width=8)
        pen.text((140, 490), "단원석", 40, MUTE, anchor="lm")
        for x in (250, 400, 550, 700):
            chair(pen, x, 610, MUTE, 7)
        (lx, ly), r = lens_at(t)
        if t >= b[1]:
            pen.oval((lx - r, ly - r, lx + r, ly + r), fill=PAPER)
            for x in (lx - r * .45, lx + r * .45):
                chair(pen, x, ly + r * .2, MUTE, 9)
            q = ease((t - b[1] - .25) / .3)
            if q > 0:
                fy = ly - (1 - q) * 500
                pen.round((lx - 40, fy - 190, lx + 40, fy + 20), 30, fill=GOLD, outline=INK, width=8)
                pen.oval((lx - 42, fy + 50, lx + 42, fy + 134), fill=GOLD, outline=INK, width=8)
        else:
            for n, when in enumerate(marks):
                if when + .1 <= t < when + .6 * max(.4, marks[1] - marks[0]) + .2:
                    pen.text((lx, ly), "OK", 64, INK, "serif")
        pen.oval((lx - r, ly - r, lx + r, ly + r), outline=INK, width=16)
        a = math.radians(45)
        pen.line([(lx + r * math.cos(a), ly + r * math.sin(a)), (lx + (r + 120) * math.cos(a), ly + (r + 120) * math.sin(a))], INK, 26)
        if t >= b[2]:
            q = ease((t - b[2]) / .3)
            chip(pen, (60, 345, 60 + 340 * q, 440), "문제 1개" if q > .7 else "", 56, INK, GOLD, "serif")
    return paint


def p5_nobody(stage, scene):
    """5장 8컷: 갈라진 화면. 오른쪽 무대엔 빈 의자와 「단원 0명」, 왼쪽엔 악보·지휘봉·박수 계산이 차례로 쌓이고 박수 숫자가 오른다. 「아무도」에 조명이 빈 의자를 훑는다."""
    b = stage.times(scene["items"])
    count = b[3] + .9
    sweep = b[4]

    def paint(d, t):
        pen = Pen(d)
        pen.round((10, 10, 480, 430), 26, fill=PANEL)
        pen.round((500, 10, 970, 430), 26, fill=INK)
        chip(pen, (30, 26, 250, 96), "있던 것", 44, INK, PAPER)
        chip(pen, (520, 26, 740, 96), "무대 위", 44, GOLD, INK)
        pen.text((875, 66), "0명", 64, GOLD, "serif")
        pen.rect((510, 380, 960, 400), fill=MUTE)
        if t >= sweep:
            x = 560 + ((t - sweep) * 300) % 400
            pen.poly([(x - 30, 110), (x + 30, 110), (x + 100, 380), (x - 100, 380)], (60, 56, 48))
        for n, x in enumerate((570, 690, 810, 930 - 20)):
            chair(pen, x, 290, PAPER if t >= sweep and abs(x - (560 + ((t - sweep) * 300) % 400)) < 70 else MUTE, 7)
        if t < b[1]:
            for n in range(4):
                if int((t - stage.start) / .4) % 4 == n:
                    pen.text(((570, 690, 810, 910)[n], 160), "?", 60, GOLD, "serif")
        rows = ((b[1], "악보"), (b[2], "지휘봉"), (b[3], "박수"))
        for n, (when, label) in enumerate(rows):
            if t < when:
                continue
            q = ease((t - when) / .35)
            y = 120 + n * 100
            x = 30 - (1 - q) * 300
            pen.round((x, y, x + 430, y + 86), 20, fill=PAPER, outline=INK, width=7)
            if n == 0:
                for k in range(3):
                    pen.line([(x + 20, y + 22 + k * 20), (x + 110, y + 22 + k * 20)], INK, 7)
                pen.oval((x + 60, y + 44, x + 92, y + 70), fill=INK)
            elif n == 1:
                pen.line([(x + 20, y + 66), (x + 110, y + 20)], GOLD, 12)
            else:
                pen.oval((x + 24, y + 18, x + 74, y + 68), fill=GOLD)
                pen.oval((x + 60, y + 18, x + 110, y + 68), fill=GOLD, outline=INK, width=7)
            if n == 2 and t >= count:
                num = int(min(1, (t - count) / 1.2) * 1000)
                pen.text((x + 140, y + 43), f"박수 {num}번", 44, INK, anchor="lm")
            else:
                pen.text((x + 140, y + 43), label, 48, INK, anchor="lm")
        if t >= sweep + 1.0:
            q = ease((t - sweep - 1.0) / .3)
            chip(pen, (590, 140 - (1 - q) * 80, 880, 220 - (1 - q) * 80), "아무도 없음", 44, PAPER, INK)
    return paint


def p5_alone(stage, scene):
    """5장 9컷: 지휘자 얼굴을 크게 잡았다가 카메라가 뒤로 빠지며 텅 빈 객석 의자 줄이 드러난다. 「팔을」에 팔을 크게 휘젓고 바람 선이 생기며, 「텅 빈 무대」 팻말, 「제 모습」에 「그때의 나」."""
    b = stage.times(scene["items"])
    pull = b[1]
    sign = (b[2] + b[3]) / 2 if b[3] - b[2] > 1.6 else b[2] + .8

    def paint(d, t):
        z = ease((t - pull) / 1.6)
        s = 1.9 - .9 * z
        px, py = 490, 300 + 81 * z
        pen = View(d, s, *focus(s, px, py))
        pen.rect((-200, -200, 1200, 1000), fill=INK)
        pen.poly([(420, -60), (560, -60), (760, 640), (220, 640)], (58, 54, 46))
        pen.oval((180, 590, 800, 690), fill=MUTE)
        for row, y in enumerate((150, 300)):
            for k in range(6):
                x = 60 + k * 172 + (row % 2) * 40
                if 330 < x < 650 and row:
                    continue
                chair(pen, x, y, MUTE, 7)
        wave = t >= b[2]
        speed, amp = (9, 55) if wave else (3, 18)
        a = amp * math.sin(t * speed)
        conductor(pen, 490, 640, 200, 35 + a, 35 - a, fill=PAPER, line=INK)
        if wave:
            for side in (-1, 1):
                q = ease((t - b[2]) / .3)
                x = 490 + side * 300
                pen.line([(x, 260), (x + side * 40 * q, 330), (x, 400)], GOLD, 10)
        if t >= sign:
            q = ease((t - sign) / .3)
            chip(pen, (300, 20 - (1 - q) * 150, 680, 120 - (1 - q) * 150), "텅 빈 무대", 52, PAPER, INK)
        if t >= b[3]:
            q = ease((t - b[3]) / .3)
            chip(pen, (660, 470, 660 + 300 * q, 570), "그때의 나" if q > .7 else "", 52, GOLD, INK, "serif")
            if q >= 1:
                pen.line([(670, 520), (600, 470)], GOLD, 10)
                arrowhead(pen, 590, 462, -1, -.7, GOLD, 24)
    return paint


ARTS = {"p5_arrive": p5_arrive, "p5_date": p5_date, "p5_first": p5_first, "p5_orchestra": p5_orchestra, "p5_perfect": p5_perfect,
        "p5_proud": p5_proud, "p5_flaw": p5_flaw, "p5_nobody": p5_nobody, "p5_alone": p5_alone}
