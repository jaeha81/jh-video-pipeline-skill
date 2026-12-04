from skills.motion.notebook import GOLD, INK, MUTE, PANEL, PAPER, Pen, chip, ease
"""4문단 「불어난 메모」 그림 장면. 좌표는 Pen 1배(폭 980, 높이 762) 기준."""
import math


def dash(pen, a, b, fill, width, seg=30, off=0.0):
    """a→b 점선. off 를 바꾸면 점선이 흐른다."""
    (x0, y0), (x1, y1) = a, b
    length = math.hypot(x1 - x0, y1 - y0) or 1
    pos = -(off % (seg * 2))
    while pos < length:
        s, e = max(0, pos), min(length, pos + seg)
        if e > s:
            pen.line([(x0 + (x1 - x0) * s / length, y0 + (y1 - y0) * s / length), (x0 + (x1 - x0) * e / length, y0 + (y1 - y0) * e / length)], fill, width)
        pos += seg * 2


def dash_box(pen, box, fill, width, off=0.0):
    x0, y0, x1, y1 = box
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        dash(pen, a, b, fill, width, off=off)


def gear(pen, cx, cy, r, ang, fill):
    for k in range(8):
        a = ang + k * math.pi / 4
        pts = []
        for da, rr in ((-.18, r * .8), (-.12, r * 1.18), (.12, r * 1.18), (.18, r * .8)):
            pts.append((cx + math.cos(a + da) * rr, cy + math.sin(a + da) * rr))
        pen.poly(pts, fill)
    pen.oval((cx - r * .86, cy - r * .86, cx + r * .86, cy + r * .86), fill=fill, outline=INK, width=8)
    pen.oval((cx - r * .3, cy - r * .3, cx + r * .3, cy + r * .3), fill=PAPER, outline=INK, width=7)


def p4_grow(stage, scene):
    """4문단 1컷: 큰 메모 한 줄이 「불어났」에 맨 아래 장으로 내려앉고 위로 종이가 수북이 쌓이며 장 수가 오른다. 「여름」 해가 뜨고 「수익 모델」 문서가 옆에서 밀려들며 막대가 자란다."""
    b0, b1, b2, b3 = stage.times(scene["items"])

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 700, 980, 716), fill=INK)
        p = ease((t - b1) / .45)
        big, small = (60, 250, 920, 520), (60, 640, 520, 700)
        box = [a + (b - a) * p for a, b in zip(big, small)]
        pen.round(box, 22, fill=PAPER, outline=INK, width=9)
        size = 84 + (40 - 84) * p
        pen.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 - 18 * (1 - p)), "메모 한 줄", size, INK, "serif")
        if p < 1:
            w = 600 * ease((t - b0 - .2) / .8)
            pen.rect((190, 470, 190 + w, 482), fill=GOLD)
        laid = 0
        for k in range(14):
            when = b1 + .45 + k * .09
            if t < when:
                continue
            laid += 1
            y = 640 - (k + 1) * 28 - (1 - ease((t - when) / .22)) * 160
            x = 60 + (14 if k % 2 else 0)
            pen.rect((x, y, x + 446, y + 26), fill=GOLD if k == 13 else PANEL, outline=INK, width=7)
        if t >= b1:
            q = ease((t - b1) / .3)
            pen.round((600, 80, 940, 260), 30, fill=INK)
            pen.text((770, 172), f"{laid + 1}장", 110 * (.7 + .3 * q), GOLD, "serif")
        if t >= b2:
            q = ease((t - b2) / .5)
            sy = 300 - 170 * q
            for a in range(10):
                ang = a * math.pi / 5 + t * .9
                pen.line([(190 + math.cos(ang) * 80, sy + math.sin(ang) * 80), (190 + math.cos(ang) * 112, sy + math.sin(ang) * 112)], GOLD, 10)
            pen.oval((130, sy - 60, 250, sy + 60), fill=GOLD, outline=INK, width=8)
            chip(pen, (300, 96, 480, 170), "여름", 48, INK, GOLD)
        if t >= b3:
            q = ease((t - b3) / .45)
            x = 560 + (1 - q) * 460
            pen.round((x, 300, x + 390, 690), 24, fill=PAPER, outline=INK, width=9)
            chip(pen, (x + 24, 318, x + 366, 400), "수익 모델", 48, INK, GOLD)
            for n in range(3):
                h = 220 * (n + 1) / 3 * ease((t - b3 - .4 - n * .3) / .5)
                if h > 0:
                    pen.rect((x + 50 + n * 110, 660 - h, x + 130 + n * 110, 660), fill=GOLD if n == 2 else MUTE, outline=INK, width=7)
            if t >= b3 + 1.4:
                bob = math.sin((t - b3) * 6) * 12
                pen.oval((x + 290, 430 + bob, x + 370, 510 + bob), fill=GOLD, outline=INK, width=7)
                pen.text((x + 330, 470 + bob), "₩", 44, INK)
    return paint


