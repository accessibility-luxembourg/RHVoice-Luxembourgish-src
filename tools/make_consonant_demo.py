#!/usr/bin/env python3
"""Before/after audio for the consonant rules (s/sh, g, zh). Same method as make_stress_demo.py:
lex/csplit/cg2p are emptied so that the rules in g2p.fst decide.  Words are chosen so that the targeted consonant was wrong
'before' and all consonants match LOD 'after'.

usage: make_consonant_demo.py REPO RHVOICE_DIR LANGPACK_DIR OUTDIR WORKDIR BEFORE_G2P_FOMA LEMMAS_BEFORE LEMMAS_AFTER [RATE=70]
  BEFORE_G2P_FOMA  g2p.foma to use as 'before' (after = REPO/g2p.foma)
  LEMMAS_BEFORE/AFTER  g2p_lemmas.tsv of both versions (from g2pcheck.py)"""
import sys, os, re, csv, random, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rhfst
from g2pfoma import build, apply_down
repo, rhv, pack, out, work, before_foma, lb, la = [os.path.abspath(a) for a in sys.argv[1:9]]
rate = sys.argv[9] if len(sys.argv) > 9 else '70'
os.makedirs(out, exist_ok=True); os.makedirs(work, exist_ok=True)

srcs = {}
for k in ('before', 'after'):
    d = os.path.join(work, 'csrc_' + k); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for f in os.listdir(repo):
        if f.endswith(('.foma', '.txt', '.tree')) and f != 'g2p.foma': os.symlink(os.path.join(repo, f), os.path.join(d, f))
    shutil.copy(before_foma if k == 'before' else os.path.join(repo, 'g2p.foma'), os.path.join(d, 'g2p.foma'))
    srcs[k] = d
fst = {}
for k, d in srcs.items():
    att = os.path.join(work, f'cg2p_{k}.att')
    s = '\n'.join(l for l in open(os.path.join(d, 'g2p.foma'), encoding='utf8').read().splitlines() if not l.strip().startswith('write att')) + f'\nwrite att {att}\n'
    open(os.path.join(d, 'g2p_att.foma'), 'w', encoding='utf8').write(s)
    subprocess.run(['foma', '-f', 'g2p_att.foma'], cwd=d, capture_output=True, check=True)
    fst[k] = os.path.join(work, f'cg2p_{k}.fst'); rhfst.write(fst[k], rhfst.from_att(att))
lang = os.path.join(rhv, 'data', 'languages', 'Luxembourgish')
shutil.rmtree(lang, ignore_errors=True); shutil.copytree(pack, lang, ignore=shutil.ignore_patterns('.git'))
for n in ('lex', 'csplit', 'cg2p'): rhfst.write(os.path.join(lang, n + '.fst'), [([], [(0, [])])])

rd = lambda p: {r['word']: r for r in csv.DictReader(open(p, encoding='utf8'), delimiter='\t')}
b, a = rd(lb), rd(la)
CONS = {'s', 'sh', 'z', 'g', 'zz', 'rh', 'zh', 'j', 'ch', 'xh', 'k', 't', 'd', 'f', 'v'}
def cons_ops(r): return [o for o in r['ops'].split() if any(p in CONS for p in re.split(r'[>+-]', o) if p)]
CASES = [  # name, regex on the word, op that was wrong before, explanation
 ('01_s-sh_after_r_or_f', r'[rf]s[tp]', ('sh>s',), 'After **r** or **f**, s before t/p is [sh]: zer-**sh**toussen, of-**sh**pullen.'),
 ('02_s-sh_after_prefix', r'^(be|ge|ze|an|ab|op|u|a)s[tp]', ('sh>s',), 'After a prefix or particle (be-, ge-, ze-, an-, ab-, op-, u-), s before t/p is [sh]: op-**sh**prangen.'),
 ('03_st_stays_s', r'[aeiouäëéö]st[aeiouäëéö]', ('s>sh',), 'Inside a word, vowel + st is plain [s], not [sh]: exhau-**s**-tiv, mini-**s**-teriell.'),
 ('04_s_after_p_or_k', r'[pk]s[aeiouäëéö]', ('s>z',), 'After p or k, s before a vowel stays unvoiced [s], not [z].'),
 ('05_g_in_gr_gl', r'g[rl][aeiouäëé]', ('g>zz', 'g>rh'), 'gr- and gl- are onset clusters: g is a plosive [g] (immi-**g**-rant).'),
 ('06_g_after_particle', r'^(zou|of|op|u|erau|on)g', ('g>zz', 'g>rh'), 'g right after a particle (zou-ginn) is a plosive [g].'),
 ('07_g_after_front_vowel', r'[eiéä]ge', ('zz>g',), 'After a front vowel, g before e is the palatal fricative, not a plosive [g] (the old "g before schwa" rule was wrong).'),
 ('08_zh_french_loans', r'(gie$|gien$|dge|dj|ajor)', ('zh>zz', 'zh>j', 'zh>g'), 'Loanword [zh]: -gie, budget, adjektiv, majoritär.')]
