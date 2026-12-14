#!/usr/bin/env python3
"""
Genereaza documentatia proiectului (HTML) -> convertita in DOCX si PDF cu LibreOffice.
Structura urmeaza "Continutul proiectului.pdf":
 1 Specificatii, 2 Alegerea convertorului, 3 Proiectare, 4 Simulare, 5 Schema,
 6 Layout, 7 Desene mecanice, 8 Test report.
Figurile se iau din ../matlab/figuri si din acest director; tabelul de test din
../matlab/tabel_test.csv (generat de flyback_05_simulari.m).
Rulare: python3 genereaza_raport.py
"""
import base64, csv, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, '..', 'matlab', 'figuri')
nr_fig = [0]
nr_tab = [0]


def img(path, caption, width='100%'):
    p = path if os.path.isabs(path) else os.path.join(FIG, path)
    if not os.path.isfile(p):
        p2 = os.path.join(HERE, path)
        p = p2 if os.path.isfile(p2) else p
    if not os.path.isfile(p):
        return f'<p class="lipsa">[figura lipsa: {path}]</p>'
    b64 = base64.b64encode(open(p, 'rb').read()).decode()
    nr_fig[0] += 1
    from PIL import Image
    wpx, hpx = Image.open(p).size
    wcm = 16.5*float(width.strip('%'))/100      # latimea utila a paginii ~16.5 cm
    hcm = wcm*hpx/wpx
    if hcm > 21:                                 # nu depasim inaltimea paginii
        wcm, hcm = wcm*21/hcm, 21
    return (f'<div class="fig"><img src="data:image/png;base64,{b64}" '
            f'style="width:{wcm:.2f}cm;height:{hcm:.2f}cm"/>'
            f'<p class="cap">Figura {nr_fig[0]}. {caption}</p></div>')


def tab(rows, header, caption, widths=None):
    nr_tab[0] += 1
    if widths:
        h = ''.join(f'<th style="width:{w}">{c}</th>' for c, w in zip(header, widths))
    else:
        h = ''.join(f'<th>{c}</th>' for c in header)
    b = ''
    for r in rows:
        b += '<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>'
    return (f'<p class="tcap">Tabelul {nr_tab[0]}. {caption}</p>'
            f'<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>')


def eq(s):
    return f'<p class="eq">{s}</p>'


# ---------------------------------------------------------------- tabelul de test
test_rows = []
csvp = os.path.join(HERE, '..', 'matlab', 'tabel_test.csv')
if os.path.isfile(csvp):
    with open(csvp, encoding='utf-8') as f:
        rd = csv.reader(f, delimiter=';')
        next(rd)
        for r in rd:
            ok = r[4] == 'TRECUT'
            r[4] = f'<b style="color:{"#1b7f2a" if ok else "#b00020"}">{"TRECUT" if ok else "NU"}</b>'
            test_rows.append(r)

CSS = """
body{font-family:'DejaVu Sans',Arial,sans-serif;font-size:10.5pt;line-height:1.45;color:#111;max-width:900px;margin:auto}
h1{font-size:20pt;color:#123c69;border-bottom:2px solid #123c69;padding-bottom:4px;margin-top:28px}
h2{font-size:14pt;color:#123c69;margin-top:20px}
h3{font-size:11.5pt;color:#333;margin-top:14px}
table{border-collapse:collapse;width:100%;margin:6px 0 14px 0;font-size:9.5pt}
th{background:#123c69;color:white;padding:4px 6px;text-align:left}
td{border:1px solid #bbb;padding:3px 6px;vertical-align:top}
tr:nth-child(even) td{background:#f3f6fa}
.fig{text-align:center;margin:10px 0}
.cap,.tcap{font-size:9pt;color:#444;font-style:italic;text-align:center}
.tcap{text-align:left;font-weight:bold;font-style:normal}
.eq{font-family:'DejaVu Serif',serif;text-align:center;margin:6px 0;font-size:11pt}
.nota{background:#fff8e1;border-left:4px solid #f0b400;padding:6px 10px;margin:8px 0}
.idee{background:#e8f1fb;border-left:4px solid #123c69;padding:6px 10px;margin:8px 0}
.dece{color:#123c69;margin:6px 0}
.cover{text-align:center;margin-top:120px}
.cover h1{border:none;font-size:26pt}
code{font-family:'DejaVu Sans Mono',monospace;font-size:9pt;background:#f2f2f2;padding:0 3px}
"""

H = []
A = H.append

# ================================================================ COPERTA
A('<div class="cover">')
A('<p style="font-size:13pt">Sisteme de conversie a energiei electrice (SCACE) - proiect</p>')
A('<h1>Sursă în comutație flyback 90 W<br/>12 V / 7,5 A</h1>')
A('<p style="font-size:12pt">Intrare 150…264 VAC, 50/60 Hz · control în mod curent cu UC3845 · DCM · 70 kHz</p>')
A('<p style="margin-top:80px;font-size:12pt">Student: ______________________ &nbsp;&nbsp; Grupa: ________</p>')
A('<p style="font-size:12pt">Îndrumător: ______________________</p>')
A('<p style="font-size:12pt">Anul universitar 2026–2027</p>')
A('</div>')
A('<p style="page-break-before:always"></p>')

A('<h1>Cuprins</h1><ol>'
  '<li>Specificații</li><li>Alegerea tipului de convertor</li><li>Proiectarea sursei</li>'
  '<li>Simulare (LTspice)</li><li>Schema electrică și lista de componente</li><li>Layout</li>'
  '<li>Desene mecanice</li><li>Test report (pe baza simulărilor)</li><li>Concluzii</li>'
  '<li>Anexe: fișierele proiectului</li></ol>')

# ================================================================ 1. SPECIFICATII
A('<h1>1. Specificații</h1>')
A('<p>Specificațiile pornesc de la documentul <i>PS100-rev1</i> (sursă de 90 W cu ieșire de 12 V / 7,5 A). '
  'Conform discuției de la curs, domeniul tensiunii de intrare a fost redus la <b>150…264 VAC</b> '
  '(în PS100 apare 85…264 VAC). Celelalte cerințe se păstrează.</p>')
A(tab([
    ['Tensiune de ieșire', '12 V ± 5 % (setată la 10 % din Inom)', '12 V ± 5 %'],
    ['Curent de ieșire', '0…7,5 A', '0…7,5 A'],
    ['Limitare de curent', '7,5…8 A; hiccup la 6 V; revenire automată', 'idem (limitare în primar + hiccup prin UVLO)'],
    ['Tensiune de intrare', '85…264 VAC, 50/60 Hz', '<b>150…264 VAC</b>, 50/60 Hz'],
    ['Reglaj de rețea / sarcină', '&lt; 0,1 % / &lt; 1 % (20…100 %)', 'idem'],
    ['Reglaj dinamic', '10…100 %, ΔI = 50 %, 1 A/µs: ΔV &lt; 2 %, t<sub>rec</sub> &lt; 3 ms', 'idem'],
    ['Riplu și zgomot', '&lt; 120 mVpp (BW 20 MHz)', 'idem'],
    ['Protecție la supratensiune', '15 V ± 5 %, reset prin deconectarea rețelei', 'idem'],
    ['Randament', '&gt; 70 % la 110/230 VAC, 90 W', '&gt; 70 % (impus în proiectare 80 %)'],
    ['Curent de inrush', '&lt; 30 A la 230 VAC, pornire la rece', 'idem'],
    ['Siguranță', '2,5 AT internă', 'idem'],
    ['Timp de pornire', '&lt; 1 s la 230 VAC', 'idem'],
    ['Hold-up', '&gt; 20 ms la 230 VAC, 90 W (măsurat la Vo = 11 V)', 'idem'],
    ['Încărcare capacitivă max.', '4 mF', 'idem'],
    ['Dimensiuni maxime', '76 × 127 × 34 mm, open frame pe placă metalică', 'idem'],
    ['Răcire', 'ventilație forțată', 'idem'],
    ['Izolație intrare–ieșire', '4240 Vdc', 'idem (izolație întărită)'],
    ['Temperatură', '0…+50 °C', 'idem'],
    ['EMC', 'EN55011 clasa B (conducție)', 'fără filtru EMI extern (cf. indicațiilor de la curs)'],
], ['Parametru', 'PS100-rev1', 'Valoare folosită în proiect'], 'Specificațiile sursei.'))

