%% =====================================================================
%  PROIECT SCACE - Sursa flyback 90 W, 12 V / 7.5 A
%  Partea 3: Alegerea componentelor si bilantul pierderilor
%     1. Condensatoarele de iesire si filtrul LC suplimentar
%     2. Dioda de iesire (pierderi, radiator)
%     3. Snubber-ul RCD (cu Llk de 2 ori mai mare - indicatia TA)
%     4. MOSFET-ul (pierderi, radiator)
%     5. Rsense, limitarea de curent, filtrul RC
%     6. UC3845: oscilator, pornire, alimentare Vcc, OVP
%     7. Reactia: TL431 + optocuplor (punctul static)
%     8. Etajul de intrare: punte, NTC, Cbulk (curent de riplu)
%     9. Bilantul pierderilor si randamentul
%
%  Necesita rezultate_partea1.mat si rezultate_partea2.mat
%  Parametrii componentelor sunt valori de catalog TIPICE (orientative);
%  se verifica in foile de catalog inainte de comanda.
%  =====================================================================
clear; clc; close all;
here = fileparts(mfilename('fullpath'));
load(fullfile(here, 'rezultate_partea1.mat'));
P2 = load(fullfile(here, 'rezultate_partea2.mat'));
Ta = 50;                                   % temperatura ambianta maxima [C]

%% 1. CONDENSATOARELE DE IESIRE
% Doua criterii (ca in Mathcad): curentul de riplu si ESR-ul.
% Riplul datorat ESR: dV = Ispk*ESR. Pentru 120 mVpp ar trebui ESR < 3.7 mOhm,
% greu de obtinut doar cu electrolitice -> folosim un filtru LC suplimentar
% (varianta 7-b din Mathcad), iar bancul C1 il dimensionam pe curentul de riplu.
% Panasonic FM (catalogul din OneDrive): EEUFM1C272S 2700 uF/16 V, 16x20 mm,
%   ESR = 17 mOhm (20 C, 100 kHz), Iripple = 3.3 A (105 C, 100 kHz)
Cu1 = 2700e-6;  ESRu1 = 0.017;  Iru1 = 3.3;
nC1 = ceil(Isac/Iru1);                     % numar de condensatoare pt. riplu
C1o = nC1*Cu1;  ESR1 = ESRu1/nC1;
dV_esr = Ispk*ESR1;
dV_cap = Io*(1 - D2)*Tsw/C1o;              % descarcarea cand dioda nu conduce
fprintf('--- 1. Condensatoare de iesire ---\n');
fprintf('Iac = %.2f A -> %d x 2700 uF/16 V (FM) = %.1f mF, ESR echiv. = %.2f mOhm\n', ...
        Isac, nC1, C1o*1e3, ESR1*1e3);
fprintf('Riplu pe C1: ESR %.0f mV + capacitiv %.1f mV -> > 120 mV, necesita filtru LC\n', ...
        dV_esr*1e3, dV_cap*1e3);

% Filtrul LC: L2 + C3 (EEUFM1C102: 1000 uF/16 V, ESR 19 mOhm, 2.18 A)
L2 = 1e-6;  C3 = 1000e-6;  ESR3 = 0.019;
f0_LC = 1/(2*pi*sqrt(L2*C3));
att   = abs(ESR3 + 1/(1j*2*pi*fsw*C3))/abs(1j*2*pi*fsw*L2);   % la fsw
Vrip_out = (dV_esr + dV_cap)*att;
fprintf('Filtru LC: L2 = %.1f uH (>= 10 A), C3 = %.0f uF -> f0 = %.1f kHz\n', L2*1e6, C3*1e6, f0_LC/1e3);
fprintf('Atenuare la fsw: %.3f -> riplu la iesire ~ %.1f mV (< 120 mV: %s)\n', ...
        att, Vrip_out*1e3, tf(Vrip_out < Vrpp_max));
fprintf('Reactia se ia de pe C1 (inaintea lui L2): L2 este in afara buclei.\n');

