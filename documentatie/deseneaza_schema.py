#!/usr/bin/env python3
"""
Deseneaza schema electrica a sursei flyback (SVG) pentru documentatie.
Valorile sunt cele din scripturile MATLAB / schema LTspice.
Rulare: python3 deseneaza_schema.py  -> schema_electrica.svg
"""
import os

W, H = 1500, 1000
el = []
INK = '#1a1a1a'
PRI = '#1f5fa8'     # albastru: partea primara
SEC = '#b5541c'     # portocaliu: partea secundara


def line(x1, y1, x2, y2, c=INK, w=1.6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    el.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{d}/>')


def wire(*pts, c=INK):
    for (a, b), (cc, d) in zip(pts[:-1], pts[1:]):
        line(a, b, cc, d, c)


def dot(x, y, c=INK):
    el.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{c}"/>')


def text(x, y, s, size=12, anchor='start', c=INK, weight='normal'):
    s = s.replace('&', '&amp;').replace('<', '&lt;')
    el.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, Arial" font-size="{size}" '
              f'text-anchor="{anchor}" fill="{c}" font-weight="{weight}">{s}</text>')


def label(x, y, s, side='r', c=INK):
    """eticheta de net (dreptunghi cu varf)"""
    w = 7.2 * len(s) + 10
    if side == 'r':
        el.append(f'<polygon points="{x},{y} {x+8},{y-8} {x+8+w},{y-8} {x+8+w},{y+8} {x+8},{y+8}" '
                  f'fill="white" stroke="{c}" stroke-width="1.2"/>')
        text(x + 12, y + 4, s, 11, c=c)
    else:
        el.append(f'<polygon points="{x},{y} {x-8},{y-8} {x-8-w},{y-8} {x-8-w},{y+8} {x-8},{y+8}" '
                  f'fill="white" stroke="{c}" stroke-width="1.2"/>')
        text(x - 12, y + 4, s, 11, anchor='end', c=c)


def gnd(x, y, c=INK):
    line(x, y, x, y + 8, c)
    line(x - 10, y + 8, x + 10, y + 8, c, 2)
    line(x - 6, y + 12, x + 6, y + 12, c, 2)
    line(x - 2, y + 16, x + 2, y + 16, c, 2)


def sgnd(x, y, c=SEC):
    """masa secundarului (simbol triunghi)"""
    line(x, y, x, y + 8, c)
    el.append(f'<polygon points="{x-9},{y+8} {x+9},{y+8} {x},{y+18}" fill="none" stroke="{c}" stroke-width="1.6"/>')


def _two(x1, y1, x2, y2, body=40):
    """intoarce (centru, vertical?) si deseneaza firele pana la corp"""
    vert = x1 == x2
    if vert:
        cy = (y1 + y2) / 2
        line(x1, y1, x1, cy - body / 2)
        line(x1, cy + body / 2, x1, y2)
        return x1, cy, True
    cx = (x1 + x2) / 2
    line(x1, y1, cx - body / 2, y1)
    line(cx + body / 2, y1, x2, y1)
    return cx, y1, False


def R(x1, y1, x2, y2, name, val, extra=None, side=1):
    cx, cy, v = _two(x1, y1, x2, y2, 36)
    if v:
        el.append(f'<rect x="{cx-7}" y="{cy-18}" width="14" height="36" fill="white" stroke="{INK}" stroke-width="1.6"/>')
        tx = cx + 12 if side > 0 else cx - 12
        a = 'start' if side > 0 else 'end'
        text(tx, cy - 3, name, 11, a, weight='bold'); text(tx, cy + 11, val, 11, a)
    else:
        el.append(f'<rect x="{cx-18}" y="{cy-7}" width="36" height="14" fill="white" stroke="{INK}" stroke-width="1.6"/>')
        text(cx, cy - 12, f'{name} {val}', 11, 'middle')
    if extra == 'ntc':
        line(cx - 14, cy + 12, cx + 14, cy - 12, INK, 1.2); text(cx + 16, cy + 16, 't°', 10)


def FUSE(x1, y1, x2, y2, name, val):
    cx, cy, v = _two(x1, y1, x2, y2, 36)
    el.append(f'<rect x="{cx-18}" y="{cy-6}" width="36" height="12" fill="white" stroke="{INK}" stroke-width="1.6"/>')
    line(cx - 18, cy, cx + 18, cy, INK, 1)
    text(cx, cy - 11, f'{name} {val}', 11, 'middle')


