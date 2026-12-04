from skills.motion.notebook import GOLD, INK, MUTE, PANEL, PAPER, Pen, chip, ease, tlen
"""3장 「메모 한 줄」 그림 장면 16개. 그림판은 Pen 1배 좌표 980x762."""
import math


def mix(a, b, p):
    p = min(1.0, max(0.0, p))
    return tuple(int(a[i] + (b[i] - a[i]) * p) for i in range(3))


def person(pen, x, base, s=1.0, fill=INK, helmet=False, line=PAPER, dy=0):
    """몸통 + 머리(+안전모). base 는 발 높이."""
    h, bw, r = 200 * s, 75 * s, 55 * s
    pen.round((x - bw, base - h, x + bw, base), 40 * s, fill=fill, outline=line, width=7)
    hy = base - h - 14 - r + dy
    pen.oval((x - r, hy - r, x + r, hy + r), fill=fill, outline=line, width=7)
    if helmet:
        pen.draw.chord(pen._box((x - r - 12, hy - r - 22, x + r + 12, hy + r - 22)), 180, 360, fill=GOLD, outline=INK, width=14)
        pen.rect((x - r - 26, hy - 30, x + r + 26, hy - 16), fill=GOLD, outline=INK, width=7)
    return hy


def hand(pen, cx, cy, s, fill):
    pen.round((cx - 40 * s, cy - 30 * s, cx + 40 * s, cy + 50 * s), 20 * s, fill=fill, outline=INK, width=7)
    for k in range(4):
        x = cx - 38 * s + k * 20 * s
        pen.round((x, cy - 80 * s, x + 17 * s, cy - 20 * s), 8 * s, fill=fill, outline=INK, width=7)
    pen.line([(cx - 36 * s, cy + 14 * s), (cx - 72 * s, cy - 24 * s)], INK, 18 * s)


def arrow_head(pen, x, y, ang, size, fill):
    pen.poly([(x + math.cos(ang) * size, y + math.sin(ang) * size), (x + math.cos(ang + 2.4) * size, y + math.sin(ang + 2.4) * size),
              (x + math.cos(ang - 2.4) * size, y + math.sin(ang - 2.4) * size)], fill)


