from skills.motion.notebook import GOLD, INK, MUTE, PANEL, PAPER, Pen, chip, ease, star, tlen
import math


def _at(stage, phrase, fallback):
    """그 말이 들리는 시각(못 찾으면 대신 쓸 시각)."""
    when = stage.at(phrase)
    return fallback if when is None else when


def _dashed_oval(pen, box, color, width, parts=18):
    for k in range(parts):
        a = k * 360 / parts
        pen.draw.arc(pen._box(box), a, a + 360 / parts * .55, fill=color, width=int(width * pen.k))


def _person(pen, x, base, h, fill=INK, line=PAPER):
    pen.round((x - 70, base - h, x + 70, base), 36, fill=fill, outline=line, width=7)
    pen.oval((x - 50, base - h - 112, x + 50, base - h - 12), fill=fill, outline=line, width=7)


def p2_name(stage, scene):
    """2문단 1컷: 검은 편집창 한가운데 「VS Code」 이름표가 작게 나타나 화면 가득 확대되고, 둘레에 ? 가 튀고 「처음 듣는 이름」이 붙는다."""
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=INK)
        for n, x in enumerate((70, 130, 190)):
            pen.oval((x - 20, 50, x + 20, 90), fill=GOLD if n == 0 else MUTE)
        z = .35 + .65 * ease((t - s0) / .6)
        w, h = 820 * z, 280 * z
        pen.round((490 - w / 2, 350 - h / 2, 490 + w / 2, 350 + h / 2), 34 * z, fill=GOLD)
        pen.text((490, 350), "VS Code", 150 * z, INK, "serif")
        for n, (x, y) in enumerate(((120, 190), (860, 170), (880, 560))):
            p = ease((t - s0 - .45 - n * .2) / .25)
            if p > 0:
                pen.text((x, y + math.sin(t * 5 + n) * 10), "?", int(110 * (.5 + .5 * p)), PAPER, "serif")
        q = ease((t - s0 - .9) / .3)
        if q > 0:
            y = 650 + (1 - q) * 90
            chip(pen, (230, y - 55, 750, y + 55), "처음 듣는 이름", 60, PAPER, INK)
    return paint


def p2_far(stage, scene):
    """2문단 2컷: 거대한 「코드」 상자가 바로 앞에 서서 사람이 덜덜 떤다. 「코드라니」에 상자가 길 저 끝으로 멀어지고 「평생 먼 얘기」 화살표, 끝에 「남의 일」 도장."""
    s0 = stage.start
    b1 = _at(stage, "코드라니", s0 + 2.4)
    b2 = max(b1 + .9, _at(stage, "평생", b1 + 1.8))

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 640, 960, 660), fill=INK)
        go = ease((t - b1) / .8)
        if go > 0:
            for n in range(6):
                x = 260 + ((n * 130 - (t - b1) * 260) % 700)
                pen.rect((x, 690, x + 70, 704), fill=MUTE)
        s = 1 - .45 * go
        cx, w, h = 560 + 260 * go, 560 * s, 380 * s
        pen.round((cx - w / 2, 640 - h, cx + w / 2, 640), 30 * s, fill=INK)
        pen.text((cx, 640 - h / 2), "코드", 190 * s, GOLD, "serif")
        shake = 7 * math.sin(t * 45) if t < b1 else 0
        _person(pen, 150 + shake, 640, 220)
        if s0 + .9 <= t < b1 + .4:
            for n in range(3):
                p = ease((t - s0 - .9 - n * .25) / .25)
                if p > 0:
                    x = 240 + n * 34 + 6 * math.sin(t * 30 + n)
                    pen.line([(x, 300 + n * 20), (x + 26 * p, 260 + n * 20)], INK, 8)
        if t < b1:
            q = ease((t - s0 - .5) / .3)
            if q > 0:
                chip(pen, (40, 40 + (1 - q) * -80, 400, 150 + (1 - q) * -80), "무서워…", 64, PANEL, INK, "serif", INK)
        if t >= b2:
            p = ease((t - b2) / .5)
            x0, x1 = 250, 250 + (cx - w / 2 - 290) * p
            pen.line([(x0, 300), (x1, 300)], INK, 10)
            pen.poly([(x1 + 34, 300), (x1, 278), (x1, 322)], INK)
            pen.poly([(x0 - 34, 300), (x0, 278), (x0, 322)], INK)
            chip(pen, (240, 140, 660, 250), "평생 먼 얘기", 64, GOLD, INK, "serif")
        q = ease((t - b2 - 1.6) / .25)
        if q > 0:
            r = 1 + .6 * (1 - q)
            sx, sy = cx, 640 - h - 70
            pen.round((sx - 150 * r, sy - 55 * r, sx + 150 * r, sy + 55 * r), 20, outline=INK, width=10)
            pen.text((sx, sy), "남의 일", int(64 * r), INK, "serif")
    return paint


