import math, sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
BG = (14, 24, 38)
CARD = (24, 38, 58)
LINE = (60, 82, 110)
WHITE = (240, 244, 248)
GREY = (160, 175, 195)
GREEN = (61, 205, 88)
AMBER = (255, 184, 48)
RED = (235, 72, 72)
BLUE = (70, 150, 255)
PH = [(200, 70, 50), (240, 200, 40), (60, 120, 230)]  # L1 L2 L3 colours (R Y B)
FD = "/usr/share/fonts/truetype/dejavu/"
_fc = {}
def F(sz, bold=False, mono=False):
    k = (sz, bold, mono)
    if k not in _fc:
        n = "DejaVuSansMono.ttf" if mono else ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
        _fc[k] = ImageFont.truetype(FD + n, sz)
    return _fc[k]

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3
def pr(t, s, d=0.6):
    return ease((t - s) / d)
def mix(c, a, under=BG):
    return tuple(int(under[i] + (c[i] - under[i]) * a) for i in range(3))

# ---------- common pieces ----------
def header(d, t, step, title, total):
    a = pr(t, 0.1)
    if step:
        d.rounded_rectangle((70, 50, 200, 120), 14, fill=mix(GREEN, a))
        d.text((135, 85), f"{step:02d}", font=F(44, True), fill=mix(BG, a, GREEN), anchor="mm")
        d.text((230, 85), title, font=F(50, True), fill=mix(WHITE, a), anchor="lm")
        d.text((1850, 85), f"Step {step} / {total}", font=F(26), fill=mix(GREY, a), anchor="rm")
    d.line((70, 145, 1850, 145), fill=mix(LINE, a), width=2)

def bullets(d, t, items, x=1060, y=200, start=0.8, gap=1.1, w=790, size=32):
    """items: list of str or (str,color). returns y end"""
    for i, it in enumerate(items):
        txt, col = (it, WHITE) if isinstance(it, str) else it
        a = pr(t, start + i * gap)
        if a <= 0:
            continue
        off = int((1 - a) * 40)
        d.ellipse((x + off, y + 12, x + 16 + off, y + 28), fill=mix(col if col != WHITE else GREEN, a))
        lines = wrap(txt, F(size), w - 40)
        for j, ln in enumerate(lines):
            d.text((x + 36 + off, y + j * (size + 10)), ln, font=F(size), fill=mix(col, a))
        y += len(lines) * (size + 10) + 22
    return y

def wrap(txt, font, width):
    out, cur = [], ""
    for w_ in txt.split(" "):
        test = (cur + " " + w_).strip()
        if font.getlength(test) <= width:
            cur = test
        else:
            out.append(cur); cur = w_
    out.append(cur)
    return out

def caption(d, t, txt, start=0.5, col=AMBER):
    a = pr(t, start)
    if a <= 0: return
    d.rounded_rectangle((70, 975, 1850, 1040), 12, fill=mix(CARD, a))
    d.text((960, 1007), txt, font=F(30, True), fill=mix(col, a, CARD), anchor="mm")