def p3_daynight(stage, scene):
    """1컷: 화면 전체가 낮의 현장(해·벽돌 쌓는 사람)인데, 「밤에는」 오른쪽 절반을 밤이 덮고 책상 스탠드가 켜진다(갈라진 화면)."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 20, 960, 742), fill=PANEL)
        a = t * 1.2
        for k in range(8):
            ang = a + k * math.pi / 4
            pen.line([(380 + math.cos(ang) * 95, 190 + math.sin(ang) * 95), (380 + math.cos(ang) * 140, 190 + math.sin(ang) * 140)], GOLD, 12)
        pen.oval((310, 120, 450, 260), fill=GOLD, outline=INK, width=8)
        rows = min(5, int((t - s0) / .3) + 1)
        for r in range(rows):
            pen.rect((290, 600 - (r + 1) * 64, 450, 600 - r * 64 - 4), fill=GOLD if r == rows - 1 else PAPER, outline=INK, width=7)
        person(pen, 150, 600, 1.0, helmet=True)
        swing = math.sin(t * 7) * 24
        pen.line([(210, 470), (270, 420 + swing)], INK, 14)
        pen.rect((250, 392 + swing, 300, 428 + swing), fill=GOLD, outline=INK, width=7)
        pen.line([(800, 600), (800, 140)], INK, 14)
        pen.line([(620, 150), (940, 150)], INK, 14)
        chip(pen, (40, 40, 210, 130), "낮", 64, INK, GOLD, "serif")
        pen.rect((20, 600, 960, 618), fill=INK)
        p = ease((t - beats[1]) / .45)
        if p <= 0:
            return
        nx = 960 - 450 * p
        pen.rect((nx, 20, 960, 742), fill=INK)
        for k in range(6):
            x, y = nx + 40 + (k * 73) % 400, 60 + (k * 91) % 200
            r = 6 + 3 * math.sin(t * 5 + k)
            pen.oval((x - r, y - r, x + r, y + r), fill=PAPER)
        pen.oval((nx + 300, 60, nx + 420, 180), fill=GOLD)
        pen.oval((nx + 330, 50, nx + 440, 160), fill=INK)
        on = t >= beats[1] + .5
        if on:
            pen.poly([(nx + 110, 360), (nx + 30, 560), (nx + 260, 560)], mix(INK, GOLD, .55 + .1 * math.sin(t * 9)))
        pen.line([(nx + 60, 560), (nx + 60, 340), (nx + 110, 330)], PANEL, 10)
        pen.round((nx + 80, 320, nx + 150, 370), 12, fill=GOLD if on else MUTE)
        pen.round((nx + 180, 400, nx + 430, 560), 14, fill=PANEL, outline=PAPER, width=7)
        for k in range(3):
            w = 180 * ease((t - beats[1] - .6 - k * .3) / .4)
            if w > 0:
                pen.rect((nx + 210, 430 + k * 40, nx + 210 + w, 450 + k * 40), fill=INK)
        pen.rect((nx + 10, 560, 960, 590), fill=PANEL)
        chip(pen, (nx + 250, 220, nx + 420, 310), "밤", 64, GOLD, INK, "serif")
    return paint


def p3_crew(stage, scene):
    """2컷: 안전모 쓴 사람 다섯이 한 줄로 서서 차례로 끄덕이고, 「아실」에 가슴마다 체크가 붙는다(가로로 늘어선 무리)."""
    beats = stage.times(scene["items"])

    def paint(d, t):
        pen = Pen(d)
        pen.round((10, 10, 970, 430), 30, fill=PANEL)
        pen.rect((10, 410, 970, 430), fill=INK)
        for n in range(5):
            x = 115 + n * 187
            nod = 16 * max(0, math.sin(t * 7 - n * .9))
            person(pen, x, 410, .62, helmet=True, dy=nod)
            if t >= beats[1] + n * .1:
                q = ease((t - beats[1] - n * .1) / .2)
                r = 38 * (.5 + .5 * q)
                cy = 410 - 62
                pen.oval((x - r, cy - r, x + r, cy + r), fill=GOLD, outline=INK, width=7)
                pen.line([(x - r * .5, cy), (x - r * .1, cy + r * .4), (x + r * .55, cy - r * .45)], INK, 9)
        chip(pen, (30, 22, 300, 112), "현장 일", 56, INK, GOLD)
        if t >= beats[1]:
            chip(pen, (620, 22, 950, 112), "다 아시죠", 56, GOLD, INK)
    return paint


def p3_sunset(stage, scene):
    """3컷: 해가 지평선 아래로 뚝 떨어지며 하늘이 캄캄해지고, 시계가 6시→9시. 「시작」에 창마다 불이 켜지며 「진짜 일 시작」."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        dark = ease((t - s0) / 1.3)
        pen.round((20, 20, 960, 742), 30, fill=mix(PANEL, INK, dark))
        for n in range(10):
            if t >= s0 + .7 + n * .07:
                x, y = 60 + (n * 191) % 860, 50 + (n * 67) % 200
                r = 6 + 3 * math.sin(t * 6 + n)
                pen.oval((x - r, y - r, x + r, y + r), fill=PAPER)
        sy = 230 + 420 * ease((t - s0) / 1.0)
        pen.oval((200, sy - 120, 440, sy + 120), fill=GOLD, outline=INK, width=8)
        pen.rect((20, 540, 960, 742), fill=MUTE)
        lit = t >= beats[1]
        for k, (x, w, h) in enumerate(((60, 170, 150), (260, 130, 220), (420, 200, 120), (650, 150, 190), (820, 120, 140))):
            pen.rect((x, 540 - h, x + w, 742), fill=INK)
            for j in range(2):
                on = lit and t >= beats[1] + (k + j) * .07
                pen.rect((x + 30 + j * (w - 90), 570 - h, x + 60 + j * (w - 90), 610 - h), fill=GOLD if on else MUTE)
        hour = 6 + 3 * ease((t - s0) / 1.6)
        pen.oval((730, 50, 930, 250), fill=PAPER, outline=INK, width=10)
        ang = -math.pi / 2 + hour / 12 * 2 * math.pi
        pen.line([(830, 150), (830 + math.cos(ang) * 60, 150 + math.sin(ang) * 60)], INK, 14)
        pen.line([(830, 150), (830 + math.cos(t * 8) * 82, 150 + math.sin(t * 8) * 82)], GOLD, 8)
        chip(pen, (740, 260, 920, 340), f"{int(hour)}시", 52, PAPER, INK)
        chip(pen, (40, 40, 270, 120), "해 지고", 52, INK, GOLD)
        if lit:
            q = ease((t - beats[1]) / .3)
            w = 280 * (.7 + .3 * q)
            chip(pen, (490 - w, 330, 490 + w, 470), "진짜 일 시작", int(72 * (.7 + .3 * q)), GOLD, INK, line=INK)
    return paint


