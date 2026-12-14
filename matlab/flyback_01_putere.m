%% =====================================================================
%  PROIECT SCACE - Sursa flyback 90 W, 12 V / 7.5 A
%  Partea 1: Specificatii, etaj de intrare, etaj de putere, transformator
%  (miez, spire, intrefier)
%
%  Structura urmeaza Mathcad-ul de referinta (flyback_18_3, D. Petreus),
%  adaptat pentru intrare AC 150...264 V fara PFC si functionare in DCM.
%  Toate marimile in SI (V, A, H, T, m, s), afisate in unitati practice.
%
%  FIRUL LOGIC (fiecare pas foloseste rezultatul pasului anterior):
%    Pin -> Vdc_min (valea pe Cbulk) -> VR, D la limita DCM -> Lp (DCM garantat)
%    -> curenti -> miez, spire, intrefier -> (partea 2) infasurari, Dowell, Llk
%    -> (partea 3) componente, bilant -> (partea 4) bucla de reglaj
%  Cazul de calcul: tensiune MINIMA (150 VAC, in vale) si sarcina MAXIMA.
%  =====================================================================
clear; clc; close all;
figdir = fullfile(fileparts(mfilename('fullpath')), 'figuri');
if ~exist(figdir,'dir'), mkdir(figdir); end
mu0 = 4*pi*1e-7;
try, set(groot, 'defaultFigureTheme', 'light'); catch, end   % figuri pe fundal alb

%% 0. SPECIFICATII (din PS100-rev1, modificate conform cursului)
% Intrarea: 150...264 VAC (in PS100 apare 85 V; la curs s-a stabilit 150 V)
Vac_min  = 150;      % [Vrms]
Vac_nom  = 230;      % [Vrms]
Vac_max  = 264;      % [Vrms]
f_line   = 50;       % [Hz]

% Iesirea
Vo       = 12;       % [V]   +/-5%
Io       = 7.5;      % [A]   curent nominal maxim
Io_lim   = 8;        % [A]   limita de curent (7.5...8 A)
Vrpp_max = 0.120;    % [Vpp] riplu + zgomot maxim
Vf_out   = 0.8;      % [V]   caderea pe dioda Schottky de iesire (estimat)

% Alte impuneri
eta      = 0.80;     % randament impus (specificatie > 70%)
fsw      = 70e3;     % [Hz]  frecventa de comutatie (propusa de profesor)
t_hold   = 20e-3;    % [s]   hold-up la 230 VAC, 90 W
D_lim    = 0.45;     % factorul de umplere maxim permis de UC3845

Tsw = 1/fsw;

%% 1. PUTERI
% Ca in Mathcad, puterea de iesire include si caderea pe dioda.
Po      = Vo*Io;                 % puterea utila
Po_tot  = (Vo+Vf_out)*Io;        % puterea "vazuta" de transformator
Pin     = Po_tot/eta;            % puterea maxima de intrare
fprintf('--- 1. Puteri ---\n');
fprintf('Po = %.1f W, Po(cu dioda) = %.1f W, Pin = %.1f W\n', Po, Po_tot, Pin);

%% 2. ETAJ DE INTRARE: punte redresoare + condensator bulk
% Fara PFC: tensiunea pe Cbulk are riplu de 100 Hz. Proiectam pentru
% VALEA tensiunii, nu pentru varf (Vac*sqrt(2)).
Vf_br     = 1.0;                         % caderea pe o dioda din punte
Vpk_min   = Vac_min*sqrt(2) - 2*Vf_br;   % varful la 150 VAC
Vpk_nom   = Vac_nom*sqrt(2) - 2*Vf_br;
Vdc_max   = Vac_max*sqrt(2);             % in gol, la 264 VAC
t_c       = 3e-3;                        % timpul de conductie al puntii (estimat, uzual 2...3 ms)
% ATENTIE: aici scara de timp este a RETELEI: 1/(2*f_line) = 10 ms este
% semiperioada tensiunii redresate (nu are legatura cu fsw). Din cei 10 ms,
% puntea incarca Cbulk ~t_c, iar restul timpului Cbulk se descarca singur.
Vdc_min_t = 180;                         % valea tintita la 150 VAC [V]

% Energia cedata de C intre doua varfuri: C/2*(Vpk^2 - Vmin^2) = Pin*(1/(2f) - tc)
C_rip = 2*Pin*(1/(2*f_line) - t_c)/(Vpk_min^2 - Vdc_min_t^2);
fprintf('\n--- 2. Etaj de intrare ---\n');
fprintf('Vpk(150VAC) = %.1f V, Vdc_max = %.1f V\n', Vpk_min, Vdc_max);
fprintf('C necesar pentru riplu (v ales %.0f V): %.1f uF\n', Vdc_min_t, C_rip*1e6);

C_bulk  = 150e-6;   % valoare standard aleasa, 400 V (verificata la hold-up mai jos)
Vdc_min = sqrt(Vpk_min^2 - 2*Pin*(1/(2*f_line) - t_c)/C_bulk);
fprintf('Ales Cbulk = %.0f uF / 400 V -> Vdc_min real = %.1f V\n', C_bulk*1e6, Vdc_min);

