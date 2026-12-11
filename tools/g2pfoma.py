"""Helpers to build and run the rules-only G2P transducer (g2p.foma) with the foma CLI."""
import os, subprocess, tempfile, shutil

def build(repo, workdir, name='g2p', tail=None):
    """Compile repo/<name>.foma into workdir/<name>.fst (the foma 'write att' path is redirected)."""
    src = open(os.path.join(repo, name + '.foma'), encoding='utf8').read()
    src = '\n'.join(l for l in src.splitlines() if not l.strip().startswith('write att'))
    src += '\n' + (tail or '') + f'\nsave stack {workdir}/{name}.fst\n'
    script = os.path.join(workdir, name + '_build.foma'); open(script, 'w', encoding='utf8').write(src)
    r = subprocess.run(['foma', '-f', script], cwd=repo, capture_output=True, text=True)  # cwd: foma 'source' paths are relative
    out = os.path.join(workdir, name + '.fst')
    if not os.path.exists(out): raise RuntimeError(r.stdout[-500:] + r.stderr[-500:])
    return out

def apply_down(fst, words, workdir):
    """Return {word: [pron token lists]} ('???' => no output => empty list). Words must not contain newlines."""
    inp = os.path.join(workdir, 'in.txt'); open(inp, 'w', encoding='utf8').write('\n'.join(words) + '\n')
    r = subprocess.run(['foma', '-e', f'load stack {fst}', '-e', f'apply down < {inp}', '-e', 'quit'],
                       capture_output=True, text=True)
    lines = r.stdout.split('\n')
    # skip the 'load stack' banner line(s): output blocks start at the first input word
    res = {}; i = 0
    while i < len(lines) and lines[i].strip() != words[0]: i += 1
    cur = None
    for l in lines[i:]:
        if l == '':
            cur = None; continue
        if cur is None:
            cur = l; res.setdefault(cur, []); continue
        if l.startswith('???'): continue
        res[cur].append([p for p in l.split('/') if p])
    return res
