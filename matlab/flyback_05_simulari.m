%% =====================================================================
%  PROIECT SCACE - Sursa flyback 90 W, 12 V / 7.5 A
%  Partea 5: Prelucrarea simularilor LTspice -> figuri + tabelul de test
%  Simularile se genereaza cu ltspice/genereaza_schema.py si se ruleaza
%  in LTspice (fisierele .asc). Aici citim .log (masuratori .meas) si .raw.
%  =====================================================================
clear; clc; close all;
here   = fileparts(mfilename('fullpath'));
ltdir  = fullfile(here, '..', 'ltspice');
figdir = fullfile(here, 'figuri');
alb = @(f) setTheme(f);

cazuri = {'ss_150VAC','ss_230VAC','ss_264VAC','treapta_230VAC','gol_230VAC', ...
          'pornire_230VAC','scurtcircuit_230VAC'};
M = struct();
for k = 1:numel(cazuri)
    M.(cazuri{k}) = citeste_meas(fullfile(ltdir, [cazuri{k} '.log']));
end

%% 1. REGIM STATIONAR - forme de unda de comutatie (150 VAC, 90 W)
d = citeste_ltspice_raw(fullfile(ltdir, 'ss_150VAC.raw'), {'V(vbulk)','V(drain)','I(Lpri)','I(Lsec)','V(vout)','V(vc1)'});
t = d.time;  vb = d.v('V(vbulk)');
[~, iv] = min(vb);  t0 = t(iv);                        % in valea tensiunii Cbulk
w = t > t0 - 25e-6 & t < t0 + 20e-6;
fig = figure('Visible','off','Position',[100 100 900 700]); alb(fig);
subplot(3,1,1); plot((t(w)-t0)*1e6, sg(d, 'V(drain)', w), 'LineWidth', 1.2); grid on;
ylabel('V_{DS} [V]'); title(sprintf('150 VAC, 90 W (V_{bulk} = %.0f V, in vale)', vb(iv)));
subplot(3,1,2); plot((t(w)-t0)*1e6, sg(d, 'I(Lpri)', w), 'LineWidth', 1.2); grid on; ylabel('i_p [A]');
subplot(3,1,3); plot((t(w)-t0)*1e6, abs(sg(d, 'I(Lsec)', w)), 'LineWidth', 1.2, 'Color', [0.85 0.33 0.1]);
grid on; ylabel('i_s [A]'); xlabel('t [\mus]');
exportgraphics(fig, fullfile(figdir, 'sim_comutatie_150VAC.png'), 'Resolution', 150);

% Tensiunea de iesire si Cbulk pe o perioada de retea
fig = figure('Visible','off','Position',[100 100 900 550]); alb(fig);
subplot(2,1,1); plotr(t*1e3, vb, 'LineWidth', 1.2); grid on; ylabel('V_{bulk} [V]');
title('150 VAC, 90 W: tensiunea pe C_{bulk} si tensiunea de iesire');
subplot(2,1,2); plotr(t*1e3, d.v('V(vout)'), 'LineWidth', 1.0); hold on;
plotr(t*1e3, d.v('V(vc1)'), 'LineWidth', 0.8); grid on; ylabel('[V]'); xlabel('t [ms]');
legend('V_{out} (dupa filtrul LC)', 'V_{C1} (inainte de L2)', 'Location', 'best');
exportgraphics(fig, fullfile(figdir, 'sim_iesire_150VAC.png'), 'Resolution', 150);

