function d = citeste_ltspice_raw(fisier, semnale)
%CITESTE_LTSPICE_RAW  Citeste un fisier .raw LTspice (binar, analiza tranzitorie).
%   d = citeste_ltspice_raw('ss_230VAC.raw')                       % toate semnalele
%   d = citeste_ltspice_raw('ss_230VAC.raw', {'V(vout)','I(Lpri)'}) % doar acestea
%   d.time         - vectorul timp [s]
%   d.v('V(vout)') - semnalul cu numele dat (containers.Map)
%   d.nume         - lista tuturor numelor de variabile din fisier
%
%   Formatul: antet text UTF-16LE terminat cu "Binary:\n", apoi pentru fiecare
%   punct: timpul ca double (8 octeti) si celelalte variabile ca float (4 octeti),
%   sau toate ca double daca Flags contine "double". Semnalele se citesc direct
%   din fisier (fread cu salt), deci fisierele mari nu se incarca integral.

    fid = fopen(fisier, 'r');
    c = onCleanup(@() fclose(fid));
    cap = fread(fid, 20000, 'uint8=>uint8')';
    cheie = uint8(unicode2native(sprintf('Binary:\n'), 'UTF-16LE'));
    i = strfind(cap, cheie);
    if isempty(i), error('Fisierul %s nu este un .raw binar', fisier); end
    i = i(1);
    antet = native2unicode(cap(1:i-1), 'UTF-16LE');
    off0  = i - 1 + numel(cheie);                 % inceputul datelor binare

    nv  = sscanf(extrage(antet, 'No. Variables:'), '%d');
    np  = sscanf(extrage(antet, 'No. Points:'), '%d');
    dbl = contains(extrage(antet, 'Flags:'), 'double');

    linii = splitlines(extractAfter(antet, sprintf('Variables:\n')));
    nume = cell(nv, 1);
    for k = 1:nv
        p = strsplit(strtrim(linii{k}), sprintf('\t'));
        nume{k} = p{2};
    end
    if nargin < 2, semnale = nume(2:end); end

    if dbl, w = 8*ones(1, nv); tip = repmat({'double'}, 1, nv);
    else,   w = [8, 4*ones(1, nv - 1)]; tip = [{'double'}, repmat({'single'}, 1, nv - 1)];
    end
    rec = sum(w);  ofs = [0, cumsum(w(1:end-1))];

    fseek(fid, off0, 'bof');
    d.time = abs(fread(fid, np, 'double', rec - 8));
    d.nume = nume;
    d.v = containers.Map();
    for s = 1:numel(semnale)
        k = find(strcmpi(nume, semnale{s}), 1);
        if isempty(k), warning('Semnalul %s nu exista in %s', semnale{s}, fisier); continue; end
        fseek(fid, off0 + ofs(k), 'bof');
        x = fread(fid, np, [tip{k} '=>' tip{k}], rec - w(k));
        d.v(semnale{s}) = double(x);
    end
end

function s = extrage(antet, cheie)
    j = strfind(antet, cheie);
    s = strtok(antet(j + numel(cheie):end), newline);
end