def p3_docs(stage, scene):
    """4컷: 견적서가 한 줄씩 채워지고, 「공정표」에 두 번째 서류가 밀려 들어와 일정 막대가 자란다(서류 두 장 겹침)."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=MUTE)
        pen.rect((60, 50, 560, 710), fill=PAPER, outline=INK, width=9)
        pen.text((310, 120), "견적서", 64, INK, "serif")
        pen.rect((90, 170, 530, 180), fill=INK)
        row = 0
        for n in range(5):
            w = ease((t - s0 - .1 - n * .28) / .25)
            if w <= 0:
                continue
            row = n
            y = 240 + n * 92
            pen.rect((90, y - 14, 90 + 190 * w, y + 14), fill=MUTE)
            if w >= 1:
                pen.rect((330, y - 14, 330 + (120, 180, 90, 200, 150)[n], y + 14), fill=INK)
        px, py = 300 + math.sin(t * 14) * 30, 230 + row * 92
        pen.line([(px, py), (px + 70, py - 90)], GOLD, 18)
        pen.poly([(px - 8, py + 12), (px - 2, py - 10), (px + 14, py + 2)], INK)
        p = ease((t - beats[1]) / .4)
        if p <= 0:
            return
        ox = (1 - p) * 520
        pen.rect((430 + ox, 150, 940 + ox, 730), fill=PAPER, outline=INK, width=9)
        pen.text((685 + ox, 215), "공정표", 64, INK, "serif")
        pen.rect((460 + ox, 265, 910 + ox, 275), fill=INK)
        for n in range(4):
            y = 330 + n * 95
            pen.rect((460 + ox, y + 30, 910 + ox, y + 34), fill=MUTE)
            w = 240 * ease((t - beats[1] - .3 - n * .2) / .4)
            if w > 0:
                x = 480 + n * 55 + ox
                pen.round((x, y - 22, x + w, y + 22), 14, fill=GOLD if n % 2 == 0 else INK)
    return paint


def p3_same(stage, scene):
    """5컷: 똑같은 견적서가 위에서 계속 떨어져 쌓이고(쌓임), 옆 숫자가 몇 번째인지 세며, 「비슷」에 줄마다 = 가 붙는다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    drops = [s0 - .9 + n * .33 for n in range(11)]

    def paint(d, t):
        pen = Pen(d)
        pen.rect((40, 712, 680, 728), fill=INK)
        landed = 0
        for n, when in enumerate(drops):
            if t < when:
                continue
            q = min(1, (t - when) / .3)
            landed += q >= 1
            x = 60 + ((n * 37) % 44) - 22
            y = 600 - n * 64 - (1 - q * q) * 500
            pen.rect((x, y, x + 600, y + 112), fill=GOLD if n == len([w for w in drops if t >= w]) - 1 else PAPER, outline=INK, width=8)
            pen.text((x + 120, y + 34), "견적서", 44, INK)
            pen.rect((x + 250, y + 26, x + 540, y + 42), fill=MUTE)
            if t >= beats[1] + n * .05 and q >= 1 and n:
                pen.text((x + 640, y + 30), "=", 60, INK, "serif")
        chip(pen, (700, 40, 950, 150), f"{max(1, landed)}번째", 56, INK, GOLD)
        chip(pen, (700, 170, 950, 250), "매번", 52, PAPER, INK, line=INK)
        if t >= beats[1]:
            chip(pen, (720, 600, 950, 710), "비슷함", 60, GOLD, INK, line=INK)
    return paint


