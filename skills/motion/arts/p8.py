from skills.motion.notebook import GOLD, INK, MUTE, PANEL, PAPER, Pen, chip, ease, star
"""8장 「까만 창」: 2025년이 저물고, Claude Code 까만 창에 「안녕」을 치고, 다음 편으로 넘어가는 장."""
import math


def turn(pts, cx, cy, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def p8_sunset(stage, scene):
    """8장 1컷(넓게): 지평선 아래로 해가 가라앉고, 옆 달력이 10월→11월→12월로 넘어간 뒤 「한 해 끝」 띠가 깔린다."""
    beats = stage.times(scene["items"])
    s0 = stage.start
    months = ("10월", "11월", "12월")

    def paint(d, t):
        pen = Pen(d)
        pen.round((0, 0, 980, 330), 30, fill=PANEL)
        sink = ease((t - s0) / 1.7)
        sy = 130 + 160 * sink
        reach = 150 - 50 * sink
        for a in range(10):
            ang = a * math.pi / 5 + t * .6
            pen.line([(620 + math.cos(ang) * 105, sy + math.sin(ang) * 105), (620 + math.cos(ang) * reach, sy + math.sin(ang) * reach)], GOLD, 10)
        pen.oval((540, sy - 80, 700, sy + 80), fill=GOLD, outline=INK, width=8)
        pen.rect((0, 290, 980, 390), fill=INK)
        dim = t >= beats[1]
        pen.text((240, 150), "2025년", 120, MUTE if dim else INK, "serif")
        pen.round((790, 24, 960, 270), 20, fill=PAPER, outline=INK, width=8)
        pen.rect((794, 28, 956, 92), fill=INK)
        pen.text((875, 60), "달력", 40, PAPER)
        k = max(0, min(2, int((t - s0 - .1) / .3)))
        drop = 1 - ease((t - s0 - .1 - k * .3) / .2)
        pen.text((875, 185 - drop * 40), months[k], 64, INK, "serif")
        if dim:
            p = ease((t - beats[1]) / .35)
            chip(pen, (40, 308, 40 + 330 * p, 382), "한 해 끝" if p > .7 else "", 48, GOLD, INK)  # 왼쪽 밖에서 잘려 들어오지 않게 제자리에서 늘어난다
    return paint


def p8_leftover(stage, scene):
    """8장 2컷: 바닥 세 칸에 문서가 한 장씩 쌓이고, 공구가 하나씩 꽂히고, 삽이 땅을 반만 판다."""
    beats = stage.times(scene["items"])

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 600, 980, 616), fill=INK)
        pen.rect((0, 616, 980, 762), fill=PANEL)
        for n, name in enumerate(("문서", "도구", "땅")):
            x = 170 + n * 320
            lit = t >= beats[n]
            chip(pen, (x - 120, 20, x + 120, 110), name, 56, INK if lit else PANEL, GOLD if lit else MUTE)
        # 문서: 한 장씩 떨어져 쌓인다
        sheets = 0 if t < beats[0] else min(10, int((t - beats[0]) / .14) + 1)
        for k in range(sheets):
            when = beats[0] + k * .14
            y = 600 - (k + 1) * 42 - (1 - ease((t - when) / .2)) * 160
            pen.rect((50 + (k % 2) * 16, y, 290 + (k % 2) * 16, y + 38), fill=GOLD if k == sheets - 1 else PAPER, outline=INK, width=7)
        # 도구: 통에 하나씩 꽂힌다
        pen.round((370, 450, 610, 600), 16, fill=INK)
        tools = 0 if t < beats[1] else min(5, int((t - beats[1]) / .3) + 1)
        for k in range(tools):
            ang = -math.pi / 2 + (k - 2) * .32
            up = ease((t - beats[1] - k * .3) / .25)
            bx, by = 490 + (k - 2) * 36, 450
            ex, ey = bx + math.cos(ang) * 230 * up, by + math.sin(ang) * 230 * up
            pen.line([(bx, by), (ex, ey)], MUTE if k % 2 else GOLD, 16)
            if k % 2:
                pen.oval((ex - 30, ey - 30, ex + 30, ey + 30), outline=INK, width=10)
            else:
                pen.rect((ex - 40, ey - 18, ex + 40, ey + 18), fill=INK)
        if tools:
            pen.text((490, 530), f"+{tools}", 64, GOLD, "serif")
        # 땅: 반만 판다(점선까지 못 감)
        for k in range(6):
            pen.rect((690 + k * 46, 736, 716 + k * 46, 746), fill=INK)
        dig = ease((t - beats[2]) / 1.1) if t >= beats[2] else 0
        depth = 64 * dig
        if depth > 0:
            pen.poly([(700, 616), (940, 616), (900, 616 + depth), (740, 616 + depth)], INK)
            pen.oval((650, 600 - 70 * dig, 760, 610), fill=MUTE)
        swing = math.sin(t * 7) * .3 if t >= beats[2] else 0
        hx, hy = 860, 600 - 40 * abs(math.sin(t * 7)) if t >= beats[2] else 600
        tip = turn([(hx, hy - 250), (hx, hy)], hx, hy, swing)
        pen.line(tip, INK, 14)
        pen.poly(turn([(hx - 34, hy), (hx + 34, hy), (hx, hy + 60)], hx, hy, swing), GOLD)
        if dig >= 1:
            chip(pen, (700, 400, 960, 480), "반쯤", 56, GOLD, INK)
    return paint


