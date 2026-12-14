%% =====================================================================
%  PROIECT SCACE - Sursa flyback 90 W, 12 V / 7.5 A
%  Partea 2: Transformatorul in detaliu
%     - conductoare, adancime de patrundere, umplerea ferestrei
%     - pierderi in cupru prin metoda DOWELL (obligatoriu, cf. curs):
%         (a) metoda simplificata: FR la fsw aplicat componentei AC (~20% eroare)
%         (b) metoda pe armonici + profilul tensiunii magnetice pe straturi
%       comparat: infasurari NEintretesute vs intretesute (P/2 - S - P/2)
%     - inductanta de scapari (pentru snubber, partea 3)
%     - pierderi in miez (Steinmetz, ca in Mathcad), incalzire
%
%  Necesita rezultate_partea1.mat (rulati intai flyback_01_putere.m)
%  =====================================================================
clear; clc; close all;
here   = fileparts(mfilename('fullpath'));
figdir = fullfile(here, 'figuri');
load(fullfile(here, 'rezultate_partea1.mat'), 'Lp','Np','Ns','Naux','n', ...
     'Ipk','Ispk','D_max','D2','Iprms','Isrms','Io','fsw','Tsw','core', ...
     'B_pk','Vdc_min','Pin','lg');
mu0 = 4*pi*1e-7;
try, set(groot, 'defaultFigureTheme', 'light'); catch, end   % figuri pe fundal alb

%% 1. CUPRUL SI ADANCIMEA DE PATRUNDERE
% Rezistivitatea creste cu temperatura; proiectam la 100 C (punctul cald).
rho20 = 1.72e-8;  alpha_cu = 0.00393;  T_cu = 100;
rho   = rho20*(1 + alpha_cu*(T_cu - 20));          % [ohm*m]
delta = @(f) sqrt(rho./(pi*mu0*f));                % adancimea de patrundere
d1    = delta(fsw);
fprintf('--- 1. Adancimea de patrundere ---\n');
fprintf('rho(%d C) = %.3g ohm*m, delta(70 kHz) = %.3f mm  (curs: 7.5/sqrt(f) cm = %.3f mm)\n', ...
        T_cu, rho, d1*1e3, 7.5/sqrt(fsw)*10);
fprintf('-> conductor rotund cu d <= 2*delta = %.2f mm\n', 2*d1*1e3);

%% 2. ARMONICILE CURENTILOR (DCM, Vdc_min, sarcina maxima)
% Curentii nu sunt sinusoidali -> FR depinde de frecventa -> descompunem
% in serie Fourier si calculam pierderile pe fiecare armonica.
% Observatie: Ispk = n*Ipk presupune ca toata energia din miez (Pin) ajunge
% in secundar -> curentii secundari sunt usor supraestimati (acoperitor).
Nt = 8192;  K = 100;                     % 100 armonici (pana la 7 MHz)
t  = (0:Nt-1)/Nt*Tsw;
ip = (t < D_max*Tsw).*Ipk.*t/(D_max*Tsw);
is = (t >= D_max*Tsw & t < (D_max+D2)*Tsw).*Ispk.*(1 - (t - D_max*Tsw)/(D2*Tsw));
Cp = fft(ip)/Nt;   Cs = fft(is)/Nt;
Ip0 = real(Cp(1));  Iph = sqrt(2)*Cp(2:K+1);   % componenta DC si fazorii RMS
Is0 = real(Cs(1));  Ish = sqrt(2)*Cs(2:K+1);
fprintf('\n--- 2. Armonici ---\n');
fprintf('Primar:   Idc = %.3f A, Irms din armonici = %.3f A (exact %.3f A)\n', ...
        Ip0, sqrt(Ip0^2 + sum(abs(Iph).^2)), Iprms);
fprintf('Secundar: Idc = %.2f A, Irms din armonici = %.2f A (exact %.2f A)\n', ...
        Is0, sqrt(Is0^2 + sum(abs(Ish).^2)), Isrms);