def C(x1, y1, x2, y2, name, val, pol=False, side=1):
    cx, cy, v = _two(x1, y1, x2, y2, 10)
    if v:
        line(cx - 13, cy - 5, cx + 13, cy - 5, INK, 2.2)
        if pol:
            el.append(f'<path d="M {cx-13} {cy+8} Q {cx} {cy+1} {cx+13} {cy+8}" fill="none" stroke="{INK}" stroke-width="2.2"/>')
            text(cx - 18, cy - 8, '+', 11, 'middle')
        else:
            line(cx - 13, cy + 5, cx + 13, cy + 5, INK, 2.2)
        tx = cx + 17 if side > 0 else cx - 17
        a = 'start' if side > 0 else 'end'
        text(tx, cy - 3, name, 11, a, weight='bold'); text(tx, cy + 11, val, 11, a)
    else:
        line(cx - 5, cy - 13, cx - 5, cy + 13, INK, 2.2)
        line(cx + 5, cy - 13, cx + 5, cy + 13, INK, 2.2)
        text(cx, cy - 18, f'{name} {val}', 11, 'middle')


def D(xa, ya, xk, yk, name, val, kind='d', side=1):
    """dioda de la anod (xa,ya) la catod (xk,yk)"""
    cx, cy, v = _two(xa, ya, xk, yk, 24)
    if v:
        s = 1 if yk > ya else -1
        el.append(f'<polygon points="{cx-11},{cy-12*s} {cx+11},{cy-12*s} {cx},{cy+10*s}" fill="white" stroke="{INK}" stroke-width="1.6"/>')
        line(cx - 11, cy + 10 * s, cx + 11, cy + 10 * s, INK, 2)
        if kind == 'z':
            line(cx - 11, cy + 10 * s, cx - 15, cy + 6 * s, INK, 2)
        if kind == 's':
            line(cx - 11, cy + 10 * s, cx - 11, cy + 6 * s, INK, 2); line(cx + 11, cy + 10 * s, cx + 11, cy + 14 * s, INK, 2)
        tx = cx + 16 if side > 0 else cx - 16
        a = 'start' if side > 0 else 'end'
        text(tx, cy - 3, name, 11, a, weight='bold'); text(tx, cy + 11, val, 11, a)
    else:
        s = 1 if xk > xa else -1
        el.append(f'<polygon points="{cx-12*s},{cy-11} {cx-12*s},{cy+11} {cx+10*s},{cy}" fill="white" stroke="{INK}" stroke-width="1.6"/>')
        line(cx + 10 * s, cy - 11, cx + 10 * s, cy + 11, INK, 2)
        if kind == 's':
            line(cx + 10 * s, cy - 11, cx + 14 * s, cy - 11, INK, 2); line(cx + 10 * s, cy + 11, cx + 6 * s, cy + 11, INK, 2)
        text(cx, cy - 16, f'{name} {val}', 11, 'middle')


def coil(x, y1, y2, c=INK, left=False):
    """bobina verticala (semicercuri)"""
    n = 4
    h = (y2 - y1) / n
    d = f'M {x} {y1} '
    for k in range(n):
        sweep = 0 if left else 1
        d += f'A {h/2} {h/2} 0 0 {sweep} {x} {y1 + (k+1)*h} '
    el.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="1.8"/>')


def L(x1, y1, x2, y2, name, val):
    cx, cy, v = _two(x1, y1, x2, y2, 48)
    n = 4; w = 48 / n
    d = f'M {cx-24} {cy} '
    for k in range(n):
        d += f'A {w/2} {w/2} 0 0 1 {cx-24+(k+1)*w} {cy} '
    el.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.8"/>')
    text(cx, cy - 16, f'{name} {val}', 11, 'middle')