def p8_seesaw(stage, scene):
    """8장 3컷: 시소 왼쪽 「실패」가 내려앉다가 「억울」 풍선에 들리고, 오른쪽 「성공」이 떨어졌다가 「양심」 가시에 찔려 튀어 올라 끝내 수평에서 흔들린다."""
    beats = stage.times(scene["items"])

    def angle(t):
        if t < beats[1]:
            a = -.22
        elif t < beats[2]:
            a = -.22 + .22 * ease((t - beats[1]) / .5)
        elif t < beats[3]:
            a = .24 * ease((t - beats[2]) / .35)
        else:
            a = .24 * (1 - ease((t - beats[3]) / .5))
        wob = .05 * math.sin(t * 5) if t >= beats[3] + .5 else 0
        return a + wob

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 700, 980, 716), fill=INK)
        pen.poly([(490, 520), (410, 700), (570, 700)], INK)
        a = -angle(t)
        (lx, ly), (rx, ry) = turn([(70, 520), (910, 520)], 490, 520, a)
        pen.line([(lx, ly), (rx, ry)], MUTE, 26)
        # 실패 상자
        pen.round((lx - 10, ly - 170, lx + 230, ly - 14), 20, fill=INK)
        pen.text((lx + 110, ly - 92), "실패", 72, PAPER, "serif")
        if t >= beats[1]:
            p = ease((t - beats[1]) / .4)
            by = ly - 300 - 30 * p + math.sin(t * 4) * 10
            pen.line([(lx + 110, ly - 170), (lx + 110, by + 70)], INK, 7)
            pen.oval((lx + 10, by - 90 * p, lx + 210, by + 70), fill=GOLD, outline=INK, width=8)
            pen.text((lx + 110, by - 10 * p), "억울", 56, INK)
        # 성공 상자
        if t >= beats[2]:
            fall = 1 - ease((t - beats[2]) / .3)
            top = ry - 170 - fall * 300
            pen.round((rx - 230, top, rx + 10, ry - 14 - fall * 300), 20, fill=GOLD, outline=INK, width=8)
            pen.text((rx - 110, top + 78), "성공", 72, INK, "serif")
        if t >= beats[3]:
            p = ease((t - beats[3]) / .3)
            sx = rx - 110
            pen.poly([(sx - 60, 700), (sx + 60, 700), (sx, 700 - 150 * p)], GOLD)
            if p > .5:
                chip(pen, (sx - 150, ry - 290, sx + 130, ry - 200), "양심 찔림", 48, INK, GOLD)
        if t >= beats[3] + .9:
            chip(pen, (260, 30, 720, 130), "애매한 한 해", 60, INK, GOLD)
    return paint