%% 3. ALEGEREA CONDUCTOARELOR SI ASEZAREA PE CARCASA
margin = 3e-3;                         % banda de margine (izolatie intarita P-S)
bw     = core.BW - 2*margin;           % latimea utila a carcasei
t_tape = 0.05e-3;                      % banda poliester, un strat
t_ps   = 3*t_tape;                     % izolatie P-S: 3 straturi (intarita)

% PRIMAR: 2 fire de 0.5 mm in paralel (bifilar) - d < 2*delta
w.dp    = 0.50e-3;  w.dp_out = 0.55e-3;  w.npar_p = 2;
A_p     = w.npar_p*pi*w.dp^2/4;
tpl     = floor(bw/(w.npar_p*w.dp_out));     % spire pe strat
J_p     = Iprms/A_p;
% SECUNDAR: folie de cupru (curent mare, 4 spire = 4 straturi)
w.ts    = 0.20e-3;  w.ws = 19e-3;
A_s     = w.ts*w.ws;
J_s     = Isrms/A_s;
% AUXILIAR: curent mic (~20 mA)
w.da    = 0.30e-3;  w.da_out = 0.34e-3;
A_a     = pi*w.da^2/4;

fprintf('\n--- 3. Conductoare ---\n');
fprintf('Latimea utila bw = %.1f mm\n', bw*1e3);
fprintf('Primar:   %d x %.2f mm, A = %.3f mm^2, J = %.2f A/mm^2, %d spire/strat -> %d straturi\n', ...
        w.npar_p, w.dp*1e3, A_p*1e6, J_p*1e-6, tpl, ceil(Np/tpl));
fprintf('Secundar: folie %.2f x %.0f mm, A = %.2f mm^2, J = %.2f A/mm^2 (%d straturi)\n', ...
        w.ts*1e3, w.ws*1e3, A_s*1e6, J_s*1e-6, Ns);
fprintf('Auxiliar: %d spire %.2f mm\n', Naux, w.da*1e3);

%% 4. FUNCTIILE DOWELL (din cursul "Circuite magnetice")
% Pierderea intr-un strat cu n_l spire, intre tensiunile magnetice Ua si Ub:
%   P = Rdc/n_l^2 * phi * [ (|Ua|^2 + |Ub|^2)*G1(phi) - 4*Re(Ua*conj(Ub))*G2(phi) ]
% Pentru M straturi identice (transformator clasic):
%   FR = phi*[ G1 + 2/3*(M^2-1)*(G1 - 2*G2) ]
% Conductor rotund: phi = sqrt(eta)*sqrt(pi)/2*d/delta, eta = n_l*d/bw (porozitate)
% Folie:            phi = sqrt(eta)*t/delta, eta = latime_folie/bw
G1 = @(x) (sinh(2*x) + sin(2*x))./(cosh(2*x) - cos(2*x));
G2 = @(x) (sinh(x).*cos(x) + cosh(x).*sin(x))./(cosh(2*x) - cos(2*x));
FRd = @(phi, M) phi.*(G1(phi) + 2/3*(M.^2 - 1).*(G1(phi) - 2*G2(phi)));

geo = struct('bw',bw,'t_tape',t_tape,'t_ps',t_ps,'MLT',core.MLT,'rho',rho, ...
             'd1',d1,'Np',Np,'Ns',Ns,'Naux',Naux,'tpl',tpl);

%% 5. CONFIGURATIILE DE INFASURARE (de la coloana centrala spre exterior)
%   A: neintretesut   P P | S S S S | aux
%   B: intretesut     P   | S S S S | P | aux    (P/2 - S - P/2)
stA = construieste_stiva(geo, w, false);
stB = construieste_stiva(geo, w, true);