# ================================================================ 2. ALEGEREA CONVERTORULUI
A('<h1>2. Alegerea tipului de convertor</h1>')
A('<h2>2.1 De ce flyback</h2>')
A('<ul>'
  '<li><b>Puterea</b> de 90 W este în domeniul tipic al convertorului flyback (de la câțiva wați până la ~100–150 W). '
  'Peste această putere, curenții de vârf și energia stocată în transformator cresc mult, iar topologiile forward / '
  'semipunte devin avantajoase.</li>'
  '<li><b>Izolația galvanică</b> cerută (4240 Vdc) se obține direct prin transformator, care la flyback este de fapt '
  'o bobină cuplată: stochează energia în timpul conducției tranzistorului și o cedează secundarului la blocare. '
  'Nu este necesară o bobină de filtrare de ieșire mare (forward) și nici o înfășurare de demagnetizare.</li>'
  '<li><b>Un singur tranzistor</b>, raportat la masă: comandă simplă, direct din UC3845, fără driver izolat.</li>'
  '<li><b>Ieșiri suplimentare ușor de obținut</b>: înfășurarea auxiliară alimentează controlerul (Vcc ≈ 15 V).</li>'
  '<li><b>Număr mic de componente și cost redus</b>, important pentru o sursă open-frame de 76 × 127 mm.</li>'
  '</ul>')
A('<p>Dezavantajele (curenți de vârf mari, riplu mare la ieșire, solicitare mare a condensatoarelor de ieșire, '
  'necesitatea unui snubber pentru energia inductanței de scăpări) sunt tratate explicit în proiectare.</p>')
A('<h2>2.2 De ce regim de conducție discontinuă (DCM)</h2>')
A('<ul>'
  '<li>Cu control în mod curent, etajul de putere în DCM este un <b>sistem de ordinul întâi</b> '
  '(un pol dat de condensatorul de ieșire și zeroul ESR) – nu apare zeroul din semiplanul drept (RHP) al CCM. '
  'Un compensator de tip 2 (TL431 + optocuplor) este suficient.</li>'
  '<li>Tranzistorul intră în conducție la curent zero (fără pierderi de suprapunere la intrarea în conducție), '
  'iar dioda de ieșire se blochează la curent zero (fără recuperare inversă).</li>'
  '<li>Energia transferată pe perioadă, ½·L<sub>p</sub>·I<sub>pk</sub><sup>2</sup>, nu depinde de tensiunea de intrare: '
  'riplul de 100 Hz de pe condensatorul de intrare este rejectat în mod natural.</li>'
  '<li>Prețul plătit: curenți de vârf și efectivi mai mari decât în CCM (secundar: 32 A vârf, 14 A efectiv).</li>'
  '</ul>')
A('<h2>2.3 Frecvența de comutație și controlerul</h2>')
A('<p><b>f<sub>sw</sub> = 70 kHz</b> (propusă la curs) este un compromis între dimensiunea transformatorului '
  '(crește la frecvență mică) și pierderile de comutație, în miez și prin efect pelicular/de proximitate '
  '(cresc cu frecvența). În plus, fundamentala și armonica a 2-a (140 kHz) se află sub 150 kHz, limita inferioară a '
  'benzii de emisii conduse din EN55011.</p>'
  '<p><b>UC3845</b>: control în mod curent de vârf (limitare de curent ciclu cu ciclu inclusă), bistabil de divizare '
  'care limitează factorul de umplere sub 50 % (deci și saturația transformatorului la pornire), praguri UVLO '
  '8,4 V / 7,6 V potrivite alimentării din înfășurarea auxiliară. Restricția D<sub>max</sub> &lt; 0,45 a fost '
  'respectată în proiectare.</p>')

# ================================================================ 3. PROIECTARE
def caseta(s, fond, bord):
    return (f'<table style="width:100%;margin:8px 0"><tr><td style="background:{fond};'
            f'border:1px solid {bord};border-left:5px solid {bord};padding:6px 10px">{s}</td></tr></table>')


def idee(s):
    return caseta(f'<b>Ideea cheie:</b> {s}', '#e8f1fb', '#123c69')


def nota(s):
    return caseta(s, '#fff8e1', '#f0b400')


def dece(s):
    return f'<p class="dece"><b>De ce acest pas acum?</b> {s}</p>'


A('<h1>3. Proiectarea sursei</h1>')

# ---------------------------------------------------------------- 3.0 firul logic
A('<h2>3.0 Firul logic al proiectării</h2>')
A('<p>Calculele sunt realizate în MATLAB, în patru scripturi comentate (echivalentul Mathcad-ului de referință '
  '<i>flyback_18_3</i>): <code>flyback_01_putere.m</code>, <code>flyback_02_transformator.m</code>, '
  '<code>flyback_03_componente.m</code>, <code>flyback_04_bucla.m</code>. Fiecare script salvează rezultatele '
  'într-un fișier <code>.mat</code>, pe care îl încarcă scriptul următor.</p>')
A('<p><b>Ordinea pașilor nu este întâmplătoare: fiecare pas folosește rezultatul pasului anterior.</b> '
  'Lanțul complet este:</p>')
A(tab([
    ['<b>Pasul 1.</b> Puterea de intrare P<sub>in</sub> = 120 W', 'specificațiile (V<sub>o</sub>, I<sub>o</sub>, η impus)', 'flyback_01_putere.m'],
    ['<b>Pasul 2.</b> Tensiunea minimă pe C<sub>bulk</sub>: V<sub>dc,min</sub> = 181,5 V', 'P<sub>in</sub> (cât de repede se descarcă C<sub>bulk</sub>)', 'flyback_01_putere.m'],
    ['<b>Pasul 3.</b> Tensiunea reflectată V<sub>R</sub> și D maxim admis în DCM', 'V<sub>dc,min</sub>', 'flyback_01_putere.m'],
    ['<b>Pasul 4.</b> Inductanța primară L<sub>p</sub> = 200 µH ⇒ D = 0,319', 'V<sub>dc,min</sub>, D, P<sub>in</sub>', 'flyback_01_putere.m'],
    ['<b>Pasul 5.</b> Curenții (vârf, efectivi) și tensiunile maxime', 'L<sub>p</sub>, D', 'flyback_01_putere.m'],
    ['<b>Pasul 6.</b> Miezul, numărul de spire, întrefierul', 'L<sub>p</sub>, I<sub>pk</sub>', 'flyback_01_putere.m'],
    ['<b>Pasul 7.</b> Înfășurările, pierderile (Dowell), L<sub>lk</sub>', 'curenții, numărul de spire', 'flyback_02_transformator.m'],
    ['<b>Pasul 8.</b> Componentele (C ieșire, diodă, snubber, MOSFET, R<sub>s</sub>, UC3845, reacție)', 'curenți, tensiuni, L<sub>lk</sub>', 'flyback_03_componente.m'],
    ['<b>Pasul 9.</b> Bilanțul pierderilor ⇒ verificarea randamentului impus la pasul 1', 'pierderile din pașii 7–8', 'flyback_03_componente.m'],
    ['<b>Pasul 10.</b> Bucla de reglaj (compensatorul)', 'L<sub>p</sub>, R<sub>s</sub>, C<sub>o</sub>, ESR', 'flyback_04_bucla.m'],
], ['Ce aflăm', 'Are nevoie de', 'Script'], 'Ordinea proiectării.'))
A(idee('<b>proiectăm pentru cazul cel mai defavorabil: tensiunea de intrare minimă</b> (150 VAC, în valea riplului '
       'de pe C<sub>bulk</sub>) <b>și sarcina maximă</b> (90 W). Acolo factorul de umplere și curenții sunt maximi și '
       'acolo convertorul este cel mai aproape de a ieși din DCM. Tensiunea maximă (264 VAC ⇒ 373 V) se folosește '
       'doar pentru <b>solicitările în tensiune</b> (MOSFET, diodă, condensatoare).'))
