#!/usr/bin/env python3
"""
Genereaza documentatia proiectului: HTML -> DOCX (LibreOffice) -> PDF.

Structura urmeaza "Continutul proiectului.pdf":
 1 Specificatii, 2 Alegerea solutiei, 3 Proiectare, 4 Simulare, 5 Schema,
 6 Layout, 7 Desene mecanice, 8 Test report, 9 Concluzii, Bibliografie, Anexe.

Numerotarea capitolelor, a relatiilor, figurilor si tabelelor este automata.
Referintele se scriu in text ca [[eq:eticheta]], [[fig:eticheta]],
[[tab:eticheta]], [[sec:eticheta]] si se inlocuiesc la final cu numarul.
Cuprinsul primeste numerele de pagina dintr-o prima conversie in PDF.

Figurile se iau din ../matlab/figuri si din acest director; tabelul de test
din ../matlab/tabel_test.csv (generat de flyback_05_simulari.m).
Rulare: python3 genereaza_raport.py   (necesita LibreOffice si pdftotext)
"""
import base64, csv, os, re, shutil, subprocess, zipfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, '..', 'matlab', 'figuri')
NUME = 'Proiect_SCACE_Flyback_90W'

# ============================================================== stil
CSS = """
body{font-family:'Liberation Serif','Times New Roman',serif;font-size:12pt;line-height:1.35;color:#000;
     max-width:820px;margin:auto}
p{text-align:justify;margin:0 0 7pt 0}
h1{font-family:'Liberation Serif','Times New Roman',serif;font-size:16pt;font-weight:bold;margin:0 0 12pt 0;
   page-break-before:always}
h2{font-family:'Liberation Serif','Times New Roman',serif;font-size:13pt;font-weight:bold;margin:16pt 0 7pt 0}
h3{font-family:'Liberation Serif','Times New Roman',serif;font-size:12pt;font-weight:bold;font-style:italic;
   margin:12pt 0 5pt 0}
li{text-align:justify;margin-bottom:3pt}
.cap{font-size:11pt;text-align:center;margin:3pt 0 12pt 0}
.tcap{font-size:11pt;text-align:center;margin:10pt 0 3pt 0}
td,th{font-size:11pt;vertical-align:top}
code{font-family:'Liberation Mono','Courier New',monospace;font-size:10.5pt}
"""
B_GROS = 'border-top:1.5pt solid #000;'
B_SUB = 'border-bottom:0.75pt solid #000;'
B_JOS = 'border-bottom:1.5pt solid #000;'

# ============================================================== numerotare
st = {'cap': 0, 'sec': 0, 'sub': 0, 'eq': 0, 'fig': 0, 'tab': 0}
ref = {}          # eticheta -> numar
cuprins = []      # (nivel, numar, titlu)
H = []
A = H.append


def _label(tip, lab, nr):
    if lab:
        key = f'{tip}:{lab}'
        assert key not in ref, key
        ref[key] = nr


def cap(titlu, lab=None, numerotat=True):
    if numerotat:
        st['cap'] += 1
        st.update(sec=0, sub=0, eq=0, fig=0, tab=0)
        nr = str(st['cap'])
        _label('sec', lab, nr)
        cuprins.append((1, nr + '.', titlu))
        A(f'<h1>{nr}. {titlu}</h1>')
    else:
        st.update(cap='A', sec=0, sub=0, eq=0, fig=0, tab=0)
        cuprins.append((1, '', titlu))
        A(f'<h1>{titlu}</h1>')


def sec(titlu, lab=None):
    st['sec'] += 1
    st['sub'] = 0
    nr = f"{st['cap']}.{st['sec']}"
    _label('sec', lab, nr)
    cuprins.append((2, nr, titlu))
    A(f'<h2>{nr} {titlu}</h2>')


def sub(titlu, lab=None):
    st['sub'] += 1
    nr = f"{st['cap']}.{st['sec']}.{st['sub']}"
    _label('sec', lab, nr)
    A(f'<h3>{nr} {titlu}</h3>')


def P(s):
    A(f'<p>{s}</p>')


