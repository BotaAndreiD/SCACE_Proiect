#!/usr/bin/env python3
"""Cititor minimal pentru fisiere .raw LTspice (binar, tranzitoriu)."""
import struct, sys

def citeste(fn):
    data = open(fn, 'rb').read()
    key = 'Binary:\n'.encode('utf-16-le')
    i = data.find(key)
    hdr = data[:i].decode('utf-16-le')
    body = data[i + len(key):]
    nv = int(hdr.split('No. Variables:')[1].split('\n')[0])
    npt = int(hdr.split('No. Points:')[1].split('\n')[0])
    flags = hdr.split('Flags:')[1].split('\n')[0]
    names = []
    for l in hdr.split('Variables:\n')[1].strip('\n').split('\n'):
        p = l.split('\t')
        names.append(p[2])
    dbl = 'double' in flags
    rec = 8 * nv if dbl else 8 + 4 * (nv - 1)
    out = {n: [] for n in names}
    for k in range(npt):
        o = k * rec
        if dbl:
            v = struct.unpack_from('<%dd' % nv, body, o)
        else:
            t = struct.unpack_from('<d', body, o)[0]
            v = (t,) + struct.unpack_from('<%df' % (nv - 1), body, o + 8)
        for n, x in zip(names, v):
            out[n].append(x)
    out[names[0]] = [abs(x) for x in out[names[0]]]
    return out

if __name__ == '__main__':
    d = citeste(sys.argv[1])
    t = d['time']
    sig = sys.argv[2:]
    step = max(1, len(t) // 60)
    for k in range(0, len(t), step):
        print('%.4e ' % t[k] + ' '.join('%10.4g' % d[s][k] for s in sig))
