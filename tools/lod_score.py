#!/usr/bin/env python3
"""Score candidate pronunciations of an inflected form against the LOD entry recording ('Ballon, Ballonen').
usage: lod_score.py CANDIDATES_TSV REC_DIR OUT_TSV
CANDIDATES_TSV columns: word, entry_id, lemma_phones, variants ('name=phones|name=phones|...').
Each candidate is scored as lemma + form against the whole recording (CTC negative log-likelihood, lower = better fit).
The lemma part is the same for every candidate, so the differences come from the form."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ctcphone import toks, logprobs, nll, greedy
cand, rec, out = sys.argv[1:4]
rows = []
for r in csv.DictReader(open(cand, encoding='utf8'), delimiter='\t'):
    wav = os.path.join(rec, r['entry_id'] + '.wav')
    if not os.path.exists(wav): continue
    lp = logprobs(wav); lem = toks(r['lemma_phones'])
    scores = {}
    for v in r['variants'].split('|'):
        name, ph = v.split('=', 1)
        scores[name] = nll(lp, lem + toks(ph))
    best = min(scores, key=scores.get)
    rows.append({'word': r['word'], 'heard': ' '.join(greedy(lp)), 'best': best,
                 'margin': round(sorted(scores.values())[1] - scores[best], 2) if len(scores) > 1 else '',
                 **{k: round(v, 2) for k, v in scores.items()}})
    print(r['word'], rows[-1], flush=True)
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(out, 'w', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=keys, delimiter='\t', restval=''); w.writeheader(); w.writerows(rows)