def mosfet(x, y, name, val):
    """drena (x,y-40), sursa (x,y+40), grila (x-50,y)"""
    line(x, y - 40, x, y - 18); line(x, y + 18, x, y + 40)
    line(x - 14, y - 20, x - 14, y + 20, INK, 2.4)
    line(x - 24, y - 16, x - 24, y + 16, INK, 2.4)
    line(x - 50, y, x - 24, y)
    for yy in (-14, 0, 14):
        line(x - 14, y + yy, x, y + yy)
    line(x, y - 18, x, y - 14); line(x, y + 14, x, y + 18); line(x, y, x, y + 14)
    el.append(f'<polygon points="{x-14},{y} {x-6},{y-5} {x-6},{y+5}" fill="{INK}"/>')
    text(x + 10, y - 4, name, 11, weight='bold'); text(x + 10, y + 10, val, 11)


def ic(x, y, w, h, name, val, pins):
    """pins: lista (latura, offset, nr, nume) ; intoarce dict nume->(x,y)"""
    el.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f7f2" stroke="{INK}" stroke-width="1.8"/>')
    text(x + w / 2, y + 18, name, 12, 'middle', weight='bold'); text(x + w / 2, y + 32, val, 11, 'middle')
    pos = {}
    for side, off, nr, nm in pins:
        if side == 'l':
            px, py = x - 20, y + off; line(px, py, x, py); text(x + 5, py + 4, nm, 10); text(x - 3, py - 3, str(nr), 9, 'end')
        elif side == 'r':
            px, py = x + w + 20, y + off; line(x + w, py, px, py); text(x + w - 5, py + 4, nm, 10, 'end'); text(x + w + 3, py - 3, str(nr), 9)
        elif side == 'b':
            px, py = x + off, y + h + 20; line(px, y + h, px, py); text(px, y + h - 6, nm, 10, 'middle')
        pos[nm] = (px, py)
    return pos


# =====================================================================
# Titlu si bariera de izolare
text(20, 30, 'Sursa flyback 90 W (12 V / 7.5 A), 150...264 VAC - schema electrica', 17, weight='bold')
text(20, 50, 'UC3845, DCM, fsw = 70 kHz, transformator ER35/3C90 Np:Ns:Naux = 31:4:5, Lp = 200 uH', 12)
BX = 720
line(BX, 70, BX, 985, '#888', 1.4, '8,6')
text(BX - 6, 100, 'PRIMAR', 12, 'end', PRI, 'bold'); text(BX + 6, 100, 'SECUNDAR', 12, 'start', SEC, 'bold')
text(BX + 6, 84, 'bariera de izolare 4240 Vdc', 10, 'start', '#666')

# =====================================================================
# ETAJ DE INTRARE
Y0, YG = 130, 470
el.append(f'<circle cx="40" cy="{Y0}" r="5" fill="white" stroke="{INK}" stroke-width="1.6"/>')
el.append(f'<circle cx="40" cy="300" r="5" fill="white" stroke="{INK}" stroke-width="1.6"/>')
text(30, Y0 + 4, 'L', 12, 'end', weight='bold'); text(30, 304, 'N', 12, 'end', weight='bold')
text(20, 340, 'J1 150...264 VAC', 11); text(20, 354, '50/60 Hz', 11)
FUSE(45, Y0, 135, Y0, 'F1', '2.5 AT')
R(135, Y0, 235, Y0, 'NTC1', '15 Ω', extra='ntc')
# punte
bx, by = 320, 230
el.append(f'<polygon points="{bx},{by-60} {bx+60},{by} {bx},{by+60} {bx-60},{by}" fill="white" stroke="{INK}" stroke-width="1.6"/>')
for (ax, ay, kx, ky) in [(bx-60, by, bx, by-60), (bx, by+60, bx+60, by), (bx, by+60, bx-60, by), (bx+60, by, bx, by-60)]:
    mx, my = (ax + kx) / 2, (ay + ky) / 2
    el.append(f'<circle cx="{mx}" cy="{my}" r="2" fill="{INK}"/>')
text(bx, by + 4, 'BR1', 11, 'middle', weight='bold'); text(bx - 15, by + 92, 'GBU4J 4 A/600 V', 10, 'end')
wire((235, Y0), (250, Y0), (250, by), (bx - 60, by))
wire((45, 300), (bx + 80, 300), (bx + 80, by), (bx + 60, by))
wire((bx, by - 60), (bx, Y0)); dot(bx, Y0)
wire((bx, by + 60), (bx, YG))
# rail VBULK si masa primara
wire((bx, Y0), (640, Y0), c=PRI)
wire((bx, YG), (600, YG))
C(420, Y0, 420, YG, 'Cbulk', '150 uF/400 V', pol=True); dot(420, Y0); dot(420, YG)
gnd(420, YG)
text(430, Y0 - 8, 'VBULK 181...373 V', 10, c=PRI)