def p4_order(stage, scene):
    """4문단 2컷: 화면이 둘로 갈린다. 왼쪽엔 점선뿐인 「플랫폼」(아직 없음), 오른쪽 검은 칸엔 「돈을」에 동전이 쏟아져 쌓이고 「정리」에 계산표가 줄줄이 채워진다."""
    b0, b1, b2, b3 = stage.times(scene["items"])

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 0, 480, 762), fill=PANEL)
        pen.rect((500, 0, 980, 762), fill=INK)
        off = (t - b0) * 60
        dash_box(pen, (90, 200, 390, 640), INK, 8, off)
        for r in range(3):
            for c in range(2):
                dash_box(pen, (140 + c * 120, 260 + r * 120, 220 + c * 120, 330 + r * 120), MUTE, 7, off)
        pen.text((240, 120 + math.sin(t * 3) * 10), "?", 110, INK, "serif")
        if t >= b1:
            q = ease((t - b1) / .3)
            chip(pen, (60, 660 + (1 - q) * 80, 420, 740 + (1 - q) * 80), "플랫폼 없음", 48, INK, PAPER)
        if t >= b2:
            for n in range(9):
                when = b2 + n * .12
                if t < when:
                    continue
                q = min(1, (t - when) / .4)
                tx, ty = 560 + (n % 3) * 120, 650 - (n // 3) * 70
                y = 160 + (ty - 160) * q * q
                pen.oval((tx, y - 34, tx + 110, y + 34), fill=GOLD, outline=PAPER, width=7)
                pen.text((tx + 55, y), "₩", 44, INK)
        chip(pen, (560, 40, 920, 130), "돈 버는 법", 52, GOLD, INK)
        if t >= b3:
            pen.round((560, 170, 920, 420), 20, fill=PAPER)
            for n in range(3):
                w = 260 * ease((t - b3 - n * .3) / .35)
                if w > 0:
                    pen.rect((600, 220 + n * 70, 600 + w, 240 + n * 70), fill=INK)
    return paint


def p4_rent(stage, scene):
    """4문단 3컷(넓은 띠): 「① 집 짓기 → ② 월세」 카드가 「순서가」에 자리를 바꾼다. 「집도」엔 집 카드가 점선 빈터가 되고, 「월세」엔 앞줄 월세 카드 위로 동전이 떨어지며 「계산 끝」."""
    b0, b1, b2 = stage.times(scene["items"])
    swap = b0 + .5

    def card(pen, cx, cy, num, label, ghost, off):
        box = (cx - 180, cy - 120, cx + 180, cy + 120)
        if ghost:
            dash_box(pen, box, INK, 8, off)
            pen.line([(cx - 90, cy + 50), (cx - 90, cy - 10), (cx, cy - 70), (cx + 90, cy - 10), (cx + 90, cy + 50)], MUTE, 8)
            pen.text((cx, cy + 90), "안 지음", 44, INK)
        else:
            pen.round(box, 24, fill=PANEL, outline=INK, width=9)
            pen.text((cx - 30 if label == "월세" else cx, cy + 10), label, 60, INK, "serif")
        pen.oval((cx - 150, cy - 150, cx - 70, cy - 70), fill=GOLD, outline=INK, width=7)
        pen.text((cx - 110, cy - 110), num, 44, INK, "serif")

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 340, 980, 354), fill=INK)
        q = ease((t - swap) / .6)
        lift = math.sin(q * math.pi) * 60
        hx, rx = 220 + 540 * q, 760 - 540 * q
        ghost = t >= b1
        card(pen, hx, 200 + lift, "1" if q < .5 else "2", "집 짓기", ghost, (t - b1) * 50)
        card(pen, rx, 200 - lift, "2" if q < .5 else "1", "월세", False, 0)
        pen.line([(440, 200), (520, 200)], INK, 12)
        pen.poly([(540, 200), (512, 178), (512, 222)], INK)
        s = 1 + .25 * abs(math.sin(t * 3))
        if t < b2 + .9:
            pen.text((490, 70), "?", 90 * s, GOLD, "serif")
        if t >= b2:
            for n in range(5):
                when = b2 + n * .14
                if t < when:
                    continue
                k = min(1, (t - when) / .35)
                y = 20 + (290 - n * 26 - 20) * k * k
                pen.oval((rx + 70 + (n % 2) * 10, y - 16, rx + 166 + (n % 2) * 10, y + 16), fill=GOLD, outline=INK, width=7)
            if t >= b2 + .9:
                chip(pen, (300, 0, 560, 70), "계산 끝", 48, INK, GOLD)
    return paint


