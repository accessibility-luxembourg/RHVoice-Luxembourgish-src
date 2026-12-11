#!/usr/bin/env python3
"""Pattern '-ie' / '-ien': plural (and n-dropped plural) of nouns ending in -i (Profi -> Profien, Profie).
lex.lex mostly gives these forms the one-syllable diphthong 'ie' (Profien = p r oo1 f ie0 n), losing the lemma's [i].

usage: ie_plural.py REPO LOD_XML OUT_TSV
Lists every Luxembourgish lex.lex entry (lines before '# German words') of the form  LEMMA+en / LEMMA+e  where LEMMA is
also in lex.lex and ends in the vowel i/ii (not a diphthong), and whose pronunciation ends in 'ie (n)'.
Proposals: en-forms -> lemma vowel + 'ax0 n'  (Sproochmaschinn reference: [i: @ n]);
           e-forms  -> option B: lemma vowel + 'ax0' (analogy with -ien), option C: lemma vowel only (Sproochmaschinn: [i]).
Columns: line, word, current, proposed_B, proposed_C, lemma, lemma_phones, lod_plural (LOD lists LEMMA+en as plural),
         stem_ok (form = lemma phones up to the final vowel, stress ignored), word_is_lod_lemma."""
import sys, os, re, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ipa_seg import LB_END_MARKER
repo, xml, out = sys.argv[1:4]
lines = open(os.path.join(repo, 'lex.lex'), encoding='utf8').read().split('\n')
entries = []; lexci = {}
for n, l in enumerate(lines, 1):
    if l.startswith(LB_END_MARKER): break
    if l.startswith('#') or '\t' not in l: continue
    w, p = l.split('\t', 1); ph = p.split()
    entries.append((n, w, ph)); lexci.setdefault(w.lower(), ph)
plural = {}; lodlemma = {}
for ev, el in ET.iterparse(xml, events=('end',)):
    if el.tag == 'entry':
        w = el.find('lemma').text
        if w:
            plural[w.lower()] = {f.text.lower() for f in el.iter('form') if f.text}
            lodlemma[w.lower()] = el.find('ipa') is not None
        el.clear()
base = lambda p: re.sub(r'\d$', '', p)
rows = []
for n, w, ph in entries:
    lw = w.lower()
    for suf in ('en', 'e'):
        L = lw[:-len(suf)]
        if not lw.endswith('i' + suf) or L not in lexci: continue
        lp = lexci[L]
        if base(lp[-1]) not in ('i', 'ii'): continue            # lemma must end in plain i / ii
        tail = ['ie', 'n'] if suf == 'en' else ['ie']
        if [base(x) for x in ph[-len(tail):]] != tail: continue  # current form must end in the diphthong
        stem = ph[:-len(tail)]
        stem_ok = [base(x) for x in stem] == [base(x) for x in lp[:-1]]
        v = lp[-1][:-1] + ph[-len(tail)][-1]                     # lemma vowel, keep the form's stress digit
        if suf == 'en': B = C = stem + [v, 'ax0', 'n']
        else: B, C = stem + [v, 'ax0'], stem + [v]
        rows.append((n, w, ' '.join(ph), ' '.join(B), ' '.join(C), L, ' '.join(lp),
                     'yes' if (L + 'en') in plural.get(L, set()) else 'no', 'yes' if stem_ok else 'NO', 'yes' if lodlemma.get(lw) else 'no'))
        break
with open(out, 'w', encoding='utf8') as f:
    f.write('line\tword\tcurrent\tproposed_B\tproposed_C\tlemma\tlemma_phones\tlod_plural\tstem_ok\tword_is_lod_lemma\n')
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
from collections import Counter
print(len(rows), 'entries;', Counter(('-ien' if r[1].lower().endswith('en') else '-ie') for r in rows),
      'lod_plural', Counter(r[7] for r in rows), 'stem_ok', Counter(r[8] for r in rows), 'word_is_lod_lemma', Counter(r[9] for r in rows))