% Verificarea ferestrei: inaltimea radiala ocupata vs disponibila
h_bob = 1.0e-3;                                % peretele carcasei
h_av  = core.HW - h_bob;
Ku    = (Np*A_p + Ns*A_s + Naux*A_a)/core.WA;
fprintf('\n--- 5. Umplerea ferestrei ---\n');
fprintf('Inaltime ocupata: A = %.2f mm, B = %.2f mm (disponibil %.2f mm)\n', ...
        sum([stA.t stA.gap])*1e3, sum([stB.t stB.gap])*1e3, h_av*1e3);
fprintf('Factor de umplere cu cupru Ku = %.3f (tipic 0.2...0.4)\n', Ku);

%% 6. (a) METODA SIMPLIFICATA - FR la fsw (cum am notat la curs, eroare ~20%)
Rdc_p  = rho*Np*core.MLT/A_p;
Rdc_s  = rho*Ns*core.MLT/A_s;
eta_p  = w.npar_p*tpl*w.dp/bw;
phi_p  = sqrt(eta_p)*sqrt(pi)/2*w.dp/d1;
phi_s  = sqrt(w.ws/bw)*w.ts/d1;
Ipac   = sqrt(Iprms^2 - Ip0^2);   Isac = sqrt(Isrms^2 - Is0^2);
% neintretesut: Mp = 2, Ms = 4 ; intretesut: fiecare jumatate vede M/2
cfg = {'A neintretesut', 2, 4; 'B intretesut', 1, 2};
fprintf('\n--- 6. (a) Metoda simplificata (FR la fsw) ---\n');
fprintf('Rdc_p = %.1f mohm, Rdc_s = %.2f mohm, phi_p = %.2f, phi_s = %.2f\n', ...
        Rdc_p*1e3, Rdc_s*1e3, phi_p, phi_s);
Psimp = zeros(2,1);
for c = 1:2
    FRp = FRd(phi_p, cfg{c,2});  FRs = FRd(phi_s, cfg{c,3});
    Pp  = Rdc_p*(Ip0^2 + FRp*Ipac^2);
    Ps  = Rdc_s*(Is0^2 + FRs*Isac^2);
    Psimp(c) = Pp + Ps;
    fprintf('%-15s FRp = %.2f, FRs = %.2f -> Pp = %.3f W, Ps = %.3f W, Pcu = %.3f W\n', ...
            cfg{c,1}, FRp, FRs, Pp, Ps, Psimp(c));
end

%% 7. (b) METODA PE ARMONICI + PROFILUL TENSIUNII MAGNETICE
% In flyback primarul si secundarul NU conduc simultan, deci tensiunea
% magnetica nu se anuleaza ca la un transformator obisnuit. Calculam pentru
% fiecare armonica fazorii Um pe fiecare strat (Um = 0 la exteriorul
% infasurarii, intrefierul fiind pe coloana centrala) si aplicam Dowell.
[PA, PAw] = pierderi_stiva(stA, Iph, Ish, Ip0, Is0, d1, G1, G2);
[PB, PBw] = pierderi_stiva(stB, Iph, Ish, Ip0, Is0, d1, G1, G2);
fprintf('\n--- 7. (b) Metoda pe armonici (Dowell pe straturi) ---\n');
fprintf('A neintretesut: Pp = %.3f W, Ps = %.3f W, Pcu = %.3f W\n', PAw(1), PAw(2), PA);
fprintf('B intretesut:   Pp = %.3f W, Ps = %.3f W, Pcu = %.3f W\n', PBw(1), PBw(2), PB);
fprintf('Pierderi doar DC (fara efecte HF): %.3f W\n', Rdc_p*Iprms^2 + Rdc_s*Isrms^2);
fprintf('Diferenta metoda simplificata vs armonici: A %+.0f%%, B %+.0f%%\n', ...
        (Psimp(1)/PA - 1)*100, (Psimp(2)/PB - 1)*100);

