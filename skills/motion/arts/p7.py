from skills.motion.notebook import GOLD, INK, MUTE, PANEL, PAPER, Pen, chip, ease, tlen
import math

RED = (190, 52, 40)  # 빨간 오류 글씨


def person(pen, x, base, h, fill=INK, edge=PAPER, s=1.0):
    pen.round((x - 90 * s, base - h, x + 90 * s, base), 44 * s, fill=fill, outline=edge, width=8)
    head = base - h - 16 * s
    pen.oval((x - 62 * s, head - 124 * s, x + 62 * s, head), fill=fill, outline=edge, width=8)
    return head - 62 * s  # 머리 가운데 y


def gear(pen, cx, cy, r, teeth, ang, fill):
    pts = []
    for i in range(teeth * 4):
        a = ang + i * math.pi * 2 / (teeth * 4)
        rr = r if i % 4 in (0, 1) else r * .8
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    pen.poly(pts, INK)
    pen.oval((cx - r * .7, cy - r * .7, cx + r * .7, cy + r * .7), fill=fill)
    pen.oval((cx - r * .2, cy - r * .2, cx + r * .2, cy + r * .2), fill=INK)


def card(pen, cx, cy, value, size, fill=PAPER, color=INK, w=None, h=None):
    w = w or tlen(value, size) + 70
    h = h or size + 60
    pen.round((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 20, fill=fill, outline=INK, width=8)
    pen.text((cx, cy), value, size, color)


def p7_crank(stage, scene):
    """7장 1컷: 화면 가득 큰 톱니바퀴. 사람이 손잡이를 밀어 보지만 덜덜 떨며 조금만 돌고, 땀방울이 하나씩 튀고 「끙!」이 터진다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        push = ease((t - s0) / 1.8)
        ang = -.6 + .55 * push + .05 * math.sin(t * 30)
        gear(pen, 400, 400, 340, 10, ang * .5, PANEL)
        kx, ky = 400 + math.cos(ang) * 250, 400 + math.sin(ang) * 250
        pen.line([(400, 400), (kx, ky)], INK, 30)
        pen.oval((kx - 46, ky - 46, kx + 46, ky + 46), fill=GOLD, outline=INK, width=8)
        lean = 10 * math.sin(t * 30)
        hy = person(pen, 840 + lean, 760, 330)
        pen.line([(800 + lean, 500), (kx + 20, ky)], INK, 22)
        for n, (x, y) in enumerate(((930, 210), (760, 190), (960, 330))):
            when = s0 + .3 + n * .4
            if t >= when:
                p = ease((t - when) / .4)
                yy = y - 30 * p
                pen.poly([(x, yy - 34), (x - 20, yy + 6), (x + 20, yy + 6)], GOLD)
                pen.oval((x - 20, yy - 10, x + 20, yy + 26), fill=GOLD)
        chip(pen, (30, 20, 330, 120), "돌려 보자", 56, INK, GOLD)
        if t >= beats[1]:
            s = 1 + .5 * (1 - ease((t - beats[1]) / .25))
            pen.text((830, hy - 150), "끙!", int(80 * s), INK, "serif")
    return paint


def p7_server(stage, scene):
    """7장 2컷: 달력이 8→9→10월로 넘어간 뒤 구석으로 비켜나고, 금빛 이름판 「오류 중계 서버」 큰 장비가 떨어진다. 「거창」에 조명·별, 「내용」에 앞판이 떨어져 속에 사람 하나뿐."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        q = ease((t - beats[1] + .3) / .5)
        x0, y0 = 120 + (20 - 120) * q, 60 + (20 - 60) * q
        x1, y1 = 860 + (370 - 860) * q, 720 + (320 - 720) * q
        k = (x1 - x0) / 740
        pen.round((x0, y0, x1, y1), 30 * k, fill=PANEL, outline=INK, width=10)
        pen.round((x0, y0, x1, y0 + 150 * k), 30 * k, fill=INK)
        pen.rect((x0, y0 + 110 * k, x1, y0 + 150 * k), fill=INK)
        pen.text(((x0 + x1) / 2, y0 + 75 * k), "기억으론", max(40, 64 * k), GOLD)
        month = 8 + min(2, int((t - s0) / .6))
        pen.text(((x0 + x1) / 2, (y0 + 150 * k + y1) / 2), f"{month}월", max(60, 260 * k), INK, "serif")
        if t >= beats[0] + 1.8 and q <= 0:
            chip(pen, (560, 600, 840, 690), "말쯤", 52, GOLD, INK)
        if t < beats[1]:
            return
        fall = ease((t - beats[1]) / .45)
        dy = (1 - fall) * -800
        if t >= beats[2]:
            g = ease((t - beats[2]) / .4)
            for a in range(7):
                ang = math.pi * (1.15 + .7 * a / 6)
                r1 = 120 + 160 * g
                pen.line([(670, 110), (670 + math.cos(ang) * r1 * 1.6, 110 + math.sin(ang) * r1)], GOLD, 10)
        pen.round((410, 170 + dy, 940, 750 + dy), 24, fill=INK)
        pen.rect((440, 200 + dy, 910, 720 + dy), fill=PAPER)
        open_p = ease((t - beats[3]) / .5) if t >= beats[3] else 0
        if open_p > 0:
            hy = person(pen, 675, 720, 230, s=.9)
            chip(pen, (470, 230, 880, 320), "사실은 나", 52, GOLD, INK)
            pen.line([(600, 560), (520, 500 + 20 * math.sin(t * 10))], INK, 18)
            pen.line([(750, 560), (830, 500 - 20 * math.sin(t * 10))], INK, 18)
        if open_p < 1:
            oy = 900 * open_p * open_p
            pen.rect((440, 200 + dy + oy, 910, 720 + dy + oy), fill=PANEL, outline=INK, width=8)
            for n in range(4):
                y = 230 + n * 122 + dy + oy
                pen.rect((470, y, 880, y + 92), fill=INK)
                on = int(t * 4 + n) % 2 == 0
                pen.oval((820, y + 26, 860, y + 66), fill=GOLD if on else MUTE)
                pen.rect((500, y + 36, 760, y + 56), fill=MUTE)
        s = 1 + (.12 * ease((t - beats[2]) / .3) if t >= beats[2] else 0)
        w = 270 * s
        pen.round((675 - w, 40 + dy, 675 + w, 160 + dy), 26, fill=GOLD, outline=INK, width=8)
        pen.text((675, 100 + dy), "오류 중계 서버", int(56 * s), INK, "serif")
        if t >= beats[2]:
            for n, (x, y) in enumerate(((380, 60), (960, 60), (400, 190), (950, 200))):
                r = 30 * (.7 + .3 * math.sin(t * 7 + n))
                pen.poly([(x, y - r), (x + r * .3, y - r * .3), (x + r, y), (x + r * .3, y + r * .3), (x, y + r), (x - r * .3, y + r * .3), (x - r, y), (x - r * .3, y - r * .3)], GOLD)
    return paint


def p7_keys(stage, scene):
    """7장 3컷: 위엔 빨간 오류가 늘어나는 터미널과 GPT 창, 아래엔 큰 Ctrl·C·V 키. C를 누르면 쪽지가 GPT로, V로 꽂히고, 답 쪽지가 다시 터미널로 날아온다. 왕복 숫자가 오른다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    b = beats
    trips = [(b[1], b[2], 0), (b[4], b[5], 1)]  # (복사, 붙여넣기, 방향 0=터미널→GPT)

    def press(t):
        hits = []
        for c, v, _ in trips:
            if 0 <= t - c < .45:
                hits += ["Ctrl", "C"]
            if 0 <= t - v < .45:
                hits += ["Ctrl", "V"]
        if 0 <= t - b[3] < .45:
            hits += ["Ctrl", "C"]
        return hits

    def paint(d, t):
        pen = Pen(d)
        shake = 8 * math.sin(t * 40) if s0 + 2.4 <= t < s0 + 2.8 else 0
        pen.round((20 + shake, 20, 470 + shake, 360), 24, fill=INK)
        pen.text((90 + shake, 60), "터미널", 40, MUTE, anchor="lm")
        reds = 1 + (t >= s0 + 1.2) + (t >= s0 + 2.4)
        for n in range(reds):
            w = 360 * ease((t - s0 - n * 1.2) / .4)
            pen.rect((60 + shake, 130 + n * 70, 60 + shake + w, 160 + n * 70), fill=RED)
        if t >= b[5] + .4:
            pen.rect((60, 330, 60 + 300 * ease((t - b[5] - .4) / .4), 346), fill=GOLD)
        pen.round((510, 20, 960, 360), 24, fill=PANEL, outline=INK, width=10)
        pen.text((735, 75), "GPT", 56, INK, "serif")
        if t >= b[2]:
            for n in range(3):
                w = 340 * ease((t - b[2] - .2 - n * .3) / .4)
                if w > 0:
                    pen.rect((560, 140 + n * 66, 560 + w, 168 + n * 66), fill=MUTE)
        for c, v, way in trips:
            if t < c:
                continue
            p = ease((t - c) / max(.4, v - c))
            sx, ex = (245, 735) if way == 0 else (735, 245)
            x = sx + (ex - sx) * p
            y = 250 - math.sin(p * math.pi) * 180
            if t >= v + .5:
                continue
            card(pen, x, y, "오류" if way == 0 else "답", 52, PAPER, RED if way == 0 else INK, 200, 110)
        trip = sum(1 for _, v, _ in trips if t >= v)
        if trip:
            chip(pen, (370, 360, 610, 430), f"왕복 {trip}", 48, GOLD, INK, line=INK)
        down = press(t)
        for name, x0, x1 in (("Ctrl", 20, 330), ("C", 350, 640), ("V", 660, 960)):
            on = name in down
            y = 470 + (18 if on else 0)
            pen.round((x0, y + 24, x1, 760), 30, fill=INK)
            pen.round((x0, y, x1, 736 if not on else 754), 30, fill=GOLD if on else PAPER, outline=INK, width=10)
            pen.text(((x0 + x1) / 2, (y + 736) / 2), name, 90 if name == "Ctrl" else 170, INK, "serif")
    return paint


def p7_courier(stage, scene):
    """7장 4컷: 길이 옆으로 흘러가는 사이 화면 가득한 사람이 걷는다. 「택배」에 금빛 모자가 떨어져 씌워지고, 「오류」 상자가 품에 안기고, 「AI」 집이 밀려 들어와 상자를 건넨다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        speed = 260 * (1 - ease((t - beats[3]) / .5))
        off = (t - s0) * speed if t < beats[3] else (beats[3] - s0) * 260 + 130
        for n in range(5):
            x = (n * 260 - off * .4) % 1300 - 160
            pen.rect((x, 160 + (n % 2) * 90, x + 150, 690), fill=PANEL)
        pen.rect((0, 690, 980, 762), fill=MUTE)
        for n in range(6):
            x = (n * 200 - off) % 1200 - 100
            pen.rect((x, 722, x + 110, 734), fill=PAPER)
        door = ease((t - beats[2]) / .6)
        if door > 0:
            dx = 1100 - 340 * door
            pen.rect((dx, 220, dx + 300, 690), fill=INK)
            pen.poly([(dx - 30, 230), (dx + 150, 90), (dx + 330, 230)], INK)
            pen.text((dx + 150, 200), "AI", 80, GOLD, "serif")
            pen.rect((dx + 80, 450, dx + 220, 690), fill=GOLD)
        bob = abs(math.sin(t * 7)) * 18 * (speed / 260)
        x = 330
        hy = person(pen, x, 690 - bob, 340, s=1.2)
        cap = max(beats[0], s0 + .6)
        if t >= cap:
            c = ease((t - cap) / .35)
            cy = hy - 40 - (1 - c) * 400
            pen.draw.chord(pen._box((x - 90, cy - 70, x + 90, cy + 70)), 180, 360, fill=GOLD, outline=INK, width=12)
            pen.rect((x - 20, cy - 10, x + 130, cy + 8), fill=GOLD)
        if t >= beats[1]:
            p = ease((t - beats[1]) / .4)
            give = ease((t - beats[3]) / .6)
            bx = x + 150 + (1 - p) * 0 + give * 380
            by = 470 - (1 - p) * 500 + give * 80
            pen.rect((bx - 130, by - 100, bx + 130, by + 100), fill=GOLD, outline=INK, width=10)
            pen.rect((bx - 14, by - 100, bx + 14, by + 100), fill=PANEL)
            pen.text((bx, by + 4), "오류", 72, RED, "serif")
            if give < .5:
                pen.line([(x + 60, 420 - bob), (bx - 120, by)], INK, 22)
        if t >= beats[3] + .6:
            chip(pen, (30, 30, 400, 130), "배달 완료", 60, INK, GOLD)
    return paint


def p7_conveyor(stage, scene):
    """7장 5컷: 생각 풍선에 전구가 켜지고, 「기계」에 벨트 위로 톱니 기계가 솟는다. 「오류」부터 오류 상자가 벨트를 타고 저절로 AI 상자에 들어가 숫자가 오르고, 사람은 팔베개를 한다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 560, 280), 120, fill=PAPER, outline=INK, width=8)
        pen.oval((150, 290, 200, 330), fill=PAPER, outline=INK, width=7)
        glow = .5 + .5 * math.sin(t * 8)
        for a in range(8):
            ang = a * math.pi / 4
            r0, r1 = 90, 112 + 18 * glow
            pen.line([(160 + math.cos(ang) * r0, 150 + math.sin(ang) * r0), (160 + math.cos(ang) * r1, 150 + math.sin(ang) * r1)], GOLD, 9)
        pen.oval((105, 85, 215, 195), fill=GOLD, outline=INK, width=8)
        pen.rect((135, 195, 185, 230), fill=INK)
        if t >= s0 + .8:
            pen.text((390, 150), "기계로!", 64, INK, "serif")
        relax = ease((t - beats[3]) / .5)
        hy = person(pen, 140, 760, 300 - 30 * relax, s=1.0)
        if relax > 0:
            pen.line([(70, 490), (60, hy - 30)], INK, 20)
            pen.line([(210, 490), (220, hy - 30)], INK, 20)
            chip(pen, (280, 330, 410, 410), "휴~", 48, GOLD, INK)
            chip(pen, (440, 210, 760, 290), "알아서 배달", 44, INK, GOLD)
        pen.round((280, 600, 960, 690), 44, fill=INK)
        for n in range(8):
            x = 300 + (n * 90 + t * 120) % 660
            pen.oval((x, 625, x + 40, 665), fill=MUTE)
        m = ease((t - beats[1]) / .45)
        if m > 0:
            top = 600 - 280 * m
            pen.rect((420, top, 640, 600), fill=PANEL, outline=INK, width=10)
            pen.text((530, top + 60), "기계", 56, INK, "serif")
            if m >= 1:
                gear(pen, 530, top + 180, 70, 8, t * 3, GOLD)
        pen.rect((770, 330, 960, 600), fill=INK)
        pen.text((865, 420), "AI", 96, GOLD, "serif")
        got = 0
        if t >= beats[2]:
            for n in range(12):
                when = beats[2] + n * .5
                if t < when:
                    break
                p = (t - when) / 1.4
                if p >= 1:
                    got += 1
                    continue
                x = 300 + 480 * p
                pen.rect((x, 520, x + 110, 598), fill=GOLD, outline=INK, width=7)
                pen.text((x + 55, 559), "오류", 40, RED)
        if got:
            chip(pen, (790, 500, 940, 580), f"+{got}", 52, GOLD, INK)
    return paint


def p7_collapse(stage, scene):
    """7장 6컷: 설계도 위에 큰 금빛 체크(그럴듯). 「장치」부터 부품이 위에서 떨어져 탑처럼 쌓이고, 「오류」에 탑이 흔들려 와르르 무너지며 「오류」 경고판이 쿵 떨어진다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    parts = [("톱니", 380), ("관", 420), ("상자", 340), ("전선", 400), ("판", 360)]
    drops = [beats[1] + n * (max(.3, beats[3] - beats[1] - .2) / len(parts)) for n in range(len(parts))]
    crash = beats[3]

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 20, 960, 742), 24, fill=PANEL, outline=INK, width=8)
        for x in range(100, 960, 120):
            pen.line([(x, 30), (x, 732)], PAPER, 7)
        for y in range(100, 742, 120):
            pen.line([(30, y), (950, y)], PAPER, 7)
        if t < crash:
            c = 1 + .3 * (1 - ease((t - s0) / .3))
            pen.line([(700 - 90 * c, 340 - 90 * c), (700, 340), (700 + 200 * c, 340 - 260 * c)], GOLD, 44)
            if t >= s0 + 1.2:
                chip(pen, (620, 440, 920, 530), "그럴듯!", 56, INK, GOLD)
        fallen = ease((t - crash) / .3)
        shake = 12 * math.sin(t * 50) if crash - .4 <= t < crash else 0
        y = 720
        for n, (name, w) in enumerate(parts):
            if t < drops[n]:
                continue
            h = 120
            land = ease((t - drops[n]) / .3)
            top = y - h - (1 - land) * 600
            x = 300 + shake * (n + 1) / 3 - w / 2
            if t >= crash:
                g = t - crash
                side = -1 if n % 2 else 1
                x = min(940 - w, max(40, x + side * (80 + 40 * n) * min(1, g * 2)))
                top = min(720 - h - (n % 2) * h, top + 900 * g * g * (1 + n * .3))
            pen.rect((x, top, x + w, top + h), fill=GOLD if n == 0 else PAPER, outline=INK, width=8)
            pen.text((x + w / 2, top + h / 2), name, 56, INK)
            y -= h
        if t >= beats[2] and t < crash:
            sw = math.sin(t * 9) * 30
            pen.line([(560, 520), (470, 440 + sw)], INK, 20)
            pen.rect((440, 410 + sw, 500, 460 + sw), fill=INK)
        if t >= crash:
            p = ease((t - crash) / .35)
            sy = -300 + 560 * p
            for a in range(6):
                if .25 < t - crash < .7:
                    ang = a * math.pi / 3
                    pen.line([(700 + math.cos(ang) * 230, sy + 100 + math.sin(ang) * 160), (700 + math.cos(ang) * 290, sy + 100 + math.sin(ang) * 200)], INK, 10)
            pen.poly([(700, sy - 110), (930, sy + 260), (470, sy + 260)], RED)
            pen.poly([(700, sy - 50), (870, sy + 225), (530, sy + 225)], PAPER)
            pen.text((700, sy + 150), "오류", 80, RED, "serif")
    return paint