def p8_gift(stage, scene):
    """8장 4컷: 화면을 꽉 채운 상자가 들썩이다 「확실히」에 뚜껑이 날아가고, 빛 속에서 카드가 솟아 「내가 원하는 것」을 보여 준다."""
    beats = stage.times(scene["items"])

    def paint(d, t):
        pen = Pen(d)
        b0, b1, b2, b3 = beats
        open_ = ease((t - b1) / .4) if t >= b1 else 0
        if open_ > 0:
            for a in range(12):
                ang = a * math.pi / 6 + t * .5
                r1 = 200 + 260 * open_
                pen.line([(490 + math.cos(ang) * 120, 380 + math.sin(ang) * 120), (490 + math.cos(ang) * r1, 380 + math.sin(ang) * r1)], GOLD, 14)
        shake = 0 if t >= b1 else math.sin(t * 30) * 8 * min(1, (t - b0) / .3)
        rise = ease((t - b1 - .3) / .7) if t >= b1 + .3 else 0
        if rise > 0:
            cy = 470 - 330 * rise
            pen.round((210, cy - 140, 770, cy + 140), 30, fill=PAPER, outline=INK, width=10)
            if t < b2:
                pen.text((490, cy), "?", 160, INK, "serif")
            else:
                q = ease((t - b2) / .3)
                pen.text((490, cy - 50), "내가", 64 * q + 1, MUTE)
                pen.text((490, cy + 40), "원하는 것", 96 * q + 1, INK, "serif")
        pen.rect((80 + shake, 420, 900 + shake, 742), fill=INK)
        pen.rect((450 + shake, 420, 530 + shake, 742), fill=GOLD)
        lid = open_
        ly = 330 - 300 * lid
        lid_pts = turn([(50, ly), (930, ly), (930, ly + 100), (50, ly + 100)], 490, ly + 50, -.5 * lid)
        if lid < 1:
            pen.poly([(x + shake, y) for x, y in lid_pts], MUTE)
            pen.poly(turn([(450, ly), (530, ly), (530, ly + 100), (450, ly + 100)], 490, ly + 50, -.5 * lid), GOLD)
        chip(pen, (370 + shake, 560, 610 + shake, 680), "하나", 64, GOLD, INK)
        if t >= b3:
            s = 1 + .6 * (1 - ease((t - b3) / .25))
            r = 110 * s
            pen.oval((860 - r, 330 - r, 860 + r, 330 + r), fill=GOLD, outline=INK, width=12)
            pen.text((860, 330), "알았다", int(52 * s), INK)
            for n in range(4):
                star(pen, 120 + n * 60, 120 + 40 * math.sin(t * 4 + n), 26, GOLD)
    return paint


