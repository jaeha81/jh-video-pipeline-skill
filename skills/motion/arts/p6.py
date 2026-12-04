from skills.motion.notebook import GOLD, INK, MUTE, PANEL, PAPER, Pen, chip, ease, split_cell, star, tlen
import math

# 6문단(오른쪽은 비었다) 그림 장면 11개. 좌표는 Pen 1배(폭 980 · 높이 762).


def person(pen, x, base, h, helmet=False, color=INK):
    """서 있는 사람(몸통 + 머리). 머리 위 y 를 돌려준다."""
    pen.round((x - 85, base - h, x + 85, base), 42, fill=color, outline=PAPER, width=7)
    head = base - h - 14
    pen.oval((x - 60, head - 120, x + 60, head), fill=color, outline=PAPER, width=7)
    if helmet:
        pen.draw.chord(pen._box((x - 74, head - 146, x + 74, head - 28)), 180, 360, fill=GOLD, outline=INK, width=14)
        pen.rect((x - 92, head - 94, x + 92, head - 78), fill=GOLD)
    return head - 120


def turned(cx, cy, w, h, a):
    """가운데 (cx,cy) 기준으로 a(라디안) 돌린 네모의 네 꼭짓점."""
    c, s = math.cos(a), math.sin(a)
    return [(cx + dx * c - dy * s, cy + dx * s + dy * c) for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def slab(pen, pts, fill, label=None, size=52, color=INK):
    pen.poly(pts, fill)
    pen.line(pts + [pts[0]], INK, 8)
    if label:
        cx, cy = sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4
        pen.text((cx, cy), label, size, color)


def dashed(pen, box, color, width=8, dash=34):
    x0, y0, x1, y1 = box
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / (dash * 2)))
        for k in range(n):
            p, q = k / n, (k + .5) / n
            pen.line([(a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p), (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)], color, width)


def p6_scale(stage, scene):
    """1컷: 큰 저울이 떨어져 흔들리고 양쪽 접시에 「왼쪽」「오른쪽」이 올라 비교가 시작된다."""
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        drop = (1 - ease((t - s0) / .35)) * -260
        pen.round((300, 690, 680, 744), 20, fill=INK)
        pen.rect((470, 300 + drop, 510, 700), fill=INK)
        a = .22 * math.sin((t - s0) * 4.2) * math.exp(-(t - s0) * .7)
        cx, cy, half = 490, 290 + drop, 300
        ends = [(cx - half * math.cos(a), cy - half * math.sin(a)), (cx + half * math.cos(a), cy + half * math.sin(a))]
        pen.line(ends, INK, 16)
        pen.oval((cx - 34, cy - 34, cx + 34, cy + 34), fill=GOLD, outline=INK, width=8)
        for n, ((ex, ey), label) in enumerate(zip(ends, ("왼쪽", "오른쪽"))):
            py = ey + 230
            pen.line([(ex, ey), (ex - 130, py)], INK, 7)
            pen.line([(ex, ey), (ex + 130, py)], INK, 7)
            pen.draw.chord(pen._box((ex - 165, py - 70, ex + 165, py + 110)), 0, 180, fill=GOLD if n == 0 else PANEL, outline=INK, width=14)
            when = s0 + .35 + n * .4
            if t >= when:
                lift = (1 - ease((t - when) / .3)) * 120
                chip(pen, (ex - 115, py - 90 - lift, ex + 115, py - 10 - lift), label, 50, INK, GOLD if n == 0 else PAPER)
    return paint