def p7_hand(stage, scene):
    """7장 7컷: 가운데 「오류」 쪽지 주위로 「?」가 하나씩 붙고(누가?), 「제가」에 화면 아래를 꽉 채운 큰 손이 올라와 쪽지를 집고, 「손으로」에 손이 옆으로 실어 나른다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        rise = ease((t - beats[1]) / .5)
        carry = ease((t - beats[2]) / .9)
        hx = -40 + 0 * rise + 260 * carry
        hy = (1 - rise) * 520
        cx, cy = 490 + hx, 200 + hy * .2 - 10 * math.sin(t * 3)
        if rise <= 0:
            cy = 300 + 12 * math.sin(t * 3)
            cx = 490
        for n, (x, y) in enumerate(((90, 110), (890, 110), (90, 500), (890, 500))):
            when = s0 + n * .5
            if t >= when and rise < 1:
                s = ease((t - when) / .3)
                pen.text((x, y + (1 - rise) * 0), "?", int(120 * (.5 + .5 * s)), GOLD if n % 2 else INK, "serif")
        if t >= s0 + .4 and rise <= 0:
            chip(pen, (280, 590, 700, 690), "누가 전달?", 60, INK, GOLD)
        if rise > 0:
            ox, oy = hx, hy
            pen.round((260 + ox, 430 + oy, 760 + ox, 900 + oy), 90, fill=GOLD, outline=INK, width=10)
            for n, fx in enumerate((280, 400, 520, 640)):
                tip = 230 + (n in (0, 3)) * 50
                pen.round((fx + ox, tip + oy, fx + 105 + ox, 520 + oy), 50, fill=GOLD, outline=INK, width=10)
            pen.round((150 + ox, 520 + oy, 300 + ox, 620 + oy), 50, fill=GOLD, outline=INK, width=10)
            cx, cy = 510 + ox, 200 + oy
        k = 1.6 - .6 * rise
        pen.rect((cx - 170 * k, cy - 110 * k, cx + 170 * k, cy + 110 * k), fill=PAPER, outline=INK, width=10)
        pen.text((cx, cy), "오류", int(100 * k), RED, "serif")
        if t >= beats[1] + .3:
            chip(pen, (30, 30, 290, 130), "제가", 64, INK, GOLD)
        if t >= beats[2]:
            chip(pen, (30, 150, 340, 250), "손으로", 64, GOLD, INK, line=INK)
            for n in range(3):
                y = 360 + n * 90
                ln = 200 * ease((t - beats[2] - n * .1) / .3)
                pen.line([(hx + 230 - ln, y), (hx + 230, y)], INK, 12)
    return paint


def p7_split(stage, scene):
    """7장 8컷: 한 장의 판 앞에 사람이 서 있다가 「멈춰서」에 멈춤 표시. 「생각을」에 왼쪽 수첩에 줄이 적히고, 「돌아가게」에 오른쪽 톱니가 돌고, 「완전히」에 판이 금빛 틈으로 쩍 갈라져 벌어진다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        gap = 70 * ease((t - beats[3]) / .5) + (6 * math.sin(t * 4) if t >= beats[3] + .5 else 0)
        if gap > 0:
            pen.rect((490 - gap, 20, 490 + gap, 742), fill=GOLD)
        pen.round((20 - gap, 20, 490 - gap, 742), 24, fill=PANEL, outline=INK, width=8)
        pen.round((490 + gap, 20, 960 + gap, 742), 24, fill=PAPER if t >= beats[2] else PANEL, outline=INK, width=8)
        if t < beats[1]:
            hy = person(pen, 490, 742, 300)
            stop = max(beats[0], s0 + .9)
            if t >= stop:
                s = 1 + .4 * (1 - ease((t - stop) / .3))
                r = 110 * s
                pen.oval((490 - r, 180 - r, 490 + r, 180 + r), fill=GOLD, outline=INK, width=8)
                pen.rect((490 - 45 * s, 180 - 55 * s, 490 - 15 * s, 180 + 55 * s), fill=INK)
                pen.rect((490 + 15 * s, 180 - 55 * s, 490 + 45 * s, 180 + 55 * s), fill=INK)
            chip(pen, (40, 40, 300, 130), "잠깐", 56, INK, GOLD)
            return
        lx = -gap
        pen.rect((70 + lx, 160, 440 + lx, 600), fill=PAPER, outline=INK, width=8)
        rows = min(5, int((t - beats[1]) / .35) + 1)
        tip = (100 + lx, 200)
        for n in range(rows):
            w = 280 * ease((t - beats[1] - n * .35) / .3)
            y = 210 + n * 80
            pen.rect((100 + lx, y, 100 + lx + w, y + 18), fill=INK)
            tip = (100 + lx + w, y)
        wig = math.sin(t * 14) * 8
        pen.line([(tip[0] + 10, tip[1] - 10 + wig), (tip[0] + 80, tip[1] - 90 + wig)], GOLD, 18)
        chip(pen, (60 + lx, 630, 450 + lx, 720), "생각 적기", 52, INK, GOLD)
        if t >= beats[2]:
            rx = gap
            gear(pen, 640 + rx, 300, 120, 9, t * 2.5, GOLD)
            gear(pen, 820 + rx, 460, 95, 7, -t * 3.2 + .3, PANEL)
            chip(pen, (530 + rx, 630, 920 + rx, 720), "돌아가게", 52, GOLD, INK)
        if t >= beats[3] + .3:
            chip(pen, (230, 40, 750, 130), "완전히 다른 일", 56, PAPER, INK, line=INK)
    return paint


