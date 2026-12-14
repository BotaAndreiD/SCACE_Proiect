#!/usr/bin/env python3
"""
Genereaza schema LTspice (.asc) a sursei flyback 90 W si variantele de simulare.

O singura lista de componente -> aceeasi schema pentru toate simularile; difera
doar parametrii (.param) si directivele de analiza. Componentele sunt legate
prin etichete de net (FLAG) puse pe fiecare pin, grupate pe blocuri functionale.

Valorile provin din scripturile MATLAB (partile 1-4).
Rulare:  python3 genereaza_schema.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# Pozitiile pinilor (din fisierele .asy ale LTspice), pentru rotatia R0
PINS = {
    'res':      [(16, 16), (16, 96)],
    'cap':      [(16, 0), (16, 64)],
    'polcap':   [(16, 0), (16, 64)],
    'ind':      [(16, 16), (16, 96)],
    'diode':    [(16, 0), (16, 64)],
    'schottky': [(16, 0), (16, 64)],
    'zener':    [(16, 0), (16, 64)],
    'nmos':     [(48, 0), (0, 80), (48, 96)],                 # D G S
    'voltage':  [(0, 16), (0, 96)],
    'current':  [(0, 0), (0, 80)],
    'bv':       [(0, 16), (0, 96)],
    'bi':       [(0, 0), (0, 80)],
    'PowerProducts\\LT1245': [(-160, -32), (-160, -96), (160, 64), (-160, 96),
                              (0, 160), (160, -64), (0, -160), (-160, 32)],
    # COMP FB Isense Rt/Ct GND Output Vcc Vref
    'Optos\\PC817B': [(-96, -48), (-96, 48), (96, -48), (96, 48)],  # A K C E
    'tl431':    [(0, -48), (0, 48), (-48, 0)],                  # K A REF
}

comps = []      # (simbol, nume, valoare, [net-uri], x, y, atribute suplimentare)
texts = []      # (x, y, text, marime)


def add(sym, name, value, nets, x, y, **extra):
    assert len(nets) == len(PINS[sym]), name
    comps.append((sym, name, value, nets, x, y, extra))


def bloc(x, y, titlu):
    texts.append((x, y, ';' + titlu, 2))


# ---------------------------------------------------------------- INTRARE
bloc(-1200, -560, 'ETAJ DE INTRARE: retea, NTC, punte, Cbulk')
add('voltage', 'Vac', 'SINE(0 {Vac*sqrt(2)} 50 0 0 {faza})', ['L', 'N'], -1200, -480,
    SpiceLine='Rser=0.3')
add('res', 'Rntc', '{Rntc}', ['L', 'L1'], -1072, -496)
add('res', 'Rn', '10Meg', ['N', '0'], -1200, -320)
add('diode', 'D1', 'DBR', ['L1', 'VBULK'], -944, -560)
add('diode', 'D2', 'DBR', ['N', 'VBULK'], -880, -560)
add('diode', 'D3', 'DBR', ['0', 'L1'], -944, -400)
add('diode', 'D4', 'DBR', ['0', 'N'], -880, -400)
add('cap', 'Cbulk', '150u Rser=0.3', ['VBULK', '0'], -784, -480)

# ---------------------------------------------------------------- ETAJ DE PUTERE
bloc(-640, -560, 'TRANSFORMATOR (ER35/3C90, 31:4:5) + SNUBBER RCD + MOSFET')
add('ind', 'Llk', '{Llk}', ['VBULK', 'P1'], -640, -496)
add('ind', 'Lpri', '200u Rser=0.355', ['P1', 'DRAIN'], -560, -496)
add('ind', 'Lsec', '3.33u Rser=2.2m', ['SGND', 'SA'], -160, -496)
add('ind', 'Laux', '5.2u Rser=0.2', ['0', 'AA'], -480, -240)
texts.append((-640, -280, '!K1 Lpri Lsec Laux 1', 2))
add('res', 'Rsn', '6.8k', ['VBULK', 'SN'], -432, -560)
add('cap', 'Csn', '22n', ['VBULK', 'SN'], -368, -544)
add('diode', 'Dsn', 'UF4007', ['DRAIN', 'SN'], -304, -544)
add('nmos', 'M1', 'MSJ650', ['DRAIN', 'GATE', 'CS'], -560, -192)
add('res', 'Rg', '10', ['OUT', 'GATE'], -688, -208)
add('res', 'Rs', '0.22', ['CS', '0'], -512, -64)
add('cap', 'Cds', '47p', ['DRAIN', '0'], -432, -192)          # capacitate parazita

# ---------------------------------------------------------------- IESIRE
bloc(-160, -560, 'IESIRE: Schottky, C1 (4x2700u), filtru LC, sarcina')
add('schottky', 'Do1', 'MBR20100CT', ['SA', 'VC1'], -48, -560)
add('schottky', 'Do2', 'MBR20100CT', ['SA', 'VC1'], 16, -560)
add('cap', 'Co1', '10.8m Rser=4.25m', ['VC1', 'SGND'], 96, -480)
add('ind', 'L2', '1u Rser=3m', ['VC1', 'VOUT'], 176, -496)
add('cap', 'Co3', '1000u Rser=19m', ['VOUT', 'SGND'], 256, -480)
add('res', 'Rdummy', '150', ['VOUT', 'SGND'], 336, -496)
add('current', 'Iload', '{Iload}', ['VOUT', 'SGND'], 432, -480)
add('res', 'Rload', '{Rload}', ['VOUT', 'SGND'], 512, -496)
add('res', 'Riso', '1m', ['SGND', '0'], 592, -496)
texts.append((560, -600, ';In simulare masa secundarului (SGND) e legata de masa primarului prin Riso=1m pentru conditii initiale corecte; in realitate izolare 4240 Vdc (Cy = condensator Y1)', 1))
add('cap', 'Cy', '2.2n', ['SGND', '0'], 656, -480)

# ---------------------------------------------------------------- COMANDA (UC3845)
bloc(-1200, -40, 'COMANDA: UC3845 (model LT1245), pornire, Vcc din infasurarea auxiliara')
add('PowerProducts\\LT1245', 'U1', 'LT1245',
    ['COMP', 'FB', 'ISNS', 'RTCT', '0', 'OUT', 'VCC', 'VREF'], -880, 160)
add('res', 'Rt', '12.4k', ['VREF', 'RTCT'], -1184, 160)
add('cap', 'Ct', '1n', ['RTCT', '0'], -1120, 240)
add('res', 'Rfilt', '1k', ['CS', 'ISNS'], -656, 144)
add('cap', 'Cfilt', '470p', ['ISNS', '0'], -592, 240)
add('res', 'Rstart', '200k', ['VBULK', 'VCC'], -1040, -64)
add('cap', 'Cvcc', '100u', ['VCC', '0'], -960, -48)
# consumul UC3845 (11 mA tipic, datasheet ST) - modelul LT1245 consuma mult mai putin;
# sursa este activa doar cat controlerul functioneaza (VREF prezent)
add('bi', 'Bicc', 'I=if(V(vref)>4, 10m, 0)', ['VCC', '0'], -880, -64)
texts.append((-880, -88, ';completare consum UC3845', 1))
add('diode', 'Daux', '1N4148', ['AA', 'VCCD'], -400, -64)
add('res', 'Raux', '10', ['VCCD', 'VCC'], -336, -80)
add('res', 'R4', '8.2k', ['FB', '0'], -1248, 336)
add('res', 'R5', '10k', ['COMP', 'FB'], -1184, 336)
add('cap', 'C2', '4.7n', ['COMP', 'FB'], -1120, 352)

# ---------------------------------------------------------------- REACTIE
bloc(-160, -40, 'REACTIE: TL431 + PC817 (CTR~2), compensator tip 2, Zener 10 V pentru RF')
add('Optos\\PC817B', 'U2', 'PC817B', ['LA', 'KTL', 'VREF', 'FB'], -192, 128,
    Value2='PC817 Igain={Igain}')
add('tl431', 'U3', 'TL431', ['KTL', 'SGND', 'REFT'], 64, 224)
add('res', 'R2', '9.53k', ['VC1', 'REFT'], 160, 112)
add('res', 'R1', '2.49k', ['REFT', 'SGND'], 160, 272)
add('res', 'R3', '47k', ['KTL', 'RC1'], 256, 112)
add('cap', 'C1', '33n', ['RC1', 'REFT'], 256, 240)
add('res', 'RF', '3.9k', ['VZ', 'LA'], -32, -16)
add('res', 'Rb', '1k', ['LA', 'KTL'], 32, 48)
add('res', 'Rz', '680', ['VC1', 'VZ'], 112, -64)
add('zener', 'Dz', 'BZX84C10L', ['SGND', 'VZ'], 192, -16)
add('cap', 'Cz', '10u', ['VZ', 'SGND'], 256, -16)

MODELS = r"""
.model DBR D(Is=1n Rs=30m N=1.8 Cjo=30p Vpk=600 Iave=4 mfg=generic type=silicon)
.model UF4007 D(Is=1n Rs=0.1 N=1.7 tt=50n Cjo=10p Vpk=1000 Iave=1 mfg=generic type=silicon)
.model MSJ650 VDMOS(Vto=3.5 Kp=8 Rd=0.17 Rs=10m Rg=1 Cgdmax=400p Cgdmin=4p A=0.5 Cgs=1.1n Cjo=80p M=0.5 Is=1p Rb=20m Vds=650 Ron=190m Qg=23n mfg=generic)
.lib LT1245.sub
.lib PC817.sub
.include tl431.sub
.options plotwinsize=0 numdgt=7
.save V(vout) V(vc1) V(drain) V(vbulk) V(vcc) V(comp) V(sn) I(Lpri) I(Lsec) I(Do1) I(Do2) I(Vac) V(L) V(N) I(Iload) I(Rload) V(gate)
"""

# Variante de simulare: parametri + analiza + masuratori
COMUN_MEAS = r"""
.meas tran Vo_avg AVG V(vout)
.meas tran Vo_pp PP V(vout)
.meas tran Vc1_pp PP V(vc1)
.meas tran Vds_max MAX V(drain)
.meas tran Ip_max MAX I(Lpri)
.meas tran Is_max MAX abs(I(Lsec))
.meas tran Vbulk_min MIN V(vbulk)
.meas tran Vbulk_max MAX V(vbulk)
.meas tran Vsn_max MAX V(sn,vbulk)
.meas tran Pin AVG -V(L,N)*I(Vac)
.meas tran Pout AVG V(vout)*(I(Iload)+I(Rload)+V(vout)/150)
.meas tran eta PARAM Pout/Pin
"""

CAZURI = {
    # nume: (parametri, analiza+ic, masuratori)
    'ss_150VAC': (
        dict(Vac=150, faza=90, Rntc=0.7, Llk='1.72u', Iload=7.5, Rload='1Meg', Igain='0.83m'),
        '.tran 0 60m 40m 20n\n.ic V(vbulk)=205 V(vc1)=12 V(vout)=12 V(vcc)=14 V(vz)=10',
        COMUN_MEAS),
    'ss_230VAC': (
        dict(Vac=230, faza=90, Rntc=0.7, Llk='1.72u', Iload=7.5, Rload='1Meg', Igain='0.83m'),
        '.tran 0 60m 40m 20n\n.ic V(vbulk)=320 V(vc1)=12 V(vout)=12 V(vcc)=14 V(vz)=10',
        COMUN_MEAS),
    'ss_264VAC': (
        dict(Vac=264, faza=90, Rntc=0.7, Llk='1.72u', Iload=7.5, Rload='1Meg', Igain='0.83m'),
        '.tran 0 60m 40m 20n\n.ic V(vbulk)=370 V(vc1)=12 V(vout)=12 V(vcc)=14 V(vz)=10',
        COMUN_MEAS),
    'treapta_230VAC': (
        dict(Vac=230, faza=90, Rntc=0.7, Llk='1.72u', Rload='1Meg', Igain='0.83m',
             Iload='PWL(0 3.75 30m 3.75 30.00375m 7.5 40m 7.5 40.00375m 3.75)'),
        '.tran 0 50m 25m 20n\n.ic V(vbulk)=320 V(vc1)=12 V(vout)=12 V(vcc)=14 V(vz)=10',
        r"""