A(nota('<b>Atenție – două scări de timp diferite:</b><ul style="margin:2px 0">'
  '<li><b>rețeaua</b>: f = 50 Hz; după punte, riplul de pe C<sub>bulk</sub> are 100 Hz, deci semiperioada este '
  '<b>1/(2f) = 10 ms</b>. Pe această scară se calculează <b>C<sub>bulk</sub></b> (pasul 2);</li>'
  '<li><b>comutația</b>: f<sub>sw</sub> = 70 kHz, deci <b>T<sub>sw</sub> = 1/f<sub>sw</sub> = 14,3 µs</b>. Pe această '
  'scară se calculează <b>D, L<sub>p</sub>, curenții</b> (pașii 3–5). Față de 14,3 µs, tensiunea de pe C<sub>bulk</sub> '
  'este practic constantă.</li></ul>'))
A('<p>Notațiile folosite pe o perioadă de comutație T<sub>sw</sub>:</p><ul>'
  '<li><b>D</b> = fracțiunea din T<sub>sw</sub> în care <b>conduce MOSFET-ul</b>: curentul din primar crește liniar, '
  'energia se stochează în L<sub>p</sub> (în întrefier);</li>'
  '<li><b>D\'</b> = fracțiunea în care <b>conduce dioda de ieșire</b>: energia trece în secundar, curentul scade la zero;</li>'
  '<li><b>1 − D − D\'</b> = <b>timpul mort</b> (ambele blocate). Existența lui înseamnă <b>DCM</b>: D + D\' &lt; 1;</li>'
  '<li><b>V<sub>R</sub> = n·(V<sub>o</sub> + V<sub>F</sub>)</b>, n = N<sub>p</sub>/N<sub>s</sub>: tensiunea '
  'secundarului „reflectată” în primar cât timp conduce dioda.</li></ul>')

# ---------------------------------------------------------------- pas 1
A('<h2>3.1 Pasul 1 – Puterea de intrare</h2>')
A(eq('P<sub>o</sub> = (V<sub>o</sub> + V<sub>F</sub>)·I<sub>o</sub> = 12,8 V · 7,5 A = 96 W ; '
     'P<sub>in</sub> = P<sub>o</sub>/η = 96/0,8 = 120 W'))
A('<p>Transformatorul trebuie să furnizeze și puterea pierdută pe dioda de ieșire (V<sub>F</sub> ≈ 0,8 V), de aceea '
  'se lucrează cu 12,8 V, nu cu 12 V. Randamentul se <b>presupune η = 80 %</b> (specificația cere &gt; 70 %); '
  'ipoteza se <b>verifică la final, la pasul 9</b> (rezultă 84,9 %).</p>')
A(dece('<b>toate componentele etajului de putere se dimensionează după puterea absorbită din rețea</b>: '
       'P<sub>in</sub> apare în calculul lui C<sub>bulk</sub>, al lui L<sub>p</sub> și al curenților.'))

# ---------------------------------------------------------------- pas 2
A('<h2>3.2 Pasul 2 – Tensiunea minimă de intrare și condensatorul C<sub>bulk</sub></h2>')
A('<p>Convertorul este alimentat din rețea prin punte redresoare și condensatorul C<sub>bulk</sub>, <b>fără PFC</b>. '
  'Puntea conduce doar un timp scurt <b>t<sub>c</sub></b>, aproape de vârful sinusoidei, cât încarcă C<sub>bulk</sub>. '
  'În restul semiperioadei <b>condensatorul singur alimentează convertorul</b> și tensiunea lui scade. Rezultă un '
  '<b>riplu de 100 Hz</b>: tensiunea oscilează între vârf (V<sub>pk</sub> = 210 V la 150 VAC) și o <b>vale</b> '
  'V<sub>dc,min</sub> (Figura următoare).</p>')
A(idee('<b>proiectarea se face pentru valea tensiunii, nu pentru vârf</b> (150·√2 = 212 V), pentru că în vale '
       'tensiunea de intrare este minimă, deci <b>factorul de umplere și curenții sunt maximi</b>. '
       'Dacă sursa funcționează corect în vale, funcționează la orice altă tensiune.'))
A(img('sim_iesire_150VAC.png', 'Tensiunea pe C<sub>bulk</sub> la 150 VAC, 90 W (simularea din cap. 4): încărcare '
      'scurtă la vârf, apoi descărcare până la valea de ≈ 181 V.', '80%'))
A('<p>Valea se calculează din <b>bilanțul de energie</b>: energia cedată de condensator între vârf și vale este '
  'energia consumată de convertor în timpul descărcării.</p>')
A(eq('½·C<sub>bulk</sub>·(V<sub>pk</sub><sup>2</sup> − V<sub>dc,min</sub><sup>2</sup>) = P<sub>in</sub>·(1/(2f) − t<sub>c</sub>)'))
A('<ul><li><b>1/(2f) = 10 ms</b> este semiperioada rețelei redresate (f = 50 Hz) – <b>nu are legătură cu f<sub>sw</sub></b>;</li>'
  '<li><b>t<sub>c</sub> ≈ 3 ms</b> este timpul de conducție al punții (cât se încarcă C<sub>bulk</sub>), o '
  '<b>valoare estimată</b> uzuală în proiectare (2…3 ms); rămân ≈ 7 ms în care C<sub>bulk</sub> se descarcă.</li></ul>')
A('<p>Procedura în trei mișcări:</p><ol>'
  '<li>se alege o vale țintă <b>V<sub>dc,min</sub> = 180 V</b> (compromis: o vale mai înaltă cere un condensator '
  'mai mare; o vale mai joasă mărește D și curenții) ⇒ din ecuație <b>C = 143 µF</b>;</li>'
  '<li>se alege valoarea standard <b>150 µF / 400 V</b> (400 V pentru că la 264 VAC tensiunea ajunge la 373 V);</li>'
  '<li>se <b>recalculează valea cu condensatorul real</b> ⇒ <b>V<sub>dc,min</sub> = 181,5 V</b>.</li></ol>')
A('<p><b>De aici înainte, V<sub>dc,min</sub> = 181,5 V este tensiunea de intrare folosită în toți pașii următori.</b></p>')
A(nota('<b>Verificare prin simulare:</b> în LTspice puntea conduce ≈ 1,8 ms (mai puțin decât '
  'cei 3 ms estimați), dar puterea absorbită reală este mai mică (randament 87 % față de 80 % presupus). '
  'Valea simulată este <b>≈ 181 V</b>, practic egală cu valoarea calculată.'))
A(tab([
    ['V<sub>pk</sub> la 150 VAC (minus 2 diode)', '210,1 V'],
    ['V<sub>dc,min</sub> (valea, 150 VAC, 90 W)', '181,5 V'],
    ['V<sub>dc,max</sub> (264 VAC, gol)', '373 V'],
    ['C<sub>bulk</sub>', '150 µF / 400 V, 105 °C, curent de riplu ≈ 1,7 A'],
    ['NTC (inrush): 323 V / 15 Ω', '21,6 A &lt; 30 A'],
    ['Curent de intrare efectiv (FP ≈ 0,6)', '1,33 A → siguranță 2,5 AT, punte GBU4J'],
    ['Hold-up la 230 VAC (verificat după pasul 4: UC3845 oprește la D = 0,45 ⇒ V = 129 V)', '54,9 ms &gt; 20 ms'],
], ['Mărime', 'Valoare'], 'Etajul de intrare.'))