def p4_autumn(stage, scene):
    """4문단 4컷: 화면 가득한 나무 잎이 회색에서 금빛으로 하나씩 물들고, 「가을」에 잎이 흩날려 바닥에 쌓인다. 「메모를」에 새 메모 한 장이 위에서 떨어져 꽂힌다."""
    b0, b1, b2 = stage.times(scene["items"])
    leaves = [(140 + (n * 157) % 700, 70 + (n * 89) % 360, (n * 0.37) % 1) for n in range(34)]

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 718, 980, 734), fill=INK)
        pen.rect((440, 360, 540, 720), fill=INK)
        pen.line([(490, 470), (330, 360)], INK, 22)
        pen.line([(490, 430), (660, 320)], INK, 22)
        piled = 0
        for n, (lx, ly, r) in enumerate(leaves):
            turn = b0 + .3 + r * max(.6, b1 - b0)
            color = GOLD if t >= turn else MUTE
            go = b1 + .2 + r * 2.4
            if t < go:
                pen.oval((lx - 52, ly - 40, lx + 52, ly + 40), fill=color, outline=INK, width=7)
                continue
            k = min(1, (t - go) / 1.1)
            gx, gy = 40 + (n * 61) % 900, 690 - (n % 3) * 14
            x = lx + (gx - lx) * k + math.sin((t - go) * 5 + n) * 40 * (1 - k)
            y = ly + (gy - ly) * k * k
            pen.oval((x - 40, y - 26, x + 40, y + 26), fill=color, outline=INK, width=7)
            piled += k >= 1
        if t >= b1:
            q = ease((t - b1) / .3)
            chip(pen, (30, 30 - (1 - q) * 120, 330, 120 - (1 - q) * 120), "가을 초입", 52, INK, GOLD)
        if t >= b2:
            q = min(1, (t - b2) / .4)
            y = -360 + (380 + 360) * q * q
            tilt = 1 - ease((t - b2 - .4) / .3) if q >= 1 else 1
            pen.round((250, y + tilt * 10, 730, y + 300), 20, fill=PAPER, outline=INK, width=9)
            pen.oval((470, y - 20, 510, y + 20), fill=GOLD, outline=INK, width=7)
            pen.text((490, y + 90), "또 메모", 72, INK, "serif")
            for j in range(2):
                w = 340 * ease((t - b2 - .5 - j * .3) / .4)
                if w > 0:
                    pen.rect((320, y + 170 + j * 60, 320 + w, y + 184 + j * 60), fill=MUTE)
    return paint