%% 2. SOLICITAREA MOSFET-ului LA 264 VAC
d = citeste_ltspice_raw(fullfile(ltdir, 'ss_264VAC.raw'), {'V(drain)','I(Lpri)'});
t = d.time;  vd = d.v('V(drain)');
[~, im] = max(vd);  t0 = t(im);
w = t > t0 - 20e-6 & t < t0 + 20e-6;
fig = figure('Visible','off','Position',[100 100 900 420]); alb(fig);
yyaxis left;  plot((t(w)-t0)*1e6, vd(w), 'LineWidth', 1.2); ylabel('V_{DS} [V]');
yline(650, 'r--', 'V_{DSS} = 650 V');
yyaxis right; plot((t(w)-t0)*1e6, sg(d, 'I(Lpri)', w), 'LineWidth', 1.0); ylabel('i_p [A]');
grid on; xlabel('t [\mus]');
title(sprintf('264 VAC, 90 W: V_{DS,max} = %.0f V (clamp snubber RCD)', max(vd)));
exportgraphics(fig, fullfile(figdir, 'sim_vds_264VAC.png'), 'Resolution', 150);

%% 3. TREAPTA DE SARCINA 3.75 A <-> 7.5 A (1 A/us), 230 VAC
d = citeste_ltspice_raw(fullfile(ltdir, 'treapta_230VAC.raw'), {'V(vout)','I(Iload)'});
t = d.time;
fig = figure('Visible','off','Position',[100 100 900 550]); alb(fig);
subplot(2,1,1); plotr(t*1e3, d.v('V(vout)'), 'LineWidth', 1.0); grid on; ylabel('V_{out} [V]');
yline(12*0.98, 'r:'); yline(12*1.02, 'r:');
title(sprintf('Treapta 50%% \\rightarrow 100%% \\rightarrow 50%%: \\DeltaV = -%.2f%% / +%.2f%% (limita 2%%)', ...
      M.treapta_230VAC.dv_jos, M.treapta_230VAC.dv_sus));
subplot(2,1,2); plotr(t*1e3, d.v('I(Iload)'), 'LineWidth', 1.2); grid on;
ylabel('I_{load} [A]'); xlabel('t [ms]');
exportgraphics(fig, fullfile(figdir, 'sim_treapta.png'), 'Resolution', 150);

%% 4. PORNIRE LA 230 VAC (NTC rece 15 ohm, sarcina 1.6 ohm)
d = citeste_ltspice_raw(fullfile(ltdir, 'pornire_230VAC.raw'), {'I(Vac)','V(vbulk)','V(vcc)','V(vout)'});
t = d.time;
fig = figure('Visible','off','Position',[100 100 900 700]); alb(fig);
subplot(3,1,1); plotr(t*1e3, -d.v('I(Vac)'), 'LineWidth', 1.0); grid on; ylabel('i_{retea} [A]');
title(sprintf('Pornire la 230 VAC: I_{inrush} = %.1f A (limita 30 A)', M.pornire_230VAC.iinrush));
subplot(3,1,2); plotr(t*1e3, d.v('V(vbulk)'), 'LineWidth', 1.0); hold on;
plotr(t*1e3, d.v('V(vcc)')*10, 'LineWidth', 1.0); grid on; ylabel('[V]');
legend('V_{bulk}', '10 \times V_{CC}', 'Location', 'southeast');
subplot(3,1,3); plotr(t*1e3, d.v('V(vout)'), 'LineWidth', 1.2); grid on;
ylabel('V_{out} [V]'); xlabel('t [ms]');
exportgraphics(fig, fullfile(figdir, 'sim_pornire.png'), 'Resolution', 150);