%% 2. DIODA DE IESIRE
% Solicitare: Vo + Vdc_max/n = 60 V -> Schottky 100 V.  MBR20100CT (2 x 10 A),
% cele doua diode in paralel. Model liniar: VF = VF0 + rd*i (per dioda).
VF0 = 0.45;  rd_1 = 0.025;  rd = rd_1/2;   % doua diode in paralel
Pd = VF0*Io + rd*Isrms^2;
Rth_jc_d = 2.0;  Rth_cs = 0.5;  Tj_max_d = 125;   % proiectam cu rezerva
Rth_sa_d = (Tj_max_d - Ta)/Pd - Rth_jc_d - Rth_cs;
fprintf('\n--- 2. Dioda de iesire ---\n');
fprintf('Vinv = %.1f V -> MBR20100CT (100 V, 2x10 A), diode in paralel\n', Vrr_out);
fprintf('Pd = VF0*Io + rd*Is_rms^2 = %.2f W -> radiator Rth_sa <= %.1f K/W\n', Pd, Rth_sa_d);

%% 3. SNUBBER RCD
% La blocarea MOSFET-ului, energia din Llk nu trece in secundar: se descarca
% in Csn si se disipa in Rsn. Indicatia TA: dimensionam pentru o inductanta
% de scapari de 2 ori mai mare decat cea calculata (terminale, trasee, toleranta),
% apoi optimizam pe baza simularii.
Llk_calc = P2.Llk;
Llk_sn   = 2*Llk_calc;
Vsn      = 1.5*VR;                               % tensiunea de clamp (ca in Mathcad)
Psn      = 0.5*Llk_sn*Ipk_lim^2*fsw*Vsn/(Vsn - VR);
Rsn      = Vsn^2/Psn;
dVsn     = 0.1*Vsn;
Csn      = Vsn/(dVsn*Rsn*fsw);
% valori standard
Rsn_std = 6.8e3;  Csn_std = 22e-9;
Psn_std = Vsn^2/Rsn_std;
Vds_pk  = Vdc_max + Vsn + dVsn/2;
fprintf('\n--- 3. Snubber RCD ---\n');
fprintf('Llk calculat = %.2f uH -> proiectam pentru %.2f uH\n', Llk_calc*1e6, Llk_sn*1e6);
fprintf('Vsn = %.0f V, Psn = %.2f W, Rsn = %.2f kOhm, Csn = %.1f nF\n', Vsn, Psn, Rsn/1e3, Csn*1e9);
fprintf('Ales: Rsn = 6.8 kOhm / 5 W (2 x rezerva), Csn = 22 nF / 630 V, dioda UF4007 (1 A, 1000 V)\n');
fprintf('Vds de varf ~ %.0f V (MOSFET 650 V: rezerva %.0f%%)\n', Vds_pk, (650/Vds_pk - 1)*100);

%% 4. MOSFET
% Infineon IPA65R190C7 (650 V, TO-220 FullPAK) - valori tipice de catalog:
M.Rds25 = 0.19;  M.kT = 1.8;           % Rds(on) la 25 C si factorul la ~110 C
M.Qg = 23e-9;  M.Qgd = 8e-9;  M.Vpl = 5.5;  M.Coss = 60e-12;   % Coss + capacitati parazite
M.Rth_jc = 3.5;
Vdrv = 13;  Rg = 10;  Rdrv = 2;          % iesirea UC3845 ~13 V, rezistor de poarta 10 ohm
Pcond = M.kT*M.Rds25*Iprms^2;
t_off = M.Qgd*(Rg + Rdrv)/M.Vpl;         % timpul de comutare (Miller) la blocare
Poff  = 0.5*(Vdc_min + Vsn)*Ipk*t_off*fsw;
% In DCM intrarea in conductie are loc la curent zero (fara pierderi de suprapunere),
% dar se descarca Coss, de la tensiunea de oscilatie (aprox. Vdc) - cazul cel mai rau Vdc_max:
Pcoss = 0.5*M.Coss*Vdc_max^2*fsw;
Pgate = M.Qg*Vdrv*fsw;                   % disipata in driver/Rg
Pmos  = Pcond + Poff + Pcoss;
Rth_sa_m = (110 - Ta)/Pmos - M.Rth_jc - 0.5;
fprintf('\n--- 4. MOSFET ---\n');
fprintf('Cerinte: Vds > %.0f V, Id > %.1f A -> IPA65R190C7 (650 V, 0.19 ohm)\n', Vds_pk, Ipk_lim);
fprintf('Pcond = %.2f W, Poff = %.2f W (t_off = %.1f ns), Pcoss = %.2f W, Pgate = %.3f W\n', ...
        Pcond, Poff, t_off*1e9, Pcoss, Pgate);
