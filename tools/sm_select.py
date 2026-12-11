#!/usr/bin/env python3
"""Pilot word selection for the Sproochmaschinn comparison.
usage: sm_select.py REPO TIER1_TSV TIER2_TSV FIXDICT OUT_TSV WORKDIR
Output columns: word, group (good|bad|tier2), lex_phones (current lex.lex, first pronunciation), alt_phones
(LOD-derived for good, user-dictionary correction for bad, lemma-expected for tier2; '' if none), note."""
import sys, os, re, csv, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ipa_seg import read_lex_ci, read_lex
from g2pfoma import build, apply_down
repo, t1, t2, fixd, out, work = sys.argv[1:7]
os.makedirs(work, exist_ok=True)
lex = read_lex_ci(os.path.join(repo, 'lex.lex'))
orig = {}  # lower -> original spelling (prefer capitalised noun form) for the TTS text
for w in read_lex(os.path.join(repo, 'lex.lex')): orig.setdefault(w.lower(), w)
random.seed(11)
rows = []
# known good: lex == LOD, plain words, 4+ letters
good = [r for r in csv.DictReader(open(t1, encoding='utf8'), delimiter='\t') if r['status'] == 'OK' and re.fullmatch(r'[A-Za-zëéäöüÄÖÜËÉ]{4,14}', r['lemma'])]
for r in random.sample(good, 100):
    rows.append((orig.get(r['lemma'].lower(), r['lemma']), 'good', r['lex_phones'], '', 'lex matches LOD ' + r['lod_ipa']))
# known bad: user dictionary corrections of ordinary words present in the LB part of lex.lex
BAD = 'aart fleeg majoritéit direktioun héije informatioun foyer agestëmmt bäigemaach bäigemaacht fön föne fönen koie koien nogefëllt nogelies pierje pierjen ugebak ugeneelt verënnerlechs cousinen dogg'.split()
xs = {}
for l in open(fixd, encoding='utf8'):
    for m in re.finditer(r'(\S+?):\[([^\]]+)\]', l.split(';')[0]): xs[m.group(1)] = m.group(2)
xfst = build(repo, work, 'x-sampa')
conv = apply_down(xfst, [xs[w] for w in BAD], work)
for w in BAD:
    fix = conv.get(xs[w]) or []
    fixp = ' '.join(fix[0]) if fix else ''
    lp = ' '.join(lex[w][0])
    if fixp and fixp.replace('1', '0') == lp.replace('1', '0'): continue   # same phones: not a phone-level error
    rows.append((orig.get(w, w), 'bad', lp, fixp, 'user dict [' + xs[w] + ']' + ('' if fixp else ' (x-sampa not converted)')))
# tier2 flags, without r-vocalisation boundary changes (huer -> huere is legitimate)
t2r = [r for r in csv.DictReader(open(t2, encoding='utf8'), delimiter='\t')
       if not re.fullmatch(r'(-(uer|ier|er|aer|yer|oer))', r['ops'].strip()) and r['form'] in lex]
for r in random.sample(t2r, 200 - len(rows)):
    rows.append((orig.get(r['form'], r['form']), 'tier2', ' '.join(lex[r['form']][0]), '', f"lemma {r['lemma']} expects {r['expected_prefix']}; ops {r['ops']}"))
with open(out, 'w', encoding='utf8') as f:
    f.write('word\tgroup\tlex_phones\talt_phones\tnote\n')
    for r in rows: f.write('\t'.join(r) + '\n')
from collections import Counter
print(Counter(r[1] for r in rows)); print([r for r in rows if r[1] == 'bad'][:5])