def p7_scale(stage, scene):
    """7장 9컷: 큰 저울. 왼쪽 접시에 메모 종이가 다닥다닥 쌓이며 달 수가 오르고 저울이 그쪽으로 기운다. 오른쪽 「뒤의 일」 접시는 비어 점선으로 떠오른다. 「열심히」에 왼쪽 더미에 별이 붙는다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pile = min(9, int((t - s0) / .3) + 2)
        tilt = .04 * pile
        pen.rect((470, 200, 510, 700), fill=INK)
        pen.round((330, 700, 650, 750), 20, fill=INK)
        months = min(6, 1 + int((t - s0) / .5))
        pen.round((380, 60, 600, 180), 26, fill=INK)
        pen.text((490, 120), f"{months}달", 72, GOLD, "serif")
        L, R = 320, 320
        lx, ly = 490 - math.cos(tilt) * L, 220 + math.sin(tilt) * L
        rx, ry = 490 + math.cos(tilt) * R, 220 - math.sin(tilt) * R
        pen.line([(lx, ly), (rx, ry)], INK, 20)
        pen.oval((470, 200, 510, 240), fill=GOLD)
        for (x, y), full in (((lx, ly), True), ((rx, ry), False)):
            py = y + 260
            pen.line([(x, y), (x, py if full else py - 200)], INK, 8)
            pen.round((x - 150, py, x + 150, py + 40), 20, fill=GOLD if full else PAPER, outline=INK, width=8)
        px, py = lx, ly + 260
        for n in range(pile):
            y = py - (n + 1) * 34
            jig = ((n * 37) % 30) - 15
            pen.rect((px - 120 + jig, y, px + 120 + jig, y + 30), fill=PAPER if n % 3 else PANEL, outline=INK, width=7)
        if t >= beats[1]:
            chip(pen, (px - 140, py + 60, px + 140, py + 150), "앞의 일", 52, INK, GOLD)
        qx, qy = rx, ry + 260
        pen.round((qx - 120, qy - 200, qx + 120, qy - 10), 20, outline=MUTE, width=7)
        pen.text((qx, qy - 105), "뒤의 일", 44, MUTE)
        if t >= beats[2]:
            for n, (dx, dy) in enumerate(((-150, -pile * 34 - 40), (130, -pile * 34 - 10), (0, -pile * 34 - 80))):
                s = ease((t - beats[2] - n * .15) / .3)
                if s > 0:
                    r = 40 * s * (.85 + .15 * math.sin(t * 8 + n))
                    x, y = px + dx, py + dy
                    pen.poly([(x, y - r), (x + r * .3, y - r * .3), (x + r, y), (x + r * .3, y + r * .3), (x, y + r), (x - r * .3, y + r * .3), (x - r, y), (x - r * .3, y - r * .3)], GOLD)
    return paint


def p7_drawer(stage, scene):
    """7장 10컷: 화면 가득 메모 한 장이 접히며 금빛 씨앗이 된다. 「서랍」에 책상이 아래서 올라오고 씨앗이 열린 서랍에 떨어지고 서랍이 닫힌다. 날짜가 1일→100일로 넘어가도, 「싹」 자리엔 빈 점선만 남는다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    shut = beats[2] + 1.0

    def paint(d, t):
        pen = Pen(d)
        up = ease((t - beats[2] + .2) / .6)
        morph = ease((t - beats[1]) / .6)
        if up < 1:
            oy = -up * 760
            w = 380 * (1 - morph) + 10
            h = 300 * (1 - morph) + 10
            if morph < 1:
                pen.rect((490 - w, 380 - h + oy, 490 + w, 380 + h + oy), fill=PAPER, outline=INK, width=10)
                for n in range(3):
                    pen.rect((490 - w + 60, 300 + n * 70 + oy, 490 - w + 60 + (2 * w - 120) * (1 - morph), 316 + n * 70 + oy), fill=MUTE) if w > 100 else None
                pen.text((490, 200 + oy), "메모", int(110 * (1 - morph) + 10), INK, "serif") if morph < .7 else None
            if morph > 0:
                r = 150 * morph
                pen.oval((490 - r * .7, 380 - r + oy, 490 + r * .7, 380 + r + oy), fill=GOLD, outline=INK, width=10)
                pen.text((490, 380 + 210 * morph + oy), "씨앗", int(40 + 40 * morph), INK, "serif") if morph > .5 and up <= 0 else None
        if up <= 0:
            return
        dy = (1 - up) * 760
        pen.rect((60, 330 + dy, 920, 380 + dy), fill=INK)
        pen.rect((90, 380 + dy, 890, 742 + dy), fill=PANEL, outline=INK, width=10)
        slide = ease((t - shut) / .5)
        out = 260 * (1 - slide)
        pen.rect((180 - out * .2, 430 + dy, 800 + out * .2, 640 + dy + out * .3), fill=PAPER, outline=INK, width=10)
        pen.round((420, 520 + dy + out * .3, 560, 560 + dy + out * .3), 18, fill=INK)
        if t >= beats[2] and slide < 1:
            f = min(1, (t - beats[2]) / .8)
            sy = 80 + 500 * f * f
            pen.oval((440, sy, 540, sy + 130), fill=GOLD, outline=INK, width=8)
        if t >= shut + .4:
            day = min(100, int(1 + (t - shut - .4) * 60))
            chip(pen, (60, 40, 400, 150), f"{day}일째", 64, INK, GOLD)
        if t >= beats[3]:
            p = ease((t - beats[3]) / .5)
            pen.round((620, 160 - 10, 700, 330), 30, outline=MUTE, width=7)
            pen.oval((520, 130, 650, 210), outline=MUTE, width=7)
            pen.oval((670, 110, 800, 190), outline=MUTE, width=7)
            if p >= 1:
                chip(pen, (480, 30, 900, 110), "싹이 안 남", 52, PAPER, INK, line=INK)
        if t >= shut + .9:
            z = int((t - shut) * 2) % 3
            pen.text((830, 520 + dy), "z" * (z + 1), 52, MUTE, "serif")
    return paint