def p4_phone(stage, scene):
    """4문단 5컷: 그림판 높이를 꽉 채운 폰. 「한 화면」에 스위치 두 개가 들어오고, 「켜고」에 「저 일」 기계가 돌기 시작, 손가락이 「돌아가고」에 「이 일」을 켜고 「멈추고」에 「저 일」을 끈다."""
    b0, b1, b2, b3, b4 = stage.times(scene["items"])
    wave = b0 + 1.4

    def toggle(pen, x, y, on):
        pen.round((x, y - 44, x + 150, y + 44), 44, fill=GOLD if on else PANEL, outline=INK, width=8)
        cx = x + 106 if on else x + 44
        pen.oval((cx - 36, y - 36, cx + 36, y + 36), fill=PAPER, outline=INK, width=7)

    def paint(d, t):
        pen = Pen(d)
        pen.round((30, 10, 450, 752), 56, fill=INK)
        pen.round((60, 90, 420, 690), 20, fill=PAPER)
        pen.round((180, 36, 300, 60), 12, fill=MUTE)
        chip(pen, (80, 110, 400, 190), "컨트롤러", 48, INK, GOLD)
        on1 = t >= b3
        on2 = b2 <= t < b4
        rows = ((330, "이 일", on1), (510, "저 일", on2))
        if t >= b1:
            for n, (y, label, on) in enumerate(rows):
                k = ease((t - b1 - n * .2) / .35)
                x = (1 - k) * 380
                pen.text((150 + x, y), label, 52, INK)
                toggle(pen, 240 + x, y, on)
        for n, (y, label, on) in enumerate(rows):
            gy = 170 + n * 350
            if t >= wave:
                ph = (t - wave) * 1.6 % 1
                for j in range(3):
                    r = 40 + ((ph + j / 3) % 1) * 90
                    pen.line([(470 + r * .4, gy - r * .6), (470 + r * .6, gy), (470 + r * .4, gy + r * .6)], GOLD if on else MUTE, 8)
            spin = (t - (b3 if n == 0 else b2)) * 3 if on else 0
            gear(pen, 760, gy, 100, spin, GOLD if on else PANEL)
            state = " 돌아감" if on else (" 멈춤" if t >= b4 and n == 1 else "")
            chip(pen, (610, gy + 130, 910, gy + 200), label + state, 40, INK if on else PANEL, GOLD if on else INK)
        if t >= b2 - .4:
            targets = [(b2 - .4, 390, 510), (b3 - .4, 390, 330), (b4 - .4, 390, 510)]
            fx, fy = 900, 720
            for when, tx, ty in targets:
                k = ease((t - when) / .4)
                fx, fy = fx + (tx - fx) * k, fy + (ty - fy) * k
            press = 16 if any(0 <= t - w - .4 < .2 for w, _, _ in targets) else 0
            pen.round((fx - 34, fy + 20 + press, fx + 34, fy + 200 + press), 34, fill=PANEL, outline=INK, width=8)
            pen.oval((fx - 30, fy - 10 + press, fx + 30, fy + 50 + press), fill=PANEL, outline=INK, width=8)
    return paint


