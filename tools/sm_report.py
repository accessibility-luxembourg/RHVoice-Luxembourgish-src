#!/usr/bin/env python3
"""Pilot report: does scoring against reference audio separate known-good from known-bad lexicon entries?
usage: sm_report.py SCORE_TSV [BIAS_FRACTION=0.08]
An edit type (e.g. 'æi>aɪ') that is the best non-trivial edit for >= BIAS_FRACTION of the known-good words is treated as a
systematic recogniser/voice bias and ignored. Each word's 'clean gain' = gain of its best non-bias edit."""
import sys, csv, re
from collections import Counter, defaultdict
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf8'), delimiter='\t'))
bias_frac = float(sys.argv[2]) if len(sys.argv) > 2 else 0.08
etype = lambda e: e.split('@')[0]
def parse(r): return [(etype(x.split(':')[0]), float(x.split(':')[1]), x.split(':')[0]) for x in r['edits'].split(';') if x]
good = [r for r in rows if r['group'] == 'good']
# bias = edit types appearing with gain > 2 in many good words
cnt = Counter()
for r in good:
    for t in {t for t, g, _ in parse(r) if g > 2}: cnt[t] += 1
bias = {t for t, c in cnt.items() if c >= bias_frac * len(good)}
print(f'{len(rows)} words scored; groups', dict(Counter(r["group"] for r in rows)))
print('bias edit types (frequent on known-good entries):', sorted(bias, key=lambda t: -cnt[t]), {t: cnt[t] for t in bias})
for r in rows:
    clean = [(g, e) for t, g, e in parse(r) if t not in bias]
    r['clean_gain'] = clean[0][0] if clean else 0.0; r['clean_edit'] = clean[0][1] if clean else ''
def q(v, p): v = sorted(v); return v[min(len(v)-1, int(p*len(v)))] if v else float('nan')
for k in ('gap', 'edit_gain', 'clean_gain'):
    print(f'--- {k}')
    for grp in ('good', 'bad', 'tier2'):
        v = [float(r[k]) for r in rows if r['group'] == grp]
        if v: print(f'  {grp:6s} n={len(v):3d}  median={q(v,.5):.2f}  p75={q(v,.75):.2f}  p90={q(v,.9):.2f}')
def auc(pos, neg):
    s = 0
    for p in pos:
        for n in neg: s += 1 if p > n else .5 if p == n else 0
    return s / (len(pos) * len(neg)) if pos and neg else float('nan')
for k in ('gap', 'clean_gain'):
    print(f'AUC good-vs-bad on {k}: {auc([float(r[k]) for r in rows if r["group"]=="bad"], [float(r[k]) for r in good]):.2f}  (0.5 = no separation, 1 = perfect)')
# threshold at 10% false positives on known-good
th = q([float(r['clean_gain']) for r in good], .9)
for grp in ('good', 'bad', 'tier2'):
    g = [r for r in rows if r['group'] == grp]
    print(f'flag rate at clean_gain > {th:.2f} (10% of good):  {grp:6s} {sum(float(r["clean_gain"]) > th for r in g)}/{len(g)}')
bad = [r for r in rows if r['group'] == 'bad' and r['nll_alt'] != '']
print(f'known-bad: user correction fits the reference audio better than lex.lex in {sum(float(r["nll_alt"]) < float(r["nll_lex"]) for r in bad)}/{len(bad)} words')
print('\nknown-bad details:'); 
for r in bad: print(f"  {r['word']:14s} lex[{r['lex_ipa']}] fix[{r['alt_ipa']}] heard[{r['heard']}] nll lex {r['nll_lex']} fix {r['nll_alt']}  clean edit {r['clean_edit']} {r['clean_gain']:.1f}")
print('\ntop tier2 flags:')
for r in sorted([r for r in rows if r['group'] == 'tier2'], key=lambda r: -r['clean_gain'])[:20]:
    print(f"  {r['word']:16s} {r['clean_gain']:5.1f} {r['clean_edit']:12s} lex[{r['lex_ipa']}] heard[{r['heard']}]  ({r['note'][:60]})")
print('\nworst known-good (false positives):')
for r in sorted(good, key=lambda r: -r['clean_gain'])[:10]:
    print(f"  {r['word']:16s} {r['clean_gain']:5.1f} {r['clean_edit']:12s} lex[{r['lex_ipa']}] heard[{r['heard']}]")
