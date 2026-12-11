#!/usr/bin/env python3
"""Pattern 'ü lost': an inflected/derived form has u/uu where its lemma has y/yy (procureur -> procureuren).
usage: u_umlaut.py REPO LOD_XML OUT_TSV
Lemma = a LOD lemma present in the Luxembourgish part of lex.lex; form = lemma + inflection ending (or lemma minus final -e
+ ending). The lemma's lex.lex pronunciation is aligned with the form's (semi-global: lemma must match a prefix of the form).
A form is a candidate when the alignment has y/yy -> u/uu substitutions and nothing else apart from stress/length and
r-vocalisation. Proposed fix: put the lemma's vowel back (keeping the form's stress digit)."""
import sys, os, re, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ipa_seg import LB_END_MARKER
repo, xml, out = sys.argv[1:4]
ENDINGS = ['en', 'e', 'er', 'es', 'em', 'n', 's', 't', 'ten', 'te', 'st', 'nen', 'ne', 'ner', 'ech', 'esch', 'eg', 'ung', 'ungen', 'chen', 'in', 'innen', 'ist', 'isten', 'ismus']
lines = open(os.path.join(repo, 'lex.lex'), encoding='utf8').read().split('\n')
ent = []; ci = {}
for n, l in enumerate(lines, 1):
    if l.startswith(LB_END_MARKER): break
    if l.startswith('#') or '\t' not in l: continue
    w, p = l.split('\t', 1); ent.append((n, w, p.split())); ci.setdefault(w.lower(), p.split())
lod = set()
for ev, el in ET.iterparse(xml, events=('end',)):
    if el.tag == 'entry':
        w = el.find('lemma').text
        if w and el.find('ipa') is not None: lod.add(w.lower())
        el.clear()
b = lambda p: re.sub(r'\d$', '', p)
SAME = [{'u', 'uu'}, {'y', 'yy'}, {'o', 'oo'}, {'a', 'aa'}, {'i', 'ii'}, {'e', 'ee'}, {'ae', 'aae'}, {'r', 'rh'}, {'t', 'd'}, {'s', 'z'}, {'f', 'v'}, {'k', 'g'}, {'ch', 'zz'}]
def cost(x, y):
    if x == y: return 0
    if {x, y} <= {'y', 'yy', 'u', 'uu'}: return .5
    if any(x in s and y in s for s in SAME): return .1
    return 1
def align(e, g):   # e: lemma bases, g: form bases. Returns (cost, pairs i->j) for best prefix of g
    n, m = len(e), len(g); D = [[0.0]*(m+1) for _ in range(n+1)]
    for i in range(1, n+1): D[i][0] = i
    for j in range(1, m+1): D[0][j] = j
    for i in range(1, n+1):
        for j in range(1, m+1):
            D[i][j] = min(D[i-1][j] + 1, D[i][j-1] + 1, D[i-1][j-1] + cost(e[i-1], g[j-1]))
    j = min(range(m+1), key=lambda j: (D[n][j], -j)); c = D[n][j]; i = n; pairs = {}; ops = []
    while i and j:
        if abs(D[i][j] - D[i-1][j-1] - cost(e[i-1], g[j-1])) < 1e-9:
            pairs[i-1] = j-1
            if e[i-1] != g[j-1]: ops.append(f'{e[i-1]}>{g[j-1]}')
            i -= 1; j -= 1
        elif abs(D[i][j] - D[i-1][j] - 1) < 1e-9: ops.append(f'-{e[i-1]}'); i -= 1
        else: ops.append(f'+{g[j-1]}'); j -= 1
    if i: ops += [f'-{x}' for x in e[:i]]
    return c, pairs, ops
rows = []
for n, w, ph in ent:
    lw = w.lower()
    if lw in lod: continue
    cand = None
    for k in range(len(lw) - 1, 2, -1):
        stem, end = lw[:k], lw[k:]
        if end in ENDINGS:
            if stem in lod and stem in ci: cand = (stem, end); break
            if stem + 'e' in lod and stem + 'e' in ci: cand = (stem + 'e', '~' + end); break
    if not cand: continue
    L, end = cand; lp = ci[L]
    if not any(b(x) in ('y', 'yy') for x in lp): continue
    e = [b(x) for x in lp]; g = [b(x) for x in ph]
    if end.startswith('~') and e[-1] == 'ax': e = e[:-1]
    c, pairs, ops = align(e, g)
    lost = [(i, j) for i, j in pairs.items() if e[i] in ('y', 'yy') and g[j] in ('u', 'uu')]
    if not lost: continue
    other = [o for o in ops if not re.fullmatch(r'(yy?>uu?|uu?>yy?|[a-z]+>[a-z]+)', o) or o.split('>')[0] != o.split('>')[-1] and not any({o.split('>')[0], o.split('>')[-1]} <= s for s in SAME + [{'y', 'yy', 'u', 'uu'}])]
    new = list(ph)
    for i, j in lost: new[j] = e[i] + (ph[j][-1] if ph[j][-1].isdigit() else '')
    # keep the form's vowel length if the lemma vowel is long but the form's was short, and vice versa: use the lemma's
    rows.append((n, w, ' '.join(ph), ' '.join(new), L, ' '.join(lp), end, ' '.join(ops), 'clean' if not other else 'other-diffs: ' + ' '.join(other)))
with open(out, 'w', encoding='utf8') as f:
    f.write('line\tword\tcurrent\tproposed\tlemma\tlemma_phones\tending\talign_ops\tstatus\n')
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
from collections import Counter
print(len(rows), 'candidates;', Counter(r[8].split(':')[0] for r in rows), Counter(r[6] for r in rows).most_common(10))