def p8_conveyor(stage, scene):
    """8장 5컷(넓게): 벨트 위 「같은 일」 카드가 손 앞에 쌓이다가 「덜」에 기계가 받아 삼키며 내 손 일 숫자가 줄고, 「돌아가게」에 톱니가 돌며 금빛 결과가 나온다."""
    beats = stage.times(scene["items"])
    b0, b1, b2 = beats

    def gear(pen, cx, cy, r, spin):
        for k in range(8):
            ang = spin + k * math.pi / 4
            pen.line([(cx + math.cos(ang) * r * .6, cy + math.sin(ang) * r * .6), (cx + math.cos(ang) * r, cy + math.sin(ang) * r)], GOLD, 14)
        pen.oval((cx - r * .7, cy - r * .7, cx + r * .7, cy + r * .7), fill=GOLD, outline=PAPER, width=7)
        pen.oval((cx - r * .25, cy - r * .25, cx + r * .25, cy + r * .25), fill=INK)

    def paint(d, t):
        pen = Pen(d)
        pen.round((0, 300, 980, 350), 24, fill=INK)
        for k in range(10):
            x = (k * 100 - t * 160) % 1000 - 10
            pen.rect((x, 318, x + 40, 332), fill=MUTE)
        # 들어오는 같은 일 카드
        speed = 230
        for k in range(8):
            x = 360 - ((t - b0) * speed - k * 130) % 1040 + 680
            if x > 980 or x < 290:
                continue
            pen.round((x, 190, x + 120, 296), 14, fill=PAPER, outline=INK, width=7)
            pen.text((x + 60, 243), "복붙", 40, INK)
        machine = ease((t - b1) / .35) if t >= b1 else 0
        if machine < 1:
            # 손 앞에 쌓이는 일
            pile = min(6, int((t - b0) / .18) + 1)
            for k in range(pile):
                pen.round((30, 250 - k * 40, 250, 290 - k * 40), 10, fill=PAPER, outline=INK, width=7)
        if machine > 0:
            my = -260 * (1 - machine)
            pen.round((320, 30 + my, 660, 300 + my), 24, fill=INK)
            spin = (t - b1) * (2 if t < b2 else 9)
            gear(pen, 420, 150 + my, 70, spin)
            gear(pen, 560, 190 + my, 55, -spin * 1.3)
        left = 10 if t < b1 else max(1, 10 - int((t - b1) / .35))
        chip(pen, (20, 20, 290, 120), f"내 손 일 {left}", 44, GOLD if t >= b1 else PANEL, INK)
        if t >= b2:
            for k in range(6):
                x = 680 + ((t - b2) * 200 + k * 140) % 300
                pen.rect((x, 210, x + 80, 290), fill=GOLD, outline=INK, width=7)
            p = ease((t - b2) / .3)
            chip(pen, (690, 30 - (1 - p) * 40, 960, 140 - (1 - p) * 40), "돌아간다", 56, INK, GOLD)
    return paint


def p8_newyear(stage, scene):
    """8장 6컷: 큰 「2025」 위로 「?」가 우수수 떨어지다가 「해가 바뀝니다」에 끝자리 5가 아래로 떨어지고 6이 위에서 떨어져 꽂힌다."""
    beats = stage.times(scene["items"])
    b0, b1, b2 = beats
    spots = [(120 + (n * 263) % 760, n) for n in range(10)]

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 300, 960, 640), 40, fill=INK)
        for n, ch in enumerate("202"):
            pen.text((140 + n * 200, 470), ch, 260, PAPER, "serif")
        if t < b2 + .4:
            fall = ease((t - b2) / .4) if t >= b2 else 0
            pen.text((740, 470 + fall * 500), "5", 260, MUTE if fall else PAPER, "serif")
        if t >= b2:
            p = ease((t - b2 - .1) / .4)
            pen.text((740, 470 - (1 - p) * 460), "6", 260, GOLD, "serif")
        pen.rect((0, 640, 980, 762), fill=PAPER)
        if t < b2:
            for x, n in spots:
                when = b0 + n * .2
                if t < when:
                    continue
                y = 40 + min(1, (t - when) / .5) ** 2 * 200
                big = 1.4 if t >= b1 else 1
                pen.text((x, y), "?", int(110 * big), GOLD if n % 2 else INK, "serif")
            chip(pen, (40, 660, 420, 750), "방법?", 56, PANEL, INK)
            if t >= b1:
                chip(pen, (460, 660, 940, 750), "몰랐을 뿐", 56, INK, GOLD)
        else:
            q = ease((t - b2 - .5) / .3)
            if q > 0:
                chip(pen, (300, 660 + (1 - q) * 60, 680, 750 + (1 - q) * 60), "새해", 64, GOLD, INK)
    return paint