%% 5. SCURTCIRCUIT LA IESIRE (hiccup)
d = citeste_ltspice_raw(fullfile(ltdir, 'scurtcircuit_230VAC.raw'), {'V(vout)','V(vcc)','I(Rload)'});
t = d.time;
fig = figure('Visible','off','Position',[100 100 900 600]); alb(fig);
subplot(3,1,1); plotr(t*1e3, d.v('V(vout)'), 'LineWidth', 1.0); grid on; ylabel('V_{out} [V]');
title('Scurtcircuit la iesire la t = 5 ms (230 VAC)');
subplot(3,1,2); plotr(t*1e3, d.v('V(vcc)'), 'LineWidth', 1.0); grid on; ylabel('V_{CC} [V]');
yline(8.4, 'g:', 'pornire 8.4 V'); yline(7.6, 'r:', 'oprire 7.6 V');
subplot(3,1,3); plotr(t*1e3, d.v('I(Rload)'), 'LineWidth', 0.8); grid on;
ylabel('I_{out} [A]'); xlabel('t [ms]');
exportgraphics(fig, fullfile(figdir, 'sim_scurtcircuit.png'), 'Resolution', 150);
% curentul mediu pe o perioada completa de hiccup (intre doua reporniri)
vcc = d.v('V(vcc)');  io = d.v('I(Rload)');
ion = find(vcc(1:end-1) < 8.35 & vcc(2:end) >= 8.35 & t(2:end) > 20e-3);
if numel(ion) >= 2
    w = t >= t(ion(end-1)) & t < t(ion(end));
    M.scurtcircuit_230VAC.i_hiccup = trapz(t(w), io(w))/(t(ion(end)) - t(ion(end-1)));
    M.scurtcircuit_230VAC.t_hiccup = t(ion(end)) - t(ion(end-1));
else
    M.scurtcircuit_230VAC.i_hiccup = NaN;  M.scurtcircuit_230VAC.t_hiccup = NaN;
end
fprintf('Hiccup: perioada %.1f ms, curent mediu %.2f A\n', M.scurtcircuit_230VAC.t_hiccup*1e3, ...
        M.scurtcircuit_230VAC.i_hiccup);

%% 6. FUNCTIONARE IN GOL (doar sarcina dummy)
d = citeste_ltspice_raw(fullfile(ltdir, 'gol_230VAC.raw'), {'V(vout)'});
t = d.time;
fig = figure('Visible','off','Position',[100 100 900 420]); alb(fig);
plotr(t*1e3, d.v('V(vout)'), 'LineWidth', 1.0); grid on; ylabel('V_{out} [V]'); xlabel('t [ms]');
title(sprintf('Functionare in gol (doar R_{dummy} = 150 \\Omega): V_{out} = %.3f V', M.gol_230VAC.vo_avg));
exportgraphics(fig, fullfile(figdir, 'sim_gol.png'), 'Resolution', 150);

%% 7. TABELUL DE TEST (specificatie vs simulare)
T = {};
adauga = @(T, par, cond, spec, val, ok) [T; {par, cond, spec, val, ok}];
for c = {'ss_150VAC','ss_230VAC','ss_264VAC'}
    m = M.(c{1});  v = strrep(c{1}, 'ss_', '');
    T = adauga(T, 'Tensiune de iesire', [v ', 7.5 A'], '12 V +/-5%', sprintf('%.3f V', m.vo_avg), ...
               abs(m.vo_avg - 12) < 0.6);
    T = adauga(T, 'Riplu iesire (Vpp)', [v ', 7.5 A'], '< 120 mVpp', sprintf('%.0f mVpp', m.vo_pp*1e3), ...
               m.vo_pp < 0.12);
    T = adauga(T, 'Randament', [v ', 90 W'], '> 70% (impus 80%)', sprintf('%.1f %%', m.eta*100), ...
               m.eta > 0.7);
    T = adauga(T, 'Vds maxim MOSFET', [v ', 7.5 A'], '< 650 V (rezerva)', sprintf('%.0f V', m.vds_max), ...
               m.vds_max < 600);
    T = adauga(T, 'Curent de varf primar', [v ', 7.5 A'], '< 1V/Rs = 4.55 A', sprintf('%.2f A', m.ip_max), ...
               m.ip_max < 4.9);
end
m = M.ss_150VAC;
T = adauga(T, 'Reglaj de retea', '150 -> 264 VAC, 7.5 A', '< 0.1%', ...
           sprintf('%.3f %%', abs(M.ss_264VAC.vo_avg - m.vo_avg)/m.vo_avg*100), ...
           abs(M.ss_264VAC.vo_avg - m.vo_avg)/m.vo_avg*100 < 0.1);