# ---------------------------------------------------------------- pas 3
A('<h2>3.3 Pasul 3 – Tensiunea reflectată și factorul de umplere maxim</h2>')
A('<p>Cât timp conduce dioda de ieșire, pe primar apare tensiunea reflectată V<sub>R</sub>, iar MOSFET-ul blocat '
  'suportă <b>V<sub>DS</sub> = V<sub>dc</sub> + V<sub>R</sub></b> (plus vârful de la inductanța de scăpări). '
  'Se impune <b>V<sub>R</sub> = 100 V</b>, ca un compromis:</p><ul>'
  '<li><b>V<sub>R</sub> mare</b> ⇒ D mai mare și curent de vârf mai mic în primar, <b>dar V<sub>DS</sub> mai mare</b>;</li>'
  '<li><b>V<sub>R</sub> mic</b> ⇒ V<sub>DS</sub> mic, dar curenți mai mari în primar și tensiune inversă mai mare pe dioda de ieșire.</li></ul>'
  '<p>Cu 100 V: V<sub>DS,max</sub> ≈ 373 + 1,5·100 ≈ 523 V, deci un <b>MOSFET de 650 V</b> are rezervă.</p>')
A('<p>Din <b>echilibrul volt-secundă</b> pe L<sub>p</sub> (fluxul crește cu V<sub>dc</sub> cât conduce MOSFET-ul și '
  'scade cu V<sub>R</sub> cât conduce dioda): V<sub>dc</sub>·D = V<sub>R</sub>·D\'. La limita CCM/DCM '
  '(D + D\' = 1, fără timp mort):</p>')
A(eq('D<sub>BCM</sub> = V<sub>R</sub>/(V<sub>dc,min</sub> + V<sub>R</sub>) = 100/(181,5 + 100) = 0,355'))
A(idee('0,355 este <b>factorul de umplere maxim la care convertorul mai este (la limită) în DCM</b>. '
       'Nu este valoarea de funcționare: D real (0,319) rezultă abia la pasul 4, după alegerea lui L<sub>p</sub>.'))
A(dece('D<sub>BCM</sub> se calculează în cazul cel mai defavorabil, deci <b>are nevoie de V<sub>dc,min</sub> de la pasul 2</b>.'))

# ---------------------------------------------------------------- pas 4
A('<h2>3.4 Pasul 4 – Inductanța primară (garantarea DCM)</h2>')
A('<p>În DCM, la fiecare perioadă energia ½·L<sub>p</sub>·I<sub>pk</sub><sup>2</sup> stocată în miez este transferată '
  'integral la ieșire, deci P<sub>in</sub> = ½·L<sub>p</sub>·I<sub>pk</sub><sup>2</sup>·f<sub>sw</sub>. Cu '
  'I<sub>pk</sub> = V<sub>dc</sub>·D/(L<sub>p</sub>·f<sub>sw</sub>) rezultă:</p>')
A(eq('D = √(2·L<sub>p</sub>·P<sub>in</sub>·f<sub>sw</sub>)/V<sub>dc</sub> ; &nbsp; D\' = D·V<sub>dc</sub>/V<sub>R</sub>'
     ' &nbsp;⇒&nbsp; D + D\' = √(L<sub>p</sub>/L<sub>crit</sub>) ; &nbsp; '
     'L<sub>crit</sub> = (V<sub>dc,min</sub>·D<sub>BCM</sub>)<sup>2</sup>/(2·P<sub>in</sub>·f<sub>sw</sub>) = 247,5 µH'))
A('<p>Dacă L<sub>p</sub> s-ar lua egal cu L<sub>crit</sub>, convertorul ar lucra <b>exact la limită</b>, iar orice '
  'toleranță (L<sub>p</sub> +10 %, rețea mai mică, randament mai slab) l-ar duce în CCM. De aceea:</p>')
A(eq('L<sub>p</sub> = 0,81·L<sub>crit</sub> ⇒ D + D\' = √0,81 = 0,9 ⇒ <b>L<sub>p</sub> = 200 µH</b>'))
A(idee('<b>L<sub>p</sub> = 0,81·L<sub>crit</sub> garantează 10 % timp mort</b> în cazul cel mai defavorabil, '
       'deci <b>DCM garantat</b>. Cu L<sub>p</sub> = 200 µH rezultă factorul de umplere real '
       '<b>D = 0,319 &lt; 0,45</b> (limita impusă pentru UC3845).'))
A(dece('L<sub>crit</sub> depinde de V<sub>dc,min</sub> (pasul 2), P<sub>in</sub> (pasul 1) și D<sub>BCM</sub> (pasul 3).'))

# ---------------------------------------------------------------- pas 5
A('<h2>3.5 Pasul 5 – Curenții și tensiunile maxime</h2>')
A('<p>Cu L<sub>p</sub> și D cunoscute, formele de undă sunt complet determinate: <b>triunghiuri</b> (Figura '
  'următoare). Curentul de vârf: I<sub>pk</sub> = V<sub>dc,min</sub>·D/(L<sub>p</sub>·f<sub>sw</sub>) = 4,14 A; '
  'curentul efectiv al unui triunghi: I<sub>rms</sub> = I<sub>pk</sub>·√(D/3). În secundar vârful este de n ori '
  'mai mare. Spirele (pasul 6) dau raportul n = 31/4, deci și V<sub>R</sub> real = 99,2 V.</p>')
A(img('forme_unda_ideale.png', 'Formele de undă ideale ale curenților în DCM (V<sub>dc</sub> = 181,5 V, 120 W).', '85%'))
A(tab([
    ['L<sub>p</sub>', '200 µH', 'D<sub>max</sub>', '0,319 (&lt; 0,45)'],
    ['I<sub>pk</sub> primar', '4,14 A', 'I<sub>rms</sub> primar', '1,35 A'],
    ['n = N<sub>p</sub>/N<sub>s</sub>', '31/4 = 7,75', 'V<sub>R</sub> real', '99,2 V'],
    ['D\'', '0,584', 'D + D\'', '0,904 (DCM)'],
    ['I<sub>pk</sub> secundar', '32,1 A', 'I<sub>rms</sub> secundar', '14,2 A'],
    ['I<sub>ac</sub> condensatoare ieșire', '12,0 A', 'V<sub>DS,max</sub> (373 V + 1,5·V<sub>R</sub>)', '≈ 522…530 V'],
    ['V<sub>invers</sub> diodă ieșire', '60 V', 'V<sub>aux</sub> (N<sub>aux</sub> = 5)', '15,3 V'],
], ['Mărime', 'Valoare', 'Mărime', 'Valoare'], 'Rezultatele etajului de putere (150 VAC, 90 W).'))
A(dece('<b>curentul de vârf dimensionează miezul</b> (pasul 6), iar <b>curenții efectivi dimensionează conductoarele</b> '
       '(pasul 7), MOSFET-ul, dioda și condensatoarele (pasul 8). Fără ei nu se poate alege nicio componentă.'))