def p2_paste(stage, scene):
    """2문단 3컷: GPT 말풍선 「여기 붙여 넣으세요」가 아래부터 쌓이고 「자꾸」에 점점 빨라지며 횟수가 오른다. 「안 깔」에 설치 창이 올라와 막대가 차고 「설치 완료」."""
    s0 = stage.start
    b1 = _at(stage, "자꾸", s0 + 1.5)
    b2 = _at(stage, "붙여", b1 + 1.2)
    b3 = max(b2 + 1, _at(stage, "안깔", b2 + 1.8))
    drops = [s0 + .1, s0 + .9] + [b1 + k * .42 for k in range(30) if b1 + k * .42 < b3 - .1]

    def paint(d, t):
        pen = Pen(d)
        pen.round((300, 20, 960, 742), 30, fill=PANEL)
        pen.round((20, 20, 280, 170), 30, fill=INK)
        pen.text((150, 95), "GPT", 72, GOLD, "serif")
        n = sum(1 for r in drops if t >= r)
        first = max(0, n - 6)
        for j, k in enumerate(range(first, n)):
            p = ease((t - drops[k]) / .25)
            y = 640 - (n - 1 - k) * 110 - (1 - p) * 120
            gold = drops[k] >= b2
            pen.round((330, y - 48, 940, y + 48), 40, fill=GOLD if gold else PAPER, outline=INK, width=7)
            pen.text((635, y), "여기 붙여 넣으세요!" if gold else "여기 붙여 넣으세요", 46, INK)
        if t >= b1:
            pen.round((20, 200, 280, 420), 30, fill=PAPER, outline=INK, width=8)
            pen.text((150, 255), "자꾸", 52, INK)
            pen.text((150, 350), f"×{n}", 96, INK, "serif")
        if t < b3:
            return
        off = (1 - ease((t - b3) / .4)) * 700
        pen.round((60, 170 + off, 920, 620 + off), 30, fill=INK)
        pen.text((490, 260 + off), "VS Code 설치", 70, PAPER, "serif")
        fill = ease((t - b3 - .4) / 1.0)
        pen.round((120, 360 + off, 860, 450 + off), 20, fill=PANEL)
        if fill > 0:
            pen.round((120, 360 + off, 120 + 740 * fill, 450 + off), 20, fill=GOLD)
        if fill < 1:
            pen.text((490, 540 + off), f"{int(fill * 100)}%", 64, PAPER)
        else:
            chip(pen, (300, 490, 680, 590), "설치 완료", 60, GOLD, INK)
    return paint


