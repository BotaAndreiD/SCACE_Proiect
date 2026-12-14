%% =====================================================================
%  PROIECT SCACE - Sursa flyback 90 W, 12 V / 7.5 A
%  Partea 4: Bucla de reglaj (UC3845 + TL431 + optocuplor)
%  Procedura din cursul "Curs_Compensare_Flyback_final":
%     Gvc(s) = 1/(3Rs) * sqrt(eta*R*Lp*fsw/2) * (1 + s/wz)/(1 + s/wp)
%         wz = 1/(Rc*Co),  wp = 1/(Co*(R/2 + Rc)) ~ 2/(R*Co)
%     HR(s)  = Gc*R5/RF * (1 + s*C1*R3)/(s*C1*R2) * 1/(1 + s*C2*R5)
%  Problema DCM (notita de la curs): polul wp se muta cu sarcina, iar la
%  sarcina mica marginea de faza scade -> zeroul compensatorului mai jos
%  + sarcina dummy (preincarcare).
%  =====================================================================
clear; clc; close all;
here = fileparts(mfilename('fullpath'));
load(fullfile(here, 'rezultate_partea1.mat'), 'Lp','fsw','Vo','Io','eta');
load(fullfile(here, 'rezultate_partea3.mat'));
figdir = fullfile(here, 'figuri');

Co = C1o;  Rc = ESR1;  R2 = R2_std;  RF = RF_std;
f_opto = 20e3;            % polul optocuplorului (emitor la masa virtuala -> sus)
f_hf   = fsw/pi;          % polul de inalta frecventa al modulatorului DCM (aprox.)

Gvc = @(s, R) 1/(3*Rs)*sqrt(eta*R*Lp*fsw/2).*(1 + s*Rc*Co)./(1 + s*Co*(R/2 + Rc));
Hhf = @(s) 1./((1 + s/(2*pi*f_opto)).*(1 + s/(2*pi*f_hf)));
HR  = @(s, Gc, R3, C1, C2) Gc*R5/RF*(1 + s*C1*R3)./(s*C1*R2)./(1 + s*C2*R5);

%% 1. ETAJUL DE PUTERE LA SARCINA MAXIMA SI MINIMA
R_fl = Vo/Io;
R_dummy = 150;                              % sarcina dummy (preincarcare)
R_min_load = R_dummy;                       % fara sarcina externa
fprintf('--- 1. Etajul de putere ---\n');
for R = [R_fl, R_min_load]
    G0 = 1/(3*Rs)*sqrt(eta*R*Lp*fsw/2);
    fprintf('R = %6.1f ohm: G0 = %.2f (%.1f dB), fp = %.2f Hz, fz(ESR) = %.0f Hz\n', ...
            R, G0, 20*log10(G0), 1/(2*pi*Co*(R/2 + Rc)), 1/(2*pi*Rc*Co));
end

%% 2. ALEGEREA LUI fC SI A COMPENSATORULUI
% fC = 2 kHz (< fsw/10 = 7 kHz). In loc de plasarea simetrica (metoda k), care
% la sarcina mica da MF < 45 (vezi tabelul din curs), folosim:
%   - zeroul fzR jos (100 Hz): la sarcina mica bucla trece prin 0 dB unde
%     compensatorul este deja "plat" (faza ~0), deci MF ramane mare;
%   - polul fpR peste zeroul ESR (anuleaza zeroul ESR, filtreaza zgomotul);
%   - Hmid ales astfel incat |T(fC)| = 1 la sarcina maxima si CTR nominal.
fC  = 2e3;  fzR = 100;  fpR = 1/(2*pi*Rc*Co);
s_c = 1j*2*pi*fC;
HRn = @(s) (1 + s/(2*pi*fzR))./(s/(2*pi*fzR))./(1 + s/(2*pi*fpR));
Hmid = 1/abs(Gvc(s_c, R_fl)*Hhf(s_c)*HRn(s_c));
R3 = Hmid*R2*RF/(R5*Gc_nom);
C1 = 1/(2*pi*R3*fzR);
C2 = 1/(2*pi*fpR*R5);
% valori standard
R3s = 47e3;  C1s = 33e-9;  C2s = 4.7e-9;
fprintf('\n--- 2. Compensator (tip 2) ---\n');
fprintf('fC = %.1f kHz, fzR = %.0f Hz, fpR = %.0f Hz, Hmid = %.1f (%.1f dB)\n', ...
        fC/1e3, fzR, fpR, Hmid, 20*log10(Hmid));
fprintf('R3 = %.1f kOhm -> %.0f kOhm, C1 = %.1f nF -> %.0f nF, C2 = %.2f nF -> %.1f nF\n', ...
        R3/1e3, R3s/1e3, C1*1e9, C1s*1e9, C2*1e9, C2s*1e9);