def p6_split(stage, scene):
    """2컷(넓은 화면): 왼쪽 칸에 써 놓은 문서 4장이 하나씩 떨어져 쌓이고, 오른쪽 칸은 막이 걷히자 텅 비어 있고 걸레질에 반짝인다."""
    beats = stage.times(scene["items"])
    labels = [split_cell(x)[0] for x in scene["items"]]
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.round((10, 10, 482, 470), 26, fill=PANEL, outline=INK, width=8)
        chip(pen, (30, 24, 290, 96), labels[0], 44, INK, GOLD)
        if t < beats[1]:
            p = (t - s0) / max(.1, beats[1] - s0)
            x = 50 + 380 * p
            pen.line([(50, 150), (x, 150 + 10 * math.sin(p * 30))], MUTE, 8)
            pen.poly([(x, 150), (x + 26, 104), (x + 56, 120), (x + 30, 166)], GOLD)
        for n in range(4):
            when = beats[1 + n]
            if t < when:
                continue
            p = ease((t - when) / .35)
            y = 112 + n * 88 - (1 - p) * 220
            bob = 4 * math.sin(t * 2 + n)
            pen.round((30 + bob, y, 462 + bob, y + 78), 16, fill=PAPER, outline=INK, width=7)
            pen.rect((46 + bob, y + 12, 82 + bob, y + 66), fill=GOLD, outline=INK, width=4)
            pen.text((100 + bob, y + 39), labels[1 + n], 44, INK, anchor="lm")
        pen.round((498, 10, 970, 470), 26, fill=PAPER, outline=INK, width=8)
        right = beats[5]
        lift = ease((t - right) / .6) if t >= right else 0
        if lift > 0:
            chip(pen, (518, 24, 820, 96), labels[5], 44, GOLD, INK)
            dashed(pen, (540, 120, 928, 440), MUTE, 7)
        if t >= right + .7 and t < beats[6]:
            k = t - right
            sx, sy = 734 + 140 * math.sin(k * 1.9), 280 + 70 * math.cos(k * 2.6)
            pen.oval((sx - 90, sy - 90, sx + 90, sy + 90), outline=GOLD, width=10)
        if t >= beats[6]:
            q = ease((t - beats[6]) / .3)
            pen.text((734, 280), labels[6], int(48 + 24 * q), MUTE, "serif")
        if t >= beats[7]:
            w = ease((t - beats[7]) / .9)
            x = 520 + 430 * w
            if w < 1:
                pen.rect((x - 10, 110, x + 10, 450), fill=GOLD)
                pen.rect((x - 40, 100, x + 40, 120), fill=INK)
            for n, (px, py) in enumerate(((600, 170), (880, 200), (620, 400), (870, 400))):
                if px < x:
                    star(pen, px, py, 30 + 12 * math.sin(t * 6 + n), GOLD)
            if w >= 1:
                chip(pen, (580, 372, 890, 448), "아주 깨끗", 44, INK, GOLD)
        if lift < 1:
            bottom = 10 + 460 * (1 - lift)
            pen.round((498, 10, 970, max(40, bottom)), 26, fill=INK)
            if lift == 0:
                pen.text((734, 240 + 10 * math.sin(t * 2)), "?", 150, GOLD, "serif")
    return paint


def p6_checklist(stage, scene):
    """3컷: 화면 가득 확인표. 지휘자·수익에 체크가 들어가고, 표가 위로 밀려 「돌아가는 것」 빈칸이 금테에 갇힌다. 아래 톱니는 점선 유령뿐."""
    beats = stage.times(scene["items"])

    def check(pen, y, when, t):
        p = ease((t - when) / .35)
        if p <= 0:
            return
        pts = [(132, y), (172, y + 40), (232, y - 52)]
        if p < .5:
            q = p / .5
            pen.line([pts[0], (pts[0][0] + 40 * q, y + 40 * q)], GOLD, 18)
        else:
            q = (p - .5) / .5
            pen.line([pts[0], pts[1], (172 + 60 * q, y + 40 - 92 * q)], GOLD, 18)

    def paint(d, t):
        pen = Pen(d)
        off = 300 * ease((t - beats[3]) / .6)
        pen.round((60, 20 - off, 920, 1200 - off), 30, fill=PAPER, outline=INK, width=10)
        chip(pen, (90, 40 - off, 290, 116 - off), "문서", 50, INK, GOLD)
        rows = (("지휘자", 220, beats[1]), ("수익", 430, beats[2]), ("돌아가는 것", 640, None))
        for name, wy, when in rows:
            y = wy - off
            pen.round((116, y - 60, 236, y + 60), 16, fill=PANEL, outline=INK, width=10)
            pen.text((290, y), name, 76, INK if when else MUTE, "serif", anchor="lm")
            if when is not None:
                check(pen, y, when, t)
        y3 = 640 - off
        if t >= beats[4]:
            r = 110 * ease((t - beats[4]) / .3) + 6 * math.sin(t * 7)
            pen.oval((176 - r, y3 - r, 176 + r, y3 + r), outline=GOLD, width=12)
            chip(pen, (700, y3 - 150, 900, y3 - 80), "딱 하나", 44, GOLD, INK)
        if t >= beats[5]:
            gx, gy, r = 300, 610, 110 * (.6 + .4 * ease((t - beats[5]) / .4))
            for k in range(8):
                a = k * math.pi / 4
                pen.line([(gx + math.cos(a) * r, gy + math.sin(a) * r), (gx + math.cos(a) * (r + 40), gy + math.sin(a) * (r + 40))], MUTE, 16)
            pen.oval((gx - r, gy - r, gx + r, gy + r), outline=MUTE, width=10)
            pen.oval((gx - 30, gy - 30, gx + 30, gy + 30), outline=MUTE, width=8)
            if t >= beats[5] + .6:
                chip(pen, (520, 570, 800, 660), "없음", 60, INK, GOLD)
    return paint


