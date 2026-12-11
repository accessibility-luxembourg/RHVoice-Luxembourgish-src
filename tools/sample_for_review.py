#!/usr/bin/env python3
"""Build a stratified review list (TSV + word list for RHVoice-test) from tier1/tier2 outputs.
usage: sample_for_review.py TIER1_TSV TIER2_TSV OUT_PREFIX [N_PER_SUFFIX=12] [N_CONTROL=60]
Strata: tier1 DIFF (all), tier1 MISSING (all), tier2 flagged (N per suffix), control = random forms tier2 judged OK.
Needs a human 'verdict' column filled in afterwards (ok / bad / names).
"""
import csv, random, sys
from collections import defaultdict
t1, t2, pre = sys.argv[1:4]
n_suf = int(sys.argv[4]) if len(sys.argv) > 4 else 12
n_ctl = int(sys.argv[5]) if len(sys.argv) > 5 else 60
random.seed(0)
rows = []
r1 = list(csv.DictReader(open(t1, encoding='utf8'), delimiter='\t'))
rows += [('tier1-diff', r['lemma'], r['lex_phones'], r['ops']) for r in r1 if r['status'] == 'DIFF']
rows += [('tier1-missing', r['lemma'], '', r['lod_ipa']) for r in r1 if r['status'] == 'MISSING']
by = defaultdict(list)
for r in csv.DictReader(open(t2, encoding='utf8'), delimiter='\t'): by[r['suffix']].append(r)
for s, lst in by.items():
    for r in random.sample(lst, min(n_suf, len(lst))):
        rows.append((f'tier2-suffix:{s}', r['form'], r['lex_phones'], r['ops']))
with open(pre + '_review.tsv', 'w', encoding='utf8') as f:
    f.write('stratum\tword\tlex_phones\tevidence\tverdict\n')
    for r in rows: f.write('\t'.join(r) + '\t\n')
with open(pre + '_words.txt', 'w', encoding='utf8') as f:
    for r in rows: f.write(r[1] + '\n')
print(len(rows), 'rows ->', pre + '_review.tsv', pre + '_words.txt')