fprintf('Pmos = %.2f W -> radiator Rth_sa <= %.0f K/W (Tj <= 110 C)\n', Pmos, Rth_sa_m);
fprintf('Radiator comun cu dioda?  NU - primarul si secundarul sunt izolate (separat).\n');

%% 5. Rsense SI LIMITAREA DE CURENT
% UC3845: pragul comparatorului de curent este 1 V (0.9...1.1 V).
% In DCM puterea depinde doar de Ipk: P = Lp*Ipk^2*fsw/2, deci limitarea
% curentului de varf limiteaza puterea. Specificatia cere 7.5...8 A.
VTh = 1.0;
I_lim_target = 8;
Pin_lim  = (Vo + Vf_out)*I_lim_target/eta;
Ipk_need = sqrt(2*Pin_lim/(Lp*fsw));
Rs_calc  = VTh/Ipk_need;
Rs = 0.22;                                 % valoare standard (2 x 0.47 ohm in paralel)
Ipk_max = VTh/Rs;
Io_lim  = eta*0.5*Lp*Ipk_max^2*fsw/(Vo + Vf_out);
PRs = Rs*Iprms^2;
t_dly = 150e-9;                            % intarzierea comparator + driver + MOSFET
dIpk  = Vdc_max*t_dly/Lp;                  % depasirea la tensiune mare
R_f = 1e3;  C_f = 470e-12;                 % filtru RC pe pinul Isense (spike la intrare)
fprintf('\n--- 5. Rsense ---\n');
fprintf('Pentru Io_lim = %.0f A: Ipk = %.2f A -> Rs = %.3f ohm; ales Rs = %.2f ohm\n', ...
        I_lim_target, Ipk_need, Rs_calc, Rs);
fprintf('Ipk_max = %.2f A -> Io_lim ~ %.1f A; PRs = %.2f W (2 x 0.47 ohm / 1 W)\n', Ipk_max, Io_lim, PRs);
fprintf('La %.0f V intarzierea de %.0f ns adauga %.2f A la Ipk (de compensat cu feed-forward daca e nevoie)\n', ...
        Vdc_max, t_dly*1e9, dIpk);
fprintf('Filtru RC pe Isense: %.0f ohm + %.0f pF (tau = %.2f us)\n', R_f, C_f*1e12, R_f*C_f*1e6);
fprintf('Obs.: limitarea precisa 7.5...8 A cere masurarea curentului in secundar;\n');
fprintf('      limitarea din primar este protectia de rezerva. La scurtcircuit Vaux\n');
fprintf('      scade, UC3845 intra in UVLO si reporneste -> mod hiccup (cerut in PS100).\n');

%% 6. UC3845 - OSCILATOR, PORNIRE, Vcc, OVP
% UC3845 are bistabil de divizare: f_iesire = f_osc/2 (de aici Dmax < 50%).
f_osc = 2*fsw;
CT = 1e-9;
RT = 1.72/(f_osc*CT);                      % formula din datasheet (RT > 5 kOhm)
RT_std = 12.4e3;  fsw_real = 1.72/(RT_std*CT)/2;
% Pornire: rezistor din Cbulk spre Vcc. I_start(UC3845) <= 1 mA (tipic 0.5 mA).
% UC3845 are histerezis UVLO mic (8.4 V pornire / 7.6 V oprire): dupa pornire,
% Cvcc trebuie sa alimenteze controlerul (Icc = 11 mA tipic + poarta) pana cand
% tensiunea de iesire creste si infasurarea auxiliara preia alimentarea.
Vcc_on = 8.4;  Vcc_off = 7.6;  Ist = 0.5e-3;  Icc = 11e-3 + Pgate/Vdrv;
Cvcc = 100e-6;
Rstart = 2*100e3;                          % doua rezistoare in serie (tensiune)
I_230  = (Vpk_nom - Vcc_on)/Rstart;
t_start = Cvcc*Vcc_on/(I_230 - Ist);
t_hold_vcc = Cvcc*(Vcc_on - Vcc_off)/(Icc - I_230);   % cat tine Cvcc dupa pornire
P_Rstart = Vdc_max^2/Rstart;
I_150 = (Vdc_min - Vcc_on)/Rstart;
% Scurtcircuit: Vaux ~ 0 -> Vcc scade pana la UVLO, controlerul se opreste,
% Rstart reincarca Cvcc de la 7.6 la 8.4 V, apoi reporneste (hiccup).
t_on_h  = t_hold_vcc;
t_off_h = Cvcc*(Vcc_on - Vcc_off)/(I_230 - Ist);
D_hic   = t_on_h/(t_on_h + t_off_h);
% OVP: Vo = 15 V -> Vaux creste proportional
Vaux_ovp = (15 + Vf_out)*Naux/Ns - Vf_aux;
fprintf('\n--- 6. UC3845 ---\n');
fprintf('f_osc = 2*fsw = %.0f kHz, CT = 1 nF -> RT = %.2f kOhm, ales 12.4 kOhm -> fsw = %.1f kHz\n', ...
        f_osc/1e3, RT/1e3, fsw_real/1e3);
