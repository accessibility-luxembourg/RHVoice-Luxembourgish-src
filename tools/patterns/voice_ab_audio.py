#!/usr/bin/env python3
"""Before/after audio with the full voice: each text is said with the current lexicon and with a patched one.
usage: [RHV_RATE=65] voice_ab_audio.py RHVOICE_DIR LANGPACK_DIR NOW_DIR NEW_DIR OUTDIR < texts (one per line)
NOW_DIR / NEW_DIR hold lex.att and downcase.att (foma 'write att' output of lex.foma and downcase.foma).
Writes OUTDIR/<name>_now.wav and OUTDIR/<name>_proposed.wav. <name> is the text with spaces replaced by '_';
when two texts differ only by case it gets _capital / _lowercase (case-insensitive file systems).
The language pack is restored at the end."""
import sys, os, shutil, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rhfst
rhv, pack, now_dir, new_dir, out = [os.path.abspath(a) for a in sys.argv[1:6]]
os.makedirs(out, exist_ok=True)
texts = [l.rstrip('\n') for l in sys.stdin if l.strip()]
lang = os.path.join(rhv, 'data', 'languages', 'Luxembourgish')
lc = {}
for t in texts: lc.setdefault(t.lower(), set()).add(t)
def name(t):
    n = re.sub(r"[ /']", '_', t.rstrip('.'))
    if len(lc[t.lower()]) > 1: n += '_capital' if t[:1].isupper() else '_lowercase'
    return n
def restore():
    shutil.rmtree(lang, ignore_errors=True); shutil.copytree(pack, lang, ignore=shutil.ignore_patterns('.git'))
try:
    for tag, d in (('now', now_dir), ('proposed', new_dir)):
        restore()
        rhfst.write(os.path.join(lang, 'lex.fst'), rhfst.from_att(os.path.join(d, 'lex.att')))
        rhfst.write(os.path.join(lang, 'downcase.fst'), rhfst.from_att(os.path.join(d, 'downcase.att')))
        for t in texts:
            f = os.path.join(out, 'w.txt'); open(f, 'w', encoding='utf8').write(t + '\n')
            subprocess.run([os.path.join(rhv, 'local/bin/RHVoice-test'), '-p', 'Mil', '-r', os.environ.get('RHV_RATE', '65'),
                            '-i', f, '-o', os.path.join(out, f'{name(t)}_{tag}.wav')], check=True, capture_output=True, cwd=rhv)
        os.remove(os.path.join(out, 'w.txt'))
finally:
    restore()
for t in texts: print(f'{t}\t{name(t)}')