%% 3. VERIFICARE IN TOATE PUNCTELE (sarcina x CTR)
f = logspace(0, log10(35e3), 3000);  s = 1j*2*pi*f;
Io_v = [7.5 5 3.75 2 1 0.5 0.2 0];          % curentul extern; +dummy
Gc_v = [1 2 3];
fprintf('\n--- 3. Verificare (sarcina externa + dummy %d ohm) ---\n', R_dummy);
fprintf('   Io[A]  CTR   fC[Hz]   MF[deg]  MA[dB]  T(100Hz)[dB]\n');
tab = [];
for io = Io_v
    R = 1/(io/Vo + 1/R_dummy);
    for gc = Gc_v
        T  = Gvc(s, R).*HR(s, gc, R3s, C1s, C2s).*Hhf(s);
        [fc, pm, gm] = margini(f, T);
        T100 = 20*log10(abs(Gvc(1j*2*pi*100, R)*HR(1j*2*pi*100, gc, R3s, C1s, C2s)));
        fprintf('  %5.2f   %d   %7.0f   %6.1f   %6.1f   %6.1f\n', io, gc, fc, pm, gm, T100);
        tab(end+1,:) = [io gc fc pm gm T100]; %#ok<AGROW>
    end
end
pm_min = min(tab(:,4));  gm_min = min(tab(:,5));
fprintf('MF minim = %.1f deg (> 45: %s), MA minim = %.1f dB (> 10: %s)\n', ...
        pm_min, tf(pm_min > 45), gm_min, tf(gm_min > 10));
fprintf('Obs.: in DCM cu control in curent Pin = Lp*Ipk^2*fsw/2 nu depinde de Vin,\n');
fprintf('      deci riplul de 100 Hz de pe Cbulk este rejectat in mod natural.\n');

%% 4. RASPUNSUL LA TREAPTA DE SARCINA (estimare, ca in curs)
dI = 3.75;                                  % 50% din Inom
dV_esr = dI*Rc;
fc_fl  = tab(tab(:,1)==7.5 & tab(:,2)==1, 3);   % cazul cel mai lent (CTR = 1)
dV_max = dI/(2*pi*fc_fl*Co);
fprintf('\n--- 4. Treapta de sarcina 50%% (3.75 A) ---\n');
fprintf('dV_ESR = %.0f mV, dV_max ~ %.0f mV (< 2%% = 240 mV: %s), revenire ~ %.1f ms\n', ...
        dV_esr*1e3, dV_max*1e3, tf(dV_max < 0.24), 3/(2*pi*fc_fl)*1e3*2);

%% 5. DIAGRAME BODE
fig = figure('Visible','off','Position',[100 100 900 650]);  try, theme(fig, 'light'); catch, end
cases = [7.5 2; 1 2; 0 2; 0 1; 7.5 3];
lbl = {};
for k = 1:size(cases,1)
    R = 1/(cases(k,1)/Vo + 1/R_dummy);
    T = Gvc(s, R).*HR(s, cases(k,2), R3s, C1s, C2s).*Hhf(s);
    subplot(2,1,1); semilogx(f, 20*log10(abs(T)), 'LineWidth', 1.4); hold on;
    subplot(2,1,2); semilogx(f, unwrap(angle(T))*180/pi, 'LineWidth', 1.4); hold on;
    lbl{end+1} = sprintf('I_o = %.1f A, CTR = %d', cases(k,1), cases(k,2)); %#ok<AGROW>
end
subplot(2,1,1); grid on; yline(0, 'k:'); ylabel('|T| [dB]'); legend(lbl, 'Location', 'southwest');
title('Castigul buclei T(s) = G_{vc}(s) H_R(s)');
subplot(2,1,2); grid on; yline(-180, 'r:'); yline(-135, 'k:'); ylabel('faza [deg]'); xlabel('f [Hz]');
exportgraphics(fig, fullfile(figdir, 'bode_bucla.png'), 'Resolution', 150);

fig = figure('Visible','off','Position',[100 100 800 380]);  try, theme(fig, 'light'); catch, end
sub = tab(:,2) == 1 | tab(:,2) == 3;
for gc = [1 2 3]
    r = tab(tab(:,2) == gc, :);
    semilogx(max(r(:,1), 0.01), r(:,4), '-o', 'LineWidth', 1.4); hold on;
end
yline(45, 'r--', 'MF minima 45^\circ'); grid on; xlabel('I_o extern [A] (0 \rightarrow doar dummy)');
ylabel('MF [deg]'); legend('CTR = 1', 'CTR = 2', 'CTR = 3', 'Location', 'southeast');
title('Marginea de faza in tot domeniul de sarcina');
exportgraphics(fig, fullfile(figdir, 'margine_faza.png'), 'Resolution', 150);

save(fullfile(here, 'rezultate_partea4.mat'), 'R3s','C1s','C2s','R_dummy','tab','fC','fzR','fpR');

%% FUNCTII LOCALE
function [fc, pm, gm] = margini(f, T)
    mag = abs(T);  ph = unwrap(angle(T))*180/pi;
    i = find(mag < 1, 1);
    fc = f(i);  pm = 180 + ph(i);
    j = find(ph <= -180, 1);
    if isempty(j), gm = Inf; else, gm = -20*log10(mag(j)); end
end
function s = tf(c)
    if c, s = 'OK'; else, s = 'NU'; end
end
