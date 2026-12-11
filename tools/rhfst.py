"""Read/write RHVoice's binary .fst format (big-endian), see RHVoice src/core/fst.cpp.
layout: [uint16 nsym, (uint8 len, bytes)*] [uint32 nstates, (uint8 final, uint32 narcs, (uint32 target, uint16 isym, uint16 osym)*)*]
        [optional: uint8 nparts, then more (symbols, states) parts]. Symbol ids start at 2 (0 = epsilon, 1 = unknown/identity)."""
import struct

def read(path):
    d = open(path, 'rb').read(); p = 0
    def part(p):
        (n,) = struct.unpack_from('>H', d, p); p += 2; syms = []
        for _ in range(n):
            l = d[p]; p += 1; syms.append(d[p:p+l].decode('utf8')); p += l
        (ns,) = struct.unpack_from('>I', d, p); p += 4; states = []
        for _ in range(ns):
            fin = d[p]; (na,) = struct.unpack_from('>I', d, p+1); p += 5
            arcs = [struct.unpack_from('>IHH', d, p + 8*i) for i in range(na)]; p += 8*na
            states.append((fin, arcs))
        return (syms, states), p
    parts = []; pt, p = part(0); parts.append(pt)
    if p < len(d):
        n = d[p]; p += 1
        for _ in range(n):
            pt, p = part(p); parts.append(pt)
    return parts

def write(path, parts):
    out = bytearray()
    def wpart(syms, states):
        out.extend(struct.pack('>H', len(syms)))
        for s in syms:
            b = s.encode('utf8'); out.append(len(b)); out.extend(b)
        out.extend(struct.pack('>I', len(states)))
        for fin, arcs in states:
            out.append(fin); out.extend(struct.pack('>I', len(arcs)))
            for t, i, o in arcs: out.extend(struct.pack('>IHH', t, i, o))
    wpart(*parts[0])
    if len(parts) > 1:
        out.append(len(parts) - 1)
        for pt in parts[1:]: wpart(*pt)
    open(path, 'wb').write(bytes(out))

def from_att(att_path):
    """Convert a foma 'write att' file to RHVoice fst parts. Symbols are numbered in order of first use
    (epsilon @0@ -> 0); arcs of each state are sorted by input symbol (stable); state 0 is the start state."""
    ids = {}; syms = []; arcs = {}; finals = set(); order = []
    def sid(s):
        if s == '@0@': return 0
        if s not in ids: ids[s] = len(syms) + 2; syms.append(s)
        return ids[s]
    for line in open(att_path, encoding='utf8'):
        f = line.rstrip('\n').split('\t')
        if len(f) == 1 and f[0] == '': continue
        a = int(f[0])
        for x in (a,) + ((int(f[1]),) if len(f) >= 4 else ()):
            if x not in arcs: arcs[x] = []; order.append(x)
        if len(f) >= 4: arcs[a].append((int(f[1]), sid(f[2]), sid(f[3])))
        else: finals.add(a)
    # keep the original state numbering (foma numbers the start state 0)
    n = max(order) + 1
    states = []
    for s in range(n):
        al = sorted(arcs.get(s, []), key=lambda t: t[1])
        states.append((1 if s in finals else 0, al))
    return [(syms, states)]
