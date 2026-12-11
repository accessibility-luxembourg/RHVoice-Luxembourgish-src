#!/usr/bin/env python3
"""Approach 1: run the RULES-ONLY G2P on LOD lemmas and compare with LOD IPA.
usage: g2pcheck.py REPO LOD_XML OUTDIR
Writes OUTDIR/g2p_lemmas.tsv and prints the most frequent error ops (systematic rule problems)."""
import sys, os, re, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
from lodcheck import compare
from g2pfoma import build, apply_down

repo, xml, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
fst = build(repo, out)
lem = {}
for ev, el in ET.iterparse(xml, events=('end',)):
    if el.tag == 'entry':
        ipa = el.find('ipa'); w = el.find('lemma').text
        if ipa is not None and w and re.fullmatch(r"[A-Za-zëéäöüÄËÉÖÜ]+", w): lem.setdefault(w.lower(), ipa.text)
        el.clear()
words = sorted(lem); res = apply_down(fst, words, out)
ops = Counter(); rows = []; nores = 0
for w in words:
    prons = res.get(w) or []
    if not prons: nores += 1; rows.append((9, w, lem[w], '', 'NO-OUTPUT')); continue
    best, unk = compare(lem[w], prons)
    d, o, sf, p = best
    rows.append((d, w, lem[w], ' '.join(p), ' '.join(o) + (' STRESS' if sf else '')))
    for x in o: ops[x] += 1
    if sf: ops['STRESS'] += 1
rows.sort(key=lambda r: (-r[0], r[1]))
with open(os.path.join(out, 'g2p_lemmas.tsv'), 'w', encoding='utf8') as f:
    f.write('dist\tword\tlod_ipa\trule_phones\tops\n')
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
n = len(rows); ex = sum(1 for r in rows if r[0] == 0); ok1 = sum(1 for r in rows if r[0] < 1)
print(f'{n} lemmas: exact {ex} ({100*ex/n:.1f}%), dist<1 {ok1} ({100*ok1/n:.1f}%), no output {nores}')
print('top ops:', ops.most_common(40))
