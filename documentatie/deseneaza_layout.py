#!/usr/bin/env python3
"""
Desen de plasare (layout) la scara si desen mecanic pentru sursa flyback 90 W.
Placa: 127 x 76 mm (dimensiunile maxime din PS100: 76 x 127 x 34 mm).
Rulare: python3 deseneaza_layout.py -> layout_plasare.svg, desen_mecanic.svg
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
K = 7.0            # px / mm
OX, OY = 70, 80    # originea placii in px


def P(x, y):
    return OX + x * K, OY + y * K


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.el = w, h, []

    def rect(self, x, y, w, h, fill='none', stroke='#222', sw=1.4, dash=None, rx=0, mm=True):
        if mm:
            (x, y), w, h = P(x, y), w * K, h * K
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.el.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                       f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def circ(self, x, y, r, fill='none', stroke='#222', sw=1.4):
        (x, y) = P(x, y)
        self.el.append(f'<circle cx="{x}" cy="{y}" r="{r*K}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def line(self, x1, y1, x2, y2, c='#222', sw=1.4, dash=None, mm=True):
        if mm:
            (x1, y1), (x2, y2) = P(x1, y1), P(x2, y2)
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.el.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{sw}"{d}/>')

    def poly(self, pts, fill='none', stroke='#222', sw=1.4, op=1):
        s = ' '.join(f'{P(x, y)[0]},{P(x, y)[1]}' for x, y in pts)
        self.el.append(f'<polygon points="{s}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=11, anchor='middle', c='#222', weight='normal', mm=True):
        if mm:
            x, y = P(x, y)
        s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        self.el.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, Arial" font-size="{size}" '
                       f'text-anchor="{anchor}" fill="{c}" font-weight="{weight}">{s}</text>')

    def save(self, fn):
        s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
             f'viewBox="0 0 {self.w} {self.h}"><rect width="{self.w}" height="{self.h}" fill="white"/>'
             + '\n'.join(self.el) + '</svg>')
        open(os.path.join(HERE, fn), 'w', encoding='utf-8').write(s)


PRI = '#dbe8f7'; SEC = '#fbe3d3'; HS = '#c9c9c9'
BW, BH = 127, 76

# ======================================================== LAYOUT (vedere de sus)
s = Svg(int(BW * K + 2 * OX + 330), int(BH * K + OY + 170))
s.text(OX, 30, 'Plasarea componentelor - vedere de sus (scara 1:1, cote in mm)', 16, 'start',
       weight='bold', mm=False)
s.text(OX, 52, 'Placa FR4 2 straturi, 1.6 mm, Cu 70 um, 127 x 76 mm; albastru = primar, portocaliu = secundar',
       11, 'start', mm=False)
s.rect(0, 0, BW, BH, fill='#2e7d32', stroke='#14421a', sw=2)
s.rect(0.6, 0.6, BW - 1.2, BH - 1.2, fill='#3c9a43', stroke='none')
# zone
s.rect(1, 1, 73, BH - 2, fill=PRI, stroke='none')
s.rect(82, 1, BW - 83, BH - 2, fill=SEC, stroke='none')
# fanta de izolare + distanta de fuga
s.poly([(74, 1), (82, 1), (82, BH - 1), (74, BH - 1)], fill='#ffffff', stroke='#999', sw=1, op=0.85)
s.rect(77, 50, 2, 22, fill='#111', stroke='none')
s.text(78, 47, 'fanta 2 mm', 9)
s.text(78, 32, '8 mm', 10, weight='bold'); s.text(78, 36, 'izolatie', 9); s.text(78, 39.5, 'intarita', 9)
# gauri de prindere (M3, cu inel de cupru doar unde e permis)
for (x, y) in [(4, 4), (BW - 4, 4), (4, BH - 4), (BW - 4, BH - 4)]:
    s.circ(x, y, 1.6, fill='white', stroke='#111')
    s.circ(x, y, 3.2, stroke='#999', sw=0.8)

# -- primar
s.rect(3, 9, 12, 9.5, fill='#fff', stroke='#111'); s.text(9, 15, 'J1', 10, weight='bold'); s.text(9, 22, 'B3P-VH', 8)
s.rect(3, 26, 9, 24, fill='#fff', stroke='#111'); s.text(7.5, 38, 'F1', 10, weight='bold'); s.text(7.5, 42, '5x20', 8)
s.circ(9, 58, 5, fill='#fff', stroke='#111'); s.text(9, 59, 'NTC1', 9, weight='bold')
s.rect(17, 25, 4.5, 22, fill='#555', stroke='#111'); s.text(19, 51, 'BR1', 10, weight='bold')
s.circ(33, 58, 12.5, fill='#1c3f8a', stroke='#111'); s.text(33, 57, 'Cbulk', 10, c='white', weight='bold')
s.text(33, 61, '150u/400V', 8, c='white'); s.text(33, 64.5, '25x30', 8, c='white')
# radiator MOSFET + Q1
s.rect(27, 4, 30, 13, fill=HS, stroke='#111'); s.text(42, 10, 'radiator HS1 (Q1)', 9)
s.rect(36, 15.5, 10, 4.5, fill='#222', stroke='#111'); s.text(41, 24, 'Q1', 10, weight='bold')
# snubber
s.rect(50, 22, 18, 5, fill='#e8e2c8', stroke='#111'); s.text(59, 25.8, 'Rsn 5 W', 8)
s.rect(50, 29, 13, 5, fill='#d8c25e', stroke='#111'); s.text(56.5, 32.6, 'Csn', 8)
s.rect(64, 29.5, 6, 3, fill='#333', stroke='#111'); s.text(67, 37, 'Dsn', 8)
s.rect(47, 38, 5, 2.5, fill='#555', stroke='#111'); s.text(49.5, 44, 'Rs', 8)
# comanda
s.rect(48, 52, 9, 6, fill='#111', stroke='#111'); s.text(52.5, 56, 'U1', 9, c='white', weight='bold')
s.text(52.5, 63, 'UC3845', 8)
s.circ(62, 50, 3, fill='#1c3f8a', stroke='#111'); s.text(62, 51, 'Cvcc', 7, c='white')
for k, (x, y) in enumerate([(44, 64), (48, 66), (52, 66), (56, 66), (60, 64)]):
    s.rect(x, y, 3, 1.6, fill='#c9a37a', stroke='#111', sw=0.8)
s.text(52, 71, 'RT, CT, R4, R5, C2, Rf, Cf', 8)
s.rect(64, 60, 6, 4, fill='#c9a37a', stroke='#111'); s.text(67, 67.5, 'Rstart', 8)
# -- transformator (peste bariera)
s.rect(58, 33, 38, 32, fill='#f2d36b', stroke='#111', sw=1.6)
s.rect(63, 36, 28, 26, fill='#7a7a7a', stroke='#111')
s.text(77, 48, 'T1', 12, c='white', weight='bold'); s.text(77, 53, 'ER35/3C90', 9, c='white')
s.text(77, 57, 'carcasa orizontala', 8, c='white')
# optocuplor + Y peste fanta
s.rect(74.5, 66, 7, 6, fill='#fff', stroke='#111'); s.text(78, 70.5, 'U2', 8, weight='bold')
s.rect(73, 19, 10, 4, fill='#3aa0d8', stroke='#111'); s.text(78, 21.8, 'CY1', 8, weight='bold')
# -- secundar
s.rect(86, 4, 30, 13, fill=HS, stroke='#111'); s.text(101, 10, 'radiator HS2 (D2)', 9)
s.rect(95, 15.5, 10, 4.5, fill='#222', stroke='#111'); s.text(100, 24, 'D2', 10, weight='bold')
for k, (x, y) in enumerate([(105, 31), (119, 31), (105, 47), (119, 47)]):
    s.circ(x, y, 7.8, fill='#1c3f8a', stroke='#111')
    s.text(x, y + 1, f'C{5+k}', 9, c='white', weight='bold')
s.text(112, 40.5, '4x2700u/16V', 7)
s.circ(103, 64, 5.5, fill='#7d5a2a', stroke='#111'); s.text(103, 65, 'L2', 9, c='white', weight='bold')
s.circ(116, 66, 5, fill='#1c3f8a', stroke='#111'); s.text(116, 67, 'C9', 9, c='white', weight='bold')
s.rect(86, 66, 8, 5, fill='#111', stroke='#111'); s.text(90, 69.5, 'U3', 7, c='white')
s.text(90, 63.5, 'TL431, R1-R3', 7)
s.rect(122, 58, 4, 3, fill='#c0392b', stroke='#111'); s.rect(122, 63, 4, 3, fill='#111', stroke='#111')
s.text(124, 57.3, '+12V', 7, weight='bold'); s.text(124, 69, '0V', 7, weight='bold')
s.text(124, 72, 'cablu', 6)
# bucle critice
s.poly([(36, 20), (58, 34), (58, 40), (49, 40), (45, 54), (33, 46)], fill='#ff0000', stroke='#c00', sw=1.5, op=0.12)
s.text(40, 31, 'bucla 1', 9, c='#c00', weight='bold')
s.poly([(97, 33), (98, 20), (104, 20), (104, 30)], fill='#ff0000', stroke='#c00', sw=1.5, op=0.12)
s.text(100.5, 27, 'bucla 2', 9, c='#c00', weight='bold')
# cote
s.line(0, BH + 6, BW, BH + 6, '#333', 1); s.text(BW / 2, BH + 10.5, '127', 11, weight='bold')
s.line(-3.5, 0, -3.5, BH, '#333', 1); s.text(-5, BH / 2, '76', 11, 'end', weight='bold')
# legenda / reguli
lx = OX + BW * K + 25
reg = ['Reguli de layout:',
       '1. Bucla 1 (Cbulk - T1 - Q1 - Rs) cat mai',
       '   mica: inductanta parazita -> varfuri',
       '   pe drena, EMI.',
       '2. Bucla 2 (Ns - D2 - C5..C8) cat mai mica:',
       '   curent de varf 32 A.',
       '3. Snubber-ul langa T1/Q1, trasee scurte.',
       '4. Masa: punct stea la (-) Cbulk; masa',
       '   semnalului UC3845 separata de Rs,',
       '   unita intr-un singur punct.',
       '5. Rf/Cf langa pinul ISENSE (pin 3).',
       '6. Izolatie intarita primar-secundar:',
       '   distanta de fuga >= 8 mm, fanta sub',
       '   U2; CY1 si T1 peste bariera.',
       '7. Radiatoarele HS1 (primar) si HS2',
       '   (secundar) separate electric.',
       '8. Trasee de 7.5 A: latime >= 4 mm',
       '   (70 um) + cositorire; cablu de',
       '   iesire lipit direct (cf. PS100).',
       '9. Nodul DRAIN: suprafata minima',
       '   (dV/dt mare -> zgomot capacitiv).']
for k, t in enumerate(reg):
    s.text(lx, OY + 14 + k * 17, t, 11 if k else 13, 'start', mm=False, weight='bold' if k == 0 else 'normal')
s.save('layout_plasare.svg')

# ======================================================== DESEN MECANIC
m = Svg(1100, 640)
m.text(40, 30, 'Desen mecanic - vedere laterala si radiatoare (cote in mm)', 16, 'start', weight='bold', mm=False)
# vedere laterala placa (x: 0..127, inaltimi)
S2 = 5.0
X0, Y0 = 60, 330


def L(x, y):
    return X0 + x * S2, Y0 - y * S2


def box(x, y, w, h, fill, label=None):
    (a, b) = L(x, y + h)
    m.el.append(f'<rect x="{a}" y="{b}" width="{w*S2}" height="{h*S2}" fill="{fill}" stroke="#111" stroke-width="1.2"/>')
    if label:
        m.text(a + w * S2 / 2, b - 5, label, 10, mm=False)


box(0, -1.6, 127, 1.6, '#2e7d32')
for x in (4, 123):
    box(x - 2.5, -1.6 - 6, 5, 6, '#e0c040')
m.text(L(2, -10)[0], L(2, -10)[1], 'distantiere 6 mm (montaj pe placa metalica)', 10, 'start', mm=False)
box(20.5, 0, 25, 30, '#1c3f8a', 'Cbulk 30')
box(27, 0, 30, 25, '#c9c9c9', 'HS1 25')
box(58, 0, 40, 33, '#f2d36b', 'T1 ~33')
box(86, 0, 30, 25, '#c9c9c9', 'HS2 25')
box(96, 0, 16, 21, '#1c3f8a', 'C5..C8 21')
box(98.5, 0, 11, 21, '#7d5a2a')
# cota de inaltime maxima
a, b = L(-6, 34)
m.el.append(f'<line x1="{L(-8,34)[0]}" y1="{b}" x2="{L(130,34)[0]}" y2="{b}" stroke="#c00" stroke-dasharray="6,4"/>')
m.text(L(130, 34)[0], b - 5, 'inaltime maxima 34 mm (PS100)', 10, 'end', c='#c00', mm=False)
m.el.append(f'<line x1="{L(0,-12)[0]}" y1="{L(0,-12)[1]}" x2="{L(127,-12)[0]}" y2="{L(127,-12)[1]}" stroke="#333"/>')
m.text(L(63.5, -15)[0], L(63.5, -15)[1], '127', 11, mm=False, weight='bold')

# radiator (profil U) - vedere de sus si frontala
RX, RY = 120, 450
m.text(RX, RY - 20, 'Radiator HS1 / HS2 (profil U, aluminiu 1.5 mm, eloxat negru)', 12, 'start', weight='bold', mm=False)
S3 = 6
pts = [(0, 0), (30, 0), (30, 25), (28.5, 25), (28.5, 1.5), (1.5, 1.5), (1.5, 25), (0, 25)]
poly = ' '.join(f'{RX + x*S3},{RY + 25*S3 - y*S3}' for x, y in pts)
m.el.append(f'<polygon points="{poly}" fill="#c9c9c9" stroke="#111" stroke-width="1.2"/>')
m.el.append(f'<rect x="{RX + 10*S3}" y="{RY + 25*S3 - 17*S3}" width="{10*S3}" height="{15*S3}" fill="#222" stroke="#111"/>')
m.el.append(f'<circle cx="{RX + 15*S3}" cy="{RY + 25*S3 - 13*S3}" r="{1.6*S3}" fill="white" stroke="#111"/>')
m.text(RX + 15 * S3, RY + 25 * S3 - 4 * S3, 'TO-220', 9, c='white', mm=False)
m.text(RX + 15 * S3, RY + 25 * S3 + 18, '30', 11, mm=False, weight='bold')
m.text(RX - 10, RY + 12.5 * S3, '25', 11, 'end', mm=False, weight='bold')
txt = ['HS1 (Q1): P = 1.75 W, Rth,sa necesar <= 30 K/W',
       'HS2 (D2): P = 5.9 W, Rth,sa necesar <= 10 K/W',
       '  -> profil U 30x25x13 mm: ~12...15 K/W in convectie',
       '     naturala; cu ventilatie fortata (PS100: forced air)',
       '     scade sub 8 K/W -> suficient pentru ambele.',
       'Montaj: surub M3, saiba izolatoare + folie termica',
       '  (Rth,cs ~ 0.5 K/W); Q1 in capsula FullPAK (izolata).',
       'Placa se monteaza pe placa metalica prin 4 distantiere',
       '  M3 x 6 mm (gauri la 4 mm de margini).',
       'Observatie: T1 (ER35, carcasa orizontala) are ~33 mm;',
       '  daca depaseste 34 mm se alege un miez low-profile',
       '  cu Ae ~1.1 cm2 (ex. EFD/ER plat) - de verificat in catalog.']
for k, t in enumerate(txt):
    m.text(RX + 230, RY + k * 16, t, 11, 'start', mm=False)
m.save('desen_mecanic.svg')
print('scris layout_plasare.svg, desen_mecanic.svg')
