#!/usr/bin/env python3
"""Approaches 1+2: simulate unknown words. Hold out a random fraction of LOD lemmas (and their inflected forms)
from lex.txt / heads.txt / mods.txt, rebuild the compound splitter, run the real fallback chain
(compound split+g2p, else rules-only g2p) and score against LOD IPA.

usage: heldout.py REPO LOD_XML OUTDIR [FRACTION=0.1] [SEED=0]
Outputs OUTDIR/heldout.tsv (path, distance, ops per word) and prints accuracy per path + top error ops."""
import sys, os, re, random, shutil, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
from lodcheck import compare
from g2pfoma import build, apply_down

repo, xml, out = sys.argv[1:4]
frac = float(sys.argv[4]) if len(sys.argv) > 4 else 0.1
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 0
os.makedirs(out, exist_ok=True)

lem = {}
for ev, el in ET.iterparse(xml, events=('end',)):
    if el.tag == 'entry':
        ipa = el.find('ipa'); w = el.find('lemma').text
        if ipa is not None and w and re.fullmatch(r"[a-zëéäöü]+", w.lower()): lem.setdefault(w.lower(), ipa.text)
        el.clear()

# lexicon words (spaced text, 2 lines per entry)
lexl = open(os.path.join(repo, 'lex.txt'), encoding='utf8').read().split('\n')
entries = [(''.join(lexl[i].split()), lexl[i], lexl[i+1]) for i in range(0, len(lexl)-1, 2)]
known = {w.lower() for w, _, _ in entries}
cands = sorted(w for w in lem if w in known and len(w) >= 4)
random.seed(seed); held = set(random.sample(cands, int(len(cands) * frac)))

def is_held(w):
    w = w.lower()
    if w in held: return True
    return any(w.startswith(h) and len(w) - len(h) <= 4 for h in (w[:n] for n in range(len(w)-1, 3, -1)) if h in held)

tmp = os.path.join(out, 'repo'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for f in os.listdir(repo):
    if f.endswith('.foma') or f.endswith('.tree'): os.symlink(os.path.abspath(os.path.join(repo, f)), os.path.join(tmp, f))
with open(os.path.join(tmp, 'lex.txt'), 'w', encoding='utf8') as f:
    for w, a, b in entries:
        if not is_held(w): f.write(a + '\n' + b + '\n')
for name in ('heads.txt', 'mods.txt'):
    with open(os.path.join(tmp, name), 'w', encoding='utf8') as f:
        for l in open(os.path.join(repo, name), encoding='utf8'):
            if not is_held(l.strip()): f.write(l)

cfst = build(tmp, out, 'compounds', tail='regex SplitCompound .o. CompoundG2p ;')
gfst = build(tmp, out, 'g2p')
words = sorted(held)
rc = apply_down(cfst, words, out); rg = apply_down(gfst, words, out)
rows = []; ops = {'compound': Counter(), 'rules': Counter()}
for w in words:
    path, prons = ('compound', rc.get(w)) if rc.get(w) else ('rules', rg.get(w))
    if not prons: rows.append(('none', 9, w, lem[w], '', '')); continue
    d, o, sf, p = compare(lem[w], prons)[0]
    rows.append((path, round(d, 2), w, lem[w], ' '.join(p), ' '.join(o) + (' STRESS' if sf else '')))
    ops[path].update(o + (['STRESS'] if sf else []))
rows.sort(key=lambda r: (-r[1], r[2]))
with open(os.path.join(out, 'heldout.tsv'), 'w', encoding='utf8') as f:
    f.write('path\tdist\tword\tlod_ipa\tphones\tops\n')
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
for path in ('compound', 'rules'):
    rr = [r for r in rows if r[0] == path]
    if not rr: continue
    ex = sum(r[1] == 0 for r in rr); ok = sum(r[1] < 1 for r in rr)
    print(f'{path:9s} n={len(rr):5d} exact={100*ex/len(rr):.1f}% dist<1={100*ok/len(rr):.1f}% mean dist={sum(r[1] for r in rr)/len(rr):.2f}')
    print('   top ops:', ops[path].most_common(15))