def p2_teachers(stage, scene):
    """2문단 4컷: 설치된 VS Code 창에서 카메라가 오른쪽으로 쭉 밀려가 유튜브 영상 네 칸이 하나씩 켜지고, 영상마다 선생님이 나와 재생 막대가 흐른다."""
    s0 = stage.start
    move = s0 + .35
    thumbs = [(20, 20), (500, 20), (20, 320), (500, 320)]
    ons = [move + .5 + k * .22 for k in range(4)]
    tag = _at(stage, "선생님", ons[-1]) + .2

    def paint(d, t):
        pen = Pen(d)
        ox = -980 * ease((t - move) / .6)
        if ox > -980:
            pen.round((20 + ox, 20, 960 + ox, 742), 30, fill=PANEL, outline=INK, width=10)
            pen.round((20 + ox, 20, 960 + ox, 140), 30, fill=INK)
            pen.rect((20 + ox, 100, 960 + ox, 140), fill=INK)
            pen.text((490 + ox, 80), "VS Code", 60, GOLD, "serif")
            pen.oval((330 + ox, 230, 650 + ox, 550), fill=GOLD)
            pen.line([(410 + ox, 390), (470 + ox, 455), (580 + ox, 320)], INK, 22)
            pen.text((490 + ox, 640), "설치 끝", 64, INK, "serif")
        dx = ox + 980
        for k, (x, y) in enumerate(thumbs):
            p = ease((t - ons[k]) / .3)
            if p <= 0:
                pen.round((x + dx, y, x + 460 + dx, y + 280), 24, outline=MUTE, width=8)
                continue
            x += dx
            pen.round((x, y, x + 460, y + 280), 24, fill=INK)
            pen.oval((x + 50, y + 40, x + 150, y + 140), fill=PANEL)
            pen.round((x + 30, y + 150, x + 170, y + 260), 40, fill=PANEL)
            r = 60 * p
            pen.poly([(x + 270 - r * .6, y + 140 - r), (x + 270 - r * .6, y + 140 + r), (x + 270 + r, y + 140)], GOLD)
            run = ((t - ons[k]) * (.25 + k * .06)) % 1
            pen.rect((x + 200, y + 236, x + 440, y + 250), fill=MUTE)
            pen.rect((x + 200, y + 236, x + 200 + 240 * run, y + 250), fill=GOLD)
        q = ease((t - tag) / .3)
        if q > 0:
            y = 680 + (1 - q) * 80
            chip(pen, (200 + dx, y - 55, 780 + dx, y + 55), "유튜브 선생님 차례", 58, GOLD, INK)
    return paint


def p2_player(stage, scene):
    """2문단 5컷: 밤, 화면을 꽉 채운 영상 창. 말에 맞춰 가운데 큰 단추가 ▶→❚❚→(자판 두드림)→◀◀(재생선이 뒤로 튐)→❚❚로 바뀌고 위 꼬리표가 따라 바뀐다."""
    s0 = stage.start
    b1 = _at(stage, "일시정지", s0 + 1.5)
    b2 = max(b1 + .5, _at(stage, "따라", b1 + .8))
    b3 = max(b2 + .5, _at(stage, "되감기", b2 + .8))
    b4 = max(b3 + .5, _at(stage, "다시", b3 + .7))
    loop = b4 + 1.0

    def head_at(t):
        x = 120 + 110 * min(t, b1) / max(b1, .1)
        x += 0 if t < b2 else 60 * min(1, (t - b2) / .8)
        if t >= b3:
            x -= 160 * ease((t - b3) / .3)
            x += 40 * min(1, max(0, t - b3 - .3) / .3)
        return x

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=INK)
        pen.oval((820, 50, 900, 130), fill=GOLD)
        pen.oval((800, 40, 870, 110), fill=INK)
        if t < b1:
            mode = "재생"
        elif t < b2:
            mode = "일시정지"
        elif t < b3:
            mode = "따라 하기"
        elif t < b4:
            mode = "되감기"
        else:
            mode = "다시 일시정지"
        chip(pen, (50, 50, 110 + tlen(mode, 56), 140), mode, 56, GOLD, INK)
        cx, cy = 490, 360
        last = max([b for b in (s0, b1, b2, b3, b4) if b <= t], default=s0)
        s = .85 + .15 * ease((t - last) / .25)
        if mode == "재생":
            r = 130 * s
            pen.poly([(cx - r * .6, cy - r), (cx - r * .6, cy + r), (cx + r, cy)], PAPER)
        elif mode in ("일시정지", "다시 일시정지"):
            pen.round((cx - 110 * s, cy - 130 * s, cx - 30 * s, cy + 130 * s), 16, fill=PAPER)
            pen.round((cx + 30 * s, cy - 130 * s, cx + 110 * s, cy + 130 * s), 16, fill=PAPER)
        elif mode == "따라 하기":
            for k in range(5):
                down = 18 if int((t - b2) * 8 + k * 3) % 5 == 0 else 0
                x = 150 + k * 140
                pen.round((x, 300 + down, x + 120, 420 + down), 18, fill=GOLD if down else PAPER, outline=INK, width=7)
        else:
            for k in range(2):
                x = cx + 40 - k * 150
                pen.poly([(x + 90 * s, cy - 110 * s), (x + 90 * s, cy + 110 * s), (x - 70 * s, cy)], PAPER)
        pen.rect((80, 600, 900, 624), fill=MUTE)
        hx = head_at(t)
        pen.rect((80, 600, 80 + hx, 624), fill=GOLD)
        pen.oval((80 + hx - 28, 584, 80 + hx + 28, 640), fill=GOLD, outline=PAPER, width=7)
        if t >= loop:
            q = ease((t - loop) / .3)
            chip(pen, (620, 650 - 20 * q, 940, 730 - 20 * q), "또 반복", 52, PAPER, INK)
    return paint