# ---------------------------------------------------------------- pas 6
A('<h2>3.6 Pasul 6 – Miezul, spirele și întrefierul</h2>')
A('<p>La flyback, transformatorul este de fapt o bobină cuplată: <b>energia se stochează în întrefier</b>. '
  'Se parcurg trei verificări, în ordine:</p><ol>'
  '<li><b>Miezul</b> – produsul de arii necesar (relația din Mathcad, ΔT = 30 °C) este 0,39 cm<sup>4</sup>; miezul '
  'ales <b>ER35 / 3C90</b> (A<sub>e</sub> = 1,11 cm<sup>2</sup>, A<sub>P</sub> = 2,32 cm<sup>4</sup>) are rezervă mare.</li>'
  '<li><b>Spirele</b> – N<sub>p</sub> minim din condiția de <b>nesaturare</b> la curentul de limitare '
  '(1,1·I<sub>pk</sub>) cu B<sub>max</sub> = 0,3 T; N<sub>s</sub> întreg astfel încât raportul să dea V<sub>R</sub> ≈ 100 V; '
  'apoi se recalculează V<sub>R</sub> cu raportul real.</li>'
  '<li><b>Întrefierul</b> – lungimea care face ca inductanța să fie exact L<sub>p</sub> = 200 µH.</li></ol>')
A(eq('N<sub>p,min</sub> = L<sub>p</sub>·1,1·I<sub>pk</sub>/(B<sub>max</sub>·A<sub>e</sub>) = 27,4 ⇒ '
     'N<sub>s</sub> = 4, N<sub>p</sub> = 31, N<sub>aux</sub> = 5'))
A(eq('l<sub>g</sub> = μ<sub>0</sub>·N<sub>p</sub><sup>2</sup>·A<sub>e</sub>/L<sub>p</sub> − l<sub>e</sub>/μ<sub>r</sub> = 0,63 mm ; '
     'B<sub>pk</sub> = L<sub>p</sub>·I<sub>pk</sub>/(N<sub>p</sub>·A<sub>e</sub>) = 0,24 T (0,265 T la limitare, B<sub>sat</sub> = 0,38 T)'))
A(idee('<b>B la limitarea de curent (0,265 T) &lt; B<sub>sat</sub> (0,38 T) ⇒ miezul nu se saturează</b> nici în '
       'cazul cel mai rău. Înfășurarea auxiliară (5 spire) dă ≈ 15 V pentru alimentarea UC3845.'))
A(dece('numărul de spire și întrefierul depind direct de <b>L<sub>p</sub> (pasul 4) și I<sub>pk</sub> (pasul 5)</b>.'))

# ---------------------------------------------------------------- pas 7
A('<h2>3.7 Pasul 7 – Înfășurările și pierderile în transformator</h2>')
A(dece('acum se cunosc <b>numărul de spire</b> (pasul 6) și <b>curenții</b> (pasul 5), deci se pot alege conductoarele '
       'și calcula pierderile. Tot aici rezultă <b>inductanța de scăpări L<sub>lk</sub>, necesară pentru snubber</b> (pasul 8).'))
A('<h3>Conductoarele</h3>')
A('<p>Adâncimea de pătrundere la 70 kHz și 100 °C este δ = 0,286 mm (cursul: 7,5/√f cm = 0,283 mm), deci '
  'conductoarele rotunde trebuie să aibă d ≤ 2δ. '
  'Primarul: 2 conductoare de 0,5 mm în paralel (J = 3,4 A/mm<sup>2</sup>), 17 spire/strat. '
  'Secundarul (14,2 A efectiv): <b>folie de cupru 0,2 × 19 mm</b> (J = 3,7 A/mm<sup>2</sup>), 4 spire = 4 straturi. '
  'Auxiliar: 5 spire de 0,3 mm. Înălțimea ocupată este 2,74 mm din 6,1 mm disponibili.</p>')
A('<h3>Pierderile în cupru – metoda Dowell</h3>')
A('<p>La frecvență înaltă curentul nu se distribuie uniform în conductor (efect pelicular și de proximitate), '
  'deci rezistența crește. Conform cursului, pierderile într-un strat cu tensiunile magnetice U<sub>a</sub>, '
  'U<sub>b</sub> pe cele două fețe sunt:</p>')
A(eq('P = (R<sub>dc</sub>/n<sub>l</sub><sup>2</sup>)·φ·[(|U<sub>a</sub>|<sup>2</sup> + |U<sub>b</sub>|<sup>2</sup>)·G<sub>1</sub>(φ) − '
     '4·Re(U<sub>a</sub>U<sub>b</sub>*)·G<sub>2</sub>(φ)]'))
A(eq('G<sub>1</sub> = (sh2φ + sin2φ)/(ch2φ − cos2φ) ; &nbsp; G<sub>2</sub> = (shφ·cosφ + chφ·sinφ)/(ch2φ − cos2φ) ; &nbsp; '
     'φ = √η·(√π/2)·d/δ'))
A(nota('<b>Observație:</b> în textul cursului G<sub>2</sub> apare cu semnul „−” în numărător. '
  'Forma corectă este cu „+”: numai așa se obține forma clasică Dowell '
  'F<sub>R</sub> = φ[G<sub>1</sub> + ⅔(M<sup>2</sup>−1)(shφ − sinφ)/(chφ + cosφ)] și, pentru φ → 0, pierderile '
  'tind la R<sub>dc</sub>·I<sup>2</sup> (verificat numeric).'))
A('<p><b>Curenții nu sunt sinusoidali</b>, deci F<sub>R</sub> depinde de frecvență: curenții au fost descompuși în '
  '100 de armonici (FFT), iar pentru fiecare armonică s-a calculat profilul tensiunii magnetice pe straturi. '
  'Specific flyback-ului, <b>primarul și secundarul nu conduc simultan</b>, deci câmpul nu se anulează între '
  'înfășurări ca la un transformator obișnuit (Figura următoare).</p>')
A(img('profil_mmf.png', 'Distribuția tensiunii magnetice pe straturi, la sfârșitul conducției (doar primarul) și '
      'la începutul demagnetizării (doar secundarul): A – neîntrețesut, B – întrețesut P/2-S-P/2.', '92%'))
A(tab([
    ['Doar R<sub>dc</sub> (fără efecte de înaltă frecvență)', '–', '–', '0,47 W'],
    ['Simplificat (F<sub>R</sub> la f<sub>sw</sub>, cf. curs, eroare estimată ~20 %)', '0,41 / 0,24 W', '0,34 / 0,29 W', '0,75 / 0,53 W'],
    ['<b>Dowell pe armonici, pe straturi</b>', '1,27 / <b>0,65 W</b>', '0,74 / <b>0,44 W</b>', '2,01 / <b>1,08 W</b>'],
    ['Inductanța de scăpări (energia câmpului din fereastră)', '', '', '3,10 / <b>0,86 µH</b>'],
], ['Metodă (neîntrețesut / întrețesut)', 'Primar', 'Secundar', 'Total'], 'Pierderile în cupru.'))
A(idee('(1) <b>întrețeserea P/2–S–P/2 reduce pierderile aproape la jumătate</b> și inductanța de scăpări de '
       '3,6 ori; (2) în flyback-ul DCM metoda simplificată <b>subestimează pierderile de ~2 ori</b> (nu cu 20 %), din '
       'cauza armonicilor puternice și a câmpului necompensat; (3) grosimea optimă a foliei este 0,2 mm (Figura următoare).'))
A(img('folie_optim.png', 'Pierderile în secundar în funcție de grosimea foliei (configurația întrețesută).', '75%'))
A('<h3>Pierderile în miez și încălzirea</h3>')
A(eq('P<sub>Fe</sub> = V<sub>e</sub>·0,055 W/cm<sup>3</sup>·(B<sub>ac</sub>/0,1 T)<sup>2,665</sup>·(f/100 kHz)<sup>1,89</sup> = 0,46 W, '
     'B<sub>ac</sub> = B<sub>pk</sub>/2 = 0,12 T'))