def p8_blackwin(stage, scene):
    """8장 7컷: 작은 창이 화면 가득 커져 까매지고, 커서가 크게 깜빡이고, 「?」가 하나씩 떠오르고, 시계가 1분→20분으로 흐른다."""
    beats = stage.times(scene["items"])
    b0, b1, b2, b3, b4 = beats

    def paint(d, t):
        pen = Pen(d)
        g = .55 + .45 * ease((t - b0) / .5)
        x0, y0, x1, y1 = 490 - 470 * g, 381 - 361 * g, 490 + 470 * g, 381 + 361 * g
        dark = ease((t - b1) / .4) if t >= b1 else 0
        body = tuple(int(PANEL[i] + (INK[i] - PANEL[i]) * dark) for i in range(3))
        pen.round((x0, y0, x1, y1), 30, fill=body, outline=INK, width=10)
        pen.round((x0, y0, x1, y0 + 100), 30, fill=INK)
        pen.rect((x0, y0 + 60, x1, y0 + 100), fill=INK)
        for k in range(3):
            pen.oval((x0 + 30 + k * 50, y0 + 32, x0 + 66 + k * 50, y0 + 68), fill=GOLD if k == 0 else MUTE)
        pen.text((x0 + 220, y0 + 52), "Claude Code", 48, PAPER, anchor="lm")
        if dark > .5:
            chip(pen, (60, 140, 400, 230), "까만 창 하나", 48, GOLD, INK)
        # 커서: 처음엔 작게, 「커서」에서 크게
        grow = ease((t - b2) / .4) if t >= b2 else 0
        cw, ch = 30 + 60 * grow, 60 + 160 * grow
        cx, cy = 140 + 220 * grow, 400
        pen.text((90 + 160 * grow, cy), ">", 72 + 60 * grow, GOLD)
        if int(t * 2.2) % 2 == 0 and t >= b1:
            pen.rect((cx, cy - ch / 2, cx + cw, cy + ch / 2), fill=PAPER)
        if grow >= 1 and t < b3:
            chip(pen, (560, 330, 860, 430), "깜빡깜빡", 52, PANEL, INK)
        if t >= b3:
            marks = [(560, 260), (800, 330), (640, 520), (880, 560), (720, 660), (760, 180)]
            for n, (x, y) in enumerate(marks):
                when = b3 + n * .45
                if t >= when:
                    p = ease((t - when) / .3)
                    pen.text((x, y + (1 - p) * 60), "?", int(110 * p) + 1, GOLD, "serif")
        if t >= b4:
            p = ease((t - b4) / .4)
            r = 110
            ox, oy = 160, 760 - 170 * p
            pen.oval((ox - r, oy - r, ox + r, oy + r), fill=PAPER, outline=GOLD, width=12)
            ang = (t - b4) * 4 - math.pi / 2
            pen.line([(ox, oy), (ox + math.cos(ang) * 80, oy + math.sin(ang) * 80)], INK, 10)
            mins = 1 + int((t - b4) / .5) * 3
            chip(pen, (290, oy - 50, 520, oy + 50), f"{min(mins, 30)}분째", 48, GOLD, INK)
    return paint


def p8_hello(stage, scene):
    """8장 8컷: 안전모 쓴 사람이 까만 화면 앞에서 자판을 두드려 「안녕」을 치고, 「19년 차」 배지가 붙은 뒤 화면에 대고 꾸벅 허리를 숙인다."""
    beats = stage.times(scene["items"])
    b0, b1, b2, b3 = beats

    def paint(d, t):
        pen = Pen(d)
        pen.rect((0, 700, 980, 716), fill=INK)
        # 까만 화면
        pen.round((470, 120, 960, 520), 26, fill=INK)
        pen.rect((690, 520, 740, 600), fill=INK)
        pen.rect((600, 600, 830, 620), fill=INK)
        if t >= b1:
            n = min(2, int((t - b1) / .15) + 1)
            pen.text((520, 320), "> " + "안녕"[:n], 110, GOLD, anchor="lm")
        elif int(t * 2.4) % 2 == 0:
            pen.text((520, 320), ">", 110, GOLD, anchor="lm")
        # 사람(엉덩이 축으로 숙인다)
        bow = .32 * ease((t - b3) / .5) if t >= b3 else 0
        hip = (230, 560)
        torso = turn([(160, 560), (300, 560), (290, 330), (170, 330)], *hip, bow)
        pen.poly(torso, MUTE)
        hx, hy = turn([(230, 250)], *hip, bow)[0]
        pen.oval((hx - 72, hy - 72, hx + 72, hy + 72), fill=INK)
        if t >= b2:
            pen.draw.chord(pen._box((hx - 86, hy - 100, hx + 86, hy + 40)), 180, 360, fill=GOLD, outline=INK, width=14)
        pen.rect((170, 560, 210, 700), fill=INK)
        pen.rect((250, 560, 290, 700), fill=INK)
        tap = 14 * abs(math.sin(t * 16)) if t < b1 + .4 else 0
        sx, sy = turn([(290, 380)], *hip, bow)[0]
        pen.line([(sx, sy), (420, 470 - tap)], INK, 16)
        pen.round((360, 470, 560, 500), 10, fill=PANEL, outline=INK, width=7)
        if t < b1:
            chip(pen, (40, 20, 400, 120), "첫마디는?", 56, PANEL, INK)
        if t >= b2:
            chip(pen, (40, 20, 400, 120), "19년 차", 56, GOLD, INK)
        if t >= b3:
            p = ease((t - b3) / .3)
            chip(pen, (600, 20 + 40 * (1 - p), 900, 110 + 40 * (1 - p)), "꾸벅", 64, GOLD, INK)
            if t >= b3 + .9:
                pen.oval((hx + 80, hy - 60 + (t - b3) * 20, hx + 112, hy - 10 + (t - b3) * 20), fill=GOLD)
    return paint