def UL(*items):
    A('<ul>' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>')


def OL(*items):
    A('<ol>' + ''.join(f'<li>{i}</li>' for i in items) + '</ol>')


def eq(expr, lab=None):
    st['eq'] += 1
    nr = f"{st['cap']}.{st['eq']}"
    _label('eq', lab, nr)
    A('<table width="100%" cellpadding="2" cellspacing="0" style="border:none;margin:4pt 0 8pt 0"><tr>'
      '<td width="8%" style="border:none"></td>'
      f'<td width="82%" align="center" style="border:none">{expr}</td>'
      f'<td width="10%" align="right" style="border:none">({nr})</td></tr></table>')


def fig(path, caption, lab=None, width=100):
    p = path if os.path.isabs(path) else os.path.join(FIG, path)
    if not os.path.isfile(p):
        p = os.path.join(HERE, path)
    st['fig'] += 1
    nr = f"{st['cap']}.{st['fig']}"
    _label('fig', lab, nr)
    if not os.path.isfile(p):
        A(f'<p class="cap">[figura lipsă: {path}]</p>')
        return
    b64 = base64.b64encode(open(p, 'rb').read()).decode()
    wpx, hpx = Image.open(p).size
    wcm = 16.0 * width / 100
    hcm = wcm * hpx / wpx
    if hcm > 20:
        wcm, hcm = wcm * 20 / hcm, 20
    A(f'<p style="text-align:center;margin:10pt 0 0 0;page-break-after:avoid"><img src="data:image/png;base64,{b64}" '
      f'style="width:{wcm:.2f}cm;height:{hcm:.2f}cm"/></p>'
      f'<p class="cap"><b>Figura {nr}.</b> {caption}</p>')


def tab(rows, header, caption, lab=None, widths=None, align=None):
    st['tab'] += 1
    nr = f"{st['cap']}.{st['tab']}"
    _label('tab', lab, nr)
    n = len(header)
    widths = widths or [None] * n
    align = align or ['left'] * n
    h = ''.join(f'<th{f" width={chr(34)}{w}{chr(34)}" if w else ""} align="{a}" '
                f'style="{B_GROS}{B_SUB}padding:3pt 5pt">{c}</th>'
                for c, w, a in zip(header, widths, align))
    b = ''
    for i, r in enumerate(rows):
        bord = B_JOS if i == len(rows) - 1 else 'border:none;'
        b += '<tr>' + ''.join(f'<td align="{a}" style="{bord}padding:2pt 5pt">{c}</td>'
                              for c, a in zip(r, align)) + '</tr>'
    A(f'<p class="tcap" style="page-break-after:avoid"><b>Tabelul {nr}.</b> {caption}</p>'
      f'<table width="100%" cellpadding="3" cellspacing="0" style="border-collapse:collapse;margin:0 0 10pt 0">'
      f'<thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'
      '<p style="margin:0;font-size:6pt">&nbsp;</p>')


# ---------------------------------------------------------------- tabelul de test
test_rows = []
csvp = os.path.join(HERE, '..', 'matlab', 'tabel_test.csv')
if os.path.isfile(csvp):
    with open(csvp, encoding='utf-8') as f:
        rd = csv.reader(f, delimiter=';')
        next(rd)
        NUME_PARAM = {
            'Tensiune de iesire': 'Tensiunea de ieșire', 'Riplu iesire (Vpp)': 'Riplul la ieșire',
            'Randament': 'Randamentul', 'Vds maxim MOSFET': 'Tensiunea maximă pe MOSFET',
            'Curent de varf primar': 'Curentul de vârf în primar', 'Reglaj de retea': 'Reglajul de rețea',
            'Reglaj de sarcina': 'Reglajul de sarcină', 'Reglaj dinamic (scadere)': 'Reglaj dinamic (↑ sarcină)',
            'Reglaj dinamic (crestere)': 'Reglaj dinamic (↓ sarcină)', 'Curent de inrush': 'Curentul de pornire',
            'Depasire la pornire': 'Supracreșterea la pornire', 'Scurtcircuit': 'Scurtcircuit la ieșire'}

        def curata(c):
            c = c.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            c = re.sub(r'(?<=\d)\.(?=\d)', ',', c)
            c = re.sub(r'(?<=\d)(VAC|%)', r' \1', c)
            for a, b in [('+/-', '± '), ('-&gt;', '→'), ('ohm', 'Ω'), ('A/us', 'A/µs'), ('mVpp', 'mV<sub>vv</sub>'),
                         (' (rezerva)', ''), ('impus', 'în calcul'), ('fara', 'fără'), ('1V/Rs', '1 V/R<sub>s</sub>'),
                         ('dV', 'ΔV'), ('pornire la rece', 'pornire la rece'), ('gol → ', 'gol → ')]:
                c = c.replace(a, b)
            return c
        for r in rd:
            r = [NUME_PARAM.get(r[0], r[0])] + [curata(c) for c in r[1:4]] + [r[4]]
            r[3] = r[3].replace(' (T = ', ', T = ').replace(' ms)', ' ms')
            r[4] = 'îndeplinit' if r[4] == 'TRECUT' else '<b>neîndeplinit</b>'
            test_rows.append(r)

# =====================================================================================
#                                     COPERTA
# =====================================================================================
A('<div style="text-align:center;margin-top:60px">'
  '<p style="text-align:center;font-size:13pt">Sisteme de conversie a energiei electrice (SCACE)</p>'
  '<p style="text-align:center;font-size:13pt">Proiect</p>'
  '<p style="text-align:center;font-size:22pt;font-weight:bold;margin-top:150px">'
  'Sursă în comutație flyback de 90 W<br/>12 V / 7,5 A</p>'
  '<p style="text-align:center;font-size:13pt;margin-top:20px">Intrare 150…264 VAC, 50/60 Hz · '
  'control în mod curent cu UC3845 · conducție discontinuă · 70 kHz</p>'
  '<p style="text-align:center;font-size:12pt;margin-top:200px">Student: ______________________ '
  '&nbsp;&nbsp; Grupa: ________</p>'
  '<p style="text-align:center;font-size:12pt">Îndrumător: ______________________</p>'
  '<p style="text-align:center;font-size:12pt;margin-top:40px">Anul universitar 2026–2027</p></div>')

A('<h1>Cuprins</h1>')
A('@@CUPRINS@@')

# =====================================================================================
#                                     1. SPECIFICATII
# =====================================================================================
cap('Specificații', 'spec')
P('Obiectul proiectului este o sursă în comutație de 90 W, cu o singură ieșire de 12 V / 7,5 A, izolată '
  'galvanic față de rețea. Punctul de plecare este specificația <i>PS100-rev1</i> [1]. Față de documentul '
  'original, domeniul tensiunii de intrare a fost restrâns la <b>150…264 VAC</b> (în PS100 apare 85…264 VAC), '
  'conform indicațiilor primite la curs. Celelalte cerințe se păstrează și sunt rezumate în '
  'Tabelul [[tab:spec]].')
tab([
    ['Tensiune de ieșire', '12 V ± 5 % (setată la 10 % din I<sub>nom</sub>)', '12 V ± 5 %'],
    ['Curent de ieșire', '0…7,5 A', '0…7,5 A'],
    ['Limitare de curent', '7,5…8 A; hiccup la 6 V; revenire automată', 'idem'],
    ['Tensiune de intrare', '85…264 VAC, 50/60 Hz', '<b>150…264 VAC</b>, 50/60 Hz'],
    ['Reglaj de rețea / de sarcină', '&lt; 0,1 % / &lt; 1 % (20…100 %)', 'idem'],
    ['Reglaj dinamic', '10…100 %, ΔI = 50 %, 1 A/µs: ΔV &lt; 2 %, t<sub>rec</sub> &lt; 3 ms', 'idem'],
    ['Riplu și zgomot', '&lt; 120 mV<sub>vv</sub> (bandă 20 MHz)', 'idem'],
    ['Protecție la supratensiune', '15 V ± 5 %, reset prin deconectarea rețelei', 'idem'],
    ['Randament', '&gt; 70 % la 110/230 VAC, 90 W', '&gt; 70 % (în calcul: 80 %)'],
    ['Curent de pornire (inrush)', '&lt; 30 A la 230 VAC, pornire la rece', 'idem'],
    ['Siguranță', '2,5 AT internă', 'idem'],
    ['Timp de pornire', '&lt; 1 s la 230 VAC', 'idem'],
    ['Hold-up', '&gt; 20 ms la 230 VAC, 90 W', 'idem'],
    ['Sarcină capacitivă maximă', '4 mF', 'idem'],
    ['Dimensiuni maxime', '76 × 127 × 34 mm, open frame', 'idem'],
    ['Răcire', 'ventilație forțată', 'idem'],
    ['Izolație intrare–ieșire', '4240 Vdc', 'idem (izolație întărită)'],
    ['Temperatură ambiantă', '0…+50 °C', 'idem'],
    ['EMC', 'EN55011 clasa B (conducție)', 'fără filtru EMI (cf. indicațiilor de la curs)'],
], ['Parametru', 'PS100-rev1', 'Valoare folosită în proiect'], 'Specificațiile sursei.', 'spec',
    ['30%', '42%', '28%'])
P('Cerințele nu au toate aceeași greutate. Unele fixează direct dimensionarea etajului de putere, altele se '
  'rezolvă cu un circuit dedicat. Tabelul [[tab:unde]] arată, pentru fiecare cerință, ce mărime de proiectare '
  'determină și în ce secțiune este tratată.')
tab([
    ['Tensiunea de intrare 150…264 VAC', 'C<sub>bulk</sub>, raportul de spire, solicitarea MOSFET-ului',
     '[[sec:intrare]], [[sec:vr]], [[sec:snubber]]'],
    ['Puterea de ieșire 90 W', 'întreg etajul de putere', '[[sec:putere]]…[[sec:trafo]]'],
    ['Riplul &lt; 120 mV<sub>vv</sub>', 'condensatoarele de ieșire, filtrul LC', '[[sec:iesire]]'],
    ['Reglajul static și dinamic', 'reacția, compensatorul', '[[sec:reactie]], [[sec:bucla]]'],
    ['Limitarea de curent, hiccup', 'R<sub>s</sub>, alimentarea UC3845', '[[sec:rs]], [[sec:hiccup]]'],
    ['Protecția la supratensiune', 'circuit Zener + tiristor', '[[sec:ovp]]'],
    ['Curentul de pornire &lt; 30 A', 'termistorul NTC', '[[sec:ntc]]'],
    ['Hold-up &gt; 20 ms', 'C<sub>bulk</sub>', '[[sec:holdup]]'],
    ['Timpul de pornire &lt; 1 s', 'R<sub>start</sub>, C<sub>vcc</sub>', '[[sec:pornire]]'],
    ['Randamentul &gt; 70 %', 'bilanțul pierderilor', '[[sec:bilant]]'],
    ['Izolația 4240 Vdc', 'construcția transformatorului, layout', '[[sec:trafo]], [[sec:layout]]'],
    ['Dimensiuni, răcire', 'plasarea, radiatoarele', '[[sec:layout]], [[sec:mecanic]]'],
], ['Cerința', 'Ce determină', 'Secțiunea'], 'Legătura dintre cerințe și proiectare.', 'unde',
    ['36%', '42%', '22%'])

# =====================================================================================
#                                     2. ALEGEREA SOLUTIEI
# =====================================================================================
cap('Alegerea soluției', 'alegere')
sec('Topologia convertorului', 'topologie')
P('Pentru 90 W cu ieșire izolată intră în discuție trei topologii: flyback, forward cu un tranzistor și '
  'semipunte. Am ales <b>flyback</b> din următoarele motive:')
UL('<b>puterea</b> de 90 W se află în domeniul tipic al convertorului flyback (de la câțiva wați până la '
   'aproximativ 100–150 W). Peste acest nivel, curenții de vârf și energia stocată în transformator cresc mult, '
   'iar forward-ul sau semipuntea devin avantajoase;',
   '<b>izolația galvanică</b> se obține direct prin transformator. La flyback acesta este de fapt o bobină '
   'cuplată: stochează energie cât conduce tranzistorul și o cedează secundarului la blocare. Nu este nevoie '
   'nici de bobina de filtrare de la forward, nici de înfășurarea de demagnetizare;',
   '<b>un singur tranzistor</b>, cu sursa la masă, comandat direct din UC3845, fără driver izolat;',
   '<b>tensiunea de alimentare a controlerului</b> se obține simplu, cu o înfășurare auxiliară;',
   '<b>număr mic de componente</b>, important pentru o placă de 76 × 127 mm.')
P('Dezavantajele topologiei sunt curenții de vârf mari, riplul mare la ieșire, solicitarea în curent a '
  'condensatoarelor de ieșire și necesitatea unui circuit de limitare (snubber) pentru energia inductanței '
  'de scăpări. Ele sunt tratate explicit în capitolul [[sec:proiect]].')

sec('Regimul de conducție', 'dcm')
P('Un flyback poate funcționa în conducție continuă (CCM), în care curentul prin transformator nu ajunge la '
  'zero în nicio perioadă, sau în conducție discontinuă (DCM), în care energia stocată se transferă integral '
  'la ieșire în fiecare perioadă și urmează un interval în care nu circulă curent. Am ales <b>DCM</b>:')
UL('în CCM funcția de transfer control–ieșire are un <b>zero în semiplanul drept (RHP)</b>, care se deplasează cu '
   'sarcina și cu tensiunea de intrare și limitează banda buclei de reglaj. În DCM, cu control în mod curent, '
   'transformatorul pornește de la curent zero în fiecare perioadă și „uită” starea anterioară, iar etajul de '
   'putere devine un <b>sistem de ordinul întâi</b> (un pol dat de condensatorul de ieșire și sarcină, plus '
   'zeroul ESR). Zeroul RHP apare abia peste frecvența de comutație, deci nu contează. De aceea un '
   '<b>compensator de tip 2</b> (TL431 + optocuplor) este suficient;',
   'tranzistorul intră în conducție la <b>curent zero</b>, deci fără pierderi de suprapunere la comutarea în '
   'conducție, iar dioda de ieșire se blochează la curent zero, deci <b>fără curent de recuperare inversă</b>;',
   'puterea transferată pe o perioadă, ½·L<sub>p</sub>·I<sub>pk</sub><sup>2</sup>, depinde doar de curentul de '
   'vârf impus de controler, nu de tensiunea de intrare. Riplul de 100 Hz de pe condensatorul de intrare este '
   'astfel rejectat în mod natural.')
P('Prețul plătit este un curent de vârf și un curent efectiv mai mari decât în CCM. În secundar ele ajung la '
  '32 A, respectiv 14 A (secțiunea [[sec:curenti]]), ceea ce se resimte în pierderile diodei și în '
  'dimensionarea condensatoarelor de ieșire.')

sec('Frecvența de comutație', 'fsw')
P('Am lucrat cu <b>f<sub>sw</sub> = 70 kHz</b>, valoarea propusă la curs. Este un compromis: la frecvență mai mică '
  'transformatorul și condensatoarele cresc, la frecvență mai mare cresc pierderile de comutație, pierderile în '
  'miez și pierderile prin efect pelicular și de proximitate în înfășurări. În plus, fundamentala (70 kHz) și '
  'armonica a doua (140 kHz) se află sub 150 kHz, limita inferioară a benzii de emisii conduse din EN55011.')

sec('Circuitul de comandă', 'uc3845')
P('Am ales controlerul <b>UC3845</b> [4], care lucrează în <b>mod curent de vârf</b>: tranzistorul este blocat '
  'când curentul măsurat pe R<sub>s</sub> atinge nivelul cerut de bucla de tensiune. Rezultă direct '
  'limitarea de curent ciclu cu ciclu. Față de celelalte variante din familie (UC3842/3/4), UC3845 are două '
  'proprietăți utile aici:')
UL('un <b>bistabil de divizare</b> la ieșire: frecvența de comutație este jumătate din frecvența oscilatorului, '
   'iar factorul de umplere nu poate depăși 50 %. Astfel transformatorul nu se poate satura din cauza unui '
   'factor de umplere scăpat de sub control, de exemplu la pornire;',
   'praguri de subtensiune (UVLO) de <b>8,4 V / 7,6 V</b>, potrivite alimentării din înfășurarea auxiliară '
   '(≈ 15 V).')
P('Din cauza timpului mort minim al oscilatorului, în proiectare am impus în plus <b>D<sub>max</sub> &lt; 0,45</b>.')

sec('Structura sursei', 'structura')
P('Schema completă se găsește în Figura [[fig:schema]]. Sursa este alcătuită din următoarele blocuri, '
  'dimensionate în ordine în capitolul [[sec:proiect]]:')
OL('<b>etajul de intrare</b>: siguranța F1, termistorul NTC1, puntea BR1 și condensatorul C<sub>bulk</sub>;',
   '<b>etajul de putere</b>: transformatorul T1, MOSFET-ul Q1, rezistorul de măsură R<sub>s</sub> și snubber-ul RCD;',
   '<b>etajul de ieșire</b>: dioda D2, condensatoarele C5–C8, filtrul L2–C9 și sarcina de preîncărcare R<sub>d</sub>;',
   '<b>comanda</b>: UC3845 (U1), alimentat la pornire prin R<sub>start</sub> și apoi din înfășurarea auxiliară;',
   '<b>reacția izolată</b>: TL431 (U3) și optocuplorul PC817 (U2).')

# =====================================================================================
#                                     3. PROIECTARE
# =====================================================================================
cap('Proiectarea sursei', 'proiect')

sec('Metoda de proiectare', 'metoda')
A('<p style="text-align:left">Calculele sunt făcute în MATLAB, în patru scripturi (echivalentul Mathcad-ului de referință '
  '<i>flyback_18_3</i> [2]): <code>flyback_01_putere.m</code>, <code>flyback_02_transformator.m</code>, '
  '<code>flyback_03_componente.m</code> și <code>flyback_04_bucla.m</code>. Fiecare script salvează rezultatele '
  'într-un fișier <code>.mat</code>, iar scriptul următor le încarcă. Scripturile publicate, cu toate valorile '
  'intermediare, se află în anexe.</p>')
P('Ordinea calculelor nu este arbitrară: <b>fiecare decizie de proiectare folosește rezultatul deciziei '
  'anterioare</b>. Puterea de calcul determină cât de repede se descarcă condensatorul de intrare. De aici '
  'rezultă tensiunea minimă de intrare, care fixează factorul de umplere. Factorul de umplere determină '
  'inductanța primară, aceasta curenții, iar curenții dimensionează transformatorul și toate celelalte '
  'componente. Bucla de reglaj se proiectează la final, pentru că depinde de componentele deja alese. '
  'Lanțul este rezumat în Tabelul [[tab:ordine]].')
tab([
    ['1', 'Puterea de calcul P<sub>in</sub>', 'specificațiile', '[[sec:putere]]'],
    ['2', 'Tensiunea minimă pe C<sub>bulk</sub>', 'P<sub>in</sub>', '[[sec:intrare]]'],
    ['3', 'Tensiunea reflectată, D maxim admis', 'V<sub>dc,min</sub>', '[[sec:vr]]'],
    ['4', 'Inductanța primară L<sub>p</sub>', 'V<sub>dc,min</sub>, D, P<sub>in</sub>', '[[sec:lp]]'],
    ['5', 'Curenții și tensiunile maxime', 'L<sub>p</sub>, D', '[[sec:curenti]]'],
    ['6', 'Transformatorul', 'L<sub>p</sub>, curenții', '[[sec:trafo]]'],
    ['7', 'Etajul de ieșire', 'curenții din secundar', '[[sec:iesire]]'],
    ['8', 'Snubber, MOSFET, R<sub>s</sub>', 'L<sub>lk</sub>, curenții din primar', '[[sec:primar]]'],
    ['9', 'Comanda și reacția', 'V<sub>dc</sub>, V<sub>aux</sub>, V<sub>o</sub>', '[[sec:comanda]], [[sec:reactie]]'],
    ['10', 'Bilanțul pierderilor', 'toate componentele', '[[sec:bilant]]'],
    ['11', 'Bucla de reglaj', 'L<sub>p</sub>, R<sub>s</sub>, C<sub>o</sub>, ESR', '[[sec:bucla]]'],
], ['Pas', 'Ce se determină', 'Pe baza a', 'Secțiunea'], 'Ordinea calculelor.', 'ordine',
    ['7%', '43%', '30%', '20%'], ['center', 'left', 'left', 'left'])
P('Etajul de putere se dimensionează pentru <b>cazul cel mai defavorabil: tensiune de intrare minimă</b> '
  '(150 VAC, în minimul riplului de pe C<sub>bulk</sub>) <b>și sarcină maximă</b> (90 W). În acest punct '
  'factorul de umplere și curenții sunt maximi, iar convertorul este cel mai aproape de ieșirea din DCM. '
  'Tensiunea maximă de intrare (264 VAC) se folosește numai pentru solicitările în tensiune ale MOSFET-ului, '
  'diodei și condensatoarelor.')
P('În calcule apar două scări de timp foarte diferite. <b>Rețeaua</b> are f = 50 Hz. După punte, riplul de pe '
  'C<sub>bulk</sub> are 100 Hz, iar semiperioada lui este 1/(2f) = 10 ms. <b>Comutația</b> are '
  'f<sub>sw</sub> = 70 kHz, deci T<sub>sw</sub> = 1/f<sub>sw</sub> = 14,3 µs. Condensatorul de intrare se '
  'calculează pe scara rețelei. Factorul de umplere, inductanța și curenții se calculează pe scara comutației, '
  'unde tensiunea de pe C<sub>bulk</sub> poate fi considerată constantă.')
P('Pe o perioadă de comutație, funcționarea în DCM are trei intervale (Figura [[fig:forme]]):')
UL('<b>D·T<sub>sw</sub></b>: MOSFET-ul conduce, curentul primar crește liniar de la zero la I<sub>pk</sub>, iar '
   'energia se stochează în întrefierul transformatorului;',
   '<b>D\'·T<sub>sw</sub></b>: MOSFET-ul este blocat, conduce dioda de ieșire, iar energia trece în secundar. '
   'Pe primar apare tensiunea reflectată V<sub>R</sub> = n·(V<sub>o</sub> + V<sub>F</sub>), unde '
   'n = N<sub>p</sub>/N<sub>s</sub>;',
   '<b>(1 − D − D\')·T<sub>sw</sub></b>: timpul mort, în care nu conduce nici tranzistorul, nici dioda. '
   'Existența lui este chiar definiția DCM: <b>D + D\' &lt; 1</b>.')

# ---------------------------------------------------------------- putere
sec('Puterea de calcul', 'putere')
P('Transformatorul trebuie să furnizeze atât puterea utilă, cât și puterea pierdută pe dioda de ieșire. Cu o '
  'cădere estimată V<sub>F</sub> = 0,8 V pe dioda Schottky, puterea de ieșire „văzută” de transformator este:')
eq('P<sub>o</sub> = (V<sub>o</sub> + V<sub>F</sub>)·I<sub>o</sub> = (12 + 0,8)·7,5 = 96 W', 'po')
P('Randamentul nu se cunoaște încă. Specificația cere peste 70 %, iar pentru calcul am <b>presupus η = 80 %</b>. '
  'Ipoteza se verifică la final, prin bilanțul pierderilor (secțiunea [[sec:bilant]]). Puterea absorbită de '
  'convertor, folosită în toate calculele următoare, este:')
eq('P<sub>in</sub> = P<sub>o</sub> / η = 96 / 0,8 = 120 W', 'pin')

# ---------------------------------------------------------------- intrare
sec('Etajul de intrare', 'intrare')
sub('Tensiunea minimă de intrare și condensatorul C<sub>bulk</sub>', 'cbulk')
P('Sursa nu are corecție a factorului de putere. Rețeaua este redresată de punte și filtrată de '
  'condensatorul C<sub>bulk</sub>. Puntea conduce numai un timp scurt t<sub>c</sub>, în jurul vârfului '
  'sinusoidei, când tensiunea rețelei depășește tensiunea condensatorului. În restul semiperioadei '
  '<b>condensatorul singur alimentează convertorul</b> și se descarcă. Tensiunea de intrare a convertorului '
  'nu este deci constantă: ea oscilează la 100 Hz între vârful V<sub>pk</sub> și un minim V<sub>dc,min</sub> '
  '(Figura [[fig:vale]]).')
P('Dacă am proiecta pentru vârful tensiunii (150·√2 ≈ 212 V), în minimul riplului convertorul ar avea '
  'nevoie de un factor de umplere mai mare decât cel calculat și ar putea trece în CCM. De aceea '
  '<b>proiectarea se face pentru minimul tensiunii pe C<sub>bulk</sub></b>, unde factorul de umplere și '
  'curenții sunt maximi.')
P('Minimul tensiunii rezultă dintr-un bilanț de energie. Energia cedată de condensator la descărcarea de la '
  'V<sub>pk</sub> la V<sub>dc,min</sub> este egală cu energia consumată de convertor pe durata descărcării:')
eq('½·C<sub>bulk</sub>·(V<sub>pk</sub><sup>2</sup> − V<sub>dc,min</sub><sup>2</sup>) = '
   'P<sub>in</sub>·(1/(2f) − t<sub>c</sub>)', 'bilant_c')
P('unde 1/(2f) = 10 ms este semiperioada rețelei redresate, iar t<sub>c</sub> este timpul de conducție al '
  'punții. Pentru t<sub>c</sub> am folosit valoarea estimată uzual în proiectare, <b>t<sub>c</sub> ≈ 3 ms</b>, '
  'deci condensatorul se descarcă aproximativ 7 ms din fiecare semiperioadă. Tensiunile de rețea din '
  'specificație sunt <b>valori efective (RMS)</b>; valoarea de vârf a sinusoidei este de √2 ori mai mare. '
  'Vârful tensiunii la 150 VAC, scăzând căderea pe cele două diode care conduc în punte, este:')
eq('V<sub>pk</sub> = √2·V<sub>ac,min</sub> − 2·V<sub>F,punte</sub> = √2·150 − 2·1 = 210,1 V', 'vpk')
P('Relația ([[eq:bilant_c]]) are două necunoscute, deci una se impune. Am ales o valoare țintă '
  '<b>V<sub>dc,min</sub> = 180 V</b>, ca un compromis. Un minim mai ridicat cere un condensator mai mare. '
  'Un minim mai coborât mărește factorul de umplere și curenții. Din ([[eq:bilant_c]]) rezultă:')
eq('C<sub>bulk</sub> = 2·P<sub>in</sub>·(1/(2f) − t<sub>c</sub>) / (V<sub>pk</sub><sup>2</sup> − '
   'V<sub>dc,min</sub><sup>2</sup>) = 2·120·7·10<sup>−3</sup> / (210,1<sup>2</sup> − 180<sup>2</sup>) = 143 µF', 'cbulk')
P('Am ales valoarea standard <b>150 µF / 400 V</b>, 105 °C, cu ESR mic. Tensiunea nominală de 400 V este '
  'necesară pentru că la 264 VAC, în gol, condensatorul se încarcă la √2·264 = 373 V. Cu valoarea aleasă, '
  'minimul tensiunii se recalculează din aceeași relație:')
eq('V<sub>dc,min</sub> = √(V<sub>pk</sub><sup>2</sup> − 2·P<sub>in</sub>·(1/(2f) − t<sub>c</sub>)/C<sub>bulk</sub>) '
   '= <b>181,5 V</b>', 'vdcmin')
P('Tensiunea de pe C<sub>bulk</sub>, care oscilează între 210,1 V și 181,5 V, este tensiunea continuă de '
  'intrare a convertorului. <b>În toate calculele următoare, tensiunea de intrare a convertorului este '
  'V<sub>dc,min</sub> = 181,5 V.</b> '
  'Rezultatul a fost confirmat prin simulare (Figura [[fig:vale]]): minimul tensiunii pe C<sub>bulk</sub> este '
  '≈ 181 V. În simulare puntea conduce ≈ 1,8 ms, mai puțin decât cei 3 ms estimați. Pe de altă parte, '
  'puterea absorbită reală este mai mică decât cea de calcul (randament 87 % în loc de 80 %), astfel că cele '
  'două abateri se compensează.')
fig('sim_iesire_150VAC.png', 'Tensiunea pe C<sub>bulk</sub> și tensiunea de ieșire la 150 VAC, 90 W (simulare '
    'LTspice): încărcare scurtă în jurul vârfului, apoi descărcare până la ≈ 181 V.', 'vale', 85)

sub('Limitarea curentului de pornire', 'ntc')
P('La conectarea la rețea condensatorul C<sub>bulk</sub> este descărcat și se comportă ca un scurtcircuit. '
  'Curentul de încărcare ar fi limitat doar de rezistența rețelei, a punții și a traseelor, deci ar ajunge la '
  'sute de amperi, iar specificația cere sub 30 A la 230 VAC. Pentru limitare am folosit un termistor '
  '<b>NTC de 15 Ω</b> (la rece) în serie cu intrarea. În cazul cel mai defavorabil, cuplarea la vârful tensiunii, '
  'curentul de pornire este:')
eq('I<sub>inrush</sub> = V<sub>pk,230</sub> / R<sub>NTC</sub> = 323,3 / 15 = 21,6 A &lt; 30 A', 'inrush')
P('După pornire termistorul se încălzește prin puterea disipată în el de curentul de intrare, iar rezistența '
  'lui scade la ≈ 0,7 Ω. Pierderile în funcționare devin astfel mici (1,2 W, secțiunea [[sec:bilant]]). '
  'Termistorul nu este o protecție la descărcări electrostatice (ESD) sau la supratensiuni de impuls, '
  'fenomene de durată ns…µs care se tratează cu varistoare sau diode TVS; rolul lui este numai limitarea '
  'curentului de încărcare a lui C<sub>bulk</sub>, de durată de ordinul milisecundelor.')

sub('Siguranța și puntea redresoare', 'punte')
P('Curentul absorbit din rețea are formă de impulsuri: puntea conduce numai t<sub>c</sub> ≈ 3 ms din fiecare '
  'semiperioadă de 10 ms. Un curent în impulsuri are, pentru aceeași putere, o valoare efectivă mai mare decât '
  'un curent sinusoidal, de aceea factorul de putere al unui redresor cu condensator este de aproximativ 0,6. '
  'Curentul efectiv de intrare la tensiunea minimă, din care se aleg siguranța și puntea, este:')
eq('I<sub>in,rms</sub> = P<sub>in</sub> / (V<sub>ac,min</sub>·FP) = 120 / (150·0,6) = 1,33 A', 'iin')
P('Pentru comparație, cu FP = 1 curentul ar fi fost 120/150 = 0,8 A. Valoarea este compatibilă cu siguranța '
  'de <b>2,5 AT</b> cerută de specificație (T = lentă, pentru a nu se arde la curentul de pornire). Am ales puntea '
  '<b>GBU4J</b> (4 A / 600 V), cu rezervă atât în curent, cât și în tensiune.')

# ---------------------------------------------------------------- VR
sec('Tensiunea reflectată și factorul de umplere', 'vr')
P('Cât timp conduce dioda de ieșire, tensiunea secundarului este transferată în primar, multiplicată cu '
  'raportul de spire: aceasta este tensiunea reflectată V<sub>R</sub> = n·(V<sub>o</sub> + V<sub>F</sub>). '
  'MOSFET-ul blocat suportă tensiunea de '
  'intrare plus V<sub>R</sub>, la care se adaugă vârful produs de inductanța de scăpări, limitat de snubber la '
  'aproximativ 1,5·V<sub>R</sub>:')
eq('V<sub>DS,max</sub> = V<sub>dc,max</sub> + 1,5·V<sub>R</sub>', 'vds')
P('Alegerea lui V<sub>R</sub> este un compromis. O tensiune reflectată mare permite un factor de umplere mai '
  'mare și, pentru aceeași putere, un curent de vârf mai mic în primar, dar crește tensiunea pe MOSFET. O '
  'tensiune reflectată mică are efectul invers și, în plus, crește tensiunea inversă pe dioda de ieșire. Am '
  'impus <b>V<sub>R</sub> = 100 V</b>. Din ([[eq:vds]]) rezultă V<sub>DS,max</sub> ≈ 373 + 150 ≈ 523 V, deci '
  'se poate folosi un <b>MOSFET de 650 V</b> cu rezervă (650 V este tensiunea nominală a tranzistorului, '
  'iar 523 V solicitarea maximă în funcționare).')
P('Factorul de umplere maxim rezultă din echilibrul volt-secundă pe inductanța primară. În regim permanent, '
  'fluxul care crește cât conduce tranzistorul (sub tensiunea V<sub>dc</sub>) trebuie să scadă la loc cât '
  'conduce dioda (sub tensiunea V<sub>R</sub>):')
eq('V<sub>dc</sub>·D = V<sub>R</sub>·D\'', 'voltsec')
P('La limita dintre CCM și DCM timpul mort dispare, deci D + D\' = 1. Înlocuind în ([[eq:voltsec]]):')
eq('D<sub>BCM</sub> = V<sub>R</sub> / (V<sub>dc,min</sub> + V<sub>R</sub>) = 100 / (181,5 + 100) = 0,355', 'dbcm')
P('Aceasta este <b>valoarea maximă a factorului de umplere la care convertorul se află încă, la limită, în '
  'DCM</b>. Nu este factorul de umplere de funcționare: acela rezultă în secțiunea următoare, după alegerea '
  'inductanței.')

# ---------------------------------------------------------------- Lp
sec('Inductanța primară', 'lp')
sub('Condiția de conducție discontinuă', 'lp_dcm')
P('Inductanța primară decide regimul de funcționare. O inductanță prea mare face ca energia să nu mai poată '
  'fi transferată complet într-o perioadă, iar convertorul trece în CCM și pierde avantajele din secțiunea '
  '[[sec:dcm]]. În DCM întreaga energie stocată ajunge la ieșire în fiecare perioadă, deci:')
eq('P<sub>in</sub> = ½·L<sub>p</sub>·I<sub>pk</sub><sup>2</sup>·f<sub>sw</sub>', 'energie')
P('Curentul primar crește liniar pe durata conducției, deci:')
eq('I<sub>pk</sub> = V<sub>dc</sub>·D / (L<sub>p</sub>·f<sub>sw</sub>)', 'ipk')
P('Din ([[eq:energie]]) și ([[eq:ipk]]) se obține factorul de umplere, iar din ([[eq:voltsec]]) durata '
  'demagnetizării:')
eq('D = √(2·L<sub>p</sub>·P<sub>in</sub>·f<sub>sw</sub>) / V<sub>dc</sub> ; &nbsp;&nbsp; '
   'D\' = D·V<sub>dc</sub> / V<sub>R</sub>', 'd')
P('Inductanța pentru care convertorul ajunge exact la limita DCM (D = D<sub>BCM</sub>) se numește '
  'inductanță critică:')
eq('L<sub>crit</sub> = (V<sub>dc,min</sub>·D<sub>BCM</sub>)<sup>2</sup> / (2·P<sub>in</sub>·f<sub>sw</sub>) '
   '= (181,5·0,355)<sup>2</sup> / (2·120·70·10<sup>3</sup>) = 247,5 µH', 'lcrit')
P('Dacă am alege L<sub>p</sub> = L<sub>crit</sub>, convertorul ar lucra exact la limită, iar orice abatere '
  '(toleranța inductanței de ±10 %, o tensiune de rețea puțin mai mică, un randament mai slab) l-ar duce în '
  'CCM. Avem nevoie deci de o margine. Combinând ([[eq:d]]) și ([[eq:lcrit]]) se obține o relație simplă:')
eq('D + D\' = √(L<sub>p</sub> / L<sub>crit</sub>)', 'marja')
P('Relația ([[eq:marja]]) arată direct cât timp mort rămâne pentru o inductanță dată. Am ales '
  '<b>L<sub>p</sub> = 0,81·L<sub>crit</sub></b>, pentru care D + D\' = √0,81 = 0,9. Rămâne astfel <b>10 % din '
  'perioadă timp mort</b> chiar în cazul cel mai defavorabil. Rotunjind în jos, <b>L<sub>p</sub> = 200 µH</b>. '
  'Cu această inductanță, ([[eq:d]]) și ([[eq:ipk]]) dau:')
eq('D<sub>max</sub> = √(2·200·10<sup>−6</sup>·120·70·10<sup>3</sup>) / 181,5 = <b>0,319</b> ; &nbsp;&nbsp; '
   'I<sub>pk</sub> = <b>4,14 A</b>', 'dmax')
P('Factorul de umplere maxim, 0,319, este sub limita de 0,45 impusă pentru UC3845, deci <b>conducția '
  'discontinuă este garantată în tot domeniul de funcționare</b>. La tensiuni de intrare mai mari, D scade '
  'conform ([[eq:d]]), iar timpul mort crește.')

sub('Verificarea timpului de menținere (hold-up)', 'holdup')
P('Specificația cere ca, după dispariția rețelei, ieșirea să se mențină cel puțin 20 ms la 230 VAC și 90 W. '
  'În acest timp convertorul este alimentat numai din C<sub>bulk</sub>. Pe măsură ce tensiunea scade, '
  'controlerul crește factorul de umplere, până la limita de 0,45. Din ([[eq:d]]), tensiunea minimă la care '
  'sursa mai poate livra puterea nominală este:')
eq('V<sub>stop</sub> = √(2·L<sub>p</sub>·P<sub>in</sub>·f<sub>sw</sub>) / 0,45 = 128,8 V', 'vstop')
P('Timpul de menținere rezultă tot dintr-un bilanț de energie pe C<sub>bulk</sub>, de la vârful tensiunii la '
  '230 VAC (V<sub>pk,230</sub> = 323,3 V) până la V<sub>stop</sub>:')
eq('t<sub>hold-up</sub> = C<sub>bulk</sub>·(V<sub>pk,230</sub><sup>2</sup> − V<sub>stop</sub><sup>2</sup>) / '
   '(2·P<sub>in</sub>) = <b>54,9 ms &gt; 20 ms</b>', 'holdup')
P('Condensatorul ales la [[sec:cbulk]] satisface deci și cerința de hold-up, cu rezervă mare.')

# ---------------------------------------------------------------- curenti
sec('Curenții și solicitările în tensiune', 'curenti')
P('Cu L<sub>p</sub> și D cunoscute, formele de undă sunt complet determinate (Figura [[fig:forme]]): '
  'curentul primar este un triunghi care crește de la zero la I<sub>pk</sub> pe durata D·T<sub>sw</sub>, iar '
  'curentul secundar pornește de la n·I<sub>pk</sub> și scade la zero pe durata D\'·T<sub>sw</sub>. Curentul '
  'secundar de vârf rezultă din conservarea solenației la comutare, N<sub>p</sub>·I<sub>pk</sub> = '
  'N<sub>s</sub>·I<sub>s,pk</sub> (31·4,14 ≈ 4·32,1 ≈ 128 A). Valorile '
  'efective ale acestor forme triunghiulare sunt:')
eq('I<sub>p,rms</sub> = I<sub>pk</sub>·√(D/3) ; &nbsp;&nbsp; I<sub>s,pk</sub> = n·I<sub>pk</sub> ; &nbsp;&nbsp; '
   'I<sub>s,rms</sub> = I<sub>s,pk</sub>·√(D\'/3)', 'irms')
P('Condensatoarele de ieșire preiau componenta alternativă a curentului secundar, deoarece sarcina absoarbe '
  'doar componenta continuă I<sub>o</sub>:')
eq('I<sub>C,ac</sub> = √(I<sub>s,rms</sub><sup>2</sup> − I<sub>o</sub><sup>2</sup>)', 'iac')
P('Solicitările în tensiune se calculează la tensiunea maximă de intrare (373 V). Pentru MOSFET se folosește '
  '([[eq:vds]]), iar dioda de ieșire suportă, cât conduce tranzistorul, tensiunea de ieșire plus tensiunea '
  'de intrare raportată în secundar:')
eq('V<sub>D,inv</sub> = V<sub>o</sub> + V<sub>dc,max</sub> / n = 12 + 373 / 7,75 = 60 V', 'vinv')
P('Rezultatele sunt adunate în Tabelul [[tab:curenti]]. Mărimile care depind de raportul de spire '
  '(n, V<sub>R</sub>, curenții din secundar) sunt calculate cu raportul real n = 31/4 stabilit în secțiunea '
  '[[sec:spire]]. Aceste valori sunt datele de intrare pentru restul proiectării: <b>curentul de vârf '
  'dimensionează miezul, iar curenții efectivi dimensionează conductoarele, MOSFET-ul, dioda și '
  'condensatoarele</b>.')
tab([
    ['Factorul de umplere D / durata demagnetizării D\'', '0,319 / 0,584', '([[eq:d]])'],
    ['D + D\' (trebuie &lt; 1 pentru DCM)', '0,904', '√(L<sub>p</sub>/L<sub>crit</sub>)'],
    ['Curentul primar: vârf / efectiv / mediu', '4,14 A / 1,35 A / 0,66 A',
     'I<sub>pk</sub>; I<sub>pk</sub>·√(D/3); I<sub>pk</sub>·D/2'],
    ['Raportul de spire n / tensiunea reflectată reală V<sub>R</sub>', '7,75 / 99,2 V',
     'N<sub>p</sub>/N<sub>s</sub>; n·(V<sub>o</sub> + V<sub>F</sub>)'],
    ['Curentul secundar: vârf / efectiv', '32,1 A / 14,2 A', 'n·I<sub>pk</sub>; I<sub>s,pk</sub>·√(D\'/3)'],
    ['Componenta alternativă prin condensatoarele de ieșire', '12,0 A', '([[eq:iac]])'],
    ['Tensiunea maximă pe MOSFET', '522 V', '373 V + 1,5·V<sub>R</sub>'],
    ['Tensiunea inversă pe dioda de ieșire', '60 V', '([[eq:vinv]])'],
], ['Mărime', 'Valoare', 'Relația'], 'Curenții și tensiunile etajului de putere (150 VAC, 90 W).', 'curenti',
    ['48%', '24%', '28%'])
fig('forme_unda_ideale.png', 'Formele de undă ideale ale curenților în DCM (V<sub>dc</sub> = 181,5 V, '
    'P<sub>in</sub> = 120 W). Intervalul de la sfârșitul perioadei, cu curenți nuli, este timpul mort.', 'forme', 80)

# ---------------------------------------------------------------- transformator
sec('Transformatorul', 'trafo')
P('Transformatorul se proiectează în ordinea: miezul, numărul de spire (din condiția de nesaturare), '
  'întrefierul (din valoarea lui L<sub>p</sub>), conductoarele, pierderile și încălzirea. Rezultatele finale '
  'sunt rezumate în Tabelul [[tab:fisa]].')

sub('Alegerea miezului', 'miez')
P('Mărimea miezului se verifică prin produsul de arii A<sub>P</sub> = A<sub>e</sub>·A<sub>w</sub> (aria '
  'secțiunii miezului înmulțită cu aria ferestrei). Un miez trebuie să aibă secțiune suficientă pentru flux '
  'și fereastră suficientă pentru cupru. Am folosit relația din Mathcad-ul de referință [2]:')
eq('A<sub>P</sub> = [L<sub>p</sub>·I<sub>pk,lim</sub>·I<sub>p,rms</sub>·10<sup>4</sup> / '
   '(B<sub>max</sub>·K<sub>j</sub>·K<sub>u</sub>)]<sup>1,31</sup> = 0,39 cm<sup>4</sup>', 'ap')
P('cu K<sub>j</sub> = 420 (coeficientul densității de curent pentru o supratemperatură de 30 °C) și '
  'K<sub>u</sub> = 0,2 (factorul de umplere a ferestrei cu cupru). Am ales miezul <b>ER35 din ferita 3C90</b> '
  '[6] (A<sub>e</sub> = 1,11 cm<sup>2</sup>, A<sub>P</sub> = 2,32 cm<sup>4</sup>). Rezerva mare față de necesar '
  'este intenționată: lasă loc pentru conductoare mai groase, pentru izolația întărită dintre primar și '
  'secundar și pentru o încălzire mică.')

sub('Numărul de spire și verificarea la saturație', 'spire')
P('Ferita are o inducție de saturație B<sub>sat</sub> de aproximativ 0,38 T la 100 °C pentru materialul 3C90. '
  'Peste această valoare permeabilitatea miezului se prăbușește, iar inductanța primară scade brusc. Curentul '
  'prin MOSFET crește atunci cu panta V<sub>dc</sub>/L, foarte mare, și poate distruge tranzistorul înainte '
  'ca limitarea de curent să apuce să reacționeze. <b>Miezul nu trebuie să se satureze în niciun regim de '
  'funcționare</b>, nici măcar la curentul de limitare.')
P('Inducția maximă se obține egalând fluxul total N·Φ = N·B·A<sub>e</sub> cu L·i:')
eq('B = L<sub>p</sub>·i / (N<sub>p</sub>·A<sub>e</sub>)', 'b')
P('Relația ([[eq:b]]) arată că, pentru o inductanță și un curent date, inducția se reduce mărind numărul de '
  'spire. Cazul cel mai defavorabil este curentul la care intervine limitarea, pe care l-am estimat la '
  '1,1·I<sub>pk</sub> = 4,55 A. Am impus <b>B<sub>max</sub> = 0,3 T</b>, cu o margine de aproximativ 20 % '
  'față de saturație. Din ([[eq:b]]) rezultă numărul minim de spire primare:')
eq('N<sub>p,min</sub> = L<sub>p</sub>·1,1·I<sub>pk</sub> / (B<sub>max</sub>·A<sub>e</sub>) = '
   '200·10<sup>−6</sup>·4,55 / (0,3·1,11·10<sup>−4</sup>) = 27,4 spire', 'npmin')
P('Raportul de spire este fixat de tensiunea reflectată aleasă: n = V<sub>R</sub>/(V<sub>o</sub> + V<sub>F</sub>) '
  '= 100/12,8 = 7,81. Secundarul trebuie să aibă un număr întreg, mic de spire, deoarece fiecare spiră '
  'secundară corespunde la aproape 8 spire primare. Am căutat cel mai mic N<sub>s</sub> pentru care '
  'N<sub>p</sub> = n·N<sub>s</sub> ≥ 27,4:')
UL('N<sub>s</sub> = 3 ⇒ N<sub>p</sub> = 23 &lt; 27,4: miezul s-ar satura, varianta se respinge;',
   'N<sub>s</sub> = 4 ⇒ N<sub>p</sub> = 31 ≥ 27,4: varianta este acceptată.')
P('Rezultă <b>N<sub>p</sub> = 31, N<sub>s</sub> = 4</b>, deci n = 7,75 și o tensiune reflectată reală '
  'V<sub>R</sub> = 7,75·12,8 = 99,2 V, practic egală cu cea impusă. Înfășurarea auxiliară trebuie să dea '
  'cel puțin 13 V pentru UC3845, pe care îl alimentează după pornire (secțiunea [[sec:pornire]]). Cu o diodă de 0,7 V sunt necesare 4·13,7/12,8 = 4,3 spire, deci '
  '<b>N<sub>aux</sub> = 5</b>, din care rezultă V<sub>aux</sub> ≈ 15,3 V.')
P('Verificarea finală se face cu numărul de spire ales, din ([[eq:b]]):')
eq('B<sub>pk</sub> = 200·10<sup>−6</sup>·4,14 / (31·1,11·10<sup>−4</sup>) = 0,24 T ; &nbsp;&nbsp; '
   'B<sub>lim</sub> = 0,265 T &lt; B<sub>sat</sub> = 0,38 T', 'bverif')
P('<b>Chiar și la curentul de limitare inducția rămâne cu 30 % sub saturație, deci miezul nu se '
  'saturează.</b>')

sub('Întrefierul', 'intrefier')
P('Ferita 3C90 are permeabilitatea relativă μ<sub>r</sub> ≈ 2300. Fără întrefier, 31 de spire ar da o '
  'inductanță de câțiva milihenry, iar miezul s-ar satura la un curent de câteva zeci de miliamperi. La '
  'flyback <b>energia se stochează în întrefier</b>, nu în ferită. Întrefierul fixează valoarea inductanței '
  'și face ca ea să depindă foarte puțin de permeabilitatea feritei. Reluctanța circuitului magnetic este '
  'suma reluctanțelor întrefierului și miezului, iar L<sub>p</sub> = N<sub>p</sub><sup>2</sup>/ℛ. De aici:')
eq('l<sub>g</sub> = μ<sub>0</sub>·N<sub>p</sub><sup>2</sup>·A<sub>e</sub> / L<sub>p</sub> − '
   'l<sub>e</sub> / μ<sub>r</sub> = <b>0,63 mm</b>', 'lg')
P('Întrefierul se realizează pe coloana centrală, ceea ce reduce câmpul de dispersie în zona înfășurărilor. '
  'Factorul de inductanță rezultat este A<sub>L</sub> = L<sub>p</sub>/N<sub>p</sub><sup>2</sup> = 208 nH/spiră<sup>2</sup>.')

sub('Conductoarele', 'conductoare')
P('La frecvență înaltă curentul nu mai circulă uniform prin secțiunea conductorului, ci se concentrează '
  'la suprafață, într-un strat de grosime egală cu <b>adâncimea de pătrundere</b>:')
eq('δ = √(ρ / (π·μ<sub>0</sub>·f<sub>sw</sub>)) = 0,286 mm &nbsp;&nbsp; (cupru la 100 °C, 70 kHz)', 'delta')
P('Valoarea concordă cu relația aproximativă de la curs, 7,5/√f cm = 0,283 mm. Un conductor rotund mai gros '
  'de 2δ ≈ 0,57 mm nu este folosit eficient, deoarece zona lui centrală practic nu conduce. Când este nevoie '
  'de o secțiune mai mare, se folosesc mai multe conductoare subțiri în paralel. Secțiunea se alege din '
  'curentul efectiv, pentru o densitate de curent J ≈ 3…4 A/mm<sup>2</sup>:')
eq('J = I<sub>rms</sub> / (n<sub>f</sub>·π·d<sup>2</sup>/4)', 'j')
P('unde n<sub>f</sub> este numărul de conductoare în paralel și d diametrul lor. Pe baza curenților efectivi '
  'din Tabelul [[tab:curenti]], am ales:')
UL('<b>primar</b> (1,35 A): două conductoare de cupru emailat de 0,5 mm în paralel (0,5 mm &lt; 2δ), cu secțiunea '
   '2·0,196 = 0,39 mm<sup>2</sup>, deci J = 1,35/0,39 = 3,4 A/mm<sup>2</sup>; 17 spire pe strat;',
   '<b>secundar</b> (14,2 A): secțiunea necesară este ≈ 3,8 mm<sup>2</sup>, adică aproximativ 20 de conductoare '
   'de 0,5 mm în paralel, greu de bobinat. Am folosit de aceea <b>folie de cupru 0,2 × 19 mm</b> '
   '(3,8 mm<sup>2</sup>, J = 3,7 A/mm<sup>2</sup>). Grosimea de 0,2 mm este mai mică decât δ, deci folia conduce '
   'pe toată secțiunea, iar lățimea de 19 mm corespunde lățimii utile a carcasei. Cele 4 spire formează 4 straturi;',
   '<b>auxiliar</b> (≈ 20 mA): 5 spire de 0,3 mm; secțiunea este aleasă din considerente mecanice, curentul '
   'fiind neglijabil.')
P('Pentru izolația întărită dintre primar și secundar (4240 Vdc) am prevăzut trei straturi de bandă poliester '
  'și margini de 3 mm la capetele carcasei. Înfășurările ocupă 2,74 mm din cei 6,1 mm disponibili în '
  'fereastră.')

sub('Pierderile în cupru (metoda Dowell)', 'dowell')
P('Pe lângă efectul pelicular, într-o înfășurare cu mai multe straturi apare <b>efectul de proximitate</b>: '
  'câmpul magnetic produs de straturile vecine induce curenți turbionari în fiecare strat. Pierderile reale '
  'pot depăși cu mult valoarea R<sub>dc</sub>·I<sup>2</sup>. Metoda Dowell [3] exprimă aceste pierderi prin '
  'factorul F<sub>R</sub> = R<sub>ac</sub>/R<sub>dc</sub>, în funcție de grosimea stratului raportată la δ și '
  'de numărul de straturi. Pentru calculul lor am folosit metoda Dowell, '
  'în forma de la curs. Pierderile într-un strat cu n<sub>l</sub> spire, aflat între tensiunile magnetice '
  'U<sub>a</sub> și U<sub>b</sub> de pe cele două fețe ale sale, sunt:')
eq('P = (R<sub>dc</sub> / n<sub>l</sub><sup>2</sup>)·φ·[(|U<sub>a</sub>|<sup>2</sup> + |U<sub>b</sub>|<sup>2</sup>)·'
   'G<sub>1</sub>(φ) − 4·Re(U<sub>a</sub>·U<sub>b</sub>*)·G<sub>2</sub>(φ)]', 'dowell')
eq('G<sub>1</sub>(φ) = (sh 2φ + sin 2φ) / (ch 2φ − cos 2φ) ; &nbsp;&nbsp; '
   'G<sub>2</sub>(φ) = (sh φ·cos φ + ch φ·sin φ) / (ch 2φ − cos 2φ)', 'g12')
P('unde φ este grosimea echivalentă a stratului raportată la δ (φ = √η·(√π/2)·d/δ pentru conductor rotund, '
  'η fiind factorul de umplere al stratului). În notițele de curs G<sub>2</sub> apare cu semnul „−” la '
  'numărător. Forma corectă este cea cu „+” din ([[eq:g12]]): numai așa, pentru M straturi identice, se '
  'regăsește expresia clasică F<sub>R</sub> = φ·[G<sub>1</sub> + ⅔·(M<sup>2</sup> − 1)·(G<sub>1</sub> − '
  '2·G<sub>2</sub>)], iar pentru φ → 0 pierderile tind la R<sub>dc</sub>·I<sup>2</sup>. Am verificat acest '
  'lucru numeric.')
P('Relația ([[eq:dowell]]) este valabilă pentru curent sinusoidal. Curenții din flyback sunt triunghiulari, '
  'cu armonici puternice, iar pierderile cresc cu frecvența. Fiecare curent a fost de aceea descompus în '
  '100 de armonici (FFT). Pentru fiecare armonică am calculat profilul tensiunii magnetice pe straturi și am '
  'aplicat ([[eq:dowell]]), apoi am însumat pierderile.')
P('Profilul tensiunii magnetice depinde de ordinea înfășurărilor. Particularitatea flyback-ului este că '
  '<b>primarul și secundarul nu conduc simultan</b>, deci câmpurile lor nu se compensează ca la un '
  'transformator obișnuit. Am comparat două variante (Figura [[fig:mmf]]): A, cu primarul complet sub '
  'secundar, și B, întrețesută, cu jumătate din primar sub secundar și jumătate deasupra (P/2–S–P/2). În '
  'varianta B tensiunea magnetică maximă se reduce la jumătate. Deoarece pierderile prin proximitate cresc '
  'cu pătratul tensiunii magnetice de pe fețele stratului, înjumătățirea ei reduce pierderile din straturile '
  'cele mai solicitate de aproximativ patru ori (2<sup>2</sup> față de 4<sup>2</sup> pentru patru straturi).')
fig('profil_mmf.png', 'Distribuția tensiunii magnetice pe straturi la sfârșitul conducției (curent doar în '
    'primar) și la începutul demagnetizării (curent doar în secundar): A – neîntrețesut, B – întrețesut '
    'P/2–S–P/2.', 'mmf', 90)
tab([
    ['Numai R<sub>dc</sub> (fără efecte de frecvență înaltă)', '–', '–', '0,47 W'],
    ['Simplificat: F<sub>R</sub> la f<sub>sw</sub>, A / B', '0,41 / 0,24 W', '0,34 / 0,29 W', '0,75 / 0,53 W'],
    ['Dowell pe armonici, A / B', '1,27 / 0,65 W', '0,74 / 0,44 W', '2,01 / <b>1,08 W</b>'],
], ['Metoda de calcul', 'Primar', 'Secundar', 'Total'],
    'Pierderile în cupru pentru variantele A (neîntrețesut) și B (întrețesut).', 'pcu',
    ['43%', '19%', '19%', '19%'], ['left', 'right', 'right', 'right'])
P('Din Tabelul [[tab:pcu]] rezultă trei concluzii:')
OL('<b>întrețeserea P/2–S–P/2 reduce pierderile în cupru aproape la jumătate</b> (de la 2,01 W la 1,08 W), '
   'de aceea am ales varianta B;',
   'metoda simplificată de la curs, cu F<sub>R</sub> calculat numai la f<sub>sw</sub>, <b>subestimează '
   'pierderile de aproximativ două ori</b> în flyback-ul DCM, nu cu 20 %. Cauzele sunt armonicile puternice '
   'ale curenților și câmpul necompensat dintre înfășurări;',
   'pentru folia secundarului există o grosime optimă: o folie mai subțire are R<sub>dc</sub> mare, o folie '
   'mai groasă are pierderi mari prin proximitate. Minimul se află la <b>0,2 mm</b> (Figura [[fig:folie]]), '
   'grosimea aleasă.')
fig('folie_optim.png', 'Pierderile în secundar în funcție de grosimea foliei (varianta întrețesută).', 'folie', 70)

sub('Inductanța de scăpări', 'llk')
P('O parte din fluxul produs de primar nu înlănțuie secundarul și se închide prin fereastra miezului, '
  'printre înfășurări. Acestui flux îi corespunde inductanța de scăpări L<sub>lk</sub>, în serie cu primarul. '
  'Energia ei, ½·L<sub>lk</sub>·I<sub>pk</sub><sup>2</sup>, nu poate trece în secundar la blocarea '
  'tranzistorului și produce un vârf de tensiune pe drenă. L<sub>lk</sub> este deci data de intrare pentru '
  'snubber (secțiunea [[sec:snubber]]). Ea se calculează din energia câmpului din fereastră când secundarul '
  'preia curentul primarului:')
eq('L<sub>lk</sub> = (μ<sub>0</sub>·l<sub>sp</sub> / b<sub>w</sub>)·∫ U<sub>m</sub><sup>2</sup>(x) dx '
   '&nbsp;&nbsp; (pentru I<sub>p</sub> = 1 A)', 'llk')
P('unde l<sub>sp</sub> este lungimea medie a unei spire, iar b<sub>w</sub> lățimea ferestrei. Rezultă '
  '3,10 µH pentru varianta A și <b>0,86 µH (0,4 % din L<sub>p</sub>)</b> pentru varianta întrețesută B. '
  'Întrețeserea reduce de 3,6 ori și energia care trebuie disipată în snubber.')

sub('Pierderile în miez și încălzirea', 'pfe')
P('În flyback inducția variază unipolar, de la 0 la B<sub>pk</sub>, deci amplitudinea componentei alternative '
  'este B<sub>ac</sub> = B<sub>pk</sub>/2 = 0,12 T. Pierderile în miez se calculează cu relația Steinmetz, cu '
  'coeficienții materialului 3C90 [6]:')
eq('P<sub>Fe</sub> = V<sub>e</sub>·0,055 W/cm<sup>3</sup>·(B<sub>ac</sub>/0,1 T)<sup>2,665</sup>·'
   '(f<sub>sw</sub>/100 kHz)<sup>1,89</sup> = 0,46 W', 'pfe')
P('Pierderile totale în transformator sunt P<sub>Cu</sub> + P<sub>Fe</sub> = 1,08 + 0,46 = 1,54 W. Cu '
  'rezistența termică estimată din produsul de arii:')
eq('R<sub>T</sub> = 23·A<sub>P</sub><sup>−0,37</sup> = 16,9 K/W ; &nbsp;&nbsp; ΔT = 1,54·16,9 = 26 K', 'rt')
P('La temperatura ambiantă maximă de 50 °C, transformatorul ajunge la aproximativ <b>76 °C</b>, sub limita '
  'de 100 °C. Pierderile în miez, ca și rezistivitatea cuprului, au fost luate în calcul chiar la 100 °C, '
  'deci estimarea este acoperitoare.')
tab([
    ['Miez', 'ER35 / 3C90, întrefier 0,63 mm pe coloana centrală, A<sub>L</sub> = 208 nH'],
    ['Spire', 'N<sub>p</sub> = 31, N<sub>s</sub> = 4, N<sub>aux</sub> = 5'],
    ['Conductoare', 'primar 2 × 0,5 mm; secundar folie 0,2 × 19 mm; auxiliar 0,3 mm'],
    ['Ordinea pe carcasă', 'P1 (16 spire) – S (4 spire, folie) – P2 (15 spire) – Aux (5 spire)'],
    ['Izolație', '3 straturi bandă poliester între P și S, margini de 3 mm (izolație întărită)'],
    ['Inducție', 'B<sub>pk</sub> = 0,24 T, B<sub>lim</sub> = 0,265 T (B<sub>sat</sub> = 0,38 T)'],
    ['Pierderi', 'P<sub>Cu</sub> = 1,08 W, P<sub>Fe</sub> = 0,46 W, total 1,54 W, ΔT = 26 K'],
    ['Inductanța de scăpări', '0,86 µH (0,4 % din L<sub>p</sub>)'],
], ['Parametru', 'Valoare'], 'Datele transformatorului T1.', 'fisa', ['27%', '73%'])

# ---------------------------------------------------------------- iesire
sec('Etajul de ieșire', 'iesire')
sub('Condensatoarele de ieșire', 'cout')
P('În flyback, condensatoarele de ieșire primesc curentul secundar în impulsuri triunghiulare de 32 A și '
  'alimentează singure sarcina pe restul perioadei. Componenta alternativă a curentului lor, 12 A conform '
  '([[eq:iac]]), le încălzește. Primul criteriu de alegere este deci <b>curentul de riplu admis</b>. Am ales '
  'condensatoare Panasonic FM [9] de 2700 µF / 16 V (ESR = 17 mΩ, curent de riplu admis 3,3 A la 105 °C):')
eq('n<sub>C</sub> = ⌈I<sub>C,ac</sub> / I<sub>riplu</sub>⌉ = ⌈12,0 / 3,3⌉ = 4 &nbsp;⇒&nbsp; '
   'C<sub>o</sub> = 4 × 2700 µF = 10,8 mF, ESR<sub>echiv</sub> = 4,25 mΩ', 'nc')
P('Al doilea criteriu este <b>riplul de tensiune</b>. Saltul de curent de 32 A la începutul demagnetizării '
  'produce pe ESR un salt de tensiune:')
eq('ΔV<sub>ESR</sub> = I<sub>s,pk</sub>·ESR<sub>echiv</sub> = 32,1·4,25·10<sup>−3</sup> = 136 mV', 'desr')
P('Valoarea depășește limita de 120 mV. Pentru a o respecta numai cu condensatoare ar fi nevoie de un ESR '
  'sub 120/32,1 = 3,7 mΩ, adică de și mai multe electrolitice în paralel. Soluția mai economică este un '
  '<b>filtru LC suplimentar</b> la ieșire.')

sub('Filtrul LC de ieșire', 'lc')
P('Am adăugat bobina <b>L2 = 1 µH / 10 A</b> și condensatorul <b>C9 = 1000 µF / 16 V</b>. Frecvența de '
  'rezonanță a filtrului este f<sub>0</sub> = 1/(2π·√(L2·C9)) = 5 kHz, mult sub f<sub>sw</sub>. La frecvența '
  'de comutație atenuarea este:')
eq('A(f<sub>sw</sub>) = |ESR<sub>C9</sub> + 1/(jωC9)| / |jωL2| = 0,044', 'lc')
P('Riplul de pe C5–C8 (136 mV pe ESR și 4 mV din descărcarea capacitivă) ajunge astfel la ieșire redus la:')
eq('ΔV<sub>ieșire</sub> ≈ (136 + 4)·0,044 ≈ <b>6 mV</b> &lt; 120 mV', 'riplu_out')
P('Tensiunea pentru reacție se ia de pe C5–C8, înaintea filtrului. Astfel rezonanța L2–C9 rămâne în afara '
  'buclei de reglaj și nu introduce defazaj suplimentar.')

sub('Dioda de ieșire', 'dioda')
P('Dioda trebuie să suporte tensiunea inversă de 60 V din ([[eq:vinv]]) și un curent efectiv de 14,2 A. Am '
  'ales o diodă Schottky, pentru căderea de tensiune mică și lipsa sarcinii de recuperare: '
  '<b>MBR20100CT</b> [8] (100 V, 2 × 10 A), cu cele două diode din capsulă legate în paralel. Cu modelul '
  'liniar V<sub>F</sub> = V<sub>F0</sub> + r<sub>d</sub>·i, pierderile sunt:')
eq('P<sub>D</sub> = V<sub>F0</sub>·I<sub>o</sub> + r<sub>d</sub>·I<sub>s,rms</sub><sup>2</sup> = '
   '0,45·7,5 + 0,0125·14,2<sup>2</sup> = 5,9 W', 'pd')
P('Pentru o temperatură a joncțiunii de cel mult 125 °C la 50 °C ambiant, rezistența termică a radiatorului '
  'trebuie să fie:')
eq('R<sub>th,sa</sub> ≤ (T<sub>j,max</sub> − T<sub>a</sub>)/P<sub>D</sub> − R<sub>th,jc</sub> − R<sub>th,cs</sub> '
   '= 75/5,9 − 2 − 0,5 = 10,3 K/W', 'rthd')
P('Dioda este cea mai mare sursă de pierderi din sursă (secțiunea [[sec:bilant]]).')

# ---------------------------------------------------------------- primar
sec('Comutatorul din primar', 'primar')
sub('Snubber-ul RCD', 'snubber')
P('La blocarea MOSFET-ului, curentul din inductanța de scăpări nu poate trece în secundar și nu se poate '
  'întrerupe instantaneu. Fără un circuit de limitare, tensiunea L<sub>lk</sub>·di/dt de pe drenă ar depăși '
  'cu mult tensiunea nominală a tranzistorului. Snubber-ul RCD preia această energie: dioda conduce când '
  'tensiunea pe drenă depășește V<sub>dc</sub> + V<sub>sn</sub>, energia se descarcă în C<sub>sn</sub> și se '
  'disipă în R<sub>sn</sub>.')
P('Inductanța de scăpări calculată (0,86 µH) nu include terminalele și traseele, iar valoarea reală se '
  'cunoaște abia după măsurarea pe prototip. Conform indicației de la curs, am dimensionat snubber-ul pentru '
  '<b>2·L<sub>lk</sub> = 1,72 µH</b> și pentru curentul de limitare. Am ales tensiunea de limitare '
  'V<sub>sn</sub> = 1,5·V<sub>R</sub> = 149 V, ca în ([[eq:vds]]). Puterea disipată în snubber este:')
eq('P<sub>sn</sub> = ½·L<sub>lk</sub>·I<sub>pk,lim</sub><sup>2</sup>·f<sub>sw</sub>·V<sub>sn</sub> / '
   '(V<sub>sn</sub> − V<sub>R</sub>) = 3,7 W', 'psn')
P('Factorul V<sub>sn</sub>/(V<sub>sn</sub> − V<sub>R</sub>) arată că, pe durata limitării, snubber-ul preia și '
  'o parte din energia care ar trebui să meargă în secundar. De aceea V<sub>sn</sub> nu poate fi ales prea '
  'aproape de V<sub>R</sub>. Rezistorul și condensatorul rezultă din condițiile ca R<sub>sn</sub> să disipe '
  'P<sub>sn</sub> la tensiunea V<sub>sn</sub> și ca riplul pe C<sub>sn</sub> să fie de 10 %:')
eq('R<sub>sn</sub> = V<sub>sn</sub><sup>2</sup> / P<sub>sn</sub> = 5,9 kΩ ; &nbsp;&nbsp; '
   'C<sub>sn</sub> = V<sub>sn</sub> / (ΔV<sub>sn</sub>·R<sub>sn</sub>·f<sub>sw</sub>) = 24 nF', 'rcsn')
P('Am ales <b>R<sub>sn</sub> = 6,8 kΩ / 5 W, C<sub>sn</sub> = 22 nF / 630 V</b> și dioda rapidă UF4007. '
  'Tensiunea maximă pe drenă la 264 VAC devine 373 + 149 + 7 ≈ <b>530 V</b>.')

sub('MOSFET-ul', 'mosfet')
P('Cerințele pentru tranzistor sunt V<sub>DS</sub> &gt; 530 V și un curent de vârf de 4,6 A. Am ales '
  '<b>IPA65R190C7</b> [7] (650 V, R<sub>DS(on)</sub> = 0,19 Ω, capsulă izolată TO-220 FullPAK), cu o rezervă '
  'de 23 % în tensiune. Pierderile au trei componente:')
eq('P<sub>cond</sub> = k<sub>T</sub>·R<sub>DS(on)</sub>·I<sub>p,rms</sub><sup>2</sup> = 1,8·0,19·1,35<sup>2</sup> '
   '= 0,62 W', 'pcond')
eq('P<sub>off</sub> = ½·(V<sub>dc,min</sub> + V<sub>sn</sub>)·I<sub>pk</sub>·t<sub>off</sub>·f<sub>sw</sub> = 0,84 W '
   '&nbsp;&nbsp; (t<sub>off</sub> = Q<sub>gd</sub>·R<sub>g</sub>/V<sub>pl</sub> ≈ 17,5 ns)', 'poff')
eq('P<sub>Coss</sub> = ½·C<sub>oss</sub>·V<sub>dc,max</sub><sup>2</sup>·f<sub>sw</sub> = 0,29 W', 'pcoss')
P('unde k<sub>T</sub> = 1,8 ține cont de creșterea rezistenței R<sub>DS(on)</sub> cu temperatura. În DCM '
  'intrarea în conducție are loc la curent zero, deci nu există pierderi de suprapunere la comutarea în '
  'conducție. Rămâne doar descărcarea capacității de ieșire C<sub>oss</sub>, calculată acoperitor la '
  'tensiunea maximă. Pierderile totale sunt <b>1,75 W</b>. Pentru T<sub>j</sub> ≤ 110 °C este necesar un '
  'radiator cu R<sub>th,sa</sub> ≤ 30 K/W. Radiatorul MOSFET-ului este separat de cel al diodei, deoarece '
  'primarul și secundarul trebuie să rămână izolate.')

sub('Rezistorul de măsură și limitarea de curent', 'rs')
P('UC3845 blochează tranzistorul când tensiunea pe R<sub>s</sub> atinge pragul de 1 V al comparatorului de '
  'curent. Din ([[eq:energie]]), în DCM puterea depinde numai de I<sub>pk</sub>, deci <b>limitarea curentului de '
  'vârf limitează puterea</b> și, implicit, curentul de ieșire. Pentru o limitare la 8 A la ieșire:')
eq('P<sub>in,lim</sub> = (V<sub>o</sub> + V<sub>F</sub>)·8 A / η = 128 W ; &nbsp;&nbsp; '
   'I<sub>pk,lim</sub> = √(2·P<sub>in,lim</sub> / (L<sub>p</sub>·f<sub>sw</sub>)) = 4,28 A', 'plim')
eq('R<sub>s</sub> = 1 V / I<sub>pk,lim</sub> = 1 / 4,28 = 0,234 Ω', 'rs')
P('Am ales <b>R<sub>s</sub> = 0,22 Ω</b> (două rezistoare de 0,47 Ω / 1 W în paralel), deci curentul de '
  'vârf maxim este 1 V/0,22 Ω = 4,55 A, puterea maximă ≈ 145 W, iar curentul de ieșire limitat ≈ 9 A. La '
  'tensiunea maximă de intrare, întârzierea de aproximativ 150 ns a comparatorului și a comenzii mai adaugă '
  '0,28 A la curentul de vârf. Pe intrarea de măsură am pus un filtru RC de 1 kΩ / 470 pF (τ = 0,47 µs), '
  'care elimină vârful de curent de la intrarea în conducție, produs de descărcarea capacităților parazite.')
P('Limitarea din primar este o protecție de rezervă. O limitare precisă în intervalul 7,5…8 A cere '
  'măsurarea curentului în secundar, deoarece pragul de 1 V și inductanța L<sub>p</sub> au toleranțe. La un '
  'scurtcircuit la ieșire, protecția este completată de funcționarea în regim hiccup (secțiunea '
  '[[sec:hiccup]]).')

# ---------------------------------------------------------------- comanda
sec('Circuitul de comandă', 'comanda')
sub('Oscilatorul', 'osc')
P('Din cauza bistabilului de divizare, oscilatorul UC3845 trebuie să lucreze la frecvența dublă, '
  'f<sub>osc</sub> = 2·f<sub>sw</sub> = 140 kHz. Cu C<sub>T</sub> = 1 nF, din relația din foaia de catalog [4]:')
eq('R<sub>T</sub> = 1,72 / (f<sub>osc</sub>·C<sub>T</sub>) = 12,3 kΩ &nbsp;→&nbsp; 12,4 kΩ ⇒ '
   'f<sub>sw</sub> = 69,4 kHz', 'rt_osc')

sub('Pornirea și alimentarea controlerului', 'pornire')
P('La conectarea la rețea înfășurarea auxiliară nu furnizează încă nimic, pentru că sursa nu comută. '
  'Controlerul este alimentat inițial printr-un rezistor R<sub>start</sub> legat la C<sub>bulk</sub>, care '
  'încarcă C<sub>vcc</sub> până la pragul de pornire de 8,4 V. UC3845 consumă cel mult 1 mA înainte de pornire '
  '(tipic 0,5 mA). Cu R<sub>start</sub> = 2 × 100 kΩ (două rezistoare în serie, din cauza tensiunii) și '
  'C<sub>vcc</sub> = 100 µF:')
eq('t<sub>start</sub> = C<sub>vcc</sub>·V<sub>on</sub> / (I<sub>Rstart</sub> − I<sub>st</sub>) = '
   '100 µF·8,4 V / (1,57 − 0,5) mA = <b>0,78 s</b> &lt; 1 s', 'tstart')
P('După pornire apare o problemă specifică UC3845: <b>histerezisul UVLO este de numai 0,8 V</b> (8,4 V / '
  '7,6 V). Controlerul consumă acum aproximativ 12,6 mA, mult mai mult decât poate furniza R<sub>start</sub>, '
  'iar C<sub>vcc</sub> se descarcă. Condensatorul trebuie să mențină alimentarea până când tensiunea de '
  'ieșire crește și înfășurarea auxiliară preia alimentarea:')
eq('t<sub>menținere</sub> = C<sub>vcc</sub>·(V<sub>on</sub> − V<sub>off</sub>) / (I<sub>cc</sub> − I<sub>Rstart</sub>) '
   '= 100 µF·0,8 V / (12,6 − 1,6) mA = 7,2 ms', 'tmentinere')
P('Cu un condensator mai mic sursa nu ar reuși să pornească: controlerul s-ar opri înainte ca ieșirea să '
  'crească. Simularea pornirii (Figura [[fig:pornire]]) confirmă că 100 µF sunt suficienți.')

sub('Funcționarea în regim hiccup', 'hiccup')
P('La un scurtcircuit la ieșire tensiunea auxiliară scade practic la zero, pentru că este proporțională cu '
  'tensiunea de ieșire. C<sub>vcc</sub> se descarcă până la 7,6 V, controlerul se oprește, R<sub>start</sub> îl '
  'reîncarcă până la 8,4 V, iar ciclul se repetă. Durata de funcționare este cea din ([[eq:tmentinere]]), '
  't<sub>on</sub> = 7,2 ms, iar durata de reîncărcare și factorul de umplere al ciclului hiccup sunt:')
eq('t<sub>off</sub> = C<sub>vcc</sub>·0,8 V / (I<sub>Rstart</sub> − I<sub>st</sub>) = 74,5 ms ; &nbsp;&nbsp; '
   't<sub>on</sub> / (t<sub>on</sub> + t<sub>off</sub>) = 7,2 / (7,2 + 74,5) = 8,9 %', 'hiccup')
P('Sursa livrează curent doar 9 % din timp, iar curentul mediu de scurtcircuit rămâne mic. Funcționarea '
  'hiccup este cerută explicit în PS100.')

sub('Protecția la supratensiune', 'ovp')
P('Dacă bucla de reacție se întrerupe (de exemplu la defectarea optocuplorului), tensiunea de ieșire ar '
  'crește necontrolat. Tensiunea auxiliară urmărește tensiunea de ieșire: la V<sub>o</sub> = 15 V ea ajunge la '
  '(15 + 0,8)·5/4 − 0,7 = 19 V. O diodă Zener de 18 V pe V<sub>cc</sub> amorsează un tiristor care ține pinul '
  'COMP la masă. Sursa rămâne oprită până la deconectarea rețelei, așa cum cere specificația.')

# ---------------------------------------------------------------- reactie
sec('Reacția: TL431 și optocuplorul', 'reactie')
P('Tensiunea de ieșire este comparată cu referința de 2,495 V a circuitului TL431 [5], prin divizorul R2/R1:')
eq('V<sub>o</sub> = V<sub>ref</sub>·(1 + R2/R1) = 2,495·(1 + 9,53/2,49) = 12,04 V', 'vo')
P('Am ales R1 = 2,49 kΩ și R2 = 9,53 kΩ din seria E96, cu toleranță de 1 %. Semnalul de eroare trece în '
  'primar prin optocuplorul PC817 (CTR între 1 și 3, inclusiv îmbătrânirea). În primar, fototranzistorul '
  'acționează asupra amplificatorului de eroare intern al UC3845 (R4 = 8,2 kΩ, R5 = 10 kΩ). Rezistorul '
  'R<sub>F</sub> din serie cu LED-ul a fost dimensionat pentru curentul maxim necesar la CTR minim:')
eq('R<sub>F</sub> = (V<sub>Z</sub> − V<sub>LED</sub> − V<sub>KA,min</sub>) / (I<sub>F,max</sub> + '
   'V<sub>LED</sub>/R<sub>b</sub>) = 3,9 kΩ', 'rf')
P('R<sub>F</sub> este alimentat dintr-o tensiune stabilizată cu diodă Zener de 10 V, nu direct din ieșire. '
  'Altfel, riplul de la ieșire ar ajunge la LED pe o cale paralelă cu compensatorul („calea rapidă”), iar '
  'funcția de transfer a reacției nu ar mai fi cea proiectată. Rezistorul R<sub>b</sub> = 1 kΩ, în paralel '
  'cu LED-ul, asigură curentul minim de 1 mA prin TL431.')

# ---------------------------------------------------------------- bilant
sec('Bilanțul pierderilor', 'bilant')
P('Cu toate componentele alese, se poate verifica ipoteza de randament din secțiunea [[sec:putere]]. '
  'Pierderile la 150 VAC și 90 W sunt adunate în Tabelul [[tab:pierderi]] și reprezentate în Figura '
  '[[fig:bilant]].')
tab([
    ['Dioda de ieșire D2', '5,88'], ['MOSFET Q1', '1,75'], ['Snubber RCD (cu L<sub>lk</sub> calculat)', '1,54'],
    ['Transformator (cupru + miez)', '1,54'], ['Termistor NTC (cald)', '1,24'], ['Punte redresoare', '1,23'],
    ['Condensatoare (ESR intrare și ieșire)', '1,03'], ['Sarcina de preîncărcare 150 Ω', '0,96'],
    ['Rezistorul de măsură R<sub>s</sub>', '0,40'], ['Comanda (UC3845, R<sub>start</sub>)', '0,35'],
    ['Bobina L2', '0,17'], ['<b>Total</b>', '<b>16,1</b>'],
], ['Componenta', 'Pierderi [W]'], 'Bilanțul pierderilor (150 VAC, 90 W).', 'pierderi', ['70%', '30%'],
    ['left', 'right'])
eq('η = P<sub>o</sub> / (P<sub>o</sub> + P<sub>pierderi</sub>) = 90 / (90 + 16,1) = <b>84,8 %</b>', 'eta')
P('<b>Randamentul estimat, 84,8 %, este mai mare decât cei 80 % presupuși la început</b>. Puterea absorbită '
  'reală este deci mai mică decât cea de calcul, iar toate dimensionările făcute pentru P<sub>in</sub> = '
  '120 W sunt acoperitoare. Proiectarea nu trebuie reluată. Cea mai mare pierdere este cea din dioda '
  'Schottky, consecință a curentului efectiv mare din secundar. Ea ar putea fi redusă prin redresare '
  'sincronă.')
fig('bilant_pierderi.png', 'Distribuția pierderilor (150 VAC, 90 W).', 'bilant', 78)

# ---------------------------------------------------------------- bucla
sec('Bucla de reglaj', 'bucla')
P('Bucla de reglaj se proiectează ultima, pentru că funcția de transfer a etajului de putere depinde de '
  'L<sub>p</sub>, R<sub>s</sub>, C<sub>o</sub> și de ESR-ul condensatoarelor, alese în secțiunile anterioare.')
sub('Funcția de transfer a etajului de putere', 'gvc')
P('Pentru flyback-ul în DCM cu control în mod curent, funcția de transfer de la tensiunea de comandă la '
  'tensiunea de ieșire este (cursul <i>Funcția de transfer flyback DCM</i> [2]):')
eq('G<sub>vc</sub>(s) = (1/(3R<sub>s</sub>))·√(η·R·L<sub>p</sub>·f<sub>sw</sub>/2)·(1 + s/ω<sub>z</sub>) / '
   '(1 + s/ω<sub>p</sub>)', 'gvc')
P('unde R este rezistența de sarcină, R<sub>c</sub> ESR-ul condensatoarelor de ieșire, iar:')
eq('ω<sub>z</sub> = 1/(R<sub>c</sub>·C<sub>o</sub>) ; &nbsp;&nbsp; ω<sub>p</sub> ≈ 2/(R·C<sub>o</sub>)', 'polzero')
P('Relațiile ([[eq:gvc]]) și ([[eq:polzero]]) confirmă ce am afirmat în secțiunea [[sec:dcm]]: un singur pol și zeroul ESR, deci '
  'un <b>sistem de ordinul întâi</b>. La sarcină maximă (R = 1,6 Ω) câștigul static este 13,1 dB, polul se '
  'află la 18 Hz, iar zeroul ESR la 3,47 kHz.')
P('Dificultatea specifică DCM se vede din ([[eq:polzero]]): <b>polul ω<sub>p</sub> este invers proporțional '
  'cu rezistența de sarcină</b>, iar câștigul crește cu √R. La 150 Ω polul coboară la 0,2 Hz. Fără sarcină '
  'polul ar coborî oricât de jos, iar marginea de fază ar depinde puternic de sarcină. La curs s-a arătat că '
  'plasarea simetrică a polului și zeroului compensatorului (metoda factorului k) dă margini de fază sub 45° '
  'la sarcină mică.')
sub('Compensatorul de tip 2', 'comp')
P('Funcția de transfer a reacției (TL431 cu R3–C1, optocuplorul și polul C2–R5 din primar) este:')
eq('H<sub>R</sub>(s) = G<sub>c</sub>·(R5/R<sub>F</sub>)·(1 + s·C1·R3) / (s·C1·R2) · 1 / (1 + s·C2·R5)', 'hr')
P('Am făcut următoarele alegeri, în ordine:')
OL('frecvența de tăiere <b>f<sub>C</sub> = 2 kHz</b> la sarcină maximă și CTR nominal, mult sub '
   'f<sub>sw</sub>/10 = 7 kHz;',
   'zeroul compensatorului coborât la <b>f<sub>zR</sub> = 100 Hz</b>. La sarcină mică bucla trece prin 0 dB la '
   'frecvențe joase, unde compensatorul are deja faza aproape zero, deci marginea de fază rămâne mare;',
   'polul compensatorului la <b>f<sub>pR</sub> = f<sub>z,ESR</sub> = 3,47 kHz</b>, care compensează zeroul ESR '
   'și atenuează zgomotul de comutație;',
   'o <b>sarcină de preîncărcare de 150 Ω</b> (80 mA, 0,96 W), care împiedică polul etajului de putere să '
   'coboare oricât la funcționarea în gol.')
P('Câștigul de bandă mijlocie rezultă din condiția |T(j2πf<sub>C</sub>)| = 1, iar componentele din:')
eq('R3 = H<sub>mid</sub>·R2·R<sub>F</sub> / (R5·G<sub>c</sub>) = 45,1 kΩ', 'r3')
eq('C1 = 1 / (2π·R3·f<sub>zR</sub>) = 35,3 nF ; &nbsp;&nbsp; C2 = 1 / (2π·R5·f<sub>pR</sub>) = 4,59 nF', 'c1c2')
P('Valorile standard alese sunt <b>R3 = 47 kΩ, C1 = 33 nF, C2 = 4,7 nF</b>.')
sub('Verificarea stabilității', 'stabilitate')
P('Bucla a fost verificată cu valorile standard în tot domeniul de sarcină, de la 7,5 A până la gol (numai '
  'sarcina de preîncărcare), și pentru CTR = 1, 2 și 3. Câteva puncte sunt date în Tabelul [[tab:margini]], '
  'iar diagramele în Figurile [[fig:bode]] și [[fig:mf]].')
tab([
    ['7,5', '1', '1058', '79,3', '32,1'], ['7,5', '3', '3076', '71,2', '22,6'],
    ['1,0', '1', '414', '74,0', '40,5'], ['1,0', '3', '1203', '78,3', '31,0'],
    ['0,2', '1', '225', '64,3', '46,4'], ['0 (gol)', '1', '137', '<b>52,4</b>', '51,8'],
    ['0 (gol)', '3', '343', '71,4', '42,3'],
], ['I<sub>o</sub> [A]', 'CTR', 'f<sub>C</sub> [Hz]', 'Marginea de fază [°]', 'Marginea de amplitudine [dB]'],
    'Marginile de stabilitate în câteva puncte de funcționare.', 'margini',
    ['16%', '12%', '18%', '25%', '29%'], ['center'] * 5)
P('<b>Marginea de fază minimă este 52,4° (&gt; 45°), iar marginea de amplitudine minimă 22,6 dB (&gt; 10 dB), '
  'deci bucla este stabilă în orice punct de funcționare.</b> Cazul cel mai dificil este funcționarea în gol '
  'cu CTR minim, adică exact situația anticipată la curs.')
P('Pentru o treaptă de sarcină de 50 % (ΔI = 3,75 A), abaterea tensiunii de ieșire se estimează din saltul '
  'pe ESR și din descărcarea condensatorului până la reacția buclei:')
eq('ΔV<sub>ESR</sub> = ΔI·R<sub>c</sub> = 16 mV ; &nbsp;&nbsp; ΔV<sub>max</sub> ≈ ΔI / (2π·f<sub>C</sub>·C<sub>o</sub>) '
   '= 52 mV &lt; 240 mV (2 %)', 'treapta')
fig('bode_bucla.png', 'Câștigul buclei T(s) = G<sub>vc</sub>(s)·H<sub>R</sub>(s) pentru diferite sarcini și CTR.',
    'bode', 88)
fig('margine_faza.png', 'Marginea de fază în tot domeniul de sarcină, cu sarcina de preîncărcare de 150 Ω.',
    'mf', 75)

# =====================================================================================
#                                     4. SIMULARE
# =====================================================================================
cap('Simulare', 'simulare')
sec('Modelul de simulare', 'model')
P('Pentru verificarea proiectului am simulat schema completă în LTspice 26. Fișierele <code>ltspice/*.asc</code> '
  'sunt generate de scriptul <code>genereaza_schema.py</code> cu valorile din capitolul [[sec:proiect]], deci '
  'toate variantele de simulare au aceeași structură. Am folosit următoarele modele:')
UL('<b>LT1245</b> din biblioteca LTspice, echivalent pin cu pin al UC3845 (UVLO 8,4/7,6 V, D<sub>max</sub> &lt; 50 %, '
   'f<sub>sw</sub> = f<sub>osc</sub>/2). Modelul consumă mult mai puțin decât circuitul real '
   '(I<sub>cc</sub> = 11 mA tipic). Am adăugat de aceea o sursă de curent de 10 mA, activă cât timp '
   'controlerul funcționează. Fără ea, simularea pornirii și a regimului hiccup ar fi nerealistă '
   '(secțiunea [[sec:pornire]]);',
   '<b>PC817</b> din biblioteca LTspice, cu parametrul Igain ales pentru CTR ≈ 2;',
   '<b>TL431</b>: model comportamental propriu (<code>tl431.sub</code>): 2,495 V, câștig 60 dB, produs '
   'amplificare–bandă ≈ 1 MHz;',
   '<b>MOSFET</b>: model VDMOS 650 V / 0,19 Ω; MBR20100CT, 1N4148 și BZX84C10L din biblioteca LTspice;',
   '<b>transformatorul</b>: trei bobine cuplate (K = 1) plus o inductanță de scăpări separată de 1,72 µH '
   '(de două ori valoarea calculată, cazul defavorabil), cu rezistențele înfășurărilor egale cu cele efective '
   'din calculul Dowell;',
   'condensatoare cu ESR, NTC de 15 Ω la pornire și 0,7 Ω la cald, rețea sinusoidală cu punte redresoare.')
P('În simulare masa secundarului este legată de masa primarului printr-o rezistență de 1 mΩ, pentru '
  'condiții inițiale corecte. În realitate cele două mase sunt izolate și cuplate doar prin condensatorul Y '
  'de 2,2 nF.')
tab([
    ['ss_150VAC<br/>ss_230VAC<br/>ss_264VAC', 'regim permanent, 7,5 A', 'tensiune, riplu, randament, solicitări'],
    ['treapta_230VAC', '3,75 → 7,5 → 3,75 A, 1 A/µs', 'reglajul dinamic'],
    ['gol_230VAC', '7,5 A → 0 A (rămâne sarcina de 150 Ω)', 'reglajul de sarcină, stabilitatea în gol'],
    ['pornire_230VAC', 'NTC rece 15 Ω, sarcină 1,6 Ω', 'curentul de pornire, creșterea tensiunii'],
    ['scurtcircuit_230VAC', 'scurtcircuit la t = 5 ms', 'regimul hiccup'],
], ['Fișier', 'Condiții', 'Ce se verifică'], 'Simulările efectuate.', 'sim', ['34%', '36%', '30%'])

sec('Regimul permanent', 'sim_ss')
P('Figura [[fig:comutatie]] prezintă formele de undă de comutație la 150 VAC și 90 W, în minimul tensiunii '
  'de pe C<sub>bulk</sub>. Se văd clar cele trei intervale ale funcționării în DCM: creșterea liniară a '
  'curentului primar, demagnetizarea prin secundar și timpul mort. În timpul mort tensiunea pe drenă '
  'oscilează între inductanța primară și capacitatea de ieșire a tranzistorului. <b>Conducția discontinuă '
  'este confirmată în cazul cel mai defavorabil.</b>')
P('Curentul de vârf simulat este 3,87 A, față de 4,14 A în calcul. Diferența se explică prin randamentul '
  'real mai bun: cu η = 87 %, puterea absorbită este de aproximativ 104 W în loc de 120 W, iar din '
  '([[eq:energie]]) rezultă I<sub>pk</sub> ≈ 3,85 A. Valoarea este practic cea simulată.')
fig('sim_comutatie_150VAC.png', 'Forme de undă de comutație la 150 VAC, 90 W, în minimul tensiunii de pe '
    'C<sub>bulk</sub>: tensiunea drenă–sursă, curentul primar și curentul secundar.', 'comutatie', 85)
P('Tensiunea pe C<sub>bulk</sub> și tensiunea de ieșire au fost prezentate deja în Figura [[fig:vale]]. '
  'Riplul la ieșire, după filtrul LC, este de 10 mV<sub>vv</sub>, inclusiv componenta de 100 Hz, deci mult sub '
  'limita de 120 mV. La 264 VAC tensiunea maximă pe MOSFET este 516 V (Figura [[fig:vds]]), sub cei 530 V '
  'estimați în secțiunea [[sec:snubber]] și cu rezervă față de 650 V.')
fig('sim_vds_264VAC.png', 'Tensiunea pe MOSFET la 264 VAC, limitată de snubber-ul RCD.', 'vds', 85)

sec('Regimul dinamic', 'sim_dinamic')
P('La o treaptă de sarcină de 50 % cu panta de 1 A/µs (Figura [[fig:treapta]]), abaterea tensiunii de ieșire '
  'este sub 0,9 % în ambele sensuri, față de limita de 2 %. Revenirea este fără oscilații, așa cum indica '
  'marginea de fază mare din secțiunea [[sec:stabilitate]].')
fig('sim_treapta.png', 'Răspunsul la treaptă de sarcină 50 % ↔ 100 % (1 A/µs), 230 VAC.', 'treapta', 85)
P('La descărcarea completă a sarcinii (Figura [[fig:gol]]) rămâne doar sarcina de preîncărcare de 150 Ω. '
  'Tensiunea de ieșire rămâne stabilă, ceea ce confirmă rolul acestei sarcini în bucla de reglaj.')
fig('sim_gol.png', 'Funcționarea în gol (numai sarcina de preîncărcare), după descărcarea sarcinii la 10 ms.',
    'gol', 85)

sec('Pornirea și scurtcircuitul', 'sim_pornire')
P('La pornirea la rece la 230 VAC (Figura [[fig:pornire]]), curentul de încărcare a lui C<sub>bulk</sub> '
  'are un vârf de 21 A, limitat de NTC, apropiat de valoarea calculată cu ([[eq:inrush]]). C<sub>vcc</sub> '
  'menține controlerul alimentat până când preia înfășurarea auxiliară. Tensiunea de ieșire crește la '
  'maximum 12,6 V, deci fără să declanșeze protecția la supratensiune.')
fig('sim_pornire.png', 'Pornirea la 230 VAC: curentul de pornire, V<sub>bulk</sub>, V<sub>cc</sub> și tensiunea '
    'de ieșire.', 'pornire', 85)
P('La scurtcircuitul de la ieșire (Figura [[fig:scurt]]), V<sub>cc</sub> scade sub pragul de 7,6 V, '
  'controlerul se oprește și repornește periodic, cu perioada de aproximativ 60 ms. Curentul mediu de '
  'ieșire este de 6,8 A, sub curentul nominal. Simularea confirmă astfel funcționarea hiccup analizată în '
  'secțiunea [[sec:hiccup]].')
fig('sim_scurtcircuit.png', 'Scurtcircuit la ieșire: V<sub>cc</sub> oscilează între pragurile UVLO, iar '
    'controlerul repornește periodic (hiccup).', 'scurt', 85)

# =====================================================================================
#                                     5. SCHEMA
# =====================================================================================
cap('Schema electrică și lista de componente', 'schema')
P('Schema electrică (Figura [[fig:schema]]) reunește blocurile descrise în secțiunea [[sec:structura]], cu '
  'valorile stabilite în capitolul [[sec:proiect]]. Lista de componente este dată în Tabelul [[tab:bom]].')
fig(os.path.join(HERE, 'schema_electrica.png'), 'Schema electrică a sursei.', 'schema', 100)
tab([
    ['J1', 'Conector JST B3P-VH', '1'], ['F1', 'Siguranță 2,5 AT, 5 × 20 mm', '1'],
    ['NTC1', 'Termistor NTC 15 Ω, I ≥ 2 A', '1'],
    ['BR1', 'Punte GBU4J, 4 A / 600 V', '1'], ['C<sub>bulk</sub>', '150 µF / 400 V, 105 °C, snap-in 25 × 30 mm', '1'],
    ['T1', 'ER35/3C90, întrefier 0,63 mm, 31:4:5 (Tabelul [[tab:fisa]])', '1'],
    ['Q1', 'IPA65R190C7, 650 V, TO-220 FullPAK, pe radiatorul HS1', '1'],
    ['R<sub>sn</sub>, C<sub>sn</sub>, D<sub>sn</sub>', '6,8 kΩ / 5 W; 22 nF / 630 V, film; UF4007', '1 + 1 + 1'],
    ['R<sub>s</sub>', '0,47 Ω / 1 W (două în paralel = 0,22 Ω)', '2'], ['R<sub>g</sub>', '10 Ω', '1'],
    ['U1', 'UC3845 (SO-8 / DIP-8)', '1'], ['R<sub>T</sub>, C<sub>T</sub>', '12,4 kΩ 1 %; 1 nF C0G', '1 + 1'],
    ['R<sub>f</sub>, C<sub>f</sub>', '1 kΩ; 470 pF', '1 + 1'], ['R4, R5, C2', '8,2 kΩ; 10 kΩ; 4,7 nF', '1 + 1 + 1'],
    ['R<sub>start</sub>', '100 kΩ / 0,5 W (două în serie)', '2'], ['C<sub>vcc</sub>', '100 µF / 35 V + 100 nF', '1 + 1'],
    ['D<sub>aux</sub>', '1N4148', '1'], ['OVP', 'Zener 18 V, tiristor 2N5060, rezistoare', '1 set'],
    ['CY1', '2,2 nF, clasa Y1', '1'],
    ['D2', 'MBR20100CT, pe radiatorul HS2', '1'], ['C5–C8', '2700 µF / 16 V, Panasonic FM EEUFM1C272S', '4'],
    ['L2', '1 µH / 10 A', '1'], ['C9', '1000 µF / 16 V, Panasonic FM', '1'],
    ['R<sub>d</sub>', '150 Ω / 2 W (sarcină de preîncărcare)', '1'], ['U2', 'PC817 (CTR 130…260 %)', '1'],
    ['U3', 'TL431 (2,495 V)', '1'], ['R1, R2, R3, C1', '2,49 kΩ 1 %; 9,53 kΩ 1 %; 47 kΩ; 33 nF', '1 + 1 + 1 + 1'],
    ['R<sub>F</sub>, R<sub>b</sub>, R<sub>z</sub>, D<sub>z</sub>, C<sub>z</sub>', '3,9 kΩ; 1 kΩ; 680 Ω; Zener 10 V; 10 µF',
     '1 + 1 + 1 + 1 + 1'],
], ['Referință', 'Componentă', 'Buc.'], 'Lista de componente.', 'bom', ['22%', '63%', '15%'],
    ['left', 'left', 'center'])

# =====================================================================================
#                                     6. LAYOUT
# =====================================================================================
cap('Layout', 'layout')
P('Componentele sunt plasate pe o placă FR4 cu două straturi, de 127 × 76 mm (dimensiunile maxime din PS100), '
  'cu cupru de 70 µm (Figura [[fig:layout]]). Plasarea a urmărit următoarele reguli:')
OL('zona primarului (stânga) și zona secundarului (dreapta) sunt separate printr-o distanță de izolație de '
   '<b>8 mm</b>, cu o fantă în placă sub optocuplor. Peste bariera de izolație trec doar T1, U2 și CY1;',
   '<b>bucla primară</b> C<sub>bulk</sub> – T1 – Q1 – R<sub>s</sub> are aria cât mai mică. Prin ea circulă '
   'curentul pulsatoriu, iar inductanța ei parazită se adaugă la L<sub>lk</sub>;',
   '<b>bucla secundară</b> N<sub>s</sub> – D2 – C5…C8 are de asemenea aria minimă, pentru că prin ea circulă '
   'impulsuri de 32 A;',
   'snubber-ul este plasat lângă T1 și Q1, cu trasee scurte;',
   'nodul de drenă are suprafață minimă, pentru că tensiunea lui variază rapid și cuplează zgomot capacitiv;',
   'masa primarului este un punct stea la borna negativă a lui C<sub>bulk</sub>. Masa de semnal a UC3845 este '
   'separată de masa de putere a lui R<sub>s</sub> și unită cu ea într-un singur punct. Filtrul R<sub>f</sub>–'
   'C<sub>f</sub> se află lângă pinul ISENSE;',
   'traseele de 7,5 A au lățimea de cel puțin 4 mm și sunt cositorite suplimentar. Cablul de ieșire se lipește '
   'direct pe placă;',
   'radiatoarele HS1 (primar) și HS2 (secundar) sunt separate electric.')
fig(os.path.join(HERE, 'layout_plasare.png'), 'Plasarea componentelor (vedere de sus, la scară).', 'layout', 100)

# =====================================================================================
#                                     7. MECANIC
# =====================================================================================
cap('Desene mecanice', 'mecanic')
P('Figura [[fig:mecanic]] prezintă vederea laterală a plăcii, cu înălțimile componentelor, și radiatoarele. '
  'Placa se montează pe placa metalică prin patru distanțiere M3 × 6 mm. Cele două radiatoare sunt profile U '
  'din aluminiu de 30 × 25 × 13 mm. În convecție naturală ele au aproximativ 12…15 K/W, iar cu ventilația '
  'forțată cerută de PS100 scad sub 8 K/W. Valoarea satisface ambele cerințe calculate: ≤ 30 K/W pentru '
  'MOSFET și ≤ 10,3 K/W pentru diodă. Componentele se montează pe radiator cu șurub M3, șaibă izolatoare și '
  'folie termică.')
P('Componenta cea mai înaltă este transformatorul, cu aproximativ 33 mm pe carcasă orizontală, foarte '
  'aproape de limita de 34 mm. Înălțimea trebuie verificată pe carcasa reală. Dacă limita este depășită, se '
  'poate trece la un miez de profil redus cu aceeași secțiune, de aproximativ 1,1 cm<sup>2</sup>.')
fig(os.path.join(HERE, 'desen_mecanic.png'), 'Vedere laterală, radiatoarele și montajul.', 'mecanic', 100)

# =====================================================================================
#                                     8. TEST REPORT
# =====================================================================================
cap('Raport de testare', 'test')
P('În lipsa prototipului, verificarea specificațiilor s-a făcut prin simulare (capitolul [[sec:simulare]]): '
  'LTspice 26.1.1, modelele din secțiunea [[sec:model]], temperatura 27 °C. Mărimile de regim permanent sunt '
  'mediate pe o perioadă întreagă a rețelei (20 ms), după stabilizare. Riplul este măsurat vârf–vârf la '
  'ieșire, după filtrul LC, inclusiv componenta de 100 Hz. Rezultatele sunt date în Tabelul [[tab:test]].')
if test_rows:
    tab(test_rows, ['Parametru', 'Condiții', 'Specificație', 'Simulare', 'Rezultat'],
        'Rezultatele testelor prin simulare.', 'test', ['27%', '22%', '19%', '19%', '13%'])
else:
    P('[tabelul de test lipsește – rulați flyback_05_simulari.m]')
P('<b>Toate cerințele verificabile prin simulare sunt îndeplinite.</b> Rămân de verificat pe prototip: '
  'emisiile EMC, temperaturile reale ale componentelor, funcționarea protecției la supratensiune cu '
  'zăvorâre (simulată doar ca principiu) și precizia limitării de curent în intervalul 7,5…8 A. Aceasta din '
  'urmă depinde de toleranța pragului de 1 V și a lui L<sub>p</sub>. Îmbătrânirea optocuplorului a fost '
  'acoperită prin verificarea buclei pentru CTR = 1…3.')

# =====================================================================================
#                                     9. CONCLUZII
# =====================================================================================
cap('Concluzii', 'concluzii')
P('Sursa flyback de 90 W proiectată îndeplinește, prin calcul și prin simulare, cerințele specificației '
  'PS100, cu intrarea restrânsă la 150…264 VAC. Principalele decizii de proiectare și rezultatele lor sunt:')
UL('funcționarea în <b>conducție discontinuă</b>, care face din etajul de putere un sistem de ordinul întâi '
   'și permite un compensator de tip 2. DCM a fost garantat explicit prin L<sub>p</sub> = 0,81·L<sub>crit</sub>, '
   'cu 10 % timp mort în cazul cel mai defavorabil;',
   'proiectarea pentru <b>minimul tensiunii pe C<sub>bulk</sub></b> (181,5 V), nu pentru vârful ei, confirmată '
   'prin simulare;',
   'transformatorul ER35/3C90 cu înfășurări întrețesute: inducția maximă rămâne cu 30 % sub saturație chiar '
   'la curentul de limitare. <b>Întrețeserea reduce pierderile în cupru aproape la jumătate</b> și inductanța '
   'de scăpări de 3,6 ori;',
   'calculul Dowell pe armonici arată că metoda simplificată <b>subestimează pierderile de aproximativ două '
   'ori</b> în flyback-ul DCM;',
   'bucla de reglaj este stabilă în tot domeniul de sarcină (marginea de fază ≥ 52°) datorită zeroului '
   'compensatorului coborât la 100 Hz și sarcinii de preîncărcare de 150 Ω;',
   'randamentul estimat este 84,8 %, iar cel simulat 86,9…88,0 %, ambele peste valoarea presupusă în calcul.')
P('Îmbunătățiri posibile: redresarea sincronă în secundar (pierderea principală, 5,9 W), optimizarea '
  'snubber-ului după măsurarea inductanței de scăpări pe prototip, limitarea precisă a curentului prin '
  'măsurare în secundar și un miez de profil redus, dacă ER35 depășește înălțimea de 34 mm.')

# =====================================================================================
#                                     BIBLIOGRAFIE + ANEXE
# =====================================================================================
cap('Bibliografie', numerotat=False)
A('<table width="100%" cellpadding="2" cellspacing="0" style="border:none">' + ''.join(
    f'<tr><td width="6%" style="border:none">[{i}]</td><td width="94%" style="border:none">{t}</td></tr>'
    for i, t in enumerate([
        'Specificația sursei PS100-rev1 (90 W, 12 V / 7,5 A).',
        'D. Petreuș, notițele de curs SCACE (circuite magnetice, funcția de transfer a flyback-ului în DCM, '
        'compensarea flyback-ului) și foaia de calcul Mathcad <i>flyback_18_3</i>.',
        'P. L. Dowell, „Effects of eddy currents in transformer windings”, <i>Proceedings of the IEE</i>, '
        'vol. 113, nr. 8, pp. 1387–1394, 1966.',
        'Texas Instruments, <i>UCx84x Current-Mode PWM Controllers</i>, foaie de catalog.',
        'Texas Instruments, <i>TL431 Precision Programmable Reference</i>, foaie de catalog.',
        'Ferroxcube, <i>3C90 Material Specification</i> și <i>ER35/21/11 Core Data</i>.',
        'Infineon Technologies, <i>IPA65R190C7, 650 V CoolMOS C7</i>, foaie de catalog.',
        'ON Semiconductor, <i>MBR20100CT Switch-mode Power Rectifier</i>, foaie de catalog.',
        'Panasonic, <i>Aluminum Electrolytic Capacitors, FM Series</i>, catalog.',
    ], 1)) + '</table>')

cap('Anexe: fișierele proiectului', numerotat=False)
tab([
    ['matlab/flyback_01_putere.m', 'puterea, etajul de intrare, V<sub>R</sub>, L<sub>p</sub>, miezul, spirele, '
     'întrefierul, curenții, hold-up'],
    ['matlab/flyback_02_transformator.m', 'conductoarele, metoda Dowell (simplificată și pe armonici), '
     'L<sub>lk</sub>, pierderile în miez, încălzirea'],
    ['matlab/flyback_03_componente.m', 'condensatoarele de ieșire, filtrul LC, dioda, snubber-ul, MOSFET-ul, '
     'R<sub>s</sub>, UC3845, reacția, bilanțul pierderilor'],
    ['matlab/flyback_04_bucla.m', 'funcția de transfer, compensatorul de tip 2, diagramele Bode, marginile'],
    ['matlab/flyback_05_simulari.m', 'prelucrarea simulărilor LTspice, tabelul de test'],
    ['matlab/citeste_ltspice_raw.m', 'citirea fișierelor .raw LTspice'],
    ['ltspice/genereaza_schema.py', 'generarea schemei LTspice și a variantelor de simulare'],
    ['ltspice/*.asc, tl431.sub, tl431.asy', 'schemele de simulare (se deschid direct în LTspice)'],
    ['documentatie/anexe/*.pdf', 'scripturile MATLAB publicate, cu toate rezultatele intermediare'],
    ['documentatie/*.py', 'generarea schemei electrice, a layout-ului, a desenului mecanic și a acestui document'],
], ['Fișier', 'Conținut'], 'Fișierele proiectului.', None, ['38%', '62%'])


# =====================================================================================
#                                     ASAMBLARE
# =====================================================================================
def rezolva_referinte(html):
    def rep(m):
        key = m.group(1)
        if key not in ref:
            raise KeyError(f'referinta necunoscuta: {key}')
        return ref[key]
    return re.sub(r'\[\[([a-z]+:[a-z0-9_]+)\]\]', rep, html)


def html_cuprins(pagini):
    rows = ''
    for niv, nr, titlu in cuprins:
        pg = pagini.get((nr, titlu), '')
        ind = '0' if niv == 1 else '0.8cm'
        w = 'bold' if niv == 1 else 'normal'
        rows += (f'<tr><td width="90%" style="border:none;padding:1pt 0 1pt {ind};font-weight:{w}">'
                 f'{nr} {titlu}</td><td width="10%" align="right" style="border:none;font-weight:{w}">{pg}</td></tr>')
    return f'<table width="100%" cellpadding="1" cellspacing="0" style="border:none">{rows}</table>'


def scrie_html(pagini):
    corp = '\n'.join(H).replace('@@CUPRINS@@', html_cuprins(pagini))
    corp = rezolva_referinte(corp)
    html = ('<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8"/>'
            '<title>Proiect SCACE - Sursa flyback 90 W</title>'
            f'<style>{CSS}</style></head><body>{corp}</body></html>')
    p = os.path.join(HERE, NUME + '.html')
    open(p, 'w', encoding='utf-8').write(html)
    return p


def numere_de_pagina(docx):
    """Adauga in subsol numarul paginii (fara numar pe coperta)."""
    tmp = docx + '.tmp'
    zin = zipfile.ZipFile(docx)
    zout = zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED)
    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    footer = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="{W}">'
              '<w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
              '<w:r><w:rPr><w:rFonts w:ascii="Liberation Serif" w:hAnsi="Liberation Serif"/><w:sz w:val="22"/></w:rPr>'
              '<w:fldChar w:fldCharType="begin"/></w:r>'
              '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
              '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r>'
              '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == 'word/document.xml':
            s = data.decode('utf-8')

            def sect(m):
                bloc = m.group(0)
                if 'footerReference' in bloc:
                    return bloc
                bloc = re.sub(r'(<w:sectPr[^>]*>)', r'\1<w:footerReference w:type="default" r:id="rIdPgNr"/>', bloc, count=1)
                if '<w:titlePg' not in bloc:
                    if '<w:docGrid' in bloc:
                        bloc = bloc.replace('<w:docGrid', '<w:titlePg/><w:docGrid', 1)
                    else:
                        bloc = bloc.replace('</w:sectPr>', '<w:titlePg/></w:sectPr>', 1)
                return bloc
            s = re.sub(r'<w:sectPr[^>]*>.*?</w:sectPr>', sect, s, flags=re.S)
            if 'xmlns:r=' not in s[:3000]:
                s = s.replace('<w:document ', '<w:document xmlns:r="http://schemas.openxmlformats.org/'
                              'officeDocument/2006/relationships" ', 1)
            data = s.encode('utf-8')
        elif item.filename == 'word/_rels/document.xml.rels':
            s = data.decode('utf-8').replace(
                '</Relationships>',
                '<Relationship Id="rIdPgNr" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                'relationships/footer" Target="footerPgNr.xml"/></Relationships>')
            data = s.encode('utf-8')
        elif item.filename == '[Content_Types].xml':
            s = data.decode('utf-8').replace(
                '</Types>',
                '<Override PartName="/word/footerPgNr.xml" ContentType="application/vnd.openxmlformats-'
                'officedocument.wordprocessingml.footer+xml"/></Types>')
            data = s.encode('utf-8')
        zout.writestr(item, data)
    zout.writestr('word/footerPgNr.xml', footer)
    zout.close()
    zin.close()
    shutil.move(tmp, docx)


def converteste():
    run = dict(cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    subprocess.run(['soffice', '--headless', '--convert-to', 'docx:MS Word 2007 XML', NUME + '.html'], **run)
    numere_de_pagina(os.path.join(HERE, NUME + '.docx'))
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', NUME + '.docx'], **run)


def pagini_din_pdf():
    txt = subprocess.run(['pdftotext', '-layout', os.path.join(HERE, NUME + '.pdf'), '-'],
                         capture_output=True, text=True).stdout
    pag = txt.split('\f')
    rez = {}
    start = 2                                 # dupa coperta si cuprins
    for niv, nr, titlu in cuprins:
        cuv = re.sub(r'<[^>]+>', '', titlu).split()[0]
        pat = re.compile(r'^\s*' + re.escape(nr) + r'\s+' + re.escape(cuv), re.M) if nr else \
            re.compile(r'^\s*' + re.escape(re.sub(r'<[^>]+>', '', titlu)) + r'\s*$', re.M)
        for i in range(start, len(pag)):
            if pat.search(pag[i]):
                rez[(nr, titlu)] = str(i + 1)
                start = i
                break
    return rez


if __name__ == '__main__':
    scrie_html({})
    converteste()
    pagini = pagini_din_pdf()
    scrie_html(pagini)
    converteste()
    print(f'scris {NUME}.html / .docx / .pdf; cuprins: {len(pagini)}/{len(cuprins)} intrari cu pagina')
