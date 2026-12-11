#!/usr/bin/env python3
"""Turn a reviewed change list into patches for lex.lex and lex.txt (the spaced-text file that lex.foma compiles).
usage: make_patch.py REPO CHANGES_TSV OUTDIR
CHANGES_TSV columns: line (lex.lex line number), word, current, new.  A line is changed only if it still holds exactly
'word<TAB>current'.  In lex.txt, every block whose word line is the spaced word (exact case or lower case) and whose
phone line equals the current value is changed.  Writes OUTDIR/lex.lex.patch, OUTDIR/lex.txt.patch, OUTDIR/changes.tsv,
and patched copies OUTDIR/lex.lex, OUTDIR/lex.txt (the repository files are not touched)."""
import sys, os, csv, difflib
repo, ch, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
lex = open(os.path.join(repo, 'lex.lex'), encoding='utf8').read().split('\n')
txt = open(os.path.join(repo, 'lex.txt'), encoding='utf8').read().split('\n')
rows = list(csv.DictReader(open(ch, encoding='utf8'), delimiter='\t'))
nlex, ntxt = list(lex), list(txt); report = []
txt_index = {}
for i in range(0, len(txt) - 1, 2): txt_index.setdefault(txt[i], []).append(i)
for r in rows:
    n = int(r['line']); w, cur, new = r['word'], r['current'], r['new']
    ok_lex = lex[n - 1] == f'{w}\t{cur}'
    if ok_lex: nlex[n - 1] = f'{w}\t{new}'
    fmt = lambda p: ' '.join('/' + x for x in p.split())
    hits = 0; other = 0
    for key in {' '.join(w), ' '.join(w.lower())}:
        for i in txt_index.get(key, []):
            if txt[i + 1] == fmt(cur): ntxt[i + 1] = fmt(new); hits += 1
            else: other += 1
    report.append((n, w, cur, new, 'ok' if ok_lex else 'LINE CHANGED - skipped', hits, other))
for name, a, b in (('lex.lex', lex, nlex), ('lex.txt', txt, ntxt)):
    d = difflib.unified_diff([x + '\n' for x in a], [x + '\n' for x in b], f'a/{name}', f'b/{name}', n=1)
    open(os.path.join(out, name + '.patch'), 'w', encoding='utf8').writelines(d)
    open(os.path.join(out, name), 'w', encoding='utf8').write('\n'.join(b))
with open(os.path.join(out, 'changes.tsv'), 'w', encoding='utf8') as f:
    f.write('line\tword\told\tnew\tlex_lex\tlex_txt_blocks_changed\tlex_txt_blocks_other_pron\n')
    for r in report: f.write('\t'.join(map(str, r)) + '\n')
from collections import Counter
print('lex.lex:', Counter(r[4] for r in report), ' lex.txt blocks changed:', sum(r[5] for r in report),
      ' words with no lex.txt block changed:', [r[1] for r in report if r[5] == 0], ' words with other lex.txt prons:', [r[1] for r in report if r[6]])