def p7_grow(stage, scene):
    """7장 11컷: 화면 아래 절반 흙 단면. 「땅에」 씨앗이 구멍에 떨어져 덮이고, 「물을」 물뿌리개가 기울어 물줄기가 쏟아지고, 「키워야」 싹이 쑥쑥 자라 큰 잎을 펴고 금빛으로 빛난다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 420, 960, 742), fill=PANEL, outline=INK, width=8)
        pen.rect((20, 400, 960, 430), fill=MUTE)
        for n in range(9):
            x, y = 70 + (n * 113) % 860, 520 + (n * 71) % 190
            pen.oval((x, y, x + 34, y + 26), fill=MUTE)
        f = min(1, max(0, (t - s0) / .5))
        sy = 120 + 420 * f * f
        pen.oval((425, sy, 535, sy + 120), fill=GOLD, outline=INK, width=8)
        cover = ease((t - s0 - .5) / .4)
        if cover > 0:
            pen.poly([(380, 440), (580, 440), (480, 440 - 50 * cover)], MUTE)
        chips = [("① 심기", beats[0]), ("② 물", beats[1]), ("③ 키우기", beats[2])]
        for n, (name, when) in enumerate(chips):
            if t >= when + .2:
                chip(pen, (30, 30 + n * 110, 330, 120 + n * 110), name, 52, GOLD if n == 2 else INK, INK if n == 2 else GOLD)
        if t >= beats[1]:
            tip = ease((t - beats[1]) / .35)
            ang = -.6 * tip
            cx, cy = 820, 140
            pen.round((cx - 90, cy - 70, cx + 90, cy + 70), 30, fill=GOLD, outline=INK, width=8)
            ex, ey = cx - 90 - 130 * math.cos(ang), cy - 130 * math.sin(ang) * -1 + 40 * tip
            pen.line([(cx - 80, cy + 10), (ex, ey)], INK, 20)
            if tip >= 1 and t < beats[2] + .6:
                for n in range(5):
                    p = (t * 2.5 + n * .2) % 1
                    x, y = ex - 20 - n * 18, ey + 20 + p * (420 - ey)
                    pen.line([(x, y), (x - 6, y + 40)], (90, 140, 200), 9)
        if t >= beats[2]:
            g = ease((t - beats[2]) / .9)
            top = 440 - 360 * g
            pen.line([(480, 440), (480 + 10 * math.sin(t * 3), top)], (70, 120, 60), 16)
            for n, (side, y) in enumerate(((-1, 330), (1, 250), (-1, 170))):
                if top < y:
                    s = ease((t - beats[2] - .3 - n * .2) / .4)
                    w = 140 * s
                    x = 480 + side * (w / 2 + 6)
                    pen.oval((x - w / 2, y - 40 * s, x + w / 2, y + 40 * s), fill=(90, 150, 70), outline=INK, width=7)
            if g >= 1:
                for a in range(8):
                    ang = a * math.pi / 4 + t
                    r0, r1 = 120, 150 + 15 * math.sin(t * 9)
                    pen.line([(480 + math.cos(ang) * r0, 120 + math.sin(ang) * r0), (480 + math.cos(ang) * r1, 120 + math.sin(ang) * r1)], GOLD, 9)
    return paint


ARTS = {"p7_crank": p7_crank, "p7_server": p7_server, "p7_keys": p7_keys, "p7_courier": p7_courier, "p7_conveyor": p7_conveyor, "p7_collapse": p7_collapse,
        "p7_hand": p7_hand, "p7_split": p7_split, "p7_scale": p7_scale, "p7_drawer": p7_drawer, "p7_grow": p7_grow}
