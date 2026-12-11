#!/usr/bin/env python3
"""Phones the voice actually uses for a list of words or sentences (RHVoice-transcribe-sentences, full voice).
usage: transcribe.py RHVOICE_DIR LANGPACK_DIR [LEX_ATT DOWNCASE_ATT [G2P_FST]] < texts (one per line)  ->  text<TAB>phones
With LEX_ATT/DOWNCASE_ATT (foma 'write att' output), lex.fst and downcase.fst are replaced for the run; G2P_FST (an RHVoice
binary .fst) replaces the rules (g2p.fst).
The language pack is restored afterwards. Phones: stressed vowels end in 1, unstressed vowels have no digit."""
import sys, os, shutil, subprocess, tempfile, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rhfst
rhv, pack = sys.argv[1:3]; atts = sys.argv[3:5]; g2p = sys.argv[5] if len(sys.argv) > 5 else None
lang = os.path.join(rhv, 'data', 'languages', 'Luxembourgish')
texts = [l.rstrip('\n') for l in sys.stdin if l.strip()]
def restore():
    shutil.rmtree(lang, ignore_errors=True); shutil.copytree(pack, lang, ignore=shutil.ignore_patterns('.git'))
restore()
if atts:
    rhfst.write(os.path.join(lang, 'lex.fst'), rhfst.from_att(atts[0]))
    rhfst.write(os.path.join(lang, 'downcase.fst'), rhfst.from_att(atts[1]))
if g2p: shutil.copy(g2p, os.path.join(lang, 'g2p.fst'))
tmp = tempfile.mkdtemp()
try:
    out = []
    for i in range(0, len(texts), 200):   # one <speak>, one sentence per text
        chunk = texts[i:i + 200]
        inp, res = os.path.join(tmp, 'in.xml'), os.path.join(tmp, 'out.txt')
        open(inp, 'w', encoding='utf8').write('<speak xml:lang="lb">' + ''.join('<s>' + html.escape(t) + '</s>' for t in chunk) + '</speak>\n')
        subprocess.run([os.path.join(rhv, 'local/bin/RHVoice-transcribe-sentences'), '-s', inp, res], check=True, capture_output=True, cwd=rhv)
        lines = [l.strip() for l in open(res, encoding='utf8') if l.strip()]
        if len(lines) != len(chunk): sys.exit(f'sentence count mismatch: {len(lines)} lines for {len(chunk)} texts')
        out += [' '.join(p for p in l.split() if p != 'pau') for l in lines]
    for t, p in zip(texts, out): print(f'{t}\t{p}')
finally:
    restore(); shutil.rmtree(tmp)