def p2_same(stage, scene):
    """2문단 6컷(갈라진 화면): 왼쪽 현장에선 선배가 망치질하고 신입이 옆에서 보고, 오른쪽 화면에선 영상 속 손을 보고 따라 한다. 「그대로」에 가운데 큰 = , 말에 맞춰 양쪽 꼬리표가 같이 「보고→따라 하고→틀리면 다시」."""
    s0 = stage.start
    on = _at(stage, "현장에서", s0 + .8) + .3
    same = _at(stage, "그대로", on + 1.2)
    steps = [_at(stage, "옆에서", same + .9), _at(stage, "따라하고", same + 1.5), _at(stage, "틀리면", same + 2.1)]
    words = ("보고", "따라 하고", "틀리면 다시")

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 470, 600), 26, fill=PANEL, outline=INK, width=8)
        pen.round((510, 20, 960, 600), 26, fill=INK)
        chip(pen, (40, 40, 220, 120), "현장", 52, INK, GOLD)
        swing = math.sin(t * 7) * 40
        _person(pen, 130, 520, 190, INK, PANEL)
        pen.line([(195, 400), (270, 330 + swing)], INK, 14)
        pen.rect((245, 300 + swing, 315, 344 + swing), fill=GOLD)
        pen.rect((230, 520, 450, 544), fill=INK)
        pen.rect((336, 450, 352, 520), fill=INK)
        _person(pen, 400, 520, 140, MUTE, PANEL)
        p = ease((t - on) / .4)
        if p > 0:
            chip(pen, (530, 40, 710, 120), "화면", 52, GOLD, INK)
            pen.round((560, 150, 910, 400), 18, fill=PANEL)
            pen.oval((600, 200 - 40 * (1 - p), 700, 300 - 40 * (1 - p)), fill=INK)
            hand = math.sin(t * 7) * 30
            pen.round((740, 240 + hand, 870, 300 + hand), 24, fill=GOLD)
            _person(pen, 735, 600, 110, PAPER, INK)
        q = ease((t - same) / .3)
        if q > 0:
            r = 1 + .5 * (1 - q)
            pen.round((490 - 30 * r, 270 - 34 * r, 490 + 30 * r, 270 - 14 * r), 6, fill=GOLD)
            pen.round((490 - 30 * r, 290 + 14 * r, 490 + 30 * r, 290 + 34 * r), 6, fill=GOLD)
        now = max([k for k in range(3) if t >= steps[k]], default=-1)
        if now >= 0:
            w = words[now]
            e = ease((t - steps[now]) / .25)
            for cx, fill, color in ((245, INK, GOLD), (735, GOLD, INK)):
                half = (tlen(w, 56) + 50) / 2
                y = 680 - 30 * (1 - e)
                chip(pen, (cx - half, y - 55, cx + half, y + 55), w, 56, fill, color)
    return paint


