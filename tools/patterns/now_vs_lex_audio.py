#!/usr/bin/env python3
"""Audio for checking words where the voice does not use the lex.lex pronunciation.
usage: [RHV_RATE=65] now_vs_lex_audio.py RHVOICE_DIR LANGPACK_DIR WORDS_TSV OUTDIR WORKDIR
WORDS_TSV columns (no header): category, word, line, lex.lex phones ('a | b' when there are several), ...
Writes OUTDIR/<word>_now.wav (<word>_capital / <word>_lowercase when two words differ only by case) (the full shipped language pack, i.e. what the voice says today) and
OUTDIR/<word>_lex<N>.wav for each lex.lex pronunciation (a tiny lexicon holding only these words).
The language pack is restored at the end."""
import sys, os, csv, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rhfst
rhv, pack, tsv, out, work = [os.path.abspath(a) for a in sys.argv[1:6]]
os.makedirs(out, exist_ok=True); os.makedirs(work, exist_ok=True)
rows = [(r[1], r[3].split(' | ')) for r in csv.reader(open(tsv, encoding='utf8'), delimiter='\t')]
lang = os.path.join(rhv, 'data', 'languages', 'Luxembourgish')
# file names must stay distinct on case-insensitive file systems (macOS): Moule / moule
_lc = {}
for w, _ in rows: _lc.setdefault(w.lower(), set()).add(w)
def fname(w):
    if len(_lc[w.lower()]) < 2: return w
    return w + ('_capital' if w[:1].isupper() else '_lowercase')
def restore():
    shutil.rmtree(lang, ignore_errors=True); shutil.copytree(pack, lang, ignore=shutil.ignore_patterns('.git'))
def say(word, wav):
    # some capitalised words fail with the tiny lexicon ("Unknown phoneme"); retry in lower case
    for w in (word, word.lower()):
        t = os.path.join(work, 'w.txt'); open(t, 'w', encoding='utf8').write(w + '\n')
        r = subprocess.run([os.path.join(rhv, 'local/bin/RHVoice-test'), '-p', 'Mil', '-r', os.environ.get('RHV_RATE', '65'),
                            '-i', t, '-o', wav], capture_output=True, cwd=rhv)
        if r.returncode == 0: return
    raise RuntimeError(f'RHVoice failed on {word}: {r.stderr.decode(errors="replace")}')
def install(entries):
    d = os.path.join(work, 'lexbuild'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    with open(os.path.join(d, 'lex.txt'), 'w', encoding='utf8') as f:
        for w, p in entries.items(): f.write(' '.join(w) + '\n' + ' '.join('/' + x for x in p.split()) + '\n')
    open(os.path.join(d, 'b.foma'), 'w').write(f'read spaced-text lex.txt\ndefine Lexicon;\nregex Lexicon;\nwrite att {d}/lex.att\n')
    subprocess.run(['foma', '-f', 'b.foma'], cwd=d, check=True, capture_output=True)
    rhfst.write(os.path.join(lang, 'lex.fst'), rhfst.from_att(os.path.join(d, 'lex.att')))
restore()
for w, _ in rows: say(w, os.path.join(out, f'{fname(w)}_now.wav'))
for n in sorted({i for _, ps in rows for i in range(len(ps))}):
    for n2 in ('csplit', 'cg2p'): rhfst.write(os.path.join(lang, n2 + '.fst'), [([], [(0, [])])])
    entries = {}
    for w, ps in rows:
        if n < len(ps): entries[w] = ps[n]; entries[w.lower()] = ps[n]
    install(entries)
    for w, ps in rows:
        if n < len(ps): say(w, os.path.join(out, f'{fname(w)}_lex{n + 1}.wav'))
restore()
print(len(rows), 'words')