%% 8. INDUCTANTA DE SCAPARI
% Energia campului din fereastra cand secundarul preia exact curentul
% primarului (Np*ip = Ns*is):  Llk = mu0*MLT/bw * integrala(Um^2 dx), I = 1 A
LlkA = inductanta_scapari(stA, geo);
LlkB = inductanta_scapari(stB, geo);
fprintf('\n--- 8. Inductanta de scapari ---\n');
fprintf('A neintretesut: Llk = %.2f uH (%.1f%% din Lp)\n', LlkA*1e6, LlkA/Lp*100);
fprintf('B intretesut:   Llk = %.2f uH (%.1f%% din Lp)\n', LlkB*1e6, LlkB/Lp*100);

%% 9. PIERDERI IN MIEZ (Steinmetz, coeficienti 3C90 din Mathcad)
% P/V = 0.055 W/cm^3 * (Bac/0.1 T)^2.665 * (f/100 kHz)^1.89
% In flyback B variaza unipolar 0 -> B_pk, deci amplitudinea AC = B_pk/2.
% In DCM la putere constanta Ipk nu depinde de Vin (Pin = Lp*Ipk^2*fsw/2),
% deci pierderile in miez sunt aceleasi la orice tensiune de intrare.
Bac = B_pk/2;
Pfe = core.Ve*1e6*0.055*(Bac/0.1)^2.665*(fsw/100e3)^1.89;
fprintf('\n--- 9. Pierderi in miez ---\n');
fprintf('B_pk = %.3f T, Bac = %.3f T -> Pfe = %.3f W\n', B_pk, Bac, Pfe);

%% 10. INCALZIREA TRANSFORMATORULUI
AP  = core.Ae*core.WA*1e8;                 % [cm^4]
RT  = 23*AP^(-0.37);                       % [K/W] (formula din Mathcad)
Ta  = 50;                                  % temperatura ambianta maxima
Ptr = PB + Pfe;
dT  = Ptr*RT;
fprintf('\n--- 10. Incalzire (configuratia B aleasa) ---\n');
fprintf('Ptrafo = Pcu + Pfe = %.3f + %.3f = %.3f W\n', PB, Pfe, Ptr);
fprintf('RT = %.1f K/W -> dT = %.1f K -> T = %.0f C la Ta = %d C (< 100 C: %s)\n', ...
        RT, dT, Ta + dT, Ta, tf(Ta + dT < 100));

%% 11. OPTIMIZAREA GROSIMII FOLIEI (configuratia B)
ts_v = (0.05:0.01:0.50)*1e-3;
Ps_v = zeros(size(ts_v));  Pp_v = Ps_v;
for i = 1:numel(ts_v)
    wi = w;  wi.ts = ts_v(i);
    [~, Pw] = pierderi_stiva(construieste_stiva(geo, wi, true), Iph, Ish, Ip0, Is0, d1, G1, G2);
    Pp_v(i) = Pw(1);  Ps_v(i) = Pw(2);
end
[Pmin, imin] = min(Ps_v);
fprintf('\n--- 11. Grosimea foliei ---\n');
fprintf('Minimul pierderilor in secundar: t = %.2f mm (Ps = %.3f W); ales %.2f mm (Ps = %.3f W)\n', ...
        ts_v(imin)*1e3, Pmin, w.ts*1e3, PBw(2));

fig = figure('Visible','off','Position',[100 100 750 420]);  try, theme(fig, 'light'); catch, end
plot(ts_v*1e3, Ps_v, 'LineWidth', 1.6); hold on;
plot(ts_v*1e3, Rdc_s*w.ts./ts_v*Isrms^2, '--', 'LineWidth', 1.2);
xline(w.ts*1e3, ':', 'ales', 'LineWidth', 1.2);
xline(d1*1e3, ':', '\delta(f_{sw})');
grid on; xlabel('grosimea foliei [mm]'); ylabel('P_{Cu,secundar} [W]');
legend('Dowell pe armonici', 'doar R_{dc}', 'Location', 'northeast');
title('Pierderi in secundar vs. grosimea foliei (intretesut)');
exportgraphics(fig, fullfile(figdir, 'folie_optim.png'), 'Resolution', 150);