A(eq('R<sub>T</sub> = 23·A<sub>P</sub><sup>−0,37</sup> = 16,9 K/W ; ΔT = (1,08 + 0,46)·16,9 = 26 K ⇒ T ≈ 76 °C la 50 °C ambiant'))
A(tab([
    ['Miez', 'ER35/3C90, întrefier 0,63 mm pe coloana centrală, A<sub>L</sub> = 208 nH'],
    ['Ordinea înfășurărilor', 'P1 (16 sp.) | S (4 sp. folie) | P2 (15 sp.) | Aux (5 sp.)'],
    ['Izolație', '3 straturi bandă poliester P–S, margini 3 mm (izolație întărită)'],
    ['Pierderi', 'P<sub>Cu</sub> = 1,08 W, P<sub>Fe</sub> = 0,46 W, total 1,54 W, ΔT = 26 K'],
    ['L<sub>lk</sub> estimat', '0,86 µH (0,4 % din L<sub>p</sub>)'],
], ['', 'Transformator T1'], 'Fișa transformatorului.'))

# ---------------------------------------------------------------- pas 8
A('<h2>3.8 Pasul 8 – Alegerea componentelor</h2>')
A(dece('fiecare componentă se alege după <b>curentul și tensiunea</b> calculate la pașii 5–7. Ordinea din script:'))
A('<ol>'
  '<li><b>Condensatoarele de ieșire</b> – după curentul alternativ I<sub>ac</sub> = 12 A (pasul 5). ESR-ul lor dă un '
  'riplu de 136 mV &gt; 120 mV, de aceea se adaugă un <b>filtru LC</b> (riplu final ≈ 6 mV);</li>'
  '<li><b>Dioda de ieșire</b> – după tensiunea inversă (60 V) și I<sub>rms</sub> din secundar;</li>'
  '<li><b>Snubber-ul RCD</b> – după <b>L<sub>lk</sub> (pasul 7)</b>, luată de 2 ori mai mare (indicația de la curs); '
  'el fixează tensiunea de clamp 1,5·V<sub>R</sub> = 149 V;</li>'
  '<li><b>MOSFET-ul</b> – după V<sub>DS,max</sub> = 373 + 149 ≈ 530 V (deci după snubber) și I<sub>rms</sub> primar;</li>'
  '<li><b>R<sub>s</sub></b> – după curentul de vârf la care trebuie să intervină limitarea (pragul UC3845 de 1 V);</li>'
  '<li><b>UC3845</b> – oscilatorul după f<sub>sw</sub>, pornirea după V<sub>dc</sub> și V<sub>aux</sub> (pasul 6);</li>'
  '<li><b>Reacția</b> (TL431 + optocuplor) – divizorul după V<sub>o</sub> = 12 V.</li></ol>')
A(tab([
    ['Condensatoare ieșire C5–C8', '4 × 2700 µF/16 V Panasonic FM (EEUFM1C272S)', 'I<sub>ac</sub> = 12 A ≤ 4 × 3,3 A; ESR echiv. 4,25 mΩ'],
    ['Filtru LC', 'L2 = 1 µH/10 A, C9 = 1000 µF/16 V', 'riplu ESR pe C5–C8 = 136 mV &gt; 120 mV ⇒ atenuare 0,044 ⇒ ~6 mV'],
    ['Diodă ieșire D2', 'MBR20100CT (2 × 10 A, 100 V), diode în paralel', 'V<sub>inv</sub> = 60 V; P = 5,9 W ⇒ radiator ≤ 10 K/W'],
    ['Snubber RCD', 'R<sub>sn</sub> = 6,8 kΩ/5 W, C<sub>sn</sub> = 22 nF/630 V, UF4007',
     'proiectat pentru 2·L<sub>lk</sub> = 1,72 µH (indicația de la curs); V<sub>sn</sub> = 1,5·V<sub>R</sub> = 149 V'],
    ['MOSFET Q1', 'IPA65R190C7 (650 V, 0,19 Ω, TO-220 FullPAK)', 'P = 1,75 W (cond. 0,62 + blocare 0,84 + C<sub>oss</sub> 0,29); radiator ≤ 30 K/W'],
    ['R<sub>s</sub>', '0,22 Ω (2 × 0,47 Ω/1 W)', 'I<sub>pk,max</sub> = 1 V/R<sub>s</sub> = 4,55 A ⇒ P<sub>lim</sub> ≈ 145 W'],
    ['Filtru I<sub>sense</sub>', '1 kΩ + 470 pF', 'τ = 0,47 µs (vârful de la intrarea în conducție)'],
    ['Oscilator UC3845', 'R<sub>T</sub> = 12,4 kΩ, C<sub>T</sub> = 1 nF', 'f<sub>osc</sub> = 1,72/(R<sub>T</sub>C<sub>T</sub>) = 139 kHz ⇒ f<sub>sw</sub> = 69,4 kHz'],
    ['Pornire', 'R<sub>start</sub> = 2 × 100 kΩ, C<sub>vcc</sub> = 100 µF', 't<sub>start</sub>(230 VAC) = 0,78 s &lt; 1 s; C<sub>vcc</sub> menține UC3845 7,2 ms după pornire (histerezis UVLO 0,8 V, I<sub>cc</sub> = 11 mA)'],
    ['Hiccup', 'prin UVLO (V<sub>aux</sub> ≈ 0 la scurtcircuit)', 't<sub>on</sub> = 7,2 ms, t<sub>off</sub> = 74,5 ms ⇒ factor de umplere 8,9 %'],
    ['Reacție (secundar)', 'TL431, R1 = 2,49 kΩ, R2 = 9,53 kΩ', 'V<sub>o</sub> = 2,495·(1 + R2/R1) = 12,04 V'],
    ['Optocuplor', 'PC817 (CTR 1…3), R<sub>F</sub> = 3,9 kΩ din Zener 10 V, R<sub>b</sub> = 1 kΩ', 'alimentarea din Zener elimină „calea rapidă”'],
    ['Primar EA', 'R4 = 8,2 kΩ, R5 = 10 kΩ, C2 = 4,7 nF', 'curentul sursă al EA &lt; 0,5 mA'],
    ['OVP', 'Zener 18 V pe V<sub>cc</sub> + tiristor pe COMP', 'V<sub>o</sub> = 15 V ⇒ V<sub>aux</sub> = 19 V; zăvorâre până la deconectarea rețelei'],
    ['Sarcină dummy', '150 Ω / 2 W', '80 mA, necesară pentru stabilitatea buclei la gol (pasul 10)'],
], ['Componentă', 'Alegere', 'Justificare'], 'Componentele principale.'))

# ---------------------------------------------------------------- pas 9
A('<h2>3.9 Pasul 9 – Bilanțul pierderilor (verificarea randamentului)</h2>')
A('<p>Adunând pierderile tuturor componentelor (pașii 7–8) la 150 VAC și 90 W rezultă un randament estimat de '
  '<b>84,9 %</b> (Figura următoare). Cea mai mare pierdere este dioda Schottky de ieșire (5,9 W), consecință a '
  'curentului efectiv mare din secundar; o îmbunătățire posibilă ar fi redresarea sincronă.</p>')
A(idee('<b>84,9 % &gt; 80 % presupus la pasul 1</b> ⇒ ipoteza a fost <b>acoperitoare</b>: puterea reală absorbită '
       'este mai mică decât cea de calcul, deci nu este nevoie să se reia proiectarea.'))
A(img('bilant_pierderi.png', 'Bilanțul estimat al pierderilor (150 VAC, 90 W).', '80%'))

# ---------------------------------------------------------------- pas 10
A('<h2>3.10 Pasul 10 – Bucla de reglaj</h2>')
A(dece('funcția de transfer a etajului de putere depinde de <b>L<sub>p</sub>, R<sub>s</sub>, C<sub>o</sub> și ESR</b>, '
       'cunoscute abia după pasul 8. De aceea compensatorul se proiectează la final.'))