def p4_list(stage, scene):
    """4문단 6컷: 「짜릿」 번개가 터진 뒤 긴 종이가 올라와 할 일이 한 줄씩 붙는다. 줄이 늘수록 종이가 위로 밀려 올라가고(카메라가 따라 내려감) 개수가 오르다, 「뿌듯」에 금메달이 붙는다."""
    b0, b1, b2, b3, b4 = stage.times(scene["items"])
    names = ("견적서 자동", "공정표 자동", "이것도 자동", "저것도 자동", "문자 자동", "집계 자동", "발주 자동", "사진 정리 자동", "보고서 자동")
    when = [b1, b1 + .5, b2, b3] + [b3 + .5 + n * .42 for n in range(5)]
    paper_at = b0 + 1.6

    def paint(d, t):
        pen = Pen(d)
        up = ease((t - paper_at) / .5)
        if up < 1:
            s = 1 + .08 * math.sin(t * 14)
            cx, cy = 490, 380 - up * 700
            pen.poly([(cx + 40 * s, cy - 300 * s), (cx - 150 * s, cy + 30 * s), (cx - 10 * s, cy + 30 * s), (cx - 60 * s, cy + 300 * s), (cx + 150 * s, cy - 40 * s), (cx + 10 * s, cy - 40 * s)], GOLD)
            for a in range(8):
                ang = a * math.pi / 4 + t * 2
                pen.line([(cx + math.cos(ang) * 330, cy + math.sin(ang) * 330), (cx + math.cos(ang) * 400, cy + math.sin(ang) * 400)], INK, 12)
            chip(pen, (40, 640 - up * 700, 300, 740 - up * 700), "짜릿!", 64, INK, GOLD, "serif")
        shown = sum(1 for w in when if t >= w)
        rows = [120 + n * 110 for n in range(len(names))]
        need = max(0, (rows[shown - 1] + 90) - 740) if shown else 0
        scroll = need * ease((t - (when[shown - 1] if shown else 0)) / .35) + (max(0, (rows[shown - 2] + 90) - 740) if shown > 1 else 0) * (1 - ease((t - (when[shown - 1] if shown else 0)) / .35))
        top = 900 - up * 880 - scroll
        pen.rect((120, top, 720, top + 1300), fill=PAPER, outline=INK, width=9)
        for n in range(shown):
            k = ease((t - when[n]) / .3)
            y = rows[n] + top - 20
            if y - 40 < 0:
                continue
            pen.round((160, y - 34, 228, y + 34), 12, fill=PAPER, outline=INK, width=8)
            if k >= 1:
                pen.line([(172, y), (192, y + 22), (220, y - 24)], GOLD, 10)
            pen.text((260 - (1 - k) * 60, y), names[n], 52, INK, anchor="lm")
        if shown:
            pen.round((790, 30, 960, 170), 26, fill=INK)
            pen.text((875, 100), f"{shown}개", 64, GOLD, "serif")
            if shown >= 5:
                h = 150 * min(1, (shown - 4) / 5)
                pen.line([(875, 200), (875, 200 + h)], INK, 12)
                pen.poly([(875, 230 + h), (850, 196 + h), (900, 196 + h)], INK)
        if t >= b4:
            k = ease((t - b4) / .35)
            r = 110 * (.6 + .4 * k)
            wob = math.sin((t - b4) * 7) * 8
            pen.poly([(800, 420), (850, 420), (905, 520), (855, 520)], INK)
            pen.oval((860 - r + wob, 620 - r, 860 + r + wob, 620 + r), fill=GOLD, outline=INK, width=9)
            pen.text((860 + wob, 620), "뿌듯", 52 * (.6 + .4 * k), INK, "serif")
    return paint


