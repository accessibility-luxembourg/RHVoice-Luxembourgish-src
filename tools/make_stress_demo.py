#!/usr/bin/env python3
"""Build before/after audio demos of the learned stress rules.

Unknown words are simulated by replacing lex.fst, csplit.fst and cg2p.fst of the language pack with empty
transducers, so that every word is pronounced by the rules in g2p.fst. 'before' = g2p.foma from git HEAD, 'after' = working tree.

usage: make_stress_demo.py REPO RHVOICE_DIR LANGPACK_DIR OUTDIR WORKDIR [RATE=70]
  RATE          RHVoice speech rate in percent (100 = normal)
  REPO          this repository (working tree = after, git HEAD = before)
  RHVOICE_DIR   built RHVoice tree (dev build, local/bin/RHVoice-test, data/ used as data path, voice Mil installed)
  LANGPACK_DIR  RHVoice-Luxembourgish-bin checkout (copied into RHVOICE_DIR/data/languages/Luxembourgish)
"""
import sys, os, re, csv, random, shutil, subprocess, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rhfst
from g2pfoma import build, apply_down

repo, rhv, pack, out, work = [os.path.abspath(a) for a in sys.argv[1:6]]
rate = sys.argv[6] if len(sys.argv) > 6 else '70'
os.makedirs(out, exist_ok=True); os.makedirs(work, exist_ok=True)

# ---- sources: before (HEAD) and after (working tree)
def export(rev, dst):
    shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
    files = subprocess.run(['git', 'ls-files'], cwd=repo, capture_output=True, text=True).stdout.split()
    for f in files:
        if '/' in f: continue
        if rev is None: shutil.copy(os.path.join(repo, f), dst)
        else:
            r = subprocess.run(['git', 'show', f'{rev}:{f}'], cwd=repo, capture_output=True)
            if r.returncode == 0: open(os.path.join(dst, f), 'wb').write(r.stdout)
srcs = {'before': os.path.join(work, 'src_before'), 'after': os.path.join(work, 'src_after')}
export('HEAD', srcs['before']); export(None, srcs['after'])

def to_att(srcdir, att):
    s = open(os.path.join(srcdir, 'g2p.foma'), encoding='utf8').read()
    s = '\n'.join(l for l in s.splitlines() if not l.strip().startswith('write att')) + f'\nwrite att {att}\n'
    open(os.path.join(srcdir, 'g2p_att.foma'), 'w', encoding='utf8').write(s)
    subprocess.run(['foma', '-f', 'g2p_att.foma'], cwd=srcdir, capture_output=True, check=True)

fst = {}
for k, d in srcs.items():
    att = os.path.join(work, f'g2p_{k}.att'); to_att(d, att)
    fst[k] = os.path.join(work, f'g2p_{k}.fst'); rhfst.write(fst[k], rhfst.from_att(att))

# ---- language pack with empty lexicon / compound splitter
lang = os.path.join(rhv, 'data', 'languages', 'Luxembourgish')
shutil.rmtree(lang, ignore_errors=True); shutil.copytree(pack, lang, ignore=shutil.ignore_patterns('.git'))
for n in ('lex', 'csplit', 'cg2p'): rhfst.write(os.path.join(lang, n + '.fst'), [([], [(0, [])])])

# ---- choose words: fixed by the new rules, native-looking, unambiguous in both versions
b = {r['word']: r for r in csv.DictReader(open(os.path.join(work, 'lemmas_before.tsv'), encoding='utf8'), delimiter='\t')}
n = {r['word']: r for r in csv.DictReader(open(os.path.join(work, 'lemmas_after.tsv'), encoding='utf8'), delimiter='\t')}
fixed = [w for w in b if 'STRESS' in b[w]['ops'] and 'STRESS' not in n[w]['ops']]
bad = re.compile(r'[çàèêâôîûù]|qu|tion|eau|oeu|ée|é$|ai[rn]|eur$|oir|ette|ier$|age$')
cands = [w for w in fixed if not bad.search(w) and 6 <= len(w) <= 12 and sum(c in 'aeiouäëéöü' for c in w) >= 3]
amb = set()
for k in ('before', 'after'):
    f = build(srcs[k], work, 'g2p'); res = apply_down(f, cands, work)
    amb |= {w for w, p in res.items() if len(p) != 1}
    fst[k + '_foma'] = res
cands = [w for w in cands if w not in amb]
CASES = [('01_prefix_ver-', ('ver',), False), ('02_prefix_er-', ('er',), False), ('03_prefix_be-', ('be',), False),
         ('04_prefix_ge-', ('ge',), False), ('05_prefix_ze-', ('ze',), False), ('06_particle_aus-', ('aus',), False),
         ('07_particle_of-', ('of',), False), ('08_particle_op-', ('op',), False), ('09_particle_zou-', ('zou',), False),
         ('10_particle_ub-uf-uk-ug-', ('ub', 'uf', 'uk', 'ug'), False),
         ('11_ending_-iv', ('iv',), True), ('12_ending_-ell', ('ell',), True), ('13_ending_-ant', ('ant',), True), ('14_ending_-aer', ('är',), True)]
random.seed(3); chosen = {}
for name, keys, suf in CASES:
    c = [w for w in cands if (w.endswith(keys) if suf else w.startswith(keys))]
    chosen[name] = random.sample(c, min(10, len(c)))

# ---- synthesise
def synth(text_path, wav):
    subprocess.run([os.path.join(rhv, 'local/bin/RHVoice-test'), '-p', 'Mil', '-r', rate, '-i', text_path, '-o', wav],
                   check=True, capture_output=True, cwd=rhv)
for k in ('before', 'after'):
    shutil.copy(fst[k], os.path.join(lang, 'g2p.fst'))
    for name, ws in chosen.items():
        d = os.path.join(out, name); os.makedirs(d, exist_ok=True)
        t = os.path.join(d, 'words.txt'); open(t, 'w', encoding='utf8').write('\n'.join(w + '.' for w in ws) + '\n')
        synth(t, os.path.join(d, k + '.wav'))
        os.remove(t)
# ---- word tables
for name, ws in chosen.items():
    with open(os.path.join(out, name, 'words.tsv'), 'w', encoding='utf8') as f:
        f.write('word\tbefore (rules)\tafter (rules)\tLOD IPA (reference)\n')
        for w in ws: f.write(f"{w}\t{b[w]['rule_phones']}\t{n[w]['rule_phones']}\t{n[w]['lod_ipa']}\n")
print({k: len(v) for k, v in chosen.items()})