fprintf('Pornire: Rstart = 2 x 100 kOhm, Cvcc = 100 uF -> t_start(230 VAC) = %.2f s (< 1 s: %s)\n', ...
        t_start, tf(t_start < 1));
fprintf('  dupa pornire Cvcc tine controlerul %.1f ms (Icc = %.1f mA) pana preia infasurarea auxiliara\n', ...
        t_hold_vcc*1e3, Icc*1e3);
fprintf('  hiccup la scurtcircuit: t_on = %.1f ms, t_off = %.1f ms, factor de umplere %.1f %%\n', ...
        t_on_h*1e3, t_off_h*1e3, D_hic*100);
fprintf('  la 150 VAC: I = %.2f mA (> %.1f mA: %s), P_Rstart(264 VAC) = %.2f W\n', ...
        I_150*1e3, Ist*1e3, tf(I_150 > Ist), P_Rstart);
fprintf('Vcc din infasurarea auxiliara: %.1f V (dioda 1N4148, Cvcc 100 uF + 100 nF)\n', Vaux);
fprintf('OVP: la Vo = 15 V, Vaux = %.1f V -> Zener 18 V + tiristor care tine COMP la masa\n', Vaux_ovp);
fprintf('     (blocat pana la deconectarea retelei, cum cere PS100)\n');

%% 7. REACTIA: TL431 + OPTOCUPLOR (regim static)
% Ca in cursul de compensare. RF este alimentat dintr-o tensiune stabilizata
% (Zener 10 V) ca sa eliminam "calea rapida" (fast lane).
Vref = 2.495;  VFD = 1.2;  Ika_min = 1e-3;  Vz_RF = 10;
R1 = 2.49e3;                               % rezistorul de jos al divizorului
R2 = R1*(Vo/Vref - 1);  R2_std = 9.53e3;
Vo_real = Vref*(1 + R2_std/R1);
Rb = 1e3;                                  % paralel cu LED-ul: curent minim TL431
R5 = 10e3;  R4 = 8.2e3;                    % in primar (EA al UC3845, FB = 2.5 V)
Gc_nom = 2;                                % CTR nominal (PC817, se verifica 1...3)
Vcomp_fl = 3*Ipk*Rs + 2*0.7;               % COMP la sarcina maxima
Ie_fl = 2.5/R4 - (Vcomp_fl - 2.5)/R5;      % curentul fototranzistorului
Ie_max = 2.5/R4 + (2.5 - 1.4)/R5;          % COMP la minim (fara comutatie)
IF_max = Ie_max/1;                         % la CTR minim = 1
RF = (Vz_RF - VFD - Vref)/(IF_max + VFD/Rb);  RF_std = 3.9e3;
fprintf('\n--- 7. TL431 + optocuplor ---\n');
fprintf('R1 = 2.49 kOhm, R2 = %.2f kOhm -> 9.53 kOhm => Vo = %.3f V\n', R2/1e3, Vo_real);
fprintf('Primar: R4 = 8.2 kOhm, R5 = 10 kOhm; COMP la sarcina max ~ %.2f V\n', Vcomp_fl);
fprintf('Ie(sarcina max) = %.2f mA, Ie(max) = %.2f mA -> IF_max = %.2f mA (CTR = 1)\n', ...
        Ie_fl*1e3, Ie_max*1e3, IF_max*1e3);
fprintf('RF = %.2f kOhm -> 3.9 kOhm (alimentat din Zener 10 V), Rb = 1 kOhm\n', RF/1e3);