def p3_again(stage, scene):
    """6컷: 「지난번」 서류 옆 「이번」 서류가 줄마다 똑같이 채워지고(≈), 아래 큰 진행 막대가 90%까지 차다가 「처음부터」 0%로 뚝 떨어져 다시 기어오른다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    b0, b1, b2 = beats

    def doc(pen, x, label, fill, lines, sheet):
        pen.round((x, 40, x + 410, 410), 24, fill=PAPER, outline=INK, width=9)
        chip(pen, (x + 20, 60, x + 230, 140), label, 52, fill, PAPER if fill == INK else INK)
        for k in range(4):
            if k < lines:
                pen.rect((x + 40, 180 + k * 52, x + 370, 204 + k * 52), fill=GOLD if k == lines - 1 and fill != INK else MUTE)
        if sheet:
            pen.round((x + 40, 380 - 30, x + 370, 380 + 14), 10, fill=GOLD if fill != INK else MUTE)

    def paint(d, t):
        pen = Pen(d)
        cleared = t >= b2
        copied = 0 if cleared else min(4, max(0, int((t - b1) / .3) + 1)) if t >= b1 else 0
        if cleared:
            copied = min(2, max(0, int((t - b2 - .8) / .6)))
        sheet = b1 + 1.3 <= t < b2
        doc(pen, 40, "지난번", INK, 4, True)
        doc(pen, 530, "이번", GOLD, copied, sheet)
        if t >= b1:
            pen.text((490, 230 + math.sin(t * 4) * 10), "≈", 96, INK, "serif")
        if t < b2:
            f = .15 + .75 * ease((t - s0) / max(.5, b2 - s0))
        else:
            drop = ease((t - b2) / .3)
            f = (.9 * (1 - drop)) + .2 * ease((t - b2 - .6) / 1.6) * drop
        pen.round((40, 470, 940, 590), 30, fill=PANEL, outline=INK, width=9)
        if f > .02:
            pen.round((52, 482, 52 + 876 * f, 578), 22, fill=GOLD)
        pen.text((40, 670), f"진행 {int(f * 100)}%", 60, INK, "serif", anchor="lm")
        if cleared:
            q = ease((t - b2) / .3)
            chip(pen, (600 - 40 * (1 - q), 615, 940, 725), "처음부터", 60, INK, GOLD)
    return paint


def p3_keys(stage, scene):
    """7컷: 화면 가득 커다란 Ctrl + C 키가 꾹 눌리고, 「붙이고」 V 로, 「고치고」 Del 로 바뀌며 위 견적 금액이 고쳐질 때마다 숫자가 바뀐다(크게 확대)."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    b0, b1, b2, b3 = beats
    presses = [s0 + .1, s0 + .5, b1, b1 + .35, b2, b2 + .3, b3, b3 + .3, b3 + .6, b3 + .9]

    def key(pen, x, label, down, size):
        y = 330 + down * 26
        pen.round((x, 356, x + 400, 736), 36, fill=INK)
        pen.round((x, y, x + 400, y + 380 - 26), 36, fill=PANEL, outline=INK, width=10)
        pen.text((x + 200, y + 170), label, size, INK, "serif")

    def paint(d, t):
        pen = Pen(d)
        down = max([1 - (t - p) / .22 for p in presses if 0 <= t - p < .22], default=0)
        letter = "C" if t < b1 else ("V" if t < b2 else "Del")
        key(pen, 40, "Ctrl", down if t < b2 else 0, 110)
        key(pen, 500, letter, down, 170 if len(letter) == 1 else 120)
        pen.round((40, 30, 940, 250), 24, fill=PAPER, outline=INK, width=9)
        fixes = (0 if t < b2 else 1) + sum(1 for p in presses[6:] if t >= p)
        if t >= b1:
            q = ease((t - b1) / .25)
            bar = (300, 360, 250, 330, 270, 310)[min(5, fixes)]
            pen.text((80 + (1 - q) * 80, 140), "견적", 64, INK, "serif", anchor="lm")
            pen.rect((260 + (1 - q) * 80, 118, 260 + (1 - q) * 80 + bar * q, 162), fill=INK)
            if any(0 <= t - p < .25 for p in presses[4:]):
                pen.rect((300, 120, 560, 160), fill=GOLD)
        else:
            pen.rect((80, 120, 80 + 400 * ease((t - s0) / .8), 160), fill=MUTE)
        label = "복사" if t < b1 else ("붙이기" if t < b2 else f"고침 {fixes}")
        chip(pen, (660, 80, 920, 200), label, 56, GOLD if t >= b2 else INK, INK if t >= b2 else GOLD)
        pen.text((470, 545 + down * 13), "+", 90, INK, "serif")
    return paint


def p3_freeze(stage, scene):
    """8컷: 위에서 내려온 큰 손이 타닥타닥 자판을 두드리고 글자가 튀어 오르다가, 「딱」에 손가락이 그대로 굳고 「딱!」이 터진 뒤 점 세 개가 하나씩 찍힌다."""
    beats = stage.times(scene["items"])
    stop = beats[1]

    def paint(d, t):
        pen = Pen(d)
        pen.round((40, 470, 940, 730), 30, fill=INK)
        for r in range(3):
            for c in range(9):
                x, y = 70 + c * 96 + (r % 2) * 30, 500 + r * 72
                pen.round((x, y, x + 80, y + 58), 10, fill=PANEL)
        tt = min(t, stop)
        pen.round((280, 60, 640, 340), 60, fill=PANEL, outline=INK, width=9)
        pen.rect((360, 20, 560, 90), fill=PANEL, outline=INK, width=9)
        for k in range(4):
            off = 26 * max(0, math.sin(tt * 15 + k * 1.7))
            x = 300 + k * 86
            pen.round((x, 290 + off, x + 66, 470 + off), 30, fill=PANEL, outline=INK, width=9)
        if t < stop:
            for n in range(5):
                p = (t * 1.8 + n * .2) % 1
                x = 120 + n * 190
                pen.text((x if n % 2 else x + 30, 460 - p * 380), "타닥타닥탁"[n], 56, MUTE if p > .6 else INK, "serif")
            chip(pen, (40, 30, 300, 120), "타닥타닥", 52, INK, GOLD)
            return
        q = ease((t - stop) / .25)
        s = 1 + .6 * (1 - q)
        pen.text((810, 180), "딱!", int(130 * s), GOLD, "serif")
        if t - stop < .5:
            for a in range(8):
                ang = a * math.pi / 4
                pen.line([(810 + math.cos(ang) * 130, 180 + math.sin(ang) * 130), (810 + math.cos(ang) * 175, 180 + math.sin(ang) * 175)], INK, 10)
        chip(pen, (40, 30, 260, 120), "멈춤", 56, GOLD, INK)
        for n in range(3):
            if t >= stop + .5 + n * .4:
                pen.oval((700 + n * 80, 360, 740 + n * 80, 400), fill=INK)
    return paint