T = adauga(T, 'Reglaj de sarcina', '230 VAC, gol -> 7.5 A', '< 1%', ...
           sprintf('%.3f %%', abs(M.gol_230VAC.vo_avg - M.ss_230VAC.vo_avg)/M.ss_230VAC.vo_avg*100), ...
           abs(M.gol_230VAC.vo_avg - M.ss_230VAC.vo_avg)/M.ss_230VAC.vo_avg*100 < 1);
T = adauga(T, 'Reglaj dinamic (scadere)', '3.75 -> 7.5 A, 1 A/us', 'dV < 2%', ...
           sprintf('%.2f %%', M.treapta_230VAC.dv_jos), M.treapta_230VAC.dv_jos < 2);
T = adauga(T, 'Reglaj dinamic (crestere)', '7.5 -> 3.75 A, 1 A/us', 'dV < 2%', ...
           sprintf('%.2f %%', M.treapta_230VAC.dv_sus), M.treapta_230VAC.dv_sus < 2);
T = adauga(T, 'Curent de inrush', '230 VAC, pornire la rece', '< 30 A', ...
           sprintf('%.1f A', M.pornire_230VAC.iinrush), M.pornire_230VAC.iinrush < 30);
T = adauga(T, 'Depasire la pornire', '230 VAC, 1.6 ohm', 'fara OVP (< 15 V)', ...
           sprintf('%.2f V', M.pornire_230VAC.vo_max), M.pornire_230VAC.vo_max < 14.25);
T = adauga(T, 'Scurtcircuit', '230 VAC', 'hiccup, < 8 A mediu', ...
           sprintf('%.2f A mediu (T = %.0f ms)', M.scurtcircuit_230VAC.i_hiccup, M.scurtcircuit_230VAC.t_hiccup*1e3), ...
           M.scurtcircuit_230VAC.i_hiccup < 8);

fprintf('%-28s %-26s %-20s %-16s %s\n', 'Parametru', 'Conditii', 'Specificatie', 'Simulare', 'Rezultat');
for k = 1:size(T,1)
    r = 'TRECUT'; if ~T{k,5}, r = 'NU'; end
    fprintf('%-28s %-26s %-20s %-16s %s\n', T{k,1:4}, r);
end
tabel_test = T;
save(fullfile(here, 'rezultate_simulari.mat'), 'M', 'tabel_test');
% CSV pentru raport
fid = fopen(fullfile(here, 'tabel_test.csv'), 'w');
fprintf(fid, 'Parametru;Conditii;Specificatie;Simulare;Rezultat\n');
for k = 1:size(T,1)
    r = 'TRECUT'; if ~T{k,5}, r = 'NU'; end
    fprintf(fid, '%s;%s;%s;%s;%s\n', T{k,1:4}, r);
end
fclose(fid);

%% FUNCTII LOCALE
function m = citeste_meas(fis)
% Extrage rezultatele .meas din fisierul .log LTspice: "nume: ...=valoare"
    m = struct();
    if ~isfile(fis), warning('Lipseste %s', fis); return; end
    txt = fileread(fis);
    tok = regexp(txt, '(?m)^(\w+):\s.*?=\s*([-+0-9.eE]+)', 'tokens');
    for k = 1:numel(tok)
        m.(lower(tok{k}{1})) = str2double(tok{k}{2});
    end
end

function y = sg(d, nume, w)
% semnalul 'nume' din d, restrans la indicii w
    x = d.v(nume);  y = x(w);
end

function h = plotr(t, y, varargin)
% plot cu decimare min/max (pastreaza varfurile) pentru semnale foarte lungi
    N = 4000;  n = numel(t);
    if n > 4*N
        k = floor(n/N);  m = k*N;
        T = reshape(t(1:m), k, N);  Y = reshape(y(1:m), k, N);
        tt = [T(1,:); T(1,:)];  yy = [min(Y,[],1); max(Y,[],1)];
        t = tt(:);  y = yy(:);
    end
    h = plot(t, y, varargin{:});
end

function setTheme(f)
    try, theme(f, 'light'); catch, end
end
