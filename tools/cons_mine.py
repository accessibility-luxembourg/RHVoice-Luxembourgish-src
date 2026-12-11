#!/usr/bin/env python3
"""Mine consonant-letter contexts where the rules disagree with LOD.
usage: cons_mine.py LOD_XML G2P_LEMMAS_TSV LETTER
Uses words with exactly one occurrence of the letter family, so the LOD segment / rule segment pair is unambiguous.
Prints, per context (prev letter, next 2 letters), LOD class vs rule class counts and a train/test split by word hash."""
import sys, re, csv, zlib, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
xml, tsv, L = sys.argv[1:4]
FAM = {'s': dict(letters='szxcçjgß', ipa={'s':'s','z':'z','ʃ':'sh'}, rule={'s':'s','z':'z','sh':'sh'}, own='s'),
       'g': dict(letters='gjxcçszß', ipa={'ɡ':'g','g':'g','ʁ':'rh','ʑ':'zz','ʒ':'zh','ɕ':'zz'}, rule={'g':'g','rh':'rh','zz':'zz','zh':'zh'}, own='g'),
       'j': dict(letters='jgxcçszß', ipa={'j':'j','ʒ':'zh','i̯':'j'}, rule={'j':'j','zh':'zh','i':'i'}, own='j')}[L]
lod = {}
for ev, el in ET.iterparse(xml, events=('end',)):
    if el.tag == 'entry':
        ipa = el.find('ipa'); w = el.find('lemma').text
        if ipa is not None and w and re.fullmatch(r"[a-zëéäöü]+", w.lower()): lod[w.lower()] = ipa.text
        el.clear()
rules = {r['word']: r['rule_phones'].split() for r in csv.DictReader(open(tsv, encoding='utf8'), delimiter='\t')}
rows = []
for w, ipa in lod.items():
    if w not in rules: continue
    fam = [c for c in w if c in FAM['letters']]
    if len(fam) != 1 or fam[0] != FAM['own'] or w.count('sch') or w.count('ng') or w.count('ch') or w.count('ss') or w.count('ts') or w.count('tz'): continue
    li = [FAM['ipa'][c] for c in ipa if c in FAM['ipa']]
    ri = [FAM['rule'][p] for p in (re.sub(r'\d','',x) for x in rules[w]) if p in FAM['rule']]
    if len(li) != 1 or len(ri) != 1: continue
    i = w.index(L); rows.append((w, w[max(0, i-1):i], w[i+1:i+3], li[0], ri[0]))
print(len(rows), 'words;  LOD vs rule overall:', Counter((r[3], r[4]) for r in rows).most_common(8))
def table(keyf, name, minn=12):
    st = defaultdict(Counter)
    for r in rows: st[keyf(r)][(r[3], r[4])] += 1
    print('---', name)
    out = []
    for k, c in st.items():
        n = sum(c.values()); wrong = sum(v for (a, b), v in c.items() if a != b)
        if n >= minn and wrong / n >= .25: out.append((wrong, k, n, c))
    for wrong, k, n, c in sorted(out, reverse=True)[:18]: print(f'  {k!s:12s} n={n:4d} wrong={100*wrong/n:3.0f}%  {dict(c.most_common(3))}')
table(lambda r: ('prev', r[1]), 'by previous letter')
table(lambda r: ('next1', r[2][:1]), 'by next letter')
table(lambda r: ('next2', r[2]), 'by next two letters', 8)
table(lambda r: (r[1], r[2][:1]), 'prev + next', 8)