def p3_why(stage, scene):
    """9컷: 커다란 「?」가 위에서 떨어져 사람 머리에 쿵 박히고(떨어짐), 「사람 손」에 손 네 개가 둘레에 하나씩 튀어나온다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=PANEL)
        pen.rect((20, 700, 960, 720), fill=INK)
        hit = s0 + .35
        p = min(1, max(0, (t - s0 + .15) / .5))
        squash = 30 * math.sin(math.pi * min(1, (t - hit) / .3)) if t >= hit else 0
        hy = person(pen, 490, 700, 1.35 - squash / 200, line=PAPER)
        qy = -120 + (hy - 230 + 120) * p * p
        wob = math.sin(t * 8) * 5 if t >= hit else 0
        pen.text((490 + wob, qy), "?", 300, GOLD, "serif")
        if hit <= t < hit + .35:
            for a in (-2.6, -2.2, -.9, -.5):
                pen.line([(490 + math.cos(a) * 140, hy - 60 + math.sin(a) * 140), (490 + math.cos(a) * 200, hy - 60 + math.sin(a) * 200)], INK, 10)
        chip(pen, (40, 40, 220, 130), "왜?", 60, INK, GOLD, "serif")
        if t < beats[1]:
            return
        for n, (x, y) in enumerate(((150, 360), (830, 360), (150, 590), (830, 590))):
            q = ease((t - beats[1] - n * .12) / .25)
            if q > 0:
                hand(pen, x, y + math.sin(t * 6 + n) * 8, 1.3 * q, GOLD if n % 2 else PAPER)
        chip(pen, (660, 40, 940, 130), "사람 손", 56, GOLD, INK)
    return paint


def p3_phone(stage, scene):
    """10컷: 밤하늘 앞 큰 폰. 화면이 켜지고 「메모장」이 열리며, 「거창한」 계획서 카드가 떴다 쪼그라든 뒤 「한 줄」만 적힌다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    b0, b1, b2 = beats
    line = "자동화하면…"

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=INK)
        for k in range(9):
            x, y = 60 + (k * 113) % 860, 60 + (k * 157) % 640
            if 300 < x < 680:
                continue
            r = 5 + 3 * math.sin(t * 4 + k)
            pen.oval((x - r, y - r, x + r, y + r), fill=PAPER)
        pen.oval((90, 70, 230, 210), fill=GOLD)
        pen.oval((130, 50, 260, 180), fill=INK)
        pen.round((320, 30, 660, 735), 50, fill=PANEL, outline=PAPER, width=8)
        light = ease((t - s0 - .5) / .3)
        pen.round((345, 90, 635, 680), 24, fill=mix(MUTE, PAPER, light))
        pen.round((440, 50, 540, 66), 8, fill=INK)
        if t >= b0:
            q = ease((t - b0) / .3)
            pen.round((345, 90, 635, 90 + 110 * q), 24, fill=GOLD)
            if q >= 1:
                pen.text((490, 145), "메모", 60, INK, "serif")
            if t >= b0 + 1.0:
                pen.rect((375, 250, 605, 258), fill=MUTE)
                pen.rect((375, 330, 605, 338), fill=MUTE)
        if b1 <= t < b1 + 1.0:
            s = 1 - ease((t - b1 - .5) / .5)
            cx, cy = 820, 300
            w, h = 140 * s, 110 * s
            if s > .05:
                pen.round((cx - w, cy - h, cx + w, cy + h), 24 * s, fill=GOLD, outline=PAPER, width=7)
                if s > .6:
                    pen.text((cx, cy - 30 * s), "거창한", int(48 * s), INK, "serif")
                    pen.text((cx, cy + 30 * s), "계획", int(48 * s), INK, "serif")
        if t >= b2:
            n = max(1, math.ceil(len(line) * min(1, (t - b2) / .9)))
            pen.text((375, 220), line[:n], 44, INK, anchor="lm")
            x = 375 + tlen(line[:n], 44) + 6
            if int(t * 2.4) % 2 == 0:
                pen.rect((x, 196, x + 10, 244), fill=GOLD)
            chip(pen, (700, 560, 940, 660), "한 줄", 64, GOLD, INK, "serif")
        elif t >= b0 + 1.0 and int(t * 2.4) % 2 == 0:
            pen.rect((380, 196, 390, 244), fill=GOLD)
    return paint