.meas tran Vo_inainte AVG V(vout) FROM 27m TO 30m
.meas tran Vo_min MIN V(vout) FROM 30m TO 35m
.meas tran Vo_max MAX V(vout) FROM 40m TO 45m
.meas tran Vo_dupa AVG V(vout) FROM 37m TO 40m
.meas tran dV_jos PARAM (Vo_inainte-Vo_min)/Vo_inainte*100
.meas tran dV_sus PARAM (Vo_max-Vo_dupa)/Vo_dupa*100
"""),
    'gol_230VAC': (
        dict(Vac=230, faza=90, Rntc=0.7, Llk='1.72u', Rload='1Meg', Igain='0.83m',
             Iload='PWL(0 7.5 10m 7.5 10.0075m 0)'),
        '.tran 0 60m 40m 20n\n.ic V(vbulk)=320 V(vc1)=12 V(vout)=12 V(vcc)=14 V(vz)=10',
        r"""
.meas tran Vo_avg AVG V(vout)
.meas tran Vo_pp PP V(vout)
.meas tran Vcc_min MIN V(vcc)
"""),
    'pornire_230VAC': (
        dict(Vac=230, faza=90, Rntc=15, Llk='1.72u', Iload=0, Rload=1.6, Igain='0.83m'),
        '.tran 0 80m 0 20n\n.ic V(vbulk)=0 V(vc1)=0 V(vout)=0 V(vz)=0 V(vcc)=8.3',
        r"""