A('<p>Funcția de transfer control–ieșire în DCM cu control în curent (cursul <i>Funcția de transfer flyback DCM</i>) '
  'are <b>un singur pol</b> (condensatorul de ieșire cu sarcina) și zeroul ESR – un <b>sistem de ordinul întâi</b>, '
  'deci un <b>compensator de tip 2</b> este suficient:</p>')
A(eq('G<sub>vc</sub>(s) = (1/(3R<sub>s</sub>))·√(η·R·L<sub>p</sub>·f<sub>sw</sub>/2)·(1 + s/ω<sub>z</sub>)/(1 + s/ω<sub>p</sub>) ; '
     'ω<sub>z</sub> = 1/(R<sub>c</sub>C<sub>o</sub>), ω<sub>p</sub> ≈ 2/(R·C<sub>o</sub>)'))
A(eq('H<sub>R</sub>(s) = G<sub>c</sub>·(R5/R<sub>F</sub>)·(1 + sC1R3)/(sC1R2)·1/(1 + sC2R5)'))
A('<p>La sarcină maximă (R = 1,6 Ω): G<sub>0</sub> = 13,1 dB, f<sub>p</sub> = 18 Hz, f<sub>z</sub> = 3,47 kHz. '
  '<b>Problema DCM: polul coboară proporțional cu sarcina</b> (la 150 Ω: 0,2 Hz). Așa cum s-a observat la curs, '
  'plasarea simetrică (metoda k) dă margini de fază sub 45° la sarcină mică.</p>')
A(idee('soluția (ca în notițele de curs): <b>zeroul compensatorului coborât la f<sub>zR</sub> = 100 Hz</b>, polul '
       'compensatorului peste zeroul ESR (f<sub>pR</sub> = 3,47 kHz) și <b>sarcină dummy de 150 Ω</b>, care împiedică '
       'polul să coboare oricât. Rezultat: <b>marginea de fază ≥ 52° la orice sarcină și CTR 1…3</b>.'))
A('<p>f<sub>C</sub> = 2 kHz (&lt; f<sub>sw</sub>/10) la sarcină maximă și CTR = 2.</p>')
A(tab([
    ['f<sub>C</sub> / f<sub>zR</sub> / f<sub>pR</sub>', '2 kHz / 100 Hz / 3,47 kHz'],
    ['R3, C1, C2 (calculat → standard)', '45,1 kΩ → 47 kΩ; 35,3 nF → 33 nF; 4,59 nF → 4,7 nF'],
    ['Marginea de fază minimă (orice sarcină, CTR 1…3)', '52,4° (&gt; 45°)'],
    ['Marginea de amplitudine minimă', '22,6 dB (&gt; 10 dB)'],
    ['Treaptă 3,75 A: ΔV<sub>ESR</sub> / ΔV<sub>max</sub> estimat', '16 mV / 52 mV (&lt; 240 mV)'],
], ['Mărime', 'Valoare'], 'Compensatorul de tip 2.'))
A(img('bode_bucla.png', 'Câștigul buclei T(s) pentru diferite sarcini și CTR.', '88%'))
A(img('margine_faza.png', 'Marginea de fază în tot domeniul de sarcină (cu sarcina dummy).', '78%'))

# ================================================================ 4. SIMULARE
A('<h1>4. Simulare (LTspice)</h1>')
A('<p>Schema completă a fost simulată în LTspice 26 (fișierele <code>ltspice/*.asc</code>, generate din '
  '<code>genereaza_schema.py</code>, deci identice ca structură). Modele folosite:</p><ul>'
  '<li><b>LT1245</b> (biblioteca LTspice) – echivalent pin cu pin al UC3845 (UVLO 8,4/7,6 V, D<sub>max</sub> &lt; 50 %, '
  'f<sub>out</sub> = f<sub>osc</sub>/2). Modelul consumă mult mai puțin decât UC3845 real (I<sub>cc</sub> = 11 mA tipic), '
  'de aceea consumul a fost completat cu o sursă de curent de 10 mA activă cât timp controlerul funcționează – '
  'esențial pentru verificarea pornirii și a modului hiccup;</li>'
  '<li><b>PC817</b> (biblioteca LTspice), cu parametrul Igain ales pentru CTR ≈ 2;</li>'
  '<li><b>TL431</b> – model comportamental propriu (<code>tl431.sub</code>): 2,495 V, câștig 60 dB, GBW ≈ 1 MHz;</li>'
  '<li><b>MOSFET</b> – model VDMOS 650 V / 0,19 Ω; <b>MBR20100CT</b>, 1N4148, BZX84C10L din biblioteca LTspice;</li>'
  '<li>transformator: trei bobine cuplate (K = 1) + inductanță de scăpări separată de 1,72 µH (2 × valoarea '
  'calculată, cazul defavorabil), rezistențele înfășurărilor egale cu cele efective rezultate din calculul Dowell;</li>'
  '<li>condensatoare cu ESR, NTC cald 0,7 Ω (15 Ω la pornire), rețea sinusoidală cu punte redresoare.</li></ul>'
  '<p>În simulare, masa secundarului este legată de masa primarului printr-o rezistență de 1 mΩ (pentru condiții '
  'inițiale corecte); în realitate cele două sunt izolate, cuplate doar prin condensatorul Y de 2,2 nF.</p>')
A(tab([
    ['ss_150VAC / ss_230VAC / ss_264VAC', 'regim staționar, 7,5 A', 'tensiune, riplu, randament, solicitări'],
    ['treapta_230VAC', '3,75 → 7,5 → 3,75 A, 1 A/µs', 'reglaj dinamic'],
    ['gol_230VAC', '7,5 A → 0 A (rămâne doar sarcina dummy)', 'reglaj de sarcină, stabilitate la gol'],
    ['pornire_230VAC', 'NTC rece 15 Ω, 1,6 Ω', 'curent de inrush, creșterea tensiunii'],
    ['scurtcircuit_230VAC', 'scurtcircuit la 5 ms', 'mod hiccup'],
], ['Fișier', 'Condiții', 'Ce se verifică'], 'Simulările efectuate.'))
for f, c in [('sim_comutatie_150VAC.png', 'Forme de undă de comutație la 150 VAC, 90 W, în valea tensiunii de pe C<sub>bulk</sub>: '
              'tensiunea drenă–sursă, curentul primar și secundar (DCM).'),
             ('sim_iesire_150VAC.png', 'Tensiunea pe C<sub>bulk</sub> și tensiunea de ieșire la 150 VAC, 90 W.'),
             ('sim_vds_264VAC.png', 'Tensiunea maximă pe MOSFET la 264 VAC (limitată de snubber-ul RCD).'),
             ('sim_treapta.png', 'Răspunsul la treaptă de sarcină 50 % ↔ 100 % (1 A/µs), 230 VAC.'),
             ('sim_gol.png', 'Funcționarea la gol (doar sarcina dummy), după descărcarea sarcinii la 10 ms.'),
             ('sim_pornire.png', 'Pornirea la 230 VAC: curentul de inrush, V<sub>bulk</sub>, V<sub>cc</sub> și tensiunea de ieșire.'),
             ('sim_scurtcircuit.png', 'Scurtcircuit la ieșire: V<sub>cc</sub> scade sub pragul UVLO, controlerul repornește periodic (hiccup).')]:
    A(img(f, c, '88%'))