def p3_titles(stage, scene):
    """11컷: 메모 목록이 위로 죽 굴러가다(카메라 이동) 「자동화하면」 줄에서 멈춰 금색으로 칠해지고, 그 제목이 화면 가득 크게 펼쳐진다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    b1 = beats[1]
    titles = ("장보기 목록", "자재 주문", "현장 일정", "견적 수정본", "거래처 번호", "공구 대여", "타일 치수", "자동화하면 돈이 되지 않을까", "보험 갱신", "애들 학원")
    goal = 7
    end_off = 200 + goal * 130 - 430

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=PAPER, outline=INK, width=10)
        off = end_off * ease((t - s0 + .3) / (b1 - s0 + .3)) ** .8
        for i, name in enumerate(titles):
            y = 200 + i * 130 - off
            if not 120 < y < 720:
                continue
            if i == goal and t >= b1:
                pen.rect((40, y - 55, 40 + 900 * ease((t - b1) / .35), y + 55), fill=GOLD)
            pen.rect((60, y + 60, 920, y + 66), fill=PANEL)
            pen.text((90, y), name, 48, INK, anchor="lm")
        pen.round((20, 20, 960, 140), 30, fill=INK)
        pen.rect((20, 100, 960, 140), fill=INK)
        pen.text((490, 80), "메모 제목", 56, GOLD, "serif")
        z = ease((t - b1 - .6) / .45)
        if z <= 0:
            return
        w, h = 450 * (.5 + .5 * z), 230 * (.5 + .5 * z)
        cy = 430
        pen.round((490 - w, cy - h, 490 + w, cy + h), 36, fill=GOLD, outline=INK, width=10)
        if z >= .8:
            pen.text((490, cy - 70), "자동화하면", 104, INK, "serif")
            pen.text((490, cy + 80), "돈이 되지 않을까?", 72, INK, "serif")
            u = ease((t - b1 - 1.8) / .5)
            if u > 0:
                pen.rect((190, cy + 140, 190 + 220 * u, cy + 156), fill=INK)
    return paint


def p3_laugh(stage, scene):
    """12컷: 화면 가득 찬 웃는 얼굴이 들썩이고, 둘레에 「ㅋ」가 하나씩 터지며 위에 그 메모 제목이 걸린다."""
    s0 = stage.start
    spots = ((140, 260), (840, 250), (110, 470), (870, 480), (200, 650), (790, 660), (90, 360), (900, 370))

    def paint(d, t):
        pen = Pen(d)
        jig = math.sin(t * 22) * 10
        cx, cy = 490 + jig, 400 + abs(math.sin(t * 11)) * -14
        pen.oval((cx - 260, cy - 260, cx + 260, cy + 260), fill=GOLD, outline=INK, width=10)
        for ex in (-100, 100):
            pen.draw.arc(pen._box((cx + ex - 60, cy - 120, cx + ex + 60, cy - 20)), 200, 340, fill=INK, width=28)
        pen.draw.chord(pen._box((cx - 160, cy - 10, cx + 160, cy + 190)), 0, 180, fill=INK)
        pen.draw.chord(pen._box((cx - 90, cy + 90, cx + 90, cy + 186)), 0, 180, fill=PAPER)
        for n, (x, y) in enumerate(spots):
            when = s0 + .1 + n * .22
            if t < when:
                continue
            s = 1 + .5 * (1 - ease((t - when) / .2))
            pen.text((x, y + math.sin(t * 9 + n) * 8), "하", int(72 * s), INK, "serif")
        chip(pen, (200, 20, 780, 120), "「자동화하면 돈?」", 52, PAPER, INK, line=INK)
        if t >= s0 + 1.0:
            chip(pen, (340, 672, 640, 756), "좀 웃김", 56, INK, GOLD)
    return paint


def p3_order(stage, scene):
    """13컷: 「자동화?」→「방법」→「돈」 순서 칸에서 자동화 칸에 물음표가 쏟아지고, 「돈부터」에 돈 칸이 펄쩍 뛰어 맨 앞으로 끼어들고 동전이 쌓인다(순서 뒤바뀜)."""
    beats = stage.times(scene["items"])
    b0, b1, b2 = beats
    xs = (170, 490, 810)

    def card(pen, x, y, label, gold):
        pen.round((x - 135, y - 95, x + 135, y + 95), 26, fill=GOLD if gold else PAPER, outline=INK if gold else MUTE, width=9)
        pen.text((x, y), label, 56, INK, "serif")

    def paint(d, t):
        pen = Pen(d)
        pen.round((10, 10, 970, 440), 30, fill=PANEL)
        pen.line([(60, 390), (900, 390)], INK, 10)
        arrow_head(pen, 920, 390, 0, 34, INK)
        for n, x in enumerate(xs):
            chip(pen, (x - 45, 30, x + 45, 100), str(n + 1), 52, INK, GOLD, "serif")
        j = ease((t - b2) / .6)
        slots = {"auto": xs[0] + (xs[1] - xs[0]) * j, "how": xs[1] + (xs[2] - xs[1]) * j}
        wob = math.sin(t * 9) * 8 if t >= b1 else 0
        card(pen, slots["auto"] + wob, 260, "자동화?", False)
        card(pen, slots["how"], 260, "방법", False)
        if t >= b1:
            for n, dx in enumerate((-100, 0, 100)):
                if t >= b1 + n * .15:
                    pen.text((slots["auto"] + dx, 135 + math.sin(t * 7 + n) * 5), "?", 60, GOLD, "serif")
        mx = xs[2] + (xs[0] - xs[2]) * j
        my = 260 - math.sin(math.pi * j) * 150
        card(pen, mx, my, "돈", True)
        for k in range(min(5, max(0, int((t - b2 - .6) / .25)))):
            pen.oval((mx + 60, my + 40 - k * 22, mx + 120, my + 64 - k * 22), fill=GOLD, outline=INK, width=7)
        if t >= b2 + .4:
            chip(pen, (600, 30, 950, 110) if j < 1 else (650, 30, 950, 110), "돈부터", 52, GOLD, INK, line=INK)
    return paint


def p3_scale(stage, scene):
    """14컷: 「솔직한 마음」 뒤로 기운 칸이 줄고(지침), 「덜 하고」에 일 막대가 두 번 쑥 줄고, 「벌고」에 벌이 막대가 치솟으며 동전이 튄다(막대 그래프)."""
    beats = stage.times(scene["items"])
    b0, b1, b2, b3 = beats

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=PANEL)
        chip(pen, (40, 40, 470, 140), "솔직한 마음", 56, INK, GOLD)
        level = 1 - .85 * ease((t - b1) / .8)
        pen.round((600, 50, 900, 150), 16, fill=PAPER, outline=INK, width=9)
        pen.rect((900, 80, 924, 120), fill=INK)
        pen.rect((615, 65, 615 + 270 * level, 135), fill=GOLD if level > .4 else MUTE)
        if b1 <= t < b3:
            chip(pen, (650, 165, 850, 245), "지침", 52, INK, PAPER)
        h1 = 420 - 170 * ease((t - b2) / .4) - 90 * ease((t - b2 - 1.0) / .4)
        h2 = 120 + 250 * ease((t - b3) / .5)
        pen.rect((60, 700, 920, 716), fill=INK)
        pen.rect((140, 700 - h1, 400, 700), fill=INK)
        pen.text((270, 650), "일", 64, PAPER, "serif")
        pen.rect((560, 700 - h2, 820, 700), fill=GOLD, outline=INK, width=9)
        pen.text((690, 650), "벌이", 60, INK, "serif")
        if t >= b2:
            y = 700 - h1 - 70 + math.sin(t * 6) * 8
            pen.rect((255, y - 60, 285, y), fill=GOLD)
            arrow_head(pen, 270, y + 10, math.pi / 2, 40, GOLD)
            chip(pen, (40, 160 if h1 > 330 else 260, 300, 240 if h1 > 330 else 340), "덜 하고", 52, PAPER, INK, line=INK)
        if t >= b3:
            y = 700 - h2 - 70 + math.sin(t * 6) * 8
            arrow_head(pen, 690, y - 10, -math.pi / 2, 40, INK)
            pen.rect((675, y, 705, y + 50), fill=INK)
            for n in range(4):
                p = ((t - b3) * 1.4 + n * .25) % 1
                x, cy = 600 + n * 60, 700 - h2 - 20 - math.sin(p * math.pi) * 110
                pen.oval((x - 22, cy - 22, x + 22, cy + 22), fill=GOLD, outline=INK, width=7)
    return paint


def p3_many(stage, scene):
    """15컷: 「반복 일」 고리가 화면 가득 돌다가 「이런 한 줄」에 네 칸으로 쪼개져 사람마다 같은 한 줄이 적히고, 「한 번쯤」 칸마다 「나도」 딱지가 붙는다(화면 가득 격자)."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    b0, b1, b2 = beats
    cells = ((40, 40, 470, 370), (510, 40, 940, 370), (40, 410, 470, 740), (510, 410, 940, 740))

    def paint(d, t):
        pen = Pen(d)
        z = ease((t - b1) / .5)
        if z < 1:
            box = [a + (b - a) * z for a, b in zip((40, 40, 940, 740), cells[0])]
            pen.round(box, 30, fill=PAPER, outline=INK, width=10)
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            r = 230 * (1 - .55 * z)
            a = t * 3
            pen.draw.arc(pen._box((cx - r, cy - r, cx + r, cy + r)), math.degrees(a), math.degrees(a) + 290, fill=GOLD, width=int(36 * (1 - .5 * z)))
            e = a + math.radians(290)
            arrow_head(pen, cx + math.cos(e) * r, cy + math.sin(e) * r, e + math.pi / 2, 50 * (1 - .4 * z), GOLD)
            if z < .3:
                pen.text((cx, cy), "반복 일", 80, INK, "serif")
                pen.text((cx + 330, 110), f"×{1 + int((t - s0) / .5)}", 60, INK, "serif")
            return
        for n, (x0, y0, x1, y1) in enumerate(cells):
            q = ease((t - b1 - .1 - n * .15) / .3)
            if q <= 0:
                continue
            k = .85 + .15 * q
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            w, h = (x1 - x0) / 2 * k, (y1 - y0) / 2 * k
            pen.round((cx - w, cy - h, cx + w, cy + h), 26, fill=PAPER, outline=INK, width=9)
            pen.oval((x0 + 30, y0 + 40, x0 + 120, y0 + 130), fill=INK)
            pen.draw.chord(pen._box((x0 + 22, y0 + 26, x0 + 128, y0 + 110)), 180, 360, fill=GOLD, outline=INK, width=12)
            w2 = 330 * ease((t - b1 - .4 - n * .15) / .5)
            if w2 > 0:
                pen.rect((x0 + 50, y0 + 270, x0 + 50 + w2, y0 + 282), fill=GOLD)
                pen.text((cx, y0 + 215), "돈이 될까?", 52, INK, "serif")
            if t >= b2 + n * .3:
                s = 1 + .5 * (1 - ease((t - b2 - n * .3) / .2))
                bw = 75 * s
                chip(pen, (x1 - 120 - bw, y0 + 85 - 40 * s, x1 - 120 + bw, y0 + 85 + 40 * s), "나도", int(48 * s), GOLD, INK, line=INK)
    return paint


