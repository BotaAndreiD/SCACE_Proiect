# Proiect SCACE – Sursă flyback 90 W (12 V / 7,5 A)

Specificații: PS100-rev1, dar cu intrarea **150…264 VAC**. Restul specificațiilor (DCM, UC3845, 70 kHz, Dowell, snubber, sarcină dummy) vin din notițele de curs.

## Livrabile (cf. `Continutul proiectului.pdf`)

| # | Cerință | Unde e |
|---|---|---|
| 1 | Specificații | `documentatie/Proiect_SCACE_Flyback_90W.docx`, cap. 1 |
| 2 | Alegerea convertorului | același document, cap. 2 |
| 3 | Proiectarea (în loc de Mathcad) | `matlab/flyback_01…04_*.m` + `documentatie/anexe/*.pdf` (scripturile publicate cu rezultate) |
| 4 | Simulare LTspice | `ltspice/*.asc` (se deschid direct în LTspice) + cap. 4 |
| 5 | Schema electrică | `documentatie/schema_electrica.png/.svg` + BOM în cap. 5 |
| 6 | Layout | `documentatie/layout_plasare.png` + reguli, cap. 6 |
| 7 | Desene mecanice | `documentatie/desen_mecanic.png`, cap. 7 |
| 8 | Test report (din simulări) | cap. 8 + `matlab/tabel_test.csv` |

Documentul final există în format **.docx** (editabil, aici completezi numele și grupa pe copertă) și **.pdf**.

## Ordinea recomandată pentru studiu

1. **`matlab/flyback_01_putere.m`**: etajul de intrare, VR, D, Lp (de ce 0,81·Lcrit), miez, spire, întrefier, curenți, hold-up.
2. **`matlab/flyback_02_transformator.m`**: adâncimea de pătrundere, conductoarele, **Dowell** (metoda simplă și cea pe armonici), întrețeserea, inductanța de scăpări, pierderile în miez.
   Figura `figuri/profil_mmf.png` e echivalentul desenelor tale de la curs.
3. **`matlab/flyback_03_componente.m`**: condensatoarele de ieșire și filtrul LC, dioda, snubber-ul, MOSFET-ul, Rsense, UC3845 (oscilator, pornire, hiccup), TL431 + optocuplor, bilanțul pierderilor.
4. **`matlab/flyback_04_bucla.m`**: funcția de transfer în DCM, compensatorul de tip 2, de ce zeroul e la 100 Hz și de ce e nevoie de sarcina dummy (exact problema notată la curs).
5. **`ltspice/flyback_schema.asc`**: deschide-l în LTspice și rulează-l (Run). Cazurile `ss_*`, `treapta_*`, `gol_*`, `pornire_*`, `scurtcircuit_*` sunt aceeași schemă cu alți parametri.
6. **`matlab/flyback_05_simulari.m`**: citește rezultatele LTspice și face figurile și tabelul de test.

## Cum se refac toate rezultatele

```bash
# 1) calculele (MATLAB), în ordine – fiecare script salvează un .mat pentru următorul
cd matlab
matlab -batch "flyback_01_putere; flyback_02_transformator; flyback_03_componente; flyback_04_bucla"

# 2) schemele LTspice (dacă schimbi valori în genereaza_schema.py)
cd ../ltspice && python3 genereaza_schema.py
#    apoi rulează fiecare .asc în LTspice (sau: wine LTspice.exe -b ss_230VAC.asc)

# 3) figurile și tabelul de test din simulări
cd ../matlab && matlab -batch "flyback_05_simulari"

# 4) documentul
cd ../documentatie && python3 deseneaza_schema.py && python3 deseneaza_layout.py && python3 genereaza_raport.py
#    (genereaza_raport.py face singur HTML -> DOCX -> PDF, cu numere de pagina si cuprins)
```

## Valorile finale (de reținut)

- Cbulk 150 µF/400 V → Vdc_min = 181,5 V; Lp = 200 µH; D_max = 0,32; Ipk = 4,14 A
- T1: ER35/3C90, Np:Ns:Naux = 31:4:5, întrefier 0,63 mm, B = 0,24 T, întrețesut P/2–S–P/2, secundar din folie 0,2 mm
- Q1 650 V; D2 MBR20100CT; C5–C8 4×2700 µF + L2 1 µH + C9 1000 µF; snubber 6,8 kΩ / 22 nF
- Rs = 0,22 Ω; RT = 12,4 kΩ, CT = 1 nF (69 kHz); Rstart = 2×100 kΩ, Cvcc = 100 µF
- Reacție: R1 = 2,49 k, R2 = 9,53 k, R3 = 47 k, C1 = 33 n, C2 = 4,7 n, RF = 3,9 k, sarcină dummy 150 Ω

## Lucruri găsite pe parcurs (bune de spus la susținere)

1. **Vdc_min nu e 150·√2 = 212 V**, ci valea riplului de pe Cbulk (181,5 V).
2. **Formulele din curs pun convertorul exact la limita CCM/DCM.** Cu Lp = 0,81·Lcrit rămâne garantat 10 % timp mort.
3. **În cursul PDF, G2 (Dowell) are semnul „−” în loc de „+”.** Am verificat numeric care e forma corectă.
4. **În flyback-ul DCM, metoda Dowell simplificată subestimează pierderile de ~2 ori, nu cu 20 %.**
5. **La UC3845 histerezisul UVLO e mic (0,8 V)**, deci Cvcc trebuie dimensionat ca să țină controlerul până preia înfășurarea auxiliară. Cu Cvcc prea mic, sursa nu pornește sau nu face hiccup corect. În simulare se vede doar dacă modelezi consumul real de 11 mA.