# =====================================================================
# SNUBBER + TRANSFORMATOR + MOSFET
PX = 640
R(500, Y0, 500, 230, 'Rsn', '6.8 kΩ/5 W', side=-1); dot(500, Y0)
C(560, Y0, 560, 230, 'Csn', '22 nF/630 V'); dot(560, Y0)
wire((500, 230), (560, 230)); dot(530, 230)
D(530, 320, 530, 230, 'Dsn', 'UF4007', side=-1)
coil(PX, 160, 280, PRI)
wire((PX, Y0), (PX, 160), c=PRI); dot(PX, Y0)
dot(PX + 12, 166, PRI)
text(PX - 8, 300, 'Np = 31', 10, 'end', PRI)
wire((PX, 280), (PX, 340)); wire((530, 320), (PX, 320)); dot(PX, 320)
text(PX - 6, 336, 'DRAIN', 9, 'end', c='#555')
# miez
line(PX + 34, 150, PX + 34, 290, INK, 2); line(PX + 40, 150, PX + 40, 290, INK, 2)
text(PX + 37, 145, 'T1', 12, 'middle', weight='bold')
text(PX + 37, 305, 'ER35', 9, 'middle'); text(PX + 37, 317, '3C90', 9, 'middle')
text(PX + 37, 329, 'lg=0.63', 9, 'middle')
mosfet(PX, 380, 'Q1', 'IPA65R190C7')
R(PX, 420, PX, YG, 'Rs', '0.22 Ω (2x0.47)', side=1)
wire((600, YG), (PX, YG)); dot(600, YG)
dot(PX, 430); label(PX, 430, 'CS', 'l')
R(500, 380, 590, 380, 'Rg', '10 Ω'); label(500, 380, 'OUT', 'l')
el.append(f'<rect x="465" y="95" width="125" height="245" fill="none" stroke="#999" stroke-dasharray="4,3"/>')
text(470, 92, 'snubber RCD', 10, c='#666')

# =====================================================================
# SECUNDAR + IESIRE
SX = 800
coil(SX, 160, 280, SEC, left=True)
dot(SX - 12, 274, SEC)
text(SX + 8, 300, 'Ns = 4 (folie)', 10, c=SEC)
YS, YSG = Y0, 380
wire((SX, 160), (SX, YS), c=SEC)
D(SX, YS, 920, YS, 'D2', 'MBR20100CT (2x)', kind='s')
wire((SX, 280), (SX, YSG))
wire((920, YS), (1180, YS), c=SEC); wire((SX, YSG), (1420, YSG))
C(980, YS, 980, YSG, 'C5-C8', '4x2700 uF/16 V', pol=True); dot(980, YS); dot(980, YSG)
text(990, YSG - 50, 'FM, ESR 4.3 mΩ', 9, c='#555')
L(1060, YS, 1180, YS, 'L2', '1 uH/10 A')
dot(1040, YS); label(1040, YS - 40, 'VC1', 'r', SEC); wire((1040, YS), (1040, YS - 40))
wire((1180, YS), (1420, YS), c=SEC)
C(1220, YS, 1220, YSG, 'C9', '1000 uF/16 V', pol=True); dot(1220, YS); dot(1220, YSG)
R(1320, YS, 1320, YSG, 'Rd', '150 Ω (dummy)'); dot(1320, YS); dot(1320, YSG)
for yy in (YS, YSG):
    el.append(f'<circle cx="1425" cy="{yy}" r="5" fill="white" stroke="{INK}" stroke-width="1.6"/>')
text(1435, YS + 4, '+12 V', 13, weight='bold', c=SEC); text(1435, YS + 20, '7.5 A', 11, c=SEC)
text(1435, YSG + 4, '0 V', 13, weight='bold', c=SEC)
sgnd(1100, YSG); dot(1100, YSG)
# condensator Y
C(BX - 40, 505, BX + 40, 505, 'CY1', '2.2 nF Y1')
wire((BX - 40, 505), (BX - 60, 505)); gnd(BX - 60, 505)
wire((BX + 40, 505), (BX + 60, 505)); sgnd(BX + 60, 505)