%% 12. FIGURA: PROFILUL TENSIUNII MAGNETICE (ca la curs)
% doua momente: sfarsitul lui ON (ip = Ipk) si inceputul lui OFF (is = Ispk)
fig = figure('Visible','off','Position',[100 100 900 600]);  try, theme(fig, 'light'); catch, end
st = {stA, stB};  ttl = {'A: neintretesut', 'B: intretesut (P/2-S-P/2)'};
for c = 1:2
    subplot(2,1,c); hold on; grid on;
    [x1, U1] = profil_mmf(st{c}, Ipk, 0);
    [x2, U2] = profil_mmf(st{c}, 0, Ispk);
    umbreste_straturi(st{c}, max([U1 U2])*1.1);
    plot(x1*1e3, U1, 'LineWidth', 1.8, 'Color', [0 0.45 0.74]);
    plot(x2*1e3, U2, 'LineWidth', 1.8, 'Color', [0.85 0.33 0.1]);
    ylabel('U_m [A-spire]'); title(ttl{c});
    legend('sfarsit ON (doar primar)', 'inceput OFF (doar secundar)', 'Location','northeast');
end
xlabel('x de la coloana centrala [mm]   (albastru deschis = primar, portocaliu = secundar)');
exportgraphics(fig, fullfile(figdir, 'profil_mmf.png'), 'Resolution', 150);

%% 13. REZUMAT + SALVARE
fprintf('\n=========== REZUMAT TRANSFORMATOR ===========\n');
fprintf('Miez %s, intrefier %.2f mm\n', core.nume, lg*1e3);
fprintf('Ordinea pe carcasa: P1 (%d sp.) | S (%d sp. folie) | P2 (%d sp.) | Aux (%d sp.)\n', ...
        stB(1).N, Ns, stB(end-1).N, Naux);
fprintf('Pcu = %.2f W, Pfe = %.2f W, total %.2f W, dT = %.0f K, Llk = %.2f uH\n', ...
        PB, Pfe, Ptr, dT, LlkB*1e6);
Llk = LlkB;  Pcu = PB;
save(fullfile(here, 'rezultate_partea2.mat'), 'Llk','Pcu','Pfe','Ptr','w','rho','Rdc_p','Rdc_s');

%% ===================== FUNCTII LOCALE =====================
function st = construieste_stiva(g, w, intretesut)
% Straturile de la coloana centrala spre exterior.
% Campuri: tip ('p','s','a'), N (spire), t (grosime), gap (izolatie dupa),
%          Rdc (rezistenta DC a stratului), phi1 (phi la fsw).
    mk = @(tip,N,t,gap,Rdc,phi1) struct('tip',tip,'N',N,'t',t,'gap',gap,'Rdc',Rdc,'phi1',phi1);
    A_p = w.npar_p*pi*w.dp^2/4;   A_s = w.ts*w.ws;   A_a = pi*w.da^2/4;
    phip = @(N) sqrt(w.npar_p*N*w.dp/g.bw)*sqrt(pi)/2*w.dp/g.d1;
    phis = sqrt(w.ws/g.bw)*w.ts/g.d1;
    lp = @(N,gap) mk('p', N, w.dp_out, gap, g.rho*N*g.MLT/A_p, phip(N));
    if intretesut
        N1 = ceil(g.Np/2);  N2 = g.Np - N1;
        st = lp(N1, g.t_ps);
    else
        N1 = min(g.tpl, g.Np);  N2 = g.Np - N1;
        st = [lp(N1, g.t_tape), lp(N2, g.t_ps)];
    end
    for k = 1:g.Ns
        gap = g.t_tape;  if k == g.Ns, gap = g.t_ps; end
        st(end+1) = mk('s', 1, w.ts, gap, g.rho*g.MLT/A_s, phis); %#ok<AGROW>
    end
    if intretesut
        st(end+1) = lp(N2, g.t_tape);
    end
    st(end+1) = mk('a', g.Naux, w.da_out, 0, g.rho*g.Naux*g.MLT/A_a, 0);
