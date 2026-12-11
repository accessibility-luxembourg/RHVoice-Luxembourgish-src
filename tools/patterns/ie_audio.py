#!/usr/bin/env python3
"""Audio for reviewing the -ie/-ien pattern: RHVoice (Mil) says each word with each candidate pronunciation, by
installing a tiny lexicon (lex.fst) that holds only those words.
usage: [RHV_RATE=80] ie_audio.py RHVOICE_DIR LANGPACK_DIR IE_TSV OUTDIR WORKDIR LEMMA [LEMMA ...]
Writes OUTDIR/<word>_<variant>.wav with variant in current | B (lemma vowel + schwa) | C (lemma vowel only, -ie forms)."""
import sys, os, csv, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rhfst
rhv, pack, tsv, out, work = [os.path.abspath(a) for a in sys.argv[1:6]]; lemmas = sys.argv[6:]
os.makedirs(out, exist_ok=True); os.makedirs(work, exist_ok=True)
rows = [r for r in csv.DictReader(open(tsv, encoding='utf8'), delimiter='\t') if r['lemma'] in lemmas]
lang = os.path.join(rhv, 'data', 'languages', 'Luxembourgish')
shutil.rmtree(lang, ignore_errors=True); shutil.copytree(pack, lang, ignore=shutil.ignore_patterns('.git'))
for n in ('csplit', 'cg2p'): rhfst.write(os.path.join(lang, n + '.fst'), [([], [(0, [])])])
def install(entries):   # entries: {word: phones}
    d = os.path.join(work, 'lexbuild'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    with open(os.path.join(d, 'lex.txt'), 'w', encoding='utf8') as f:
        for w, p in entries.items(): f.write(' '.join(w.lower()) + '\n' + ' '.join('/' + x for x in p.split()) + '\n')
    open(os.path.join(d, 'b.foma'), 'w').write(f'read spaced-text lex.txt\ndefine Lexicon;\nregex Lexicon;\nwrite att {d}/lex.att\n')
    subprocess.run(['foma', '-f', 'b.foma'], cwd=d, check=True, capture_output=True)
    rhfst.write(os.path.join(lang, 'lex.fst'), rhfst.from_att(os.path.join(d, 'lex.att')))
def say(word, wav):
    # some capitalised words fail in RHVoice ('Vaccine': "Unknown phoneme: V"); retry in lower case
    for w in (word, word.lower()):
        t = os.path.join(work, 'w.txt'); open(t, 'w', encoding='utf8').write(w + '\n')
        r = subprocess.run([os.path.join(rhv, 'local/bin/RHVoice-test'), '-p', 'Mil', '-r', os.environ.get('RHV_RATE', '80'), '-i', t, '-o', wav], capture_output=True, cwd=rhv)
        if r.returncode == 0: return
    raise RuntimeError(f'RHVoice failed on {word}: {r.stderr.decode(errors="replace")}')
for variant, col in (('current', 'current'), ('B', 'proposed_B'), ('C', 'proposed_C')):
    entries = {r['word']: r[col] for r in rows}
    for r in rows: entries[r['lemma']] = r['lemma_phones']
    install(entries)
    for r in rows:
        if variant == 'C' and r['proposed_C'] == r['proposed_B']: continue   # identical to B
        say(r['word'], os.path.join(out, f"{r['word']}_{variant}.wav"))
    if variant == 'current':
        for L in lemmas: say(L, os.path.join(out, f'{L}_lemma.wav'))
print(len(rows), 'forms')