def p4_thick(stage, scene):
    """4문단 7컷: 왼쪽 계획서가 두툼하게 불어나고(쪽수↑) 「공사가」에 오른쪽 건물 위로 점선 층이 쑥쑥 솟는다(=). 「현장 19년」에 점선 층이 무너져 내리고 「아니라는」에 = 에 빗금이 그어져 ≠, 건물은 1층 그대로."""
    b0, b1, b2, b3 = stage.times(scene["items"])

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 700, 980, 716), fill=INK)
        pages = 1 + int(29 * ease((t - b0) / max(.8, b1 - b0)))
        for k in range(pages):
            x = 50 + (6 if k % 2 else 0)
            pen.rect((x, 690 - (k + 1) * 18, x + 360, 690 - k * 18), fill=PANEL if k < pages - 1 else PAPER, outline=INK, width=7)
        top = 690 - pages * 18
        chip(pen, (60, top - 180, 400, top - 30), "계획서", 60, INK, GOLD, "serif")
        pen.text((230, top - 230), f"{pages * 30}쪽", 56, INK, "serif")
        pen.rect((560, 560, 900, 700), fill=PANEL, outline=INK, width=9)
        for c in range(3):
            pen.rect((600 + c * 100, 600, 660 + c * 100, 650), fill=PAPER, outline=INK, width=7)
        if t >= b1:
            fall = 0 if t < b2 else 1600 * (t - b2) ** 2
            for f in range(4):
                k = ease((t - b1 - f * .25) / .3)
                if k <= 0:
                    continue
                y0 = 560 - (f + 1) * 100 + fall * (1 + .3 * f) * (1 if f % 2 else 1.15)
                if y0 > 720:
                    continue
                y = y0 + (1 - k) * 60
                dash_box(pen, (560 + (f % 2) * 10, y, 900 + (f % 2) * 10, y + 92), MUTE if t >= b2 else INK, 8, t * 40)
            if t < b2:
                chip(pen, (590, 30, 870, 110), "빨리 끝?", 48, GOLD, INK)
            sx = 480
            pen.rect((sx - 50, 330, sx + 50, 346), fill=INK)
            pen.rect((sx - 50, 380, sx + 50, 396), fill=INK)
        if t >= b2:
            q = ease((t - b2) / .3)
            chip(pen, (560, 30 - (1 - q) * 140, 930, 120 - (1 - q) * 140), "현장 19년", 52, INK, GOLD)
        if t >= b3:
            q = ease((t - b3) / .3)
            pen.line([(450, 420), (450 + 60 * q, 420 - 120 * q)], GOLD, 16)
            if t >= b3 + 1.0:
                chip(pen, (560, 450, 900, 530), "공사 그대로", 48, GOLD, INK)
    return paint


def p4_chain(stage, scene):
    """4문단 8컷: 연필이 큰 메모에 줄을 긋다가 끝나면 메모가 왼쪽 더미로 날아가고, 오른쪽에서 전구와 함께 새 메모가 튀어나온다. 이게 박자마다 이어지며 더미와 장 수가 늘어난다."""
    b0, b1, b2, b3, b4 = stage.times(scene["items"])
    done = [b2, b3, b4]

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 700, 980, 716), fill=INK)
        n = sum(1 for w in done if t >= w)
        for k in range(n):
            when = done[k]
            q = ease((t - when) / .5)
            sx, sy = 380 + (40 + k * 16 - 380) * q, 140 + (520 - k * 70 - 140) * q
            w, h = 520 + (260 - 520) * q, 480 + (170 - 480) * q
            pen.rect((sx, sy, sx + w, sy + h), fill=PANEL, outline=INK, width=8)
            for j in range(3):
                pen.rect((sx + w * .12, sy + h * (.25 + j * .22), sx + w * .85, sy + h * (.25 + j * .22) + 12), fill=MUTE)
        start = done[n - 1] if n else b0
        pop = ease((t - start) / .35) if n else 1
        x = 380 + (1 - pop) * 500
        pen.rect((x, 140, x + 520, 620), fill=PAPER, outline=INK, width=9)
        span = (done[n] if n < len(done) else stage.seconds) - start
        tip = (x + 80, 230)
        for j in range(4):
            k = ease((t - start - .3 - j * span * .2) / (span * .2))
            if k > 0:
                pen.rect((x + 60, 220 + j * 100, x + 60 + 400 * k, 236 + j * 100), fill=INK)
                tip = (x + 60 + 400 * k, 228 + j * 100)
        wig = math.sin(t * 14) * 6
        px, py = tip
        pen.line([(px + 10, py - 20 + wig), (px + 110, py - 150 + wig)], GOLD, 22)
        pen.poly([(px, py + wig), (px + 4, py - 30 + wig), (px + 26, py - 14 + wig)], INK)
        if n:
            g = ease((t - start) / .3)
            r = 50 * g
            bx, by = 860, 90
            for a in range(6):
                ang = a * math.pi / 3 + t
                pen.line([(bx + math.cos(ang) * (r + 14), by + math.sin(ang) * (r + 14)), (bx + math.cos(ang) * (r + 40), by + math.sin(ang) * (r + 40))], GOLD, 8)
            pen.oval((bx - r, by - r, bx + r, by + r), fill=GOLD, outline=INK, width=7)
        pen.round((20, 20, 300, 110), 24, fill=INK)
        pen.text((160, 65), f"메모 {n + 1}", 52, GOLD, "serif")
        if t >= b1:
            q = ease((t - b1) / .3)
            chip(pen, (380, 640 + (1 - q) * 100, 900, 700 + (1 - q) * 100), "손이 안 멈춤", 44, INK, GOLD)
    return paint