def p3_seed(stage, scene):
    """16컷: 메모 한 줄이 씨앗으로 굴러 떨어져 흙 위에 놓이고, 옆에 심을 구덩이가 파이지만 씨앗은 그대로. 「쓰기만」에 메모 종이만 오른쪽에 계속 쌓인다(넓은 땅)."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    b0, b1, b2, b3 = beats
    hole_at = (b1 + b2) / 2

    def paint(d, t):
        pen = Pen(d)
        g = 280
        pen.rect((10, g, 970, 460), fill=PANEL)
        pen.rect((10, g, 970, g + 14), fill=INK)
        for x in range(60, 960, 140):
            pen.line([(x, g + 60), (x - 30, g + 90)], MUTE, 8)
        pen.round((30, 30, 410, 170), 22, fill=PAPER, outline=INK, width=8)
        pen.text((220, 100), "자동화하면 돈?", 40, INK)
        if t >= b1:
            p = min(1, (t - b1) / .5)
            sx = 220 + (300 - 220) * p
            sy = 170 + (g - 45 - 170) * p * p
            if p >= 1:
                sy -= abs(math.sin((t - b1) * 3)) * 12
            pen.oval((sx - 34, sy - 45, sx + 34, sy + 45), fill=GOLD, outline=INK, width=8)
            if p >= 1:
                chip(pen, (230, g + 40, 370, g + 110), "씨앗", 48, INK, GOLD)
        hole = ease((t - hole_at) / .5)
        if hole > 0:
            pen.poly([(520, g + 14), (680, g + 14), (650, g + 14 + 90 * hole), (550, g + 14 + 90 * hole)], INK)
            pen.poly([(690, g), (730, g - 30 * hole), (770, g)], MUTE)
            pen.text((600, g + 145), "심을 자리", 44, INK)
        if t >= b2:
            q = ease((t - b2) / .4)
            pen.line([(350, g - 60), (350 + 160 * q, g - 60)], INK, 10)
            if q >= 1:
                arrow_head(pen, 520, g - 60, 0, 30, INK)
            chip(pen, (430, 40, 700, 130), "안 심음", 56, GOLD, INK, line=INK)
        pages = 1 + (max(0, int((t - b3) / .3) + 1) if t >= b3 else 0)
        for n in range(min(pages, 4)):
            y = g - (n + 1) * 30
            pen.rect((740 + (n % 2) * 14, y, 940 + (n % 2) * 14, y + 26), fill=GOLD if n == min(pages, 4) - 1 else PAPER, outline=INK, width=7)
        if t >= b3:
            top = g - min(pages, 4) * 30
            wig = math.sin(t * 14) * 18
            pen.line([(820 + wig, top - 10), (860 + wig, top - 60)], GOLD, 18)
            pen.text((850, g + 75), f"메모 {pages}장", 48, INK)
            chip(pen, (720, 10, 950, 95), "쓰기만", 56, INK, GOLD)
    return paint


ARTS = {"p3_daynight": p3_daynight, "p3_crew": p3_crew, "p3_sunset": p3_sunset, "p3_docs": p3_docs, "p3_same": p3_same, "p3_again": p3_again,
        "p3_keys": p3_keys, "p3_freeze": p3_freeze, "p3_why": p3_why, "p3_phone": p3_phone, "p3_titles": p3_titles, "p3_laugh": p3_laugh,
        "p3_order": p3_order, "p3_scale": p3_scale, "p3_many": p3_many, "p3_seed": p3_seed}
