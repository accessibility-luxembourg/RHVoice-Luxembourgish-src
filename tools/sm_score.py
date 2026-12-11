#!/usr/bin/env python3
"""Score lex.lex pronunciations against reference audio (e.g. Sproochmaschinn TTS) with a multilingual phoneme CTC model
(facebook/wav2vec2-xlsr-53-espeak-cv-ft).  Run with a Python that has torch + transformers.

usage: sm_score.py WORDS_TSV AUDIO_DIR OUT_TSV
For each word:  nll_lex   = -log P(lex phones | audio)          (CTC, all alignments)
                nll_free  = -log P(greedy decoded phones | audio)
                gap       = (nll_lex - nll_free) / #phones      -> how badly the lexicon entry fits the audio
                best_edit = the single substitution/deletion that lowers nll_lex the most, and its gain (nats)
                nll_alt   = same for the alternative pronunciation (user-dict correction), if given
"""
import sys, os, csv, math
words_tsv, audio_dir, out_tsv = sys.argv[1:4]
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from ctcphone import *
idx = {}
for r in csv.reader(open(os.path.join(audio_dir, 'index.tsv'), encoding='utf8'), delimiter='\t'):
    if len(r) > 4 and r[4] == 'ok': idx[r[1]] = os.path.join(audio_dir, r[0] + '.wav')
rows = []
for r in csv.DictReader(open(words_tsv, encoding='utf8'), delimiter='\t'):
    w = r['word']
    if w not in idx: continue
    lp = logprobs(idx[w]); seq = toks(r['lex_phones']); free = greedy(lp)
    nl, nf = nll(lp, seq), nll(lp, free)
    edits = []
    for i, t in enumerate(seq):
        for alt in sorted(ALT.get(t, ())) + [None]:
            cand = seq[:i] + ([alt] if alt else []) + seq[i+1:]
            g = nl - nll(lp, cand)
            if g > 0: edits.append((g, f'{t}>{alt or "∅"}@{i}'))
    edits.sort(reverse=True)
    # keep the best edit per position (top 5 positions)
    seen = set(); top = []
    for g, e in edits:
        pos = e.split('@')[1]
        if pos in seen: continue
        seen.add(pos); top.append((g, e))
        if len(top) == 5: break
    best = top[0] if top else (0.0, '')
    na = nll(lp, toks(r['alt_phones'])) if r['alt_phones'] else float('nan')
    rows.append({'word': w, 'group': r['group'], 'lex_ipa': ' '.join(seq), 'heard': ' '.join(free), 'nll_lex': round(nl, 2), 'nll_free': round(nf, 2),
                 'gap': round((nl - nf) / max(1, len(seq)), 3), 'best_edit': best[1], 'edit_gain': round(best[0], 2), 'edits': ';'.join(f'{e}:{g:.2f}' for g, e in top),
                 'alt_ipa': ' '.join(toks(r['alt_phones'])) if r['alt_phones'] else '', 'nll_alt': round(na, 2) if na == na else '',
                 'note': r['note']})
    print(w, rows[-1]['gap'], rows[-1]['best_edit'], rows[-1]['edit_gain'], flush=True)
with open(out_tsv, 'w', encoding='utf8') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter='\t'); wr.writeheader(); wr.writerows(rows)