def p8_blush(stage, scene):
    """8장 9컷: 화면 가득한 얼굴이 두 손으로 눈을 가리고, 「민망」에 볼이 금빛으로 달아오르며 김이 피어오른다."""
    beats = stage.times(scene["items"])
    b0, b1 = beats

    def paint(d, t):
        pen = Pen(d)
        pen.oval((180, 140, 800, 760), fill=PANEL, outline=INK, width=12)
        hot = ease((t - b1) / .3) if t >= b1 else 0
        r = 70 + 40 * hot
        for cx in (290, 690):
            pen.oval((cx - r, 470 - r * .7, cx + r, 470 + r * .7), fill=GOLD if hot else PAPER)
        up = ease((t - b0) / .5)
        for side in (-1, 1):
            x = 490 + side * 160
            y = 760 - 420 * up
            pen.round((x - 130, y - 110, x + 130, y + 170), 70, fill=MUTE, outline=INK, width=10)
            for k in range(3):
                fx = x - 80 + k * 80
                pen.line([(fx, y - 100), (fx, y - 30)], INK, 8)
        pen.line([(420, 620), (490, 650), (560, 620)], INK, 10)
        if hot:
            for k in range(3):
                q = ((t - b1) * 1.5 + k / 3) % 1
                x = (110, 870, 130)[k] + math.sin(q * 6) * 20
                pen.oval((x - 40 + q * 10, 300 - q * 200, x + 40 - q * 10, 360 - q * 200), outline=MUTE, width=8)
            s = 1 + .5 * (1 - hot)
            pen.round((300, 0, 680, 130), 30, fill=INK)
            pen.text((490, 65), "민망", int(80 * s), GOLD, "serif")
    return paint


