#!/usr/bin/env python3
"""Add new keys to lex.txt at their sorted position (the repository file is not touched).
usage: add_entries.py REPO ADD_TSV OUTDIR
ADD_TSV columns (header): key, phones. Refuses keys that are already in lex.txt.
Writes OUTDIR/lex.txt and OUTDIR/lex.txt.patch."""
import sys, os, csv, bisect, difflib
repo, add_tsv, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
T = open(os.path.join(repo, 'lex.txt'), encoding='utf8').read().split('\n')
blocks = [[T[i], T[i + 1]] for i in range(0, len(T) - 1, 2)]; tail = T[len(blocks) * 2:]
keys = [b[0] for b in blocks]; have = {k.replace(' ', '') for k in keys}
add = [(r['key'], r['phones']) for r in csv.DictReader(open(add_tsv, encoding='utf8'), delimiter='\t')]
dup = [k for k, _ in add if k in have]
if dup: sys.exit(f'already in lex.txt: {dup}')
ins = {}
for k, p in add: ins.setdefault(bisect.bisect_left(keys, ' '.join(k)), []).append([' '.join(k), ' '.join('/' + x for x in p.split())])
new = []
for i, b in enumerate(blocks + [None]):
    for nb in sorted(ins.get(i, [])): new += nb
    if b: new += b
new += tail
open(os.path.join(out, 'lex.txt'), 'w', encoding='utf8').write('\n'.join(new))
open(os.path.join(out, 'lex.txt.patch'), 'w', encoding='utf8').writelines(
    difflib.unified_diff([x + '\n' for x in T], [x + '\n' for x in new], 'a/lex.txt', 'b/lex.txt', n=1))
print(len(add), 'keys added')