def p6_blind(stage, scene):
    """4컷: 얼굴을 크게 당겨 웃는 눈(^ ^)과 「하하」가 튀다가, 문서 한 장이 날아와 두 눈을 가리고 물음표가 뜬다."""
    beats = stage.times(scene["items"])
    beats[2] = min(stage.seconds - .4, max(beats[2], (stage.at("못 봤어요") or 0) - .08))
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        shake = 6 * math.sin(t * 16) if t < beats[1] else 0
        pen.oval((150, 110 + shake, 830, 770 + shake), fill=INK)
        pen.rect((360, 690, 620, 762), fill=INK)
        if t < beats[1]:
            for ex in (340, 640):
                pen.line([(ex - 70, 380 + shake), (ex, 320 + shake), (ex + 70, 380 + shake)], PAPER, 16)
            m = 80 + 40 * abs(math.sin(t * 9))
            pen.draw.chord(pen._box((330, 470 + shake, 650, 470 + m * 2 + shake)), 0, 180, fill=PAPER)
            for n, box in enumerate(((20, 30, 230, 122), (750, 30, 960, 122))):
                when = s0 + .1 + n * .35
                if t >= when:
                    lift = (1 - ease((t - when) / .25)) * 50
                    chip(pen, (box[0], box[1] + lift, box[2], box[3] + lift), "하하", 56, GOLD, INK)
        else:
            for ex in (340, 640):
                pen.oval((ex - 60, 300, ex + 60, 420), fill=PAPER)
            pen.line([(390, 560), (590, 560)], PAPER, 14)
            p = ease((t - beats[1]) / .35)
            x = -820 + 920 * p
            pen.round((x, 250, x + 800, 450), 18, fill=PANEL, outline=INK, width=8)
            pen.text((x + 400, 330), "문서", 72, INK, "serif")
            for k in range(3):
                pen.rect((x + 120 + k * 200, 400, x + 260 + k * 200, 414), fill=MUTE)
        if t >= beats[2]:
            for n, cx in enumerate((110, 870)):
                bob = 10 * math.sin(t * 6 + n * 2)
                pen.text((cx, 90 + bob), "?", 110, GOLD, "serif")
    return paint


def p6_pile(stage, scene):
    """5컷: 문서 더미가 쑥쑥 쌓일수록 옆 진행 막대도 차오르다가, 끝에 「착각」 딱지가 덮인다."""
    beats = stage.times(scene["items"])
    beats[2] = min(stage.seconds - .5, max(beats[2], (stage.at("알았거든요") or 0) - .08))
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 720, 960, 736), fill=INK)
        sheets = min(15, 3 + int((t - s0) * 6))
        for n in range(sheets):
            y, shift = 690 - n * 36, ((n * 53) % 70) - 35
            pen.round((70 + shift, y - 30, 500 + shift, y + 4), 8, fill=GOLD if n == sheets - 1 else (PANEL if n % 2 else PAPER), outline=INK, width=7)
        chip(pen, (90, 40, 330, 120), "문서", 52, INK, GOLD)
        pen.text((420, 80), f"{sheets}장", 64, INK, "serif")
        fill = sheets / 15 * .5
        if t >= beats[1]:
            fill = .5 + .45 * ease((t - beats[1]) / .8)
        top = 720 - 560 * fill
        pen.round((620, 150, 880, 720), 24, fill=PAPER, outline=INK, width=10)
        pen.round((636, top, 864, 704), 16, fill=GOLD)
        pen.text((750, min(660, top + 50)), f"{round(fill * 100)}%", 60, INK, "serif")
        chip(pen, (620, 50, 880, 130), "진행", 52, INK, PAPER)
        if t >= beats[2]:
            s = 1 + .6 * (1 - ease((t - beats[2]) / .25))
            w, h = 200 * s, 70 * s
            chip(pen, (750 - w, 400 - h, 750 + w, 400 + h), "착각", int(80 * s), INK, GOLD)
    return paint