end

function [Ua, Ub, F] = mmf_straturi(st, Ip, Is)
% Ip, Is pot fi vectori de fazori (cate unul pe armonica).
% Ua = Um la marginea exterioara a stratului, Ub = la marginea interioara.
    nL = numel(st);  F = zeros(nL, numel(Ip));
    for j = 1:nL
        if st(j).tip == 'p', F(j,:) = st(j).N*Ip; end
        if st(j).tip == 's', F(j,:) = st(j).N*Is; end
    end
    Ua = flipud(cumsum(flipud(F), 1)) - F;
    Ub = Ua + F;
end

function [P, Pw] = pierderi_stiva(st, Iph, Ish, Ip0, Is0, d1, G1, G2)
% Pierderi totale (P) si pe infasurari (Pw = [primar secundar]).
    [Ua, Ub] = mmf_straturi(st, Iph, Ish);
    k  = 1:numel(Iph);
    Pw = [0 0];
    for j = 1:numel(st)
        if st(j).tip == 'a', continue; end
        phik = st(j).phi1*sqrt(k);
        Pk = st(j).Rdc/st(j).N^2*phik.*((abs(Ua(j,:)).^2 + abs(Ub(j,:)).^2).*G1(phik) ...
             - 4*real(Ua(j,:).*conj(Ub(j,:))).*G2(phik));
        if st(j).tip == 'p', I0 = Ip0; idx = 1; else, I0 = Is0; idx = 2; end
        Pw(idx) = Pw(idx) + st(j).Rdc*I0^2 + sum(Pk);
    end
    P = sum(Pw);
    % (stratul auxiliar e la exterior, unde Um ~ 0 -> pierderi neglijabile)
    % Nota: d1 este pastrat in semnatura pentru claritate.
    if d1 <= 0, error('delta invalid'); end
end

function L = inductanta_scapari(st, g)
% Secundarul preia curentul primarului: Np*1A = Ns*(Np/Ns) A -> MMF neta 0.
    [Ua, Ub] = mmf_straturi(st, 1, -g.Np/g.Ns);
    integ = 0;
    for j = 1:numel(st)
        integ = integ + st(j).t*(Ua(j)^2 + Ua(j)*Ub(j) + Ub(j)^2)/3 ...  % in conductor (liniar)
                      + st(j).gap*Ua(j)^2;                              % in izolatia de dupa
    end
    L = 4*pi*1e-7*g.MLT/g.bw*integ;
end

function [x, U] = profil_mmf(st, Ip, Is)
% Puncte (x, Um) pentru grafic, de la coloana centrala spre exterior.
    [Ua, Ub] = mmf_straturi(st, Ip, Is);
    x = 0; U = Ub(1);  pos = 0;
    for j = 1:numel(st)
        pos = pos + st(j).t;   x(end+1) = pos; U(end+1) = Ua(j); %#ok<AGROW>
        pos = pos + st(j).gap; x(end+1) = pos; U(end+1) = Ua(j); %#ok<AGROW>
    end
end

function umbreste_straturi(st, ymax)
    pos = 0;
    for j = 1:numel(st)
        switch st(j).tip
            case 'p', c = [0.80 0.88 0.97];
            case 's', c = [0.99 0.87 0.78];
            otherwise, c = [0.90 0.90 0.90];
        end
        patch(([pos pos+st(j).t pos+st(j).t pos])*1e3, [0 0 ymax ymax], c, ...
              'EdgeColor', 'none', 'HandleVisibility', 'off');
        pos = pos + st(j).t + st(j).gap;
    end
end

function s = tf(c)
    if c, s = 'OK'; else, s = 'NU'; end
end