# =====================================================================
# COMANDA UC3845
pins = [('l', 40, 8, 'VREF'), ('l', 100, 4, 'RT/CT'), ('l', 160, 1, 'COMP'), ('l', 220, 2, 'FB'),
        ('r', 40, 7, 'VCC'), ('r', 100, 6, 'OUT'), ('r', 160, 3, 'ISENSE'), ('b', 80, 5, 'GND')]
P = ic(280, 600, 160, 250, 'U1', 'UC3845', pins)
text(280, 590, 'COMANDA (primar)', 12, c=PRI, weight='bold')
# RT/CT
vx, vy = P['VREF']; rx, ry = P['RT/CT']
wire((vx, vy), (200, vy)); wire((rx, ry), (200, ry))
R(200, vy, 200, ry, 'RT', '12.4 kΩ', side=-1); dot(200, vy); dot(200, ry)
C(60, ry, 60, ry + 70, 'CT', '1 nF', side=1); wire((200, ry), (60, ry)); gnd(60, ry + 70)
wire((200, vy), (100, vy)); label(100, vy, 'VREF', 'l')
# compensare EA: R5 || C2 intre COMP si FB, R4 FB -> masa
cx_, cy_ = P['COMP']; fx, fy = P['FB']
wire((cx_, cy_), (210, cy_)); wire((fx, fy), (210, fy))
R(210, cy_, 210, fy, 'R5', '10 kΩ', side=1); dot(210, cy_); dot(210, fy)
wire((210, cy_), (150, cy_)); wire((210, fy), (150, fy))
C(150, cy_, 150, fy, 'C2', '4.7 nF', side=-1)
wire((210, fy), (210, fy + 30)); R(210, fy + 30, 210, fy + 100, 'R4', '8.2 kΩ'); gnd(210, fy + 100)
wire((150, fy), (90, fy)); label(90, fy, 'FB', 'l'); dot(150, fy)
# VCC
vcx, vcy = P['VCC']
wire((vcx, vcy), (600, vcy)); dot(540, vcy); dot(600, vcy)
C(540, vcy, 540, vcy + 80, 'Cvcc', '100 uF', pol=True, side=-1); gnd(540, vcy + 80)
R(600, vcy - 100, 600, vcy, 'Rstart', '2x100 kΩ'); label(600, vcy - 100, 'VBULK', 'r', PRI)
D(645, vcy, 600, vcy, 'Daux', '1N4148')
coil(645, vcy + 10, vcy + 90, PRI, left=True); wire((645, vcy), (645, vcy + 10))
dot(657, vcy + 16, PRI); gnd(645, vcy + 90)
text(632, vcy + 62, 'Naux = 5', 10, 'end', c=PRI)
# OUT, ISENSE
ox, oy = P['OUT']; label(ox, oy, 'OUT', 'r')
ix, iy = P['ISENSE']
wire((ix, iy), (500, iy)); dot(500, iy)
C(500, iy, 500, iy + 70, 'Cf', '470 pF', side=-1); gnd(500, iy + 70)
R(500, iy, 600, iy, 'Rf', '1 kΩ'); label(600, iy, 'CS', 'r')
gx, gy = P['GND']; gnd(gx, gy)
text(300, 994, 'OVP: Zener 18 V (Vcc) + tiristor pe COMP, cu zavorare', 10, c='#555')

# =====================================================================
# REACTIE: optocuplor + TL431
ox0, oy0 = BX - 60, 690
el.append(f'<rect x="{ox0}" y="{oy0}" width="120" height="110" fill="#f7f7f2" stroke="{INK}" stroke-width="1.6"/>')
text(BX, oy0 - 8, 'U2 PC817 (CTR 1...3)', 11, 'middle', weight='bold')
# fototranzistor (stanga)
tx_ = ox0 + 35
line(tx_, oy0 + 35, tx_, oy0 + 75, INK, 2.4)
line(tx_, oy0 + 45, ox0, oy0 + 25); line(tx_, oy0 + 65, ox0, oy0 + 90)
line(ox0, oy0 + 25, ox0 - 30, oy0 + 25); line(ox0, oy0 + 90, ox0 - 30, oy0 + 90)
label(ox0 - 30, oy0 + 25, 'VREF', 'l'); label(ox0 - 30, oy0 + 90, 'FB', 'l')
text(ox0 + 4, oy0 + 20, 'C', 9); text(ox0 + 4, oy0 + 104, 'E', 9)
# LED (dreapta)
lx = ox0 + 90
el.append(f'<polygon points="{lx-10},{oy0+40} {lx+10},{oy0+40} {lx},{oy0+60}" fill="white" stroke="{INK}" stroke-width="1.6"/>')
line(lx - 10, oy0 + 60, lx + 10, oy0 + 60, INK, 2)
line(lx, oy0 + 25, lx, oy0 + 40); line(lx, oy0 + 60, lx, oy0 + 90)
line(lx, oy0 + 25, ox0 + 150, oy0 + 25); line(lx, oy0 + 90, ox0 + 150, oy0 + 90)
for k in (0, 10):
    line(lx - 14, oy0 + 45 + k, lx - 26, oy0 + 45 + k, '#777', 1.2)