% Curentul de inrush (spec: < 30 A la 230 V, pornire la rece) -> termistor NTC
R_NTC = 15;   % [ohm] la rece
fprintf('Inrush cu NTC %d ohm: %.1f A (< 30 A)\n', R_NTC, Vpk_nom/R_NTC);
% Curentul RMS de intrare (redresor cu C, factor de putere ~0.6)
PF = 0.6;
Iin_rms = Pin/(Vac_min*PF);
fprintf('Iin_rms(150VAC) ~ %.2f A -> sigurante 2.5 AT (ok), punte >= 2 A / 600 V\n', Iin_rms);

%% 3. TENSIUNEA REFLECTATA SI FACTORUL DE UMPLERE
VR = 100;                         % [V] impusa (initial)
D_bcm = VR/(Vdc_min + VR);        % factorul de umplere la limita CCM/DCM
fprintf('\n--- 3. VR si factorul de umplere ---\n');
fprintf('VR = %.0f V -> D_max (limita CCM/DCM) = %.3f\n', VR, D_bcm);

%% 4. INDUCTANTA PRIMARA - garantarea DCM
% Daca am lua Lp = L_crit, convertorul ar fi exact la limita (D + D' = 1).
% In DCM, D = sqrt(2*Lp*Pin*fsw)/Vin si D' = D*Vin/VR, deci la Vdc_min:
%      D + D' = sqrt(Lp/L_crit)
% Alegem Lp = k*L_crit cu k = 0.81 -> D + D' = 0.9 (10% timp mort garantat).
L_crit = (Vdc_min*D_bcm)^2/(2*Pin*fsw);
k_dcm  = 0.81;
Lp     = k_dcm*L_crit;
Lp     = floor(Lp*1e6)*1e-6;      % rotunjit in jos la uH intreg
D_max  = sqrt(2*Lp*Pin*fsw)/Vdc_min;
Ipk    = Vdc_min*D_max/(Lp*fsw);  % = 2*Pin/(Vdc_min*D_max)
fprintf('\n--- 4. Inductanta primara ---\n');
fprintf('L_crit = %.1f uH, ales Lp = %.0f uH\n', L_crit*1e6, Lp*1e6);
fprintf('D_max(Vdc_min) = %.3f  (< %.2f UC3845: %s)\n', D_max, D_lim, tf(D_max<D_lim));
fprintf('Ipk = %.3f A\n', Ipk);

%% 5. MIEZUL - verificare cu produsul de arii AP (formula din Mathcad)
Ipk_lim = 1.1*Ipk;                % curentul la care intervine limitarea
Iprms   = Ipk*sqrt(D_max/3);
Bmax    = 0.30;                   % [T] impus (3C90: Bsat ~0.38 T la 100 C)
% AP = (Lp*Ipkk*Iprms*1e4 / (Bmax*420*0.2))^1.31  [cm^4]  (dT = 30 C)
AP_nec = (Lp*Ipk_lim*Iprms*1e4/(Bmax*420*0.2))^1.31;

% ER35 / 3C90 (date Ferroxcube, ca in Mathcad)
core.nume = 'ER35 / 3C90';
core.Ae  = 1.11e-4;     % [m^2]
core.WA  = 2.087e-4;    % [m^2]  aria ferestrei
core.Ve  = 9.95e-6;     % [m^3]
core.le  = core.Ve/core.Ae;
core.MLT = 5.79e-2;     % [m]    lungimea medie a unei spire
core.BW  = 25.6e-3;     % [m]    latimea carcasei
core.HW  = 7.1e-3;      % [m]    inaltimea ferestrei (pe o parte)
core.mur = 2300;        % permeabilitatea relativa 3C90
core.Bsat = 0.38;       % [T] la 100 C
AP_er35 = core.Ae*core.WA*1e8;    % [cm^4]
fprintf('\n--- 5. Miez ---\n');
fprintf('AP necesar = %.3f cm^4, AP %s = %.3f cm^4 -> %s\n', ...
        AP_nec, core.nume, AP_er35, tf(AP_er35 > AP_nec));

%% 6. NUMARUL DE SPIRE
% Ns ales intreg, Np = round(n*Ns), cu conditia Np >= Np_min (fara saturatie
% la curentul de limitare). Apoi RECALCULAM VR cu raportul real.
Np_min  = Lp*Ipk_lim/(Bmax*core.Ae);
n_ideal = VR/(Vo + Vf_out);
for Ns = 1:10
    Np = round(n_ideal*Ns);
    if Np >= Np_min, break; end
end
n   = Np/Ns;
VR  = n*(Vo + Vf_out);            % VR real
% Infasurarea auxiliara pentru alimentarea UC3845 (UVLO 8.4/7.6 V, Vcc < 30 V)
Vaux_t = 13; Vf_aux = 0.7;
Naux = ceil(Ns*(Vaux_t + Vf_aux)/(Vo + Vf_out));   % rotunjit in sus
Vaux = Naux/Ns*(Vo + Vf_out) - Vf_aux;
fprintf('\n--- 6. Spire ---\n');
fprintf('Np_min = %.1f, n_ideal = %.2f\n', Np_min, n_ideal);
fprintf('Np = %d, Ns = %d, Naux = %d -> n = %.3f, VR real = %.1f V, Vaux = %.1f V\n', ...
        Np, Ns, Naux, n, VR, Vaux);

%% 7. INTREFIERUL
% Reluctanta totala: R = lg/(mu0*Ae) + le/(mu0*mur*Ae)  si  Lp = Np^2/R
lg = mu0*Np^2*core.Ae/Lp - core.le/core.mur;
AL = Lp/Np^2;
B_pk  = Lp*Ipk/(Np*core.Ae);
B_lim = Lp*Ipk_lim/(Np*core.Ae);
fprintf('\n--- 7. Intrefier ---\n');
fprintf('lg = %.3f mm (pe coloana centrala), AL = %.0f nH/spira^2\n', lg*1e3, AL*1e9);
fprintf('B_pk = %.3f T, B la limitare = %.3f T (< Bsat %.2f T: %s)\n', ...
        B_pk, B_lim, core.Bsat, tf(B_lim < core.Bsat));

%% 8. CURENTI (la Vdc_min, sarcina maxima)
D2    = D_max*Vdc_min/VR;         % durata de demagnetizare (D')
Ipdc  = Pin/Vdc_min;
Ipac  = sqrt(Iprms^2 - Ipdc^2);
Ispk  = n*Ipk;
Isrms = Ispk*sqrt(D2/3);
Isac  = sqrt(Isrms^2 - Io^2);
fprintf('\n--- 8. Curenti ---\n');
fprintf('D = %.3f, D'' = %.3f, D + D'' = %.3f (DCM: %s)\n', D_max, D2, D_max+D2, tf(D_max+D2<1));
fprintf('Primar:   Ipk = %.2f A, Irms = %.3f A, Idc = %.3f A, Iac = %.3f A\n', Ipk, Iprms, Ipdc, Ipac);
fprintf('Secundar: Ipk = %.2f A, Irms = %.2f A, Iac(condensator) = %.2f A\n', Ispk, Isrms, Isac);

%% 9. SOLICITARI IN TENSIUNE
Vclamp = 1.5*VR;                  % tensiunea snubber-ului (ca in Mathcad)
Vds_max = Vdc_max + Vclamp;
Vrr_out = Vo + Vdc_max/n;
fprintf('\n--- 9. Solicitari ---\n');
fprintf('Vds_max = %.0f V -> MOSFET 650 V\n', Vds_max);
fprintf('Vinversa dioda iesire = %.1f V -> Schottky 100 V\n', Vrr_out);

%% 10. VERIFICARE HOLD-UP (spec: > 20 ms la 230 VAC, 90 W)
% Dupa disparitia retelei, Cbulk se descarca pana cand UC3845 atinge D_lim.
V_drop = sqrt(2*Lp*Pin*fsw)/D_lim;
t_hu   = C_bulk*(Vpk_nom^2 - V_drop^2)/(2*Pin);
fprintf('\n--- 10. Hold-up ---\n');
fprintf('Tensiunea minima de functionare (D = %.2f): %.1f V\n', D_lim, V_drop);
fprintf('t_hold-up(230 VAC) = %.1f ms (> 20 ms: %s)\n', t_hu*1e3, tf(t_hu > t_hold));

%% 11. FORME DE UNDA IDEALE (Vdc_min, sarcina maxima)
t  = linspace(0, Tsw, 1000);
ip = (t < D_max*Tsw).*Ipk.*t/(D_max*Tsw);
is = (t >= D_max*Tsw & t < (D_max+D2)*Tsw).*Ispk.*(1 - (t - D_max*Tsw)/(D2*Tsw));
fig = figure('Visible','off','Position',[100 100 800 450]);  try, theme(fig, 'light'); catch, end
subplot(2,1,1); plot(t*1e6, ip, 'LineWidth', 1.5); grid on;
ylabel('i_p [A]'); title(sprintf('Curent primar (V_{dc} = %.0f V, P_{in} = %.0f W)', Vdc_min, Pin));
subplot(2,1,2); plot(t*1e6, is, 'LineWidth', 1.5, 'Color', [0.85 0.33 0.1]); grid on;
ylabel('i_s [A]'); xlabel('t [\mus]'); title('Curent secundar - DCM (timp mort la final)');
exportgraphics(fig, fullfile(figdir, 'forme_unda_ideale.png'), 'Resolution', 150);

%% Salvare rezultate pentru partea 2 (infasurari, Dowell, pierderi)
save(fullfile(fileparts(mfilename('fullpath')), 'rezultate_partea1.mat'));
fprintf('\nRezultate salvate in rezultate_partea1.mat\n');

function s = tf(c)
    if c, s = 'OK'; else, s = 'NU'; end
end