.meas tran Iinrush MAX abs(I(Vac))
.meas tran t_reg WHEN V(vout)=11.4 RISE=1
.meas tran Vo_max MAX V(vout)
.meas tran Vo_fin AVG V(vout) FROM 70m TO 80m
"""),
    'scurtcircuit_230VAC': (
        dict(Vac=230, faza=90, Rntc=0.7, Llk='1.72u', Iload=0, Igain='0.83m',
             Rload='{if(time<5m, 1.6, 10m)}'),
        '.tran 0 250m 0 50n\n.ic V(vbulk)=320 V(vc1)=12 V(vout)=12 V(vcc)=14 V(vz)=10',
        r"""
.meas tran Iout_sc_avg AVG I(Rload) FROM 50m TO 250m
.meas tran Vcc_min MIN V(vcc) FROM 5m TO 250m
.meas tran Pin_sc AVG -V(L,N)*I(Vac) FROM 50m TO 250m
"""),
}


def flag_lines(sym, nets, x, y):
    out = []
    for (px, py), net in zip(PINS[sym], nets):
        out.append(f'FLAG {x + px} {y + py} {net}')
    return out


SAVE_SCURT = '.save V(vout) V(vcc) V(comp) V(vbulk) I(Rload) I(Lpri) I(Vac) V(L) V(N) I(Iload)'


def scrie_asc(nume, params, analiza, meas):
    L = ['Version 4', 'SHEET 1 2400 1400']
    for sym, name, value, nets, x, y, extra in comps:
        L += flag_lines(sym, nets, x, y)
    for sym, name, value, nets, x, y, extra in comps:
        L.append(f'SYMBOL {sym} {x} {y} R0')
        L.append(f'SYMATTR InstName {name}')
        L.append(f'SYMATTR Value {value}')
        for k, v in extra.items():
            L.append(f'SYMATTR {k} {v}')
    for x, y, t, sz in texts:
        L.append(f'TEXT {x} {y} Left {sz} {t}')
    par = ' '.join(f'{k}={v}' for k, v in params.items() if k not in ('Iload', 'Rload'))
    # Iload/Rload pot fi expresii -> le scriem ca .param doar cand sunt numere
    dirs = [f'.param {par}']
    for k in ('Iload', 'Rload'):
        v = str(params[k])
        if v.startswith('PWL') or v.startswith('{'):
            pass
        else:
            dirs.append(f'.param {k}={v}')
    models = MODELS.strip()
    if nume in ('pornire_230VAC', 'scurtcircuit_230VAC'):
        models = '\n'.join(SAVE_SCURT if l.startswith('.save') else l for l in models.split('\n'))
    txt = '\n'.join(dirs) + '\n' + analiza + '\n' + models + '\n' + meas.strip()
    # in .asc, mai multe linii intr-un TEXT se separa cu \n
    L.append(f'TEXT 720 -560 Left 2 !{txt}'.replace('\n', '\\n'))
    L.append(f'TEXT 720 -620 Left 3 ;Simulare: {nume}')
    s = '\n'.join(L) + '\n'
    # inlocuim valorile expresie (PWL / if) direct in componente
    for k in ('Iload', 'Rload'):
        v = str(params[k])
        if v.startswith('PWL') or v.startswith('{'):
            s = s.replace('{' + k + '}', v if not v.startswith('{') else 'R=' + v[1:-1])
    with open(os.path.join(HERE, nume + '.asc'), 'w', encoding='utf-8') as f:
        f.write(s)


TL431_SUB = r"""* Model comportamental TL431 (referinta reglabila 2.495 V)
* K = catod, A = anod, REF = intrarea de referinta
* Castig in bucla deschisa 60 dB, pol la ~1 kHz (GBW ~ 1 MHz)
.subckt TL431 K A REF
B1 A N1 I=1m*(V(REF,A)-2.495)
R1 N1 A 1Meg
C1 N1 A 160p
B2 K A I=limit(V(N1,A)*10m, 0, 100m)*limit(V(K,A)-1, 0, 1) + 50u*limit(V(K,A), 0, 1)
C2 K A 10p
.ends TL431
"""

TL431_ASY = """Version 4
SymbolType CELL
LINE Normal -16 -16 16 -16
LINE Normal -16 16 16 16
LINE Normal -16 16 0 -16
LINE Normal 16 16 0 -16
LINE Normal 0 -48 0 -16
LINE Normal 0 16 0 48
LINE Normal -48 0 -8 0
LINE Normal 16 -16 24 -24
WINDOW 0 24 -32 Left 2
WINDOW 3 24 32 Left 2
SYMATTR Value TL431
SYMATTR Prefix X
SYMATTR Description Referinta reglabila TL431 (model comportamental)
PIN 0 -48 NONE 0
PINATTR PinName K
PINATTR SpiceOrder 1
PIN 0 48 NONE 0
PINATTR PinName A
PINATTR SpiceOrder 2
PIN -48 0 NONE 0
PINATTR PinName REF
PINATTR SpiceOrder 3
"""

if __name__ == '__main__':
    with open(os.path.join(HERE, 'tl431.sub'), 'w') as f:
        f.write(TL431_SUB)
    with open(os.path.join(HERE, 'tl431.asy'), 'w') as f:
        f.write(TL431_ASY)
    for nume, (p, a, m) in CAZURI.items():
        scrie_asc(nume, p, a, m)
    # schema "curata" pentru documentatie = cazul nominal 230 VAC
    scrie_asc('flyback_schema', CAZURI['ss_230VAC'][0], CAZURI['ss_230VAC'][1], COMUN_MEAS)
    print('Generat:', ', '.join(list(CAZURI) + ['flyback_schema']))