# ================================================================ 5. SCHEMA
A('<h1>5. Schema electrică și lista de componente</h1>')
A(img(os.path.join(HERE, 'schema_electrica.png'), 'Schema electrică a sursei.', '100%'))
A(tab([
    ['J1', 'Conector JST B3P-VH', '1'], ['F1', 'Siguranță 2,5 AT, 5×20 mm', '1'],
    ['NTC1', 'Termistor NTC 15 Ω, I ≥ 2 A, C<sub>max</sub>(230 VAC) ≥ 150 µF', '1'],
    ['BR1', 'Punte GBU4J 4 A / 600 V', '1'], ['Cbulk', '150 µF / 400 V, 105 °C, snap-in 25×30', '1'],
    ['T1', 'ER35/3C90, lg 0,63 mm, 31:4:5 (vezi §3.6–3.7)', '1'],
    ['Q1', 'IPA65R190C7, 650 V (TO-220 FullPAK) + radiator HS1', '1'],
    ['Rsn, Csn, Dsn', '6,8 kΩ/5 W; 22 nF/630 V film; UF4007', '1+1+1'],
    ['Rs', '0,47 Ω / 1 W (2 în paralel = 0,22 Ω)', '2'], ['Rg', '10 Ω', '1'],
    ['U1', 'UC3845 (SO-8/DIP-8)', '1'], ['RT, CT', '12,4 kΩ 1 %; 1 nF C0G', '1+1'],
    ['Rf, Cf', '1 kΩ; 470 pF', '1+1'], ['R4, R5, C2', '8,2 kΩ; 10 kΩ; 4,7 nF', '1+1+1'],
    ['Rstart', '100 kΩ / 0,5 W (2 în serie)', '2'], ['Cvcc', '100 µF / 35 V + 100 nF', '1+1'],
    ['Daux', '1N4148', '1'], ['OVP', 'Zener 18 V + tiristor 2N5060 + R', '1 set'],
    ['CY1', '2,2 nF clasa Y1', '1'],
    ['D2', 'MBR20100CT + radiator HS2', '1'], ['C5–C8', '2700 µF / 16 V Panasonic FM EEUFM1C272S', '4'],
    ['L2', '1 µH / 10 A (bobină pe bară)', '1'], ['C9', '1000 µF / 16 V Panasonic FM', '1'],
    ['Rd', '150 Ω / 2 W (sarcină dummy)', '1'], ['U2', 'PC817 (CTR 130…260 %)', '1'],
    ['U3', 'TL431 (2,495 V)', '1'], ['R1, R2, R3, C1', '2,49 kΩ 1 %; 9,53 kΩ 1 %; 47 kΩ; 33 nF', '1+1+1+1'],
    ['RF, Rb, Rz, Dz, Cz', '3,9 kΩ; 1 kΩ; 680 Ω; Zener 10 V; 10 µF', '1+1+1+1+1'],
], ['Referință', 'Componentă', 'Buc.'], 'Lista de componente (BOM).'))

# ================================================================ 6. LAYOUT
A('<h1>6. Layout</h1>')
A('<p>Plasarea componentelor pe placa de 127 × 76 mm (dimensiunile maxime din PS100), cu zonele primar / secundar '
  'separate de o distanță de izolație de 8 mm și o fantă sub optocuplor. Sunt marcate cele două bucle de curent '
  'critice: bucla primară (C<sub>bulk</sub> – T1 – Q1 – R<sub>s</sub>) și bucla secundară (N<sub>s</sub> – D2 – C5…C8), '
  'care trebuie să aibă aria cât mai mică.</p>')
A(img(os.path.join(HERE, 'layout_plasare.png'), 'Plasarea componentelor (vedere de sus, la scară) și regulile de layout.', '100%'))

# ================================================================ 7. MECANIC
A('<h1>7. Desene mecanice</h1>')
A(img(os.path.join(HERE, 'desen_mecanic.png'), 'Vedere laterală (înălțimi), radiatoarele și montajul.', '100%'))

# ================================================================ 8. TEST REPORT
A('<h1>8. Test report (pe baza simulărilor)</h1>')
A('<p>Condiții: LTspice 26.1.1, modelele din §4, temperatură 27 °C. Mărimile staționare sunt mediate pe o perioadă '
  'întreagă a rețelei (20 ms), după stabilizare. Riplul este măsurat vârf–vârf pe ieșire (după filtrul LC), '
  'inclusiv componenta de 100 Hz.</p>')
if test_rows:
    A(tab(test_rows, ['Parametru', 'Condiții', 'Specificație', 'Simulare', 'Rezultat'], 'Rezultatele testelor prin simulare.'))
else:
    A('<p class="lipsa">[tabelul de test lipsește – rulați flyback_05_simulari.m]</p>')
A('<p><b>Ce nu poate fi verificat prin simulare</b> și rămâne pentru prototip: emisiile EMC, temperaturile reale ale '
  'componentelor, comportarea OVP cu zăvorâre (simulată doar ca principiu), precizia limitării de curent 7,5…8 A '
  '(depinde de toleranța pragului de 1 V și a lui L<sub>p</sub>; pentru precizie este necesară măsurarea curentului '
  'în secundar), îmbătrânirea optocuplorului (CTR) – acoperită în calcul prin verificarea la CTR = 1…3.</p>')

# ================================================================ 9. CONCLUZII
A('<h1>9. Concluzii</h1><ul>'
  '<li>Sursa flyback DCM de 90 W cu UC3845 îndeplinește prin calcul și simulare cerințele din PS100 (cu intrarea '
  'redusă la 150…264 VAC).</li>'
  '<li>Garantarea DCM s-a făcut explicit prin L<sub>p</sub> = 0,81·L<sub>crit</sub> (10 % timp mort în cazul cel mai '
  'defavorabil).</li>'
  '<li>Pierderile în înfășurări au fost calculate cu metoda Dowell pe armonici; întrețeserea reduce pierderile la '
  'jumătate și inductanța de scăpări de 3,6 ori. Metoda simplificată subestimează pierderile de ~2 ori în DCM.</li>'
  '<li>Bucla de reglaj este stabilă în tot domeniul de sarcină (MF ≥ 52°) datorită zeroului coborât la 100 Hz și '
  'sarcinii dummy de 150 Ω, conform observației de la curs.</li>'
  '<li>Posibile îmbunătățiri: redresare sincronă în secundar (pierderea principală, 5,9 W), optimizarea snubber-ului '
  'după măsurarea L<sub>lk</sub> pe prototip, limitarea precisă a curentului în secundar, miez low-profile dacă '
  'ER35 depășește înălțimea de 34 mm.</li></ul>')

# ================================================================ ANEXE
A('<h1>10. Anexe: fișierele proiectului</h1>')
A(tab([
    ['matlab/flyback_01_putere.m', 'specificații, etaj de intrare, L<sub>p</sub>, miez, spire, întrefier, curenți, hold-up'],
    ['matlab/flyback_02_transformator.m', 'conductoare, Dowell (simplificat și pe armonici), L<sub>lk</sub>, miez, încălzire'],
    ['matlab/flyback_03_componente.m', 'C ieșire, LC, diodă, snubber, MOSFET, R<sub>s</sub>, UC3845, reacție, bilanț'],
    ['matlab/flyback_04_bucla.m', 'funcția de transfer, compensatorul de tip 2, Bode, margini'],
    ['matlab/flyback_05_simulari.m', 'prelucrarea simulărilor LTspice, tabelul de test'],
    ['matlab/citeste_ltspice_raw.m', 'cititor de fișiere .raw LTspice'],
    ['ltspice/genereaza_schema.py', 'generează schema LTspice și variantele de simulare'],
    ['ltspice/*.asc, tl431.sub, tl431.asy', 'schemele de simulare (se deschid direct în LTspice)'],
    ['documentatie/*.py', 'generează schema electrică, layout-ul, desenul mecanic și acest document'],
], ['Fișier', 'Conținut'], 'Fișierele proiectului.'))

html = ('<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8"/>'
        '<title>Proiect SCACE - Sursa flyback 90 W</title>'
        f'<style>{CSS}</style></head><body>' + '\n'.join(H) + '</body></html>')
out = os.path.join(HERE, 'Proiect_SCACE_Flyback_90W.html')
open(out, 'w', encoding='utf-8').write(html)
print('scris', out)