LA = (ox0 + 150, oy0 + 25); KT = (ox0 + 150, oy0 + 90)
dot(*LA); dot(*KT)
# Rb paralel cu LED
R(ox0 + 150, LA[1], ox0 + 150, KT[1], 'Rb', '1 kΩ', side=1)
wire(LA, (ox0 + 230, LA[1])); R(ox0 + 230, LA[1], ox0 + 330, LA[1], 'RF', '3.9 kΩ')
wire((ox0 + 330, LA[1]), (ox0 + 380, LA[1])); dot(ox0 + 380, LA[1])
# alimentarea RF: Zener 10 V
ZX, ZY = ox0 + 380, LA[1]
R(ZX, ZY - 110, ZX, ZY, 'Rz', '680 Ω', side=1); label(ZX, ZY - 110, 'VC1', 'r', SEC)
wire((ZX, ZY), (ZX + 60, ZY)); dot(ZX + 60, ZY)
D(ZX + 60, ZY + 80, ZX + 60, ZY, 'Dz', '10 V', kind='z'); sgnd(ZX + 60, ZY + 80)
wire((ZX + 60, ZY), (ZX + 130, ZY)); C(ZX + 130, ZY, ZX + 130, ZY + 80, 'Cz', '10 uF'); sgnd(ZX + 130, ZY + 80)
# TL431
TX, TY = ox0 + 300, 860
wire(KT, (TX, KT[1]), (TX, TY - 30)); dot(TX, KT[1])
el.append(f'<polygon points="{TX-11},{TY+10} {TX+11},{TY+10} {TX},{TY-10}" fill="white" stroke="{INK}" stroke-width="1.6"/>')
line(TX - 11, TY - 10, TX + 11, TY - 10, INK, 2); line(TX + 11, TY - 10, TX + 15, TY - 6, INK, 2)
line(TX, TY - 30, TX, TY - 10); line(TX, TY + 10, TX, TY + 40); sgnd(TX, TY + 40)
line(TX - 4, TY + 2, TX - 40, TY + 2)
text(TX + 16, TY + 4, 'U3 TL431', 11, weight='bold')
# divizor si compensare
RX = TX - 40
dot(RX, TY + 2)
R(RX, TY - 140 + 40, RX, TY + 2, 'R2', '9.53 kΩ', side=-1)
label(RX, TY - 100, 'VC1', 'l', SEC)
wire((RX, TY + 2), (RX, TY + 20)); R(RX, TY + 20, RX, TY + 100, 'R1', '2.49 kΩ', side=-1); sgnd(RX, TY + 100)
# R3 + C1 intre catod si REF
CX3 = TX + 90
wire((TX, TY - 30), (CX3, TY - 30)); dot(TX, TY - 30)
R(CX3, TY - 30, CX3, TY + 40, 'R3', '47 kΩ')
C(CX3, TY + 40, CX3, TY + 110, 'C1', '33 nF')
wire((CX3, TY + 110), (CX3, TY + 118), (RX + 20, TY + 118), (RX + 20, TY + 2))
dot(RX + 20, TY + 2)
text(BX + 20, 994, 'REACTIE (secundar): TL431 + compensator tip 2 (fz = 100 Hz)', 11, c=SEC, weight='bold')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<rect width="{W}" height="{H}" fill="white"/>' + '\n'.join(el) + '</svg>')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema_electrica.svg')
open(out, 'w', encoding='utf-8').write(svg)
print('scris', out)