def terminal_block(d, x, y, n, labels=None, a=1.0, pitch=34, h=46, col=(40, 120, 70), lab_above=True):
    d.rectangle((x, y, x + n * pitch, y + h), fill=mix(col, a), outline=mix((10, 30, 18), a))
    for i in range(n):
        cx = x + i * pitch + pitch // 2
        d.ellipse((cx - 9, y + h // 2 - 9, cx + 9, y + h // 2 + 9), fill=mix((180, 185, 190), a))
        d.line((cx - 6, y + h // 2, cx + 6, y + h // 2), fill=mix((60, 60, 60), a), width=2)
        if labels:
            ly = y - 16 if lab_above else y + h + 16
            d.text((cx, ly), labels[i], font=F(15, True), fill=mix(WHITE, a), anchor="mm")

def meter(d, x, y, s=1.0, a=1.0, label=True):
    """ION9000T base without display. x,y top-left. ~360x360 at s=1"""
    w = int(360 * s); h = int(360 * s)
    body = (205, 210, 215)
    d.rounded_rectangle((x, y, x + w, y + h), int(14 * s), fill=mix(body, a), outline=mix((90, 95, 100), a), width=3)
    # top & bottom terminal strips
    for k in range(3):
        bx = x + int((20 + k * 112) * s)
        d.rectangle((bx, y - int(18 * s), bx + int(95 * s), y + int(14 * s)), fill=mix((40, 120, 70), a))
        d.rectangle((bx, y + h - int(14 * s), bx + int(95 * s), y + h + int(18 * s)), fill=mix((40, 120, 70), a))
    # current input module on right side
    d.rectangle((x + w - int(70 * s), y + int(40 * s), x + w + int(16 * s), y + h - int(40 * s)), fill=mix((55, 60, 66), a))
    for i in range(5):
        cy = y + int((70 + i * 52) * s)
        d.ellipse((x + w - int(40 * s), cy - int(12 * s), x + w - int(16 * s), cy + int(12 * s)), fill=mix((190, 190, 190), a))
    # LED column + logo area
    for i in range(6):
        cy = y + int((80 + i * 30) * s)
        d.ellipse((x + int(30 * s), cy, x + int(44 * s), cy + int(14 * s)), fill=mix([GREEN, AMBER, RED, RED, BLUE, GREEN][i], a))
    if label:
        d.text((x + int(160 * s), y + int(170 * s)), "ION9000T", font=F(max(12, int(34 * s)), True), fill=mix((40, 50, 60), a, body), anchor="mm")
        d.text((x + int(160 * s), y + int(215 * s)), "METSEION95030", font=F(max(10, int(20 * s))), fill=mix((70, 80, 90), a, body), anchor="mm")
    return w, h

def display(d, x, y, s=1.0, a=1.0, t=0.0, label=True):
    """RD192 192x192 remote display, ~380 at s=1"""
    w = int(380 * s)
    d.rounded_rectangle((x, y, x + w, y + w), int(22 * s), fill=mix((35, 38, 44), a), outline=mix((120, 125, 135), a), width=3)
    sx, sy, sw = x + int(28 * s), y + int(28 * s), w - int(56 * s)
    d.rectangle((sx, sy, sx + sw, sy + int(sw * 0.82)), fill=mix((230, 240, 245), a))
    # tiny live screen
    d.rectangle((sx, sy, sx + sw, sy + int(30 * s)), fill=mix((0, 140, 80), a))
    if label:
        d.text((sx + 8, sy + int(15 * s)), "Summary", font=F(max(10, int(17 * s)), True), fill=mix(WHITE, a, (0, 140, 80)), anchor="lm")
    rows = ["Vll 415.2 V", "I avg 102.4 A", "kW 61.8", "PF 0.97"]
    for i, r in enumerate(rows):
        d.text((sx + int(14 * s), sy + int((48 + i * 38) * s)), r, font=F(max(9, int(22 * s)), True, True), fill=mix((20, 40, 60), a, (230, 240, 245)))
    # buttons
    by = y + w - int(40 * s)
    for i in range(5):
        bx = x + int((60 + i * 60) * s)
        d.ellipse((bx, by - int(10 * s), bx + int(22 * s), by + int(12 * s)), fill=mix((90, 95, 105), a))
    return w

def arrow(d, x1, y1, x2, y2, col, a=1.0, w=6):
    d.line((x1, y1, x2, y2), fill=mix(col, a), width=w)
    ang = math.atan2(y2 - y1, x2 - x1)
    L = 22
    p = [(x2, y2), (x2 - L * math.cos(ang - 0.45), y2 - L * math.sin(ang - 0.45)), (x2 - L * math.cos(ang + 0.45), y2 - L * math.sin(ang + 0.45))]
    d.polygon(p, fill=mix(col, a))

def wire(d, pts, col, a, w=7, prog=1.0):
    """draw polyline progressively"""
    segs = list(zip(pts[:-1], pts[1:]))
    total = sum(math.dist(p, q) for p, q in segs)
    left = total * prog
    for p, q in segs:
        L = math.dist(p, q)
        if left <= 0: break
        if L == 0: continue
        f = min(1, left / L)
        d.line((p[0], p[1], p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f), fill=mix(col, a), width=w)
        left -= L

def fuse(d, x, y, a, vertical=False):
    if vertical:
        d.rounded_rectangle((x - 12, y - 26, x + 12, y + 26), 6, fill=mix((235, 235, 235), a), outline=mix((60, 60, 60), a), width=2)
    else:
        d.rounded_rectangle((x - 26, y - 12, x + 26, y + 12), 6, fill=mix((235, 235, 235), a), outline=mix((60, 60, 60), a), width=2)

# ---------- scenes ----------
TOTAL = 11

def s_title(d, t):
    a = pr(t, 0.2, 0.8)
    d.text((960, 150), "PowerLogic ION9000T  -  Installation Guide", font=F(54, True), fill=mix(WHITE, a), anchor="mm")
    d.text((960, 215), "Part No. METSEION95040  (meter + RD192 remote colour display)", font=F(32), fill=mix(GREY, a), anchor="mm")
    # meter slides from left, display from right, then "=" result
    am = pr(t, 1.0, 0.9); ad = pr(t, 1.6, 0.9)
    mx = int(260 - (1 - am) * 200)
    meter(d, mx, 380, 0.85, am)
    d.text((mx + 153, 720), "METSEION95030", font=F(30, True), fill=mix(GREEN, am), anchor="mm")
    d.text((mx + 153, 760), "Base meter (DIN, no display)", font=F(24), fill=mix(GREY, am), anchor="mm")
    ap = pr(t, 1.4)
    d.text((750, 520), "+", font=F(110, True), fill=mix(AMBER, ap), anchor="mm")
    dx = int(880 + (1 - ad) * 200)
    display(d, dx, 360, 0.85, ad)
    d.text((dx + 161, 720), "METSERD192", font=F(30, True), fill=mix(GREEN, ad), anchor="mm")
    d.text((dx + 161, 760), "Remote colour touch display 192 mm", font=F(24), fill=mix(GREY, ad), anchor="mm")
    ae = pr(t, 2.6)
    d.text((1355, 520), "=", font=F(110, True), fill=mix(AMBER, ae), anchor="mm")
    ak = pr(t, 3.0, 0.8)
    d.rounded_rectangle((1440, 380, 1820, 700), 24, fill=mix(CARD, ak), outline=mix(GREEN, ak), width=4)
    d.text((1630, 470), "METSEION95040", font=F(36, True), fill=mix(GREEN, ak, CARD), anchor="mm")
    d.text((1630, 530), "Integrated kit", font=F(28), fill=mix(WHITE, ak, CARD), anchor="mm")
    d.text((1630, 580), "+ back-to-back adapter", font=F(24), fill=mix(GREY, ak, CARD), anchor="mm")
    d.text((1630, 620), "+ hardware kit", font=F(24), fill=mix(GREY, ak, CARD), anchor="mm")
    caption(d, t, "Reference: Schneider Electric instruction sheet NVE78642-03", 4.0, GREY)

def s_box(d, t):
    header(d, t, 1, "What is in the kit", TOTAL)
    meter(d, 140, 260, 0.8, pr(t, 0.5))
    display(d, 520, 250, 0.78, pr(t, 0.9))
    # adapter plate
    a = pr(t, 1.3)
    d.rounded_rectangle((180, 680, 420, 900), 10, fill=mix((150, 155, 160), a))
    d.ellipse((275, 765, 325, 815), fill=mix(BG, a, (150, 155, 160)))
    for cx, cy in [(220, 720), (380, 720), (220, 860), (380, 860)]:
        d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=mix(BG, a, (150, 155, 160)))
    d.text((300, 930), "Back-to-back adapter", font=F(22), fill=mix(GREY, a), anchor="mm")
    a = pr(t, 1.7)
    d.rectangle((560, 700, 820, 880), outline=mix((150, 155, 160), a), width=14)
    d.text((690, 930), "1/4 DIN cut-out adapter", font=F(22), fill=mix(GREY, a), anchor="mm")
    bullets(d, t, [
        "ION9000T meter base, DIN-rail mount, no local display (METSEION95030)",
        "RD192 remote colour touchscreen, 192 x 192 mm (METSERD192)",
        "Back-to-back mounting adapter + 1/4 DIN panel cut-out adapter",
        "Hardware kit: terminal covers, plugs, mounting parts",
        ("Check part numbers & meter serial before going to site", AMBER),
    ], start=1.0, gap=1.2)

def s_safety(d, t):
    header(d, t, 2, "Safety first", TOTAL)
    a = pr(t, 0.4)
    # warning triangle
    cx, cy = 420, 520
    pulse = 1 + 0.04 * math.sin(t * 4)
    r = 230 * pulse
    tri = [(cx, cy - r), (cx - r * 1.05, cy + r * 0.75), (cx + r * 1.05, cy + r * 0.75)]
    d.polygon(tri, fill=mix(AMBER, a))
    d.text((cx, cy + 40), "!", font=F(240, True), fill=mix(BG, a, AMBER), anchor="mm")
    d.text((cx, 850), "DANGER", font=F(60, True), fill=mix(RED, a), anchor="mm")
    d.text((cx, 905), "Shock / explosion / arc flash", font=F(28), fill=mix(GREY, a), anchor="mm")
    bullets(d, t, [
        "Wear proper PPE, follow safe electrical work practice (NFPA 70E / local rules)",
        "Switch OFF all supply to the meter and the panel",
        "Confirm dead with a rated voltage tester",
        ("NEVER open a CT secondary - short it first", RED),
        ("NEVER short a VT secondary", RED),
        "Earth (ground) the CT secondary circuit",
        "Treat comms and I/O wiring as live until proven otherwise",
    ], start=0.8, gap=1.0, size=30)
    caption(d, t, "Installation only by qualified electrical personnel", 7.5)

def s_mount_cons(d, t):
    header(d, t, 3, "Choose the mounting location", TOTAL)
    # panel with meter vertical + arrows showing space
    a = pr(t, 0.4)
    d.rectangle((150, 200, 850, 940), outline=mix(LINE, a), width=4)
    d.text((500, 225), "Panel / enclosure", font=F(24), fill=mix(GREY, a), anchor="mm")
    d.rectangle((170, 560, 830, 590), fill=mix((150, 155, 160), a))  # DIN rail
    meter(d, 330, 400, 0.9, pr(t, 0.8))
    ap = pr(t, 1.6)
    arrow(d, 475, 380, 475, 280, GREEN, ap); arrow(d, 475, 750, 475, 850, GREEN, ap)
    d.text((560, 300), "space for wiring", font=F(22), fill=mix(GREEN, ap), anchor="lm")
    d.text((560, 830), "space for wiring", font=F(22), fill=mix(GREEN, ap), anchor="lm")
    bullets(d, t, [
        "Mount VERTICAL - retaining clips at the bottom",
        "Operating temp. -25 to 70 deg C, 5-95 % RH non-condensing",
        "Indoor only, IP30 body - not for wet locations",
        "Meter size about 160 x 160 mm (more with option modules)",
        "Leave room above & below for wiring and access",
    ], start=1.0, gap=1.1)

def s_din(d, t):
    header(d, t, 4, "DIN-rail mounting (meter base)", TOTAL)
    a = pr(t, 0.3)
    railY = 600
    d.rectangle((120, railY - 18, 960, railY + 18), fill=mix((165, 170, 175), a))
    d.text((540, railY + 300), "DIN rail TH35-7.5 or TH35-15 (IEC 60715)", font=F(24), fill=mix(GREY, a), anchor="mm")
    # animation: meter comes in tilted from top, hooks, rotates down, click
    p1 = pr(t, 1.0, 1.4)   # move down
    p2 = pr(t, 2.6, 0.8)   # click
    mx, my = 360, int(railY - 180 - (1 - p1) * 300)
    meter(d, mx, my, 1.0, a)
    if p1 >= 1:
        # hook arrow on top, click burst at bottom clip
        d.rectangle((mx + 140, railY + 150, mx + 220, railY + 190), fill=mix((60, 60, 66), a))
        if t > 2.6 and t < 4.5:
            k = pr(t, 2.6, 0.3)
            for i in range(8):
                ang = i * math.pi / 4
                r1, r2 = 30, 30 + 40 * k
                cx, cy = mx + 180, railY + 210
                d.line((cx + r1 * math.cos(ang), cy + r1 * math.sin(ang), cx + r2 * math.cos(ang), cy + r2 * math.sin(ang)), fill=mix(GREEN, 1 - pr(t, 3.6, 0.8)), width=5)
            d.text((mx + 300, railY + 230), "CLICK", font=F(40, True), fill=mix(GREEN, 1 - pr(t, 3.8, 0.7)), anchor="lm")
    else:
        arrow(d, mx + 180, my - 40, mx + 180, my - 5, AMBER, a)
    bullets(d, t, [
        "1. Hook the top of the meter on the rail",
        "2. Press the bottom in until the clip clicks",
        "3. Pull gently - meter must not move",
        "To remove: screwdriver in the bottom clip, pull clip down, tilt meter out",
    ], start=1.0, gap=1.3)
    caption(d, t, "Isolate supply before mounting or removing", 6.0)

def s_rd192(d, t):
    header(d, t, 5, "Mount the RD192 display (back-to-back)", TOTAL)
    # panel cut-out drawing
    a = pr(t, 0.3)
    ox, oy, sc = 110, 230, 2.9  # mm scale
    d.rectangle((ox, oy, ox + 420, oy + 420), outline=mix(LINE, a), width=3)
    cx, cy = ox + 190, oy + 200
    hs = 82.4 * sc / 2
    d.ellipse((cx - 30.5 * sc / 2, cy - 30.5 * sc / 2, cx + 30.5 * sc / 2, cy + 30.5 * sc / 2), outline=mix(AMBER, a), width=4)
    for sx_, sy_ in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
        px, py = cx + sx_ * hs, cy + sy_ * hs
        d.ellipse((px - 8, py - 8, px + 8, py + 8), outline=mix(AMBER, a), width=4)
    ad = pr(t, 1.2)
    d.line((cx - hs, cy + hs + 40, cx + hs, cy + hs + 40), fill=mix(GREY, ad), width=2)
    d.text((cx, cy + hs + 65), "82.4 mm", font=F(22, True), fill=mix(GREY, ad), anchor="mm")
    d.line((cx + hs + 40, cy - hs, cx + hs + 40, cy + hs), fill=mix(GREY, ad), width=2)
    d.text((cx + hs + 52, cy), "82.4 mm", font=F(22, True), fill=mix(GREY, ad), anchor="lm")
    d.text((cx, cy), "30-31 mm", font=F(18, True), fill=mix(AMBER, ad), anchor="mm")
    d.text((cx + 20, oy + 470), "Panel drill pattern (front view)", font=F(26, True), fill=mix(WHITE, a), anchor="mm")
    # side view: display | panel | adapter | meter
    sv = pr(t, 3.0, 1.0)
    bx, by = 640, 300
    d.rectangle((bx, by, bx + 40, by + 380), fill=mix((35, 38, 44), sv))           # display
    d.text((bx - 10, by + 190), "RD192", font=F(22, True), fill=mix(WHITE, sv), anchor="rm")
    d.rectangle((bx + 46, by - 40, bx + 58, by + 420), fill=mix((120, 130, 140), sv))  # panel
    d.text((bx + 52, by - 60), "panel 1-6 mm", font=F(18), fill=mix(GREY, sv), anchor="mm")
    slide = int((1 - pr(t, 4.0, 1.0)) * 120)
    d.rectangle((bx + 60 + slide, by + 100, bx + 80 + slide, by + 280), fill=mix((150, 155, 160), sv))  # adapter
    d.rectangle((bx + 82 + slide, by + 60, bx + 300 + slide, by + 320), fill=mix((205, 210, 215), sv), outline=mix((90, 95, 100), sv), width=3)
    d.text((bx + 191 + slide, by + 190), "ION9000T", font=F(24, True), fill=mix((40, 50, 60), sv, (205, 210, 215)), anchor="mm")
    if pr(t, 4.0, 1.0) > 0.2:
        arrow(d, bx + 260 + slide + 80, by + 190, bx + 310 + slide, by + 190, GREEN, sv)
    bullets(d, t, [
        "Drill panel: centre hole 30-31 mm + 4 holes 3.5-4.0 mm on 82.4 mm square",
        "Fit RD192 on front, back-to-back adapter (METSE9B2BMA) behind panel",
        "Fix meter base onto the adapter; tighten screws 0.9-1.0 N·m",
        "Or use the 1/4 DIN cut-out adapter for a standard cut-out",
        "Connect display cable to meter REMOTE DISPLAY port",
    ], x=1080, start=1.5, gap=1.4, w=780, size=30)

def s_volt(d, t):
    header(d, t, 6, "Wire the voltage inputs (3-phase 4-wire)", TOTAL)
    a = pr(t, 0.3)
    # bus bars
    names = ["L1", "L2", "L3", "N"]
    cols = PH + [(30, 30, 30)]
    for i in range(4):
        y = 230 + i * 55
        d.line((120, y, 980, y), fill=mix(cols[i] if i < 3 else (200, 200, 200), a), width=8)
        d.text((95, y), names[i], font=F(24, True), fill=mix(WHITE, a), anchor="rm")
    # meter terminals
    tx, ty = 330, 720
    labels = ["V1", "V2", "V3", "V4", "VN", "VE"]
    terminal_block(d, tx, ty, 6, labels, a, pitch=70, h=60, lab_above=False)
    for i, nm in enumerate(["1", "2", "3", "4", "5", "6"]):
        d.text((tx + i * 70 + 35, ty + 100), nm, font=F(18), fill=mix(GREY, a), anchor="mm")
    d.text((tx + 210, ty + 140), "Meter VOLTAGE INPUTS terminals", font=F(24), fill=mix(GREY, a), anchor="mm")
    # wires
    order = [(0, 0), (1, 1), (2, 2), (3, 4)]
    for k, (bus, term) in enumerate(order):
        p = pr(t, 1.2 + k * 0.7, 1.0)
        if p <= 0: continue
        bx = 300 + k * 120
        by = 230 + bus * 55
        x2 = tx + term * 70 + 35
        col = cols[bus] if bus < 3 else (200, 200, 200)
        d.ellipse((bx - 9, by - 9, bx + 9, by + 9), fill=mix(col, 1))
        wire(d, [(bx, by), (bx, 560), (x2, 560), (x2, ty)], col, 1, 6, p)
        if bus < 3 and p > 0.4:
            fuse(d, bx, 480, pr(t, 1.6 + k * 0.7), vertical=True)
    # earth
    pe = pr(t, 4.2)
    x6 = tx + 5 * 70 + 35
    wire(d, [(x6, ty), (x6, 620), (x6 + 140, 620), (x6 + 140, 660)], (60, 170, 60), pe, 6, pe)
    if pe > 0.5:
        ex, ey = x6 + 140, 660
        for i, ww in enumerate([40, 26, 12]):
            d.line((ex - ww, ey + i * 10, ex + ww, ey + i * 10), fill=mix((60, 170, 60), pe), width=4)
    af = pr(t, 3.0)
    d.text((280, 480), "2 A fuses +\ndisconnect switch", font=F(22, True), fill=mix(AMBER, af), anchor="rm", align="right")
    bullets(d, t, [
        "L1 > V1, L2 > V2, L3 > V3, N > VN, earth > VE",
        "Each phase through a 2 A fuse + labelled disconnect switch",
        "Wire 0.82-3.31 mm² (18-12 AWG), strip 8 mm, 0.5-0.6 N·m",
        "Direct up to 400 V L-N / 690 V L-L (IEC) - above that use VTs",
        ("Set meter Volts mode = 4W-WYE", AMBER),
    ], x=1080, start=1.0, gap=1.3, w=780, size=30)

def s_curr(d, t):
    header(d, t, 7, "Wire the current inputs (CTs)", TOTAL)
    a = pr(t, 0.3)
    cols = PH
    # 3 conductors with CTs
    for i in range(3):
        x = 220 + i * 200
        d.line((x, 200, x, 450), fill=mix(cols[i], a), width=14)
        ac = pr(t, 0.8 + i * 0.3)
        d.ellipse((x - 50, 300, x + 50, 350), outline=mix((230, 230, 230), ac), width=10)
        d.text((x + 60, 325), f"CT{i+1}", font=F(22, True), fill=mix(WHITE, ac), anchor="lm")
    # shorting block
    sb = pr(t, 1.8)
    d.rounded_rectangle((150, 560, 760, 640), 8, fill=mix((70, 75, 85), sb))
    d.text((455, 600), "CT shorting block", font=F(24, True), fill=mix(WHITE, sb, (70, 75, 85)), anchor="mm")
    # meter current terminals (ring lug studs)
    mt = pr(t, 2.2)
    d.rounded_rectangle((150, 760, 860, 880), 10, fill=mix((55, 60, 66), mt))
    for i, nm in enumerate(["I1", "I2", "I3", "I4", "I5"]):
        x = 220 + i * 140
        d.ellipse((x - 22, 795, x + 22, 839), fill=mix((190, 190, 190), mt))
        d.text((x, 860), nm, font=F(20, True), fill=mix(WHITE, mt, (55, 60, 66)), anchor="mm")
    for i in range(3):
        p = pr(t, 2.6 + i * 0.6, 0.9)
        x = 220 + i * 200
        xt = 220 + i * 140
        wire(d, [(x, 350), (x, 560)], cols[i], 1, 5, p)
        wire(d, [(x, 640), (x, 700), (xt, 700), (xt, 795)], cols[i], 1, 5, max(0, p * 1.3 - 0.3))
    # earth on shorting block
    pe = pr(t, 4.6)
    wire(d, [(760, 600), (830, 600), (830, 650)], (60, 170, 60), pe, 6, pe)
    if pe > 0.5:
        for i, ww in enumerate([34, 22, 10]):
            d.line((830 - ww, 650 + i * 9, 830 + ww, 650 + i * 9), fill=mix((60, 170, 60), pe), width=4)
    bullets(d, t, [
        "Each CT secondary to I1 / I2 / I3 (I4 for neutral if used) via shorting block",
        "Observe polarity: P1 / S1 towards the source",
        "Ring lugs, 3.3-5.3 mm² (12-10 AWG) up to 10 A; 8.4 mm² for 10-20 A",
        "Lug for 3.68 mm stud, max 6.35 mm wide; PH2, 0.9-1.0 N·m",
        ("Earth the CT secondary. Never open a live CT circuit", RED),
    ], x=1080, start=1.0, gap=1.3, w=780, size=30)

def s_power(d, t):
    header(d, t, 8, "Connect control (auxiliary) power", TOTAL)
    a = pr(t, 0.3)
    terminal_block(d, 520, 700, 2, ["L1", "L2"], a, pitch=110, h=70, lab_above=False)
    d.text((630, 815), "terminals 8 / 9  (CONTROL POWER)", font=F(22), fill=mix(GREY, a), anchor="mm")
    d.text((180, 260), "Supply side (utility side)\nor UPS / DC battery", font=F(26, True), fill=mix(WHITE, a), anchor="lm")
    p1 = pr(t, 1.0, 1.4); p2 = pr(t, 1.6, 1.4)
    wire(d, [(300, 350), (300, 500), (575, 500), (575, 700)], PH[0], 1, 7, p1)
    wire(d, [(420, 350), (420, 560), (685, 560), (685, 700)], (200, 200, 200), 1, 7, p2)
    af = pr(t, 2.4)
    fuse(d, 300, 430, af, True); fuse(d, 420, 430, af, True)
    d.text((240, 430), "2 A", font=F(22, True), fill=mix(AMBER, af), anchor="rm")
    d.text((470, 430), "2 A\n(if neutral\nnot earthed)", font=F(18, True), fill=mix(AMBER, af), anchor="lm")
    d.text((300, 370), "Phase", font=F(18), fill=mix(GREY, af), anchor="mm")
    d.text((420, 370), "Neutral", font=F(18), fill=mix(GREY, af), anchor="mm")
    bullets(d, t, [
        "90-480 V AC 50/60 Hz  or  110-480 V DC",
        "L1 / L2 not polarised - put neutral on L2",
        "Always fuse L1; fuse L2 too if the neutral is not earthed",
        "Labelled disconnect switch within operator reach",
        "Wire 0.82-3.31 mm², strip 8 mm, 0.5-0.6 N·m",
    ], x=1080, start=1.0, gap=1.3, w=780, size=30)

def s_comms(d, t):
    header(d, t, 9, "Display, Ethernet & RS-485", TOTAL)
    a = pr(t, 0.3)
    meter(d, 160, 360, 0.95, a)
    display(d, 760, 200, 0.6, pr(t, 0.6))
    # display cable
    p = pr(t, 1.0, 1.2)
    wire(d, [(320, 345), (320, 280), (680, 280), (680, 330), (760, 330)], AMBER, 1, 8, p)
    d.text((500, 255), "REMOTE DISPLAY port (34) > RD192", font=F(22, True), fill=mix(AMBER, p), anchor="mm")
    # ethernet switch
    ae = pr(t, 2.2)
    d.rounded_rectangle((700, 640, 1000, 720), 10, fill=mix((50, 60, 75), ae))
    d.text((850, 680), "Ethernet switch", font=F(24, True), fill=mix(WHITE, ae, (50, 60, 75)), anchor="mm")
    pe = pr(t, 2.6, 1.0)
    wire(d, [(420, 710), (420, 760), (780, 760), (780, 720)], BLUE, 1, 7, pe)
    d.text((600, 790), "ETH1 / ETH2 (30, 31) - CAT5 or better", font=F(20), fill=mix(BLUE, pe), anchor="mm")
    pr4 = pr(t, 3.6, 1.0)
    wire(d, [(250, 710), (250, 880), (600, 880)], (200, 120, 255), 1, 7, pr4)
    d.text((610, 880), "RS-485 #1 (22-25) / #2 (26-29)", font=F(20), fill=mix((200, 120, 255), pr4), anchor="lm")
    bullets(d, t, [
        "Plug the RD192 cable into the REMOTE DISPLAY port",
        "Ethernet: 2 switched ports - daisy-chain meters or go to a switch",
        "Loop / ring topology: enable RSTP",
        "RS-485: shielded twisted pair, + / - / shield",
        "I/O wire 0.05-3.31 mm², strip 7 mm, 0.5-0.6 N·m",
    ], x=1080, start=1.2, gap=1.3, w=780, size=30)

def s_seal(d, t):
    header(d, t, 10, "Covers, sealing & power-up", TOTAL)
    a = pr(t, 0.3)
    meter(d, 200, 330, 1.0, a)
    ac = pr(t, 1.0, 1.0)
    off = int((1 - ac) * 120)
    # covers coming down/up
    d.rounded_rectangle((190, 290 - off, 570, 340 - off), 8, fill=mix((120, 125, 130), ac))
    d.rounded_rectangle((190, 680 + off, 570, 730 + off), 8, fill=mix((120, 125, 130), ac))
    if ac > 0.9:
        for (x, y) in [(560, 315), (560, 705)]:
            d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=mix(RED, pr(t, 2.0)))
    # power on LED blink
    if t > 3.0:
        on = (int(t * 2) % 2 == 0)
        d.ellipse((222, 402, 250, 430), fill=GREEN if on else (40, 90, 50))
        d.text((640, 416), "Power ON LED", font=F(24, True), fill=mix(GREEN, pr(t, 3.0)), anchor="lm")
        arrow(d, 630, 416, 260, 416, GREEN, pr(t, 3.0), 4)
    bullets(d, t, [
        "Re-check every terminal and torque",
        "Fit voltage, control power and current terminal covers",
        "Seal covers (revenue / billing use) - control power cover must be sealed for IEC 62052-11",
        "Close CT shorting links (remove shorts), then switch ON",
        "Check Power ON LED and Wh / VARh pulse LEDs",
    ], x=1080, start=1.0, gap=1.3, w=780, size=30)

def s_setup(d, t):
    header(d, t, 11, "Basic setup", TOTAL)
    a = pr(t, 0.3)
    display(d, 140, 230, 1.15, a)
    d.rectangle((172, 262, 545, 620), fill=mix((230, 240, 245), a))
    # menu overlay on screen
    steps = ["Home", "Setup Menu", "Meter Setup", "Volts mode / PT / CT", "Select = save"]
    for i, s_ in enumerate(steps):
        ai = pr(t, 1.0 + i * 0.6)
        y = 300 + i * 56
        d.rounded_rectangle((200, y, 560, y + 46), 8, fill=mix((0, 140, 80) if i == 0 else (255, 255, 255), ai, (230, 240, 245)))
        d.text((380, y + 23), s_, font=F(22, True), fill=mix(WHITE if i == 0 else (20, 40, 60), ai, (0, 140, 80) if i == 0 else (255, 255, 255)), anchor="mm")
    ab = pr(t, 4.0)
    d.rounded_rectangle((140, 720, 580, 920), 14, fill=mix(CARD, ab))
    d.text((360, 760), "Default login", font=F(26, True), fill=mix(AMBER, ab, CARD), anchor="mm")
    d.text((360, 810), "User: USER1   Password: 0", font=F(24, True, True), fill=mix(WHITE, ab, CARD), anchor="mm")
    d.text((360, 860), "Name: ION9000-<last 6 of MAC>", font=F(20, False, True), fill=mix(GREY, ab, CARD), anchor="mm")
    bullets(d, t, [
        "RD192: Home > Setup Menu > Language / Meter / Communications Setup",
        "Set Volts mode, PT & CT ratios, nominal values",
        "Set IP address (Communications Setup)",
        "Web: PC and meter on same LAN (no router), type meter IP in browser",
        ("Open Real-time data - check V, I, kW and PF are correct", AMBER),
        "Change the default password",
    ], x=1080, start=1.0, gap=1.2, w=780, size=30)

def s_end(d, t):
    a = pr(t, 0.2)
    d.text((960, 200), "Final checklist", font=F(60, True), fill=mix(WHITE, a), anchor="mm")
    items = ["Mounted vertical, clip locked", "Voltage: fused, correct phase order",
             "CTs: correct polarity, secondary earthed", "Control power fused",
             "Display + comms connected", "Covers fitted & sealed", "Readings verified"]
    for i, it in enumerate(items):
        ai = pr(t, 0.6 + i * 0.45)
        y = 300 + i * 82
        d.rounded_rectangle((560, y, 600, y + 40), 8, outline=mix(GREEN, ai), width=4)
        if t > 0.9 + i * 0.45:
            d.line((568, y + 20, 578, y + 32, 594, y + 8), fill=mix(GREEN, ai), width=6, joint="curve")
        d.text((630, y + 20), it, font=F(34), fill=mix(WHITE, ai), anchor="lm")
    caption(d, t, "Full details: instruction sheet NVE78642 & ION9000 user manual", 4.0, GREY)

SCENES = [
    ("01_title", s_title, 7.0), ("02_box", s_box, 9.0), ("03_safety", s_safety, 11.0),
    ("04_loc", s_mount_cons, 9.0), ("05_din", s_din, 11.0), ("06_rd192", s_rd192, 13.0),
    ("07_volt", s_volt, 13.0), ("08_curr", s_curr, 13.0), ("09_power", s_power, 11.0),
    ("10_comms", s_comms, 12.0), ("11_seal", s_seal, 11.0), ("12_setup", s_setup, 13.0),
    ("13_end", s_end, 9.0),
]

def frame(fn, t, dur):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    fn(d, t)
    # thin progress bar
    d.rectangle((0, H - 6, int(W * t / dur), H), fill=GREEN)
    # fade in / out
    fa = min(1, t / 0.4, (dur - t) / 0.4)
    if fa < 1:
        img = Image.blend(Image.new("RGB", (W, H), BG), img, max(0, fa))
    return img

def render(name, fn, dur):
    out = f"out/{name}.mp4"; tmp = f"out/{name}.tmp.mp4"
    n = int(round(dur * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(fn, i / FPS, dur).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)

if __name__ == "__main__":
    os.makedirs("out", exist_ok=True)
    mode = sys.argv[1]
    if mode == "preview":
        for name, fn, dur in SCENES:
            frame(fn, dur - 0.6, dur).save(f"out/prev_{name}.png")
    else:
        for name, fn, dur in SCENES:
            if mode == "all" or mode == name:
                render(name, fn, dur)