random.seed(5); chosen = {}
for name, rx, ops, _ in CASES:
    c = []
    for w in a:
        if not re.search(rx, w) or not 5 <= len(w) <= 14: continue
        if not any(o in b[w]['ops'].split() for o in ops): continue
        if cons_ops(a[w]): continue                      # consonants must be fully right after
        if float(a[w]['dist']) > 1.5: continue           # and the word not otherwise far off
        c.append(w)
    chosen[name] = c
# keep only unambiguous words
allw = sorted({w for v in chosen.values() for w in v}); amb = set()
for k in ('before', 'after'):
    f = build(srcs[k], work, 'g2p'); res = apply_down(f, allw, work); amb |= {w for w, p in res.items() if len(p) != 1}
for name in chosen:
    c = [w for w in chosen[name] if w not in amb]; random.shuffle(c); chosen[name] = c[:10]
print({k: len(v) for k, v in chosen.items()})
def synth(t, wav):
    subprocess.run([os.path.join(rhv, 'local/bin/RHVoice-test'), '-p', 'Mil', '-r', rate, '-i', t, '-o', wav], check=True, capture_output=True, cwd=rhv)
for k in ('before', 'after'):
    shutil.copy(fst[k], os.path.join(lang, 'g2p.fst'))
    for name, ws in chosen.items():
        d = os.path.join(out, name); os.makedirs(d, exist_ok=True); t = os.path.join(d, 'w.txt')
        open(t, 'w', encoding='utf8').write('\n'.join(w + '.' for w in ws) + '\n'); synth(t, os.path.join(d, k + '.wav')); os.remove(t)
md = ['# Consonant rules: before / after examples', '',
 'Each folder has `before.wav` (previous rules, i.e. with the stress rules only), `after.wav` (new consonant rules) and the 10 words in `words.tsv`. Voice **Mil**, speech rate %s%%.' % rate, '',
 'Same method as the stress demo: `lex.fst`, `csplit.fst` and `cg2p.fst` are replaced by empty transducers so every word is pronounced by the rules alone, as an unknown word would be. Words were chosen so that the targeted consonant was wrong before and every consonant matches LOD after.', '',
 'Phones: `sh` = [S], `zh` = [Z], `zz` = palatal fricative, `rh` = velar fricative, `g` = plosive. Last column: LOD IPA.', '']
for name, rx, ops, desc in CASES:
    ws = chosen[name]
    with open(os.path.join(out, name, 'words.tsv'), 'w', encoding='utf8') as f:
        f.write('word\tbefore\tafter\tLOD IPA\n')
        for w in ws: f.write(f"{w}\t{b[w]['rule_phones']}\t{a[w]['rule_phones']}\t{a[w]['lod_ipa']}\n")
    md += [f'## {name}', '', desc, '', f'[before.wav]({name}/before.wav) · [after.wav]({name}/after.wav)', '', '| word | before | after | LOD IPA |', '|---|---|---|---|']
    md += [f"| **{w}** | `{b[w]['rule_phones']}` | `{a[w]['rule_phones']}` | `{a[w]['lod_ipa']}` |" for w in ws] + ['']
open(os.path.join(out, 'README.md'), 'w', encoding='utf8').write('\n'.join(md))
