#!/usr/bin/env python3
"""Summarise a g2p_lemmas.tsv (from g2pcheck.py): exact matches and counts of selected consonant ops, train/test halves.
usage: opscore.py TSV [TSV2 ...]   (first one is the reference for the delta columns)"""
import sys, csv, zlib
from collections import Counter
OPS = ['s>sh', 'sh>s', 's>z', 'z>s', 'g>zz', 'g>rh', 'zz>g', 'rh>g', 'zh>j', 'zh>g', 'g>zh', 'STRESS']
def load(p):
    rows = list(csv.DictReader(open(p, encoding='utf8'), delimiter='\t'))
    c = Counter(); ex = Counter(); n = Counter()
    for r in rows:
        h = zlib.crc32(r['word'].encode()) % 2
        n[h] += 1; ex[h] += float(r['dist']) == 0
        for o in r['ops'].split(): 
            if o in OPS: c[(h, o)] += 1
    return n, ex, c
base = None
for p in sys.argv[1:]:
    n, ex, c = load(p)
    print(f'== {p.split("/")[-2]}: exact train {100*ex[0]/n[0]:.1f}%  TEST {100*ex[1]/n[1]:.1f}%  (all {100*(ex[0]+ex[1])/(n[0]+n[1]):.2f}%)')
    print('   ' + '  '.join(f'{o}:{c[(0,o)]+c[(1,o)]}' + (f'({c[(0,o)]+c[(1,o)]-base[2][(0,o)]-base[2][(1,o)]:+d})' if base else '') for o in OPS))
    base = base or (n, ex, c)