def p4_free(stage, scene):
    """4문단 9컷(넓은 띠): 큰 전구 옆 가격표가 흔들리다 「공짜」에 「0원」이 쾅. 「돈도」에 동전 칸이 0에서 안 오르고, 「오류도」에 오류 칸도 0, 두 칸에 금빛 체크."""
    b0, b1, b2, b3 = stage.times(scene["items"])

    def paint(d, t):
        pen = Pen(d)
        glow = 1 + .1 * math.sin(t * 5)
        for a in range(8):
            ang = a * math.pi / 4 + t * .6
            pen.line([(150 + math.cos(ang) * 120 * glow, 150 + math.sin(ang) * 120 * glow), (150 + math.cos(ang) * 150 * glow, 150 + math.sin(ang) * 150 * glow)], GOLD, 10)
        pen.oval((60, 60, 240, 240), fill=GOLD, outline=INK, width=9)
        pen.rect((110, 240, 190, 320), fill=INK)
        swing = math.sin(t * 3) * (14 if t < b1 else 4)
        pen.line([(470, 0), (470 + swing, 50)], INK, 8)
        pen.poly([(330 + swing, 110), (380 + swing, 50), (560 + swing, 50), (610 + swing, 110), (610 + swing, 330), (330 + swing, 330)], INK)
        pen.oval((455 + swing, 70, 485 + swing, 100), fill=PAPER)
        if t < b1:
            pen.text((470 + swing, 225), "?원", 100, PAPER, "serif")
        else:
            s = 1 + .6 * (1 - ease((t - b1) / .25))
            pen.text((470 + swing, 225), "무료", 120 * s, GOLD, "serif")
        for n, (b, label) in enumerate(((b2, "돈"), (b3, "오류"))):
            y, x = 20 + n * 175, 660
            pen.round((x, y, x + 310, y + 150), 24, fill=PANEL if t >= b else PAPER, outline=INK, width=8)
            pen.text((x + 80, y + 75), label, 48, INK)
            if t < b:
                pen.text((x + 190, y + 75), "?", 80, MUTE, "serif")
                continue
            roll = 9 - min(9, int((t - b) / .06))
            pen.text((x + 180, y + 75), str(roll), 90, INK, "serif")
            if roll == 0 and t >= b + .9:
                pen.line([(x + 225, y + 75), (x + 250, y + 105), (x + 290, y + 45)], GOLD, 12)
    return paint


ARTS = {"p4_grow": p4_grow, "p4_order": p4_order, "p4_rent": p4_rent, "p4_autumn": p4_autumn, "p4_phone": p4_phone,
        "p4_list": p4_list, "p4_thick": p4_thick, "p4_chain": p4_chain, "p4_free": p4_free}