def p2_icons(stage, scene):
    """2문단 7컷: 모니터 바탕화면에 앱 아이콘이 하나씩 생긴다. 「깔고」에 내려받기 화살표가 떨어져 새 아이콘, 「연결」에 아이콘끼리 선이 이어지고 날짜가 넘어가며, 「실력」에 옆 눈금이 쭉 오른다."""
    s0 = stage.start
    b1 = _at(stage, "이걸깔고", s0 + 3.8)
    b2 = max(b1 + 1, _at(stage, "저걸연결", b1 + 1.5))
    b3 = max(b2 + 1.6, _at(stage, "실력도", b2 + 2.6))
    names = ("VS", "GPT", "Git", "AI", "Py", "DB", "npm", "웹", "앱")
    cells = [(150 + 210 * (k % 3), 140 + 165 * (k // 3)) for k in range(9)]
    ons = [s0 + .2 + k * .7 for k in range(4)] + [b1 + .35] + [b2 + 1.2 + k * .38 for k in range(4)]
    links = ((0, 1), (1, 2), (2, 4), (4, 3))

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 700, 590), 26, fill=INK)
        pen.round((44, 44, 676, 566), 14, fill=PANEL)
        pen.rect((330, 590, 390, 640), fill=INK)
        pen.round((220, 636, 500, 660), 10, fill=INK)
        for n, (a, b) in enumerate(links):
            p = ease((t - b2 - n * .25) / .3)
            if p > 0 and t >= ons[b]:
                (x0, y0), (x1, y1) = cells[a], cells[b]
                pen.line([(x0, y0), (x0 + (x1 - x0) * p, y0 + (y1 - y0) * p)], GOLD, 12)
        for k, (x, y) in enumerate(cells):
            p = ease((t - ons[k]) / .25)
            if p <= 0:
                continue
            r = 64 * (.6 + .4 * p)
            pen.round((x - r, y - r, x + r, y + r), 22, fill=GOLD if k % 3 == 0 else PAPER, outline=INK, width=7)
            pen.text((x, y), names[k], 44 if len(names[k]) < 3 else 40, INK)
        if b1 - .2 <= t < b1 + .35:
            q = ease((t - b1 + .2) / .5)
            x, y = cells[4][0], 60 + (cells[4][1] - 60) * q
            pen.rect((x - 14, y - 70, x + 14, y), fill=INK)
            pen.poly([(x - 40, y), (x + 40, y), (x, y + 44)], INK)
        day = 1 if t < b2 else (2 if t < ons[5] else 3)
        chip(pen, (560, 670, 940, 750), f"{day}일차", 52, INK, GOLD)
        pen.round((790, 120, 930, 640), 20, outline=INK, width=8)
        pen.text((860, 70), "실력", 56, INK, "serif")
        level = .08 + .82 * ease((t - b3) / 1.4) if t >= b3 else .08
        top = 632 - 504 * level
        pen.round((798, top, 922, 632), 14, fill=GOLD)
        if t >= b3:
            y = top - 40 - math.sin(t * 6) * 10
            pen.poly([(860, y - 40), (820, y + 10), (900, y + 10)], INK)
    return paint


def p2_illusion(stage, scene):
    """2문단 8컷: 「착각」 큰 글자가 위에서 쾅 떨어진다. 공구함에서 공구가 솟아 꽉 차고, 「목수」에 점선 생각 풍선 속 목수가 떠오르다 펑 터진다."""
    s0 = stage.start
    b1 = _at(stage, "공구함이", s0 + 1.2)
    b2 = max(b1 + .7, _at(stage, "목수가", b1 + 1.0))
    burst = b2 + 1.1
    tools = ((230, "hammer"), (330, "saw"), (430, "wrench"), (530, "hammer"), (630, "saw"), (730, "wrench"))

    def paint(d, t):
        pen = Pen(d)
        for k, (x, kind) in enumerate(tools):
            p = ease((t - b1 - k * .14) / .3)
            if p <= 0:
                continue
            top = 470 - 170 * p
            if kind == "hammer":
                pen.rect((x - 9, top, x + 9, 500), fill=INK)
                pen.round((x - 40, top - 10, x + 40, top + 28), 8, fill=GOLD, outline=INK, width=7)
            elif kind == "saw":
                pen.poly([(x - 30, 500), (x + 30, 500), (x + 18, top), (x - 18, top + 30)], MUTE)
                pen.round((x - 34, top - 30, x + 10, top + 10), 10, fill=INK)
            else:
                pen.rect((x - 9, top + 20, x + 9, 500), fill=INK)
                pen.oval((x - 34, top - 26, x + 34, top + 40), fill=INK)
                pen.oval((x - 14, top - 26, x + 14, top + 6), fill=PAPER)
        shake = 6 * math.sin(t * 50) if 0 <= t - s0 - .3 < .25 else 0
        pen.round((150 + shake, 480, 830 + shake, 740), 26, fill=INK)
        pen.rect((150 + shake, 540, 830 + shake, 560), fill=GOLD)
        pen.round((400 + shake, 440, 580 + shake, 490), 20, outline=INK, width=12)
        if t >= b1 + .9:
            chip(pen, (380, 600, 600, 690), "꽉 참", 52, GOLD, INK)
        fall = ease((t - s0) / .3)
        y = -280 + 300 * fall
        pen.round((20, y, 440, y + 230), 30, fill=GOLD, outline=INK, width=10)
        pen.text((230, y + 115), "착각", 150, INK, "serif")
        if 0 <= t - s0 - .3 < .3:
            for a in range(6):
                ang = math.pi * (.1 + .8 * a / 5)
                pen.line([(230 + math.cos(ang) * 230, 250 + math.sin(ang) * 60), (230 + math.cos(ang) * 290, 250 + math.sin(ang) * 90)], INK, 9)
        if t < b2:
            return
        if t < burst:
            p = ease((t - b2) / .5)
            cy = 220 + (1 - p) * 120
            _dashed_oval(pen, (500, cy - 180, 960, cy + 160), INK, 8)
            for k in range(3):
                bx, by = 560 - k * 40, cy + 200 + k * 40
                pen.oval((bx - 16 + k * 4, by - 16 + k * 4, bx + 16 - k * 4, by + 16 - k * 4), outline=INK, width=7)
            _person(pen, 640, cy + 120, 90, INK, PAPER)
            pen.draw.chord(pen._box((580, cy - 105, 700, cy - 5)), 180, 360, fill=GOLD, outline=INK, width=14)
            pen.text((830, cy - 20), "목수", 64, INK, "serif")
            return
        q = ease((t - burst) / .3)
        for a in range(10):
            ang = a * math.pi / 5
            r0, r1 = 80 + 100 * q, 140 + 140 * q
            pen.line([(730 + math.cos(ang) * r0, 220 + math.sin(ang) * r0 * .7), (730 + math.cos(ang) * r1, 220 + math.sin(ang) * r1 * .7)], INK, 9)
        pen.text((730, 220), "펑", int(90 + 30 * q), INK, "serif")
    return paint


def p2_zero(stage, scene):
    """2문단 9컷: 오른쪽엔 처음부터 빈 판자와 「박은 못」(?). 왼쪽 큰 숫자 「공구」가 1→24로 오르며 공구가 쏟아져 쌓이고, 「못 하나」에 오른쪽 판자에 큰 못이 꽂혀 「박은 못 0」. 「박아」에 0이 쾅, 끝엔 못이 휘청 기운다."""
    s0 = stage.start
    b1 = _at(stage, "못하나", s0 + 2.1)
    b2 = max(b1 + .7, _at(stage, "박아", b1 + 1.2))
    b3 = max(b2 + .6, _at(stage, "없었어요", b2 + 1.0))
    pile = [(40 + (k * 97) % 330, 700 - (k // 4) * 34, k % 3) for k in range(24)]

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 480, 742), 26, fill=PANEL)
        count = max(1, min(24, int((t - s0) / .09) + 1)) if t < b1 else 24
        for k in range(count):
            x, y, kind = pile[k]
            when = s0 + k * .09
            yy = y - (1 - ease((t - when) / .25)) * 260
            pen.round((x, yy - 26, x + 110, yy), 10, fill=(GOLD, INK, MUTE)[kind])
        chip(pen, (60, 50, 440, 150), "늘어난 공구", 52, INK, GOLD)
        pen.text((250, 330), str(count), 220, INK, "serif")
        chip(pen, (520, 50, 940, 150), "박은 못", 56, GOLD, INK)
        pen.rect((520, 640, 960, 700), fill=PANEL, outline=INK, width=8)
        if t < b1:
            pen.text((740, 420), "?", 160 + 20 * math.sin(t * 4), MUTE, "serif")
            return
        p = ease((t - b1) / .35)
        tilt = -.15 * ease((t - b3) / .5) + (.04 * math.sin(t * 8) if t >= b3 else 0)
        base = (860, 640)
        length = 340
        tip = (base[0] + math.sin(tilt) * length, base[1] - math.cos(tilt) * length - (1 - p) * 300)
        bottom = (base[0], base[1] - (1 - p) * 300)
        pen.line([bottom, tip], INK, 26)
        pen.round((tip[0] - 70, tip[1] - 22, tip[0] + 70, tip[1] + 6), 10, fill=INK)
        if t >= b2:
            s = 1 + .7 * (1 - ease((t - b2) / .25))
            pen.text((620, 400), "0", int(260 * s), INK, "serif")
            if t >= b2 + .3:
                pen.rect((550, 560, 690, 576), fill=GOLD)
    return paint


def p2_fun(stage, scene):
    """2문단 10컷: 가운데 큰 웃는 얼굴이 커지고 둘레 햇살이 돌며 별이 바깥으로 튄다. 「재밌」에 아래 「너무 재밌다」."""
    s0 = stage.start
    word = _at(stage, "재밌었습니다", s0 + 1.6)

    def paint(d, t):
        pen = Pen(d)
        g = .7 + .3 * ease((t - s0) / .4)
        spin = t * .8
        for a in range(12):
            ang = spin + a * math.pi / 6
            r0, r1 = 290 * g, (330 + 30 * math.sin(t * 6 + a)) * g
            pen.line([(490 + math.cos(ang) * r0, 330 + math.sin(ang) * r0), (490 + math.cos(ang) * r1, 330 + math.sin(ang) * r1)], GOLD, 14)
        r = 250 * g
        pen.oval((490 - r, 330 - r, 490 + r, 330 + r), fill=GOLD, outline=INK, width=10)
        smile = ease((t - s0 - .5) / .4)
        for ex in (400, 580):
            pen.draw.arc(pen._box((ex - 50 * g, 230 * g + 60, ex + 50 * g, 330 * g + 60)), 200, 340, fill=INK, width=int(14 * pen.k))
        pen.draw.arc(pen._box((490 - 150 * g, 330 - 120 * g, 490 + 150 * g, 330 + 160 * g)), 25 + 30 * (1 - smile), 155 - 30 * (1 - smile), fill=INK, width=int(16 * pen.k))
        for n in range(8):
            p = (t - s0 - 1.0 - n * .08) / .8
            if p <= 0:
                continue
            ang = n * math.pi / 4 + .4
            rr = 280 + 170 * min(1, ease(p))
            star(pen, 490 + math.cos(ang) * rr * 1.15, 330 + math.sin(ang) * rr * .8, 34, PAPER if n % 2 else INK)
        q = ease((t - word) / .3)
        if q > 0:
            y = 680 + (1 - q) * 60
            chip(pen, (240, y - 60, 740, y + 60), "너무 재밌다", 64, INK, GOLD, "serif")
    return paint


def _scribble(pen, x0, x1, y, t, seed, width=10):
    pts = [(x0 + (x1 - x0) * k / 10, y + math.sin(k * 1.9 + seed + t * 3) * 24) for k in range(11)]
    pen.line(pts, INK, width)


def p2_words(stage, scene):
    """2문단 11컷: 낙서 같은 카드 세 장이 하나씩 뒤집혀 「서버·API·깃허브」 아는 말이 된다. 「어제는」에 큰 말풍선 속 외계어 낙서, 「오늘은」에 날짜가 넘어가고 「대충」 알아듣는 말로 바뀌며, 「들리는」에 귀로 소리 물결이 간다."""
    s0 = stage.start
    b1 = _at(stage, "어제는", s0 + 4.3)
    b2 = max(b1 + .8, _at(stage, "오늘은", b1 + 2.0))
    b3 = max(b2 + .4, _at(stage, "대충", b2 + .6))
    b4 = max(b3 + .8, _at(stage, "들리는", b3 + 1.3))
    words = ("서버", "API", "깃허브")
    flips = [s0 + .7 + k * (max(1.6, b1 - s0 - 1.2) / 3) for k in range(3)]

    def paint(d, t):
        pen = Pen(d)
        out = ease((t - b1 + .3) / .4)
        if out < 1:
            for k in range(3):
                y = 60 + k * 230 - out * 900
                f = (t - flips[k]) / .4
                sy = abs(math.cos(math.pi * min(1, max(0, f)))) if 0 < f < 1 else 1
                done = f >= .5
                cy, h = y + 100, 100 * sy
                pen.round((60, cy - h, 920, cy + h), 26, fill=GOLD if done else PANEL, outline=INK, width=8)
                if sy > .5:
                    if done:
                        pen.text((490, cy), words[k], 110, INK, "serif")
                    else:
                        _scribble(pen, 180, 800, cy, t, k)
        if t < b1 - .3:
            return
        p = ease((t - b1) / .4)
        y0 = (1 - p) * 500
        heard = t >= b3
        pen.round((40, 230 + y0, 790, 620 + y0), 40, fill=PAPER, outline=INK, width=10)
        pen.poly([(140, 610 + y0), (240, 610 + y0), (110, 720 + y0)], INK)
        if heard:
            pen.text((415, 425 + y0), "대충 알겠다", 100, INK, "serif")
        else:
            for k in range(3):
                _scribble(pen, 110, 720, 320 + k * 100 + y0, t, k + 4)
        day = "오늘" if t >= b2 else "어제"
        flip = ease((t - b2) / .3) if t >= b2 else 1
        pen.round((40, 40, 300, 40 + 150 * flip), 24, fill=INK)
        if flip > .5:
            pen.text((170, 115), day, 80, GOLD, "serif")
        label = "들린다" if t >= b4 else "외계어"
        chip(pen, (340, 70, 640, 170), label, 60, GOLD if t >= b4 else PANEL, INK, "serif", INK)
        ex, ey = 880, 430
        pen.draw.arc(pen._box((ex - 70, ey - 120, ex + 70, ey + 120)), 200, 520 - 60, fill=INK, width=int(16 * pen.k))
        pen.oval((ex - 18, ey - 30, ex + 18, ey + 30), fill=INK)
        if t >= b4:
            for k in range(3):
                q = ((t - b4) * 1.6 - k * .3) % 1
                r = 40 + 50 * k + q * 20
                pen.draw.arc(pen._box((800 - r, ey - r, 800 + r, ey + r)), -40, 40, fill=GOLD, width=int(12 * pen.k))
    return paint


def p2_nights(stage, scene):
    """2문단 12컷: 캄캄한 밤, 빛나는 화면 앞에 앉은 뒷모습. 「매일」부터 날짜가 1일→30일로 빨리 넘어가고, 「화면」에 화면 속 줄이 차오르며, 책상 위 커피잔이 하나씩 늘어 간다."""
    s0 = stage.start
    b1 = _at(stage, "매일", s0 + 1.1)
    b2 = max(b1 + .5, _at(stage, "화면", b1 + .7))
    cups = [b2 + 1.0 + k * .45 for k in range(4)]

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 30, fill=INK)
        for n in range(10):
            x, y = 60 + (n * 211) % 860, 50 + (n * 137) % 120
            s = 6 + 4 * (1 + math.sin(t * 3 + n))
            pen.oval((x - s, y - s, x + s, y + s), fill=PAPER)
        p = min(1, (t - s0) / max(1, stage.seconds))
        mx = 760 + 140 * p
        pen.oval((mx - 50, 60, mx + 50, 160), fill=GOLD)
        glow = .6 + .4 * ease((t - b2) / .4)
        pen.round((230, 190, 750, 520), 20, fill=PANEL)
        pen.rect((256, 216, 724, 494), fill=PAPER if glow > .9 else PANEL)
        if t >= b2:
            for k in range(5):
                w = min(420, 120 + ((t - b2) * 260 + k * 90) % 420)
                pen.rect((280, 240 + k * 50, 280 + w, 262 + k * 50), fill=GOLD if k % 2 else INK)
        pen.rect((450, 520, 530, 600), fill=PANEL)
        pen.rect((40, 600, 940, 620), fill=PANEL)
        _person(pen, 490, 742, 200, INK, MUTE)
        if t >= b1:
            n = 1 + int(29 * ease((t - b1) / max(1, stage.seconds - b1 - .5)))
            chip(pen, (40, 40, 330, 150), f"{n}일째", 64, GOLD, INK, "serif")
        for k, when in enumerate(cups):
            q = ease((t - when) / .25)
            if q <= 0:
                continue
            x, y = 780 + (k % 2) * 90, 600 - (k // 2) * 90 - (1 - q) * 60
            pen.round((x, y - 80, x + 80, y), 12, fill=PAPER, outline=MUTE, width=7)
            pen.draw.arc(pen._box((x + 60, y - 66, x + 110, y - 20)), -90, 90, fill=PAPER, width=int(8 * pen.k))
    return paint


ARTS = {"p2_name": p2_name, "p2_far": p2_far, "p2_paste": p2_paste, "p2_teachers": p2_teachers, "p2_player": p2_player, "p2_same": p2_same,
        "p2_icons": p2_icons, "p2_illusion": p2_illusion, "p2_zero": p2_zero, "p2_fun": p2_fun, "p2_words": p2_words, "p2_nights": p2_nights}
