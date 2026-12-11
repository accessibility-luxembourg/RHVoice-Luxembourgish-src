#!/usr/bin/env python3
"""Luxembourgish words of lex.lex that are missing from lex.txt (the voice falls back to the rules), and the other
forms of their paradigms.
usage: missing_words.py REPO LOD_PKL MISSING_TSV OUT_TSV
MISSING_TSV: tools/reports/lexlex_missing_in_lextxt_rules_differ.tsv (column 'word').
For each missing word the pronunciation is derived from the LOD lemma (paradigm.py) and compared with the lex.lex
candidates (most missing words have several, conflicting pronunciations in lex.lex):
  confirmed  the derived pronunciation is one of the lex.lex candidates
  inferred   derived, but none of the lex.lex candidates has it
  ambiguous  several derived pronunciations (homographs) match lex.lex candidates
  manual     no derivation (irregular form, no LOD lemma); lex.lex candidates are listed
Variants: every form of the same lemma found in lex.lex (Luxembourgish part) or in LOD (plural, n-rule form,
past participle), compared with lex.txt:
  variant_missing  not in lex.txt -> added with the derived pronunciation
  variant_differs  lex.txt has another pronunciation (listed for review, not changed)
  (variant_ok forms are not written)
  english          the word is in enwords.txt (also an English word, handled by switching to the English voice):
                   never added
"""
import sys, os, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import Lod
repo, pkl, miss_tsv, out = sys.argv[1:5]
L = Lod(pkl)
lines = open(os.path.join(repo, 'lex.lex'), encoding='utf8').read().split('\n')
end = next(i for i, l in enumerate(lines) if l.startswith('# German words'))
cand = collections.defaultdict(list); lbwords = []
for i, l in enumerate(lines):
    if '\t' in l and not l.startswith('#'):
        w, p = l.split('\t', 1)
        cand[w.lower()].append(p)
        if i < end: lbwords.append((i + 1, w))
t = open(os.path.join(repo, 'lex.txt'), encoding='utf8').read().split('\n')
T = {t[i].replace(' ', ''): t[i + 1].replace('/', '') for i in range(0, len(t) - 1, 2)}
def txt(w): return T.get(w, T.get(w.lower()))

missing = [r['word'] for r in csv.DictReader(open(miss_tsv, encoding='utf8'), delimiter='\t')]
mset = set(missing)
rows = []; homes = set()
for w in missing:
    cs = list(dict.fromkeys(cand[w.lower()]))
    d = L.derive(w)
    match = [x for x in d if x[2] in cs]
    if not d: st, ph, home, kind = 'manual', '', '', ''
    elif len({x[2] for x in match}) == 1: st, (home, kind, ph) = 'confirmed', match[0]
    elif len({x[2] for x in match}) > 1: st, home, kind, ph = 'ambiguous', ' / '.join(x[0] for x in match), match[0][1], ' / '.join(x[2] for x in match)
    elif len({x[2] for x in d}) == 1: st, (home, kind, ph) = 'inferred', d[0]
    else: st, home, kind, ph = 'ambiguous', ' / '.join(x[0] for x in d), d[0][1], ' / '.join(x[2] for x in d)
    for x in d: homes.add(x[0])
    rows.append((st, w, kind, home, ph, ' | '.join(cs), ''))

# variants: forms of the same lemmas
forms = collections.defaultdict(set)
for ln, w in lbwords:
    if w in mset: continue
    for x in L.derive(w):
        if x[0] in homes: forms[w].add(x)
for h in homes:
    for e in L.lem.get(h, []):
        for f, nr in e['plural']:
            for v in (f, nr):
                if v and v not in mset:
                    for x in L.derive(v):
                        if x[0] == h: forms[v].add(x)
        for v in e['pp'] + ([e['nrule']] if e['nrule'] else []):
            if v and v not in mset:
                for x in L.derive(v):
                    if x[0] == h: forms[v].add(x)
en = {l.strip().lower() for l in open(os.path.join(repo, 'enwords.txt'), encoding='utf8') if l.strip()}
rows = [('english',) + r[1:] if r[1].lower() in en else r for r in rows]
for v, xs in sorted(forms.items()):
    xs = sorted(xs); cur = txt(v)
    if cur is not None and any(x[2] == cur for x in xs): continue
    st = 'variant_missing' if cur is None else 'variant_differs'
    if v.lower() in en: st = 'english'
    rows.append((st, v, xs[0][1], ' / '.join(sorted({x[0] for x in xs})), ' / '.join(sorted({x[2] for x in xs})),
                 ' | '.join(dict.fromkeys(cand[v.lower()])), cur or ''))
with open(out, 'w', encoding='utf8') as f:
    f.write('status\tword\tkind\tlemma\tproposed\tlex_lex\tlex_txt\n')
    for r in rows: f.write('\t'.join(r) + '\n')
print(collections.Counter(r[0] for r in rows))