def p8_drawer(stage, scene):
    """8장 10컷: 「안녕」 말풍선이 날아와 서랍장을 두드리면 서랍이 열리고, 잠자던 메모 네 장이 「깨우기」에 벌떡 솟아오른다."""
    beats = stage.times(scene["items"])
    b0, b1, b2, b3 = beats
    memos = ("자동화하면?", "돈이 될까", "지휘자 문서", "자동화 메모")

    def paint(d, t):
        pen = Pen(d)
        pen.rect((60, 300, 920, 762), fill=MUTE, outline=INK, width=10)
        pen.rect((80, 560, 900, 740), fill=PANEL, outline=INK, width=10)
        pen.round((390, 630, 590, 670), 20, fill=INK)
        slide = ease((t - b1) / .5) if t >= b1 else 0
        # 서랍 속
        if slide > 0:
            pen.rect((100, 330, 880, 330 + 220 * slide), fill=INK)
        wake = ease((t - b3) / .5) if t >= b3 else 0
        if slide > 0:
            for n, text in enumerate(memos):
                col, row = n % 2, n // 2
                x = 110 + col * 390
                y0 = 350 + row * 70
                y = y0 - wake * (330 - row * 70) + (math.sin(t * 5 + n) * 12 if wake >= 1 else 0)
                tilt = (.08 if n % 2 else -.08) * wake
                box = turn([(x, y), (x + 370, y), (x + 370, y + 110), (x, y + 110)], x + 185, y + 55, tilt)
                if t >= b2 or wake > 0:
                    pen.poly(box, GOLD if wake > 0 else PANEL)
                    pen.text((x + 185, y + 55), text, 44, INK)
            if t < b3 and t >= b1 + .5:
                pen.text((820, 290 - (t * 30) % 40), "Zzz", 52, MUTE, "serif")
        # 서랍 앞판
        fy = 330 + 230 * slide
        pen.rect((80, fy, 900, fy + 190), fill=PANEL, outline=INK, width=10)
        pen.round((390, fy + 70, 590, fy + 110), 20, fill=INK)
        # 안녕 말풍선
        if t < b1 + .2:
            p = ease((t - b0) / .8)
            bx, by = 40 + 300 * p, 40 + 120 * p
            knock = 10 * math.sin(t * 40) if t >= b0 + .8 else 0
            pen.round((bx + knock, by, bx + 300 + knock, by + 110), 40, fill=INK)
            pen.text((bx + 150 + knock, by + 55), "안녕", 60, GOLD)
        if wake > 0:
            chip(pen, (620, 600, 900, 690), "깨어남!", 56, INK, GOLD)
    return paint


def p8_next(stage, scene):
    """8장 11컷(넓게, 끝): 까만 창에 「> 안녕」 아래로 답이 가려진 채 줄줄이 생기고, 「다음 편」에 셔터가 내려와 닫힌 뒤 「계속」 도장이 찍힌다."""
    beats = stage.times(scene["items"])
    b0, b1, b2 = beats

    def paint(d, t):
        pen = Pen(d)
        pen.round((20, 0, 960, 400), 26, fill=INK)
        pen.text((70, 80), "> 안녕", 64, GOLD, anchor="lm")
        if t >= b1:
            for k in range(3):
                if int(t * 3) % 3 >= k:
                    pen.oval((80 + k * 50, 160, 110 + k * 50, 190), fill=PAPER)
            pen.text((900, 200), "?", 150 + 10 * math.sin(t * 5), GOLD, "serif")
            for k in range(4):
                when = b1 + .5 + k * .5
                if t >= when:
                    w = 360 * ease((t - when) / .3) - k * 50
                    pen.round((80, 230 + (k % 2) * 70, 80 + max(10, w), 270 + (k % 2) * 70), 10, fill=MUTE)
        close = ease((t - b2) / .6) if t >= b2 else 0
        if close > 0:
            h = 400 * close
            pen.round((20, 0, 960, h), 26, fill=PANEL, outline=INK, width=10)
            for k in range(1, 6):
                y = h - k * 70
                if y > 20:
                    pen.rect((40, y, 940, y + 8), fill=MUTE)
            if close > .7:
                pen.text((370, h - 200), "다음 편에서", 100, INK, "serif")
        if t >= b2 + .8:
            s = 1 + .8 * (1 - ease((t - b2 - .8) / .25))
            r = 110 * s
            pen.oval((830 - r, 200 - r, 830 + r, 200 + r), fill=GOLD, outline=INK, width=12)
            pen.text((830, 200), "계속", int(60 * s), INK, "serif")
    return paint


ARTS = {"p8_sunset": p8_sunset, "p8_leftover": p8_leftover, "p8_seesaw": p8_seesaw, "p8_gift": p8_gift, "p8_conveyor": p8_conveyor, "p8_newyear": p8_newyear,
        "p8_blackwin": p8_blackwin, "p8_hello": p8_hello, "p8_blush": p8_blush, "p8_drawer": p8_drawer, "p8_next": p8_next}