def p6_ruler(stage, scene):
    """6컷: 맨 위 「기준」 자리는 점선 빈칸이라 흔들리고, 「?」 상자들이 떨어져 비뚤게 쌓이다 맨 위가 넘어진다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    lands = ((250, 635, 0), (400, 465, .05), (530, 295, -.06))
    drops = [beats[1] + .8, beats[2], beats[2] + .55]
    topple = beats[2] + 1.5

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 720, 960, 736), fill=INK)
        jolt = 12 * math.sin(t * 40) if 0 <= t - beats[1] < .45 else 0
        draw = ease((t - s0) / 1.0)
        dashed(pen, (60 + jolt, 50, 60 + jolt + 860 * max(.05, draw), 190), INK, 9)
        pen.text((380 + jolt, 120), "기준", 80, MUTE, "serif")
        if t >= beats[1]:
            s = 1 + .5 * (1 - ease((t - beats[1]) / .25))
            chip(pen, (760 - 110 * s, 160 - 46 * s, 760 + 110 * s, 160 + 46 * s), "없음", int(56 * s), INK, GOLD)
        for n, ((cx, cy, a), when) in enumerate(zip(lands, drops)):
            if t < when:
                continue
            p = min(1, (t - when) / .4)
            y = cy - 900 * (1 - p) ** 2
            if p >= 1:
                y -= 20 * abs(math.sin((t - when - .4) * 9)) * max(0, 1 - (t - when - .4) * 3)
            x, ang = cx, a
            if n == 2 and t >= topple:
                q = ease((t - topple) / .7)
                x, y, ang = cx + 300 * q, y + 340 * q ** 2, a + 1.4 * q
            fill, color = (INK, GOLD) if n % 2 == 0 else (PANEL, INK)
            slab(pen, turned(x, y, 280, 170, ang), fill, "?", 100, color)
    return paint


def p6_build(stage, scene):
    """7컷: 크레인 갈고리가 오가며 기초 → 골조 → 마감 순서로 집이 아래부터 올라간다."""
    beats = stage.times(scene["items"])
    beats[4] = min(stage.seconds - .8, max(beats[4], (stage.at("마감") or 0) - .08))

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 700, 960, 716), fill=INK)
        pen.rect((870, 60, 900, 700), fill=INK)
        pen.rect((300, 50, 960, 84), fill=INK)
        targets = [(900, 0, 760)]
        for k, when in enumerate(beats[2:]):
            if t >= when - .5:
                targets.append((430, when - .5, (600, 400, 260)[k]))
        hx, _, hy = targets[-1]
        if len(targets) > 1:
            px, since = targets[-2][0], targets[-1][1]
            hx = px + (targets[-1][0] - px) * ease((t - since) / .5)
        hx += 14 * math.sin(t * 3)
        hy = min(hy, 520) + 20 * math.sin(t * 2.2)
        pen.rect((hx - 40, 76, hx + 40, 100), fill=GOLD)
        pen.line([(hx, 100), (hx, hy - 30)], INK, 7)
        pen.line([(hx - 20, hy - 30), (hx, hy), (hx + 20, hy - 30)], INK, 9)
        if t < beats[4] and t >= beats[1]:
            s = 1 + .5 * (1 - ease((t - beats[1]) / .25))
            chip(pen, (60, 120, 60 + 330 * s, 120 + 90 * s), "고민 없음", int(52 * s), GOLD, INK)
        if t < beats[2]:
            for k in range(3):
                pen.text((200 + k * 230, 640), str(k + 1), 80, MUTE, "serif")
            return
        p = ease((t - beats[2]) / .4)
        pen.rect((80, 700 - 90 * p, 780, 700), fill=PANEL, outline=INK, width=8)
        if t >= beats[4]:
            q = ease((t - beats[4]) / .45)
            pen.rect((100, 610 - 280 * q, 760, 610), fill=PAPER, outline=INK, width=8)
            for wx in (170, 600):
                if q >= 1:
                    pen.rect((wx, 410, wx + 90, 500), fill=GOLD, outline=INK, width=7)
            if q >= 1:
                pen.poly([(60, 340), (430, 150), (800, 340)], INK)
                chip(pen, (330, 420, 530, 500), "마감", 52, GOLD, INK)
        if t >= beats[3]:
            q = ease((t - beats[3]) / .4)
            top = 610 - 280 * q
            for cx in (110, 320, 540, 750):
                pen.rect((cx - 14, top, cx + 14, 610), fill=INK)
            pen.rect((96, top, 764, top + 20), fill=INK)
            if t < beats[4]:
                chip(pen, (340, 440, 520, 520), "골조", 52, INK, GOLD)
        pen.text((430, 655), "기초", 52, INK)
    return paint


def p6_wreck(stage, scene):
    """8컷: 지붕이 아래·기초가 위인 거꾸로 탑이 흔들리고, 철거 쇳덩이가 날아와 부숴 조각이 흩어진다."""
    beats = stage.times(scene["items"])
    hit = beats[2] + .3
    blocks = (("마감", PAPER, INK, 635, (-220, -500, 1.5)), ("지붕", GOLD, INK, 465, (260, -700, -2.0)), ("기초", INK, GOLD, 295, (420, -900, 2.6)))

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 720, 960, 736), fill=INK)
        wob = .05 * math.sin(t * 9) * (1 if t >= beats[1] else .3)
        for n, (name, fill, color, cy, (vx, vy, w)) in enumerate(blocks):
            cx = 600 - (cy - 635) * math.sin(wob)
            ang = wob
            if t >= hit:
                k = t - hit
                cx, cy = cx + vx * k, min(cy + vy * k + 1500 * k * k, 635)
                ang = wob + w * min(k, .5)
            slab(pen, turned(min(max(cx, 420), 770), cy, 340, 170, ang), fill, name, 60, color)
        if t >= beats[1] and t < hit + .3:
            chip(pen, (560, 40, 940, 130), "틀린 순서", 52, INK, GOLD)
        a = -.5 + .04 * math.sin(t * 3)
        if t >= beats[2]:
            a = -.5 + .75 * ease((t - beats[2]) / .3)
            if t >= hit:
                a = .25 - .4 * ease((t - hit) / .6)
        bx, by = 300 + 420 * math.sin(a), 20 + 420 * math.cos(a)
        pen.line([(300, 0), (bx, by)], INK, 8)
        pen.oval((bx - 80, by - 80, bx + 80, by + 80), fill=INK, outline=GOLD, width=8)
        if t >= hit + .5:
            chip(pen, (40, 600, 330, 700), "다시 부숨", 52, GOLD, INK)
    return paint


def p6_gauge(stage, scene):
    """9컷: 화면 가득 「현장 감」 계기판 바늘이 19년 끝에서 떨다가, 모니터 틀이 둘러싸자 바늘이 0으로 뚝 떨어진다."""
    beats = stage.times(scene["items"])

    def paint(d, t):
        pen = Pen(d)
        cx, cy, r = 490, 560, 360
        pen.draw.arc(pen._box((cx - r, cy - r, cx + r, cy + r)), 180, 300, fill=MUTE, width=80)
        pen.draw.arc(pen._box((cx - r, cy - r, cx + r, cy + r)), 300, 360, fill=GOLD, width=80)
        for k in range(7):
            a = math.pi + k * math.pi / 6
            pen.line([(cx + math.cos(a) * (r - 60), cy + math.sin(a) * (r - 60)), (cx + math.cos(a) * (r - 100), cy + math.sin(a) * (r - 100))], INK, 9)
        pen.text((cx - r + 40, cy + 50), "0", 56, INK, "serif")
        pen.text((cx + r - 50, cy + 50), "19년", 48, INK)
        ang = 335 + 4 * math.sin(t * 11)
        if t >= beats[2]:
            k = t - beats[2]
            ang = 335 - 150 * ease(k / .35) + 18 * math.sin(k * 14) * math.exp(-k * 4) * (k > .35)
        a = math.radians(ang)
        pen.line([(cx, cy), (cx + math.cos(a) * 300, cy + math.sin(a) * 300)], INK, 18)
        pen.oval((cx - 44, cy - 44, cx + 44, cy + 44), fill=GOLD, outline=INK, width=9)
        if t >= beats[2] + .4:
            chip(pen, (300, 610, 680, 700), "작동 안 함", 52, INK, GOLD)
        else:
            pen.text((cx, 655), "현장 감", 60, INK, "serif")
        if t >= beats[1]:
            q = ease((t - beats[1]) / .4)
            w = 44 * q
            m = 140 * (1 - q)
            pen.round((10 - m, 10 - m, 970 + m, 740 + m), 30, outline=INK, width=w)
            if q > .9:
                pen.rect((420, 740, 560, 762), fill=INK)
            chip(pen, (360, 34, 620, 114), "화면 앞", 52, GOLD, INK)
    return paint


def p6_float(stage, scene):
    """10컷: 공중에 지붕 그림·소파·초대장이 차례로 떠오른 뒤, 카메라가 아래로 내려가면 땅에서는 아직 삽질 중이다."""
    beats = stage.times(scene["items"])
    pan = beats[3]

    def paint(d, t):
        pen = Pen(d)
        off = 500 * ease((t - pan) / .8)
        bob = lambda k: 8 * math.sin(t * 2 + k) - off
        y = bob(0)
        pen.round((90, 40 + y, 890, 290 + y), 20, fill=PAPER, outline=INK, width=8)
        w = ease((t - beats[0]) / 1.0)
        pts = [(200, 260 + y), (490, 90 + y), (780, 260 + y)]
        if w < .5:
            q = w / .5
            pen.line([pts[0], (200 + 290 * q, 260 - 170 * q + y)], INK, 12)
        else:
            q = (w - .5) / .5
            pen.line([pts[0], pts[1], (490 + 290 * q, 90 + 170 * q + y)], INK, 12)
        chip(pen, (40, 20 + y, 300, 100 + y), "지붕 그림", 46, GOLD, INK)
        if t >= beats[1]:
            p = ease((t - beats[1]) / .4)
            y = bob(1) + (1 - p) * 120
            pen.rect((170, 320 + y, 560, 390 + y), fill=GOLD, outline=INK, width=8)
            pen.rect((150, 380 + y, 580, 470 + y), fill=GOLD, outline=INK, width=8)
            pen.rect((640, 340 + y, 652, 480 + y), fill=INK)
            lit = t >= beats[1] + 1.0
            pen.poly([(590, 350 + y), (610, 300 + y), (680, 300 + y), (700, 350 + y)], GOLD if lit else PANEL)
            if lit:
                for k in range(3):
                    pen.line([(645 + (k - 1) * 40, 360 + y), (645 + (k - 1) * 70, 400 + y)], GOLD, 8)
            chip(pen, (700, 400 + y, 960, 480 + y), "인테리어", 46, INK, GOLD)
        if t >= beats[2]:
            p = ease((t - beats[2]) / .45)
            x, y = (1 - p) * 700, bob(2)
            pen.rect((250 + x, 520 + y, 730 + x, 690 + y), fill=PAPER, outline=INK, width=8)
            pen.line([(250 + x, 520 + y), (490 + x, 600 + y), (730 + x, 520 + y)], INK, 7)
            pen.text((490 + x, 640 + y), "집들이", 60, INK, "serif")
            if t >= beats[2] + .9:
                for n, (sx, sy) in enumerate(((230, 520), (750, 540), (760, 680))):
                    star(pen, sx + x, sy + y, 26 + 10 * math.sin(t * 6 + n), GOLD)
        g = 1000 - off
        if g > 762:
            return
        pen.rect((20, g + 16, 960, g + 400), fill=PANEL)
        pen.rect((20, g, 960, g + 16), fill=INK)
        dig = max(0, t - pan - .6)
        depth = 40 + min(120, dig * 70)
        pen.oval((440, g - 10, 700, g + 2 * depth), fill=INK)
        pile = min(110, 30 + dig * 55)
        pen.poly([(740, g), (850, g - pile), (960, g)], MUTE)
        person(pen, 300, g, 160)
        swing = math.sin(dig * 5) * 40 if dig > 0 else 0
        pen.line([(360, g - 120), (520 + swing, g + 30)], GOLD, 12)
        pen.rect((500 + swing, g + 20, 560 + swing, g + 60), fill=GOLD)
        if dig > 0:
            k = (dig * 1.6) % 1
            for n in range(3):
                pen.oval((560 + k * 220 + n * 30 - 12, g - 160 * math.sin(k * math.pi) - n * 20 - 12, 560 + k * 220 + n * 30 + 12, g - 160 * math.sin(k * math.pi) - n * 20 + 12), fill=MUTE)
        if t >= pan + 1.2:
            chip(pen, (560, g - 260, 940, g - 176), "아직 파는 중", 52, INK, GOLD)
    return paint


def p6_mirror(stage, scene):
    """11컷: 안전모 쓴 감독이 지붕부터 얹는 일꾼에게 큰 말풍선으로 잔소리하는데, 「그게」에 일꾼 머리에도 같은 안전모가 내려앉고 「나」 딱지가 붙는다."""
    beats = stage.times(scene["items"])
    s0 = stage.start

    def paint(d, t):
        pen = Pen(d)
        pen.rect((20, 720, 960, 736), fill=INK)
        person(pen, 200, 720, 300, helmet=True)
        point = 6 * math.sin(t * 12) if t >= beats[1] else 0
        pen.line([(280, 520), (430, 470 + point)], INK, 16)
        hop = abs(math.sin(t * 5)) * 16 if t < beats[2] else 0
        top = person(pen, 700, 720 - hop, 260)
        if t >= s0 + .7:
            p = min(1, (t - s0 - .7) / .35)
            y = 720 - 900 * (1 - p) ** 2
            pen.poly([(800, y), (880, y - 130), (960, y)], GOLD)
            pen.line([(800, y), (880, y - 130), (960, y), (800, y)], INK, 7)
        if s0 + 1.4 <= t < beats[1]:
            chip(pen, (560, 120, 840, 200), "지붕 먼저", 48, PANEL, INK)
        if t >= beats[1]:
            s = 1 + .3 * (1 - ease((t - beats[1]) / .3))
            jit = 5 * math.sin(t * 30) if t >= beats[1] + .7 else 0
            pen.poly([(220 + jit, 248), (330 + jit, 248), (240, 285)], PAPER)  # 꼬리가 아래 인물 모자에 안 닿게
            pen.round((40 + jit, 40, 40 + 520 * s + jit, 40 + 210 * s), 40, fill=PAPER, outline=INK, width=8)
            pen.text((40 + 260 * s + jit, 40 + 105 * s), "순서부터!" if t < beats[1] + .7 else "기초부터!", int(70 * s), INK, "serif")
        if t >= beats[2]:
            p = min(1, (t - beats[2]) / .3)
            hy = top + 120 - (1 - p) ** 2 * 500
            head = hy
            pen.draw.chord(pen._box((700 - 74, head - 146, 700 + 74, head - 28)), 180, 360, fill=GOLD, outline=INK, width=14)
            pen.rect((700 - 92, head - 94, 700 + 92, head - 78), fill=GOLD)
            if t >= beats[2] + .3:
                s = 1 + .5 * (1 - ease((t - beats[2] - .3) / .25))
                chip(pen, (700 - 70 * s, 120 - 60 * s, 700 + 70 * s, 120 + 60 * s), "나", int(90 * s), INK, GOLD, "serif")
    return paint


ARTS = {"p6_scale": p6_scale, "p6_split": p6_split, "p6_checklist": p6_checklist, "p6_blind": p6_blind, "p6_pile": p6_pile,
        "p6_ruler": p6_ruler, "p6_build": p6_build, "p6_wreck": p6_wreck, "p6_gauge": p6_gauge, "p6_float": p6_float, "p6_mirror": p6_mirror}