%% 8. ETAJUL DE INTRARE - verificari suplimentare
Vdc_avg = (Vpk_min + Vdc_min)/2;
Idc_in  = Pin/Vdc_avg;
I_LF    = sqrt(max(Iin_rms^2 - Idc_in^2, 0));      % componenta de 100 Hz
I_Cb    = sqrt(I_LF^2 + Ipac^2);                    % + componenta de inalta frecventa
P_bridge = 2*1.0*Idc_in;                            % 2 diode conduc, VF ~ 1 V
R_NTC_hot = 0.7;  P_NTC = R_NTC_hot*Iin_rms^2;
fprintf('\n--- 8. Etaj de intrare ---\n');
fprintf('Curent RMS prin Cbulk ~ %.2f A (100 Hz: %.2f A, HF: %.2f A) -> 150 uF/400 V, 105 C, low-ESR\n', ...
        I_Cb, I_LF, Ipac);
fprintf('Punte GBU4J (4 A, 600 V): P = %.2f W; NTC 15 ohm (cald ~0.7 ohm): P = %.2f W\n', P_bridge, P_NTC);

%% 9. BILANTUL PIERDERILOR SI RANDAMENTUL (150 VAC, sarcina maxima)
P_dummy = Vo^2/150;                        % sarcina dummy (vezi partea 4)
P_ctrl  = 15*11e-3 + Pgate + P_Rstart*(Vdc_min/Vdc_max)^2;   % UC3845 + poarta + Rstart
P_Cesr  = ESR1*Isac^2 + 0.3*Ipac^2;        % ESR condensatoare (iesire + intrare)
P_L2    = 3e-3*Io^2;                       % rezistenta bobinei L2 (~3 mOhm)
Psn_est = 0.5*Llk_calc*Ipk^2*fsw*Vsn/(Vsn - VR);   % cu Llk-ul calculat
L = {'Punte redresoare', P_bridge; 'Termistor NTC', P_NTC; ...
     'MOSFET', Pmos; 'Snubber RCD', Psn_est; 'Rsense', PRs; ...
     'Transformator (Cu+miez)', P2.Ptr; 'Dioda de iesire', Pd; ...
     'Condensatoare (ESR)', P_Cesr; 'Bobina L2', P_L2; ...
     'Comanda (UC3845, Rstart)', P_ctrl; 'Sarcina dummy 150 ohm', P_dummy};
Ploss = sum([L{:,2}]);
eta_est = Po/(Po + Ploss);
fprintf('\n--- 9. Bilantul pierderilor (150 VAC, 90 W) ---\n');
for k = 1:size(L,1), fprintf('  %-28s %6.2f W\n', L{k,1}, L{k,2}); end
fprintf('  %-28s %6.2f W\n', 'TOTAL', Ploss);
fprintf('Randament estimat = %.1f %% (specificatie > 70 %%, impus 80 %%: %s)\n', ...
        eta_est*100, tf(eta_est > 0.8));

fig = figure('Visible','off','Position',[100 100 800 420]);  try, theme(fig, 'light'); catch, end
[vals, ix] = sort([L{:,2}], 'descend');
barh(vals, 'FaceColor', [0.2 0.45 0.75]); set(gca, 'YTick', 1:numel(vals), ...
    'YTickLabel', L(ix,1), 'YDir', 'reverse'); grid on;
xlabel('Pierderi [W]');
title(sprintf('Bilantul pierderilor la 150 VAC, 90 W (\\eta = %.1f %%)', eta_est*100));
exportgraphics(fig, fullfile(here, 'figuri', 'bilant_pierderi.png'), 'Resolution', 150);

%% SALVARE pentru partea 4 si pentru LTspice
save(fullfile(here, 'rezultate_partea3.mat'), 'C1o','ESR1','nC1','L2','C3','ESR3', ...
     'Rsn_std','Csn_std','Vsn','Rs','Ipk_max','RT_std','CT','Rstart','Cvcc', ...
     'R1','R2_std','Rb','R4','R5','RF_std','Vz_RF','Gc_nom','Vref','eta_est','Ploss', ...
     'Llk_sn','Pd','Pmos','R_f','C_f');

function s = tf(c)
    if c, s = 'OK'; else, s = 'NU'; end
end
