#!/usr/bin/env python3
"""Build g2p.foma variants (cumulative text replacements) in scratch dirs and score them.  usage: variants.py REPO LOD_XML WORKDIR"""
import sys, os, subprocess, shutil
repo, xml, work = [os.path.abspath(a) for a in sys.argv[1:4]]
src = open(os.path.join(repo, 'g2p.foma'), encoding='utf8').read()
OLD_S = '''define SRule 
[{ss} -> "/s"] 
.o. [s -> "/z" ||  _ pVowel] 
.o. [s -> "/sh" || [.#. | pVowel]  _ [t | p] [r | pVowel]] 
.o. [s -> "/sh" || .#.  _ [t | p] ] 
 ; '''
assert OLD_S in src
SH_PREFIX = '''.#. [ b "/ax0" | g "/ax0" | z "/ax0" | "/a0" n | "/a0" b | "/o0" p | "/u0" | "/a0" ]'''
def S(keep_vowel_rule, prefix, zrule):
    zc = {'pk': 'p | k', 'pkt': 'p | k | t', 'pktf': 'p | k | t | f', 'all': 'p | k | t | f | b | d | g | h | w'}
    z = ('[s -> "/s" || [%s] _ pVowel] .o. [s -> "/z" ||  _ pVowel]' % zc[zrule]) if zrule else '[s -> "/z" ||  _ pVowel]'
    return ('define SRule \n[{ss} -> "/s"] \n.o. [s -> "/sh" || [r | f] _ [t | p] ] \n'
        + (f'.o. [s -> "/sh" || {SH_PREFIX} _ [t | p] ] \n' if prefix else '')
        + f'.o. {z} \n'
        + ('.o. [s -> "/sh" || [.#. | pVowel]  _ [t | p] [r | pVowel]] \n' if keep_vowel_rule else '')
        + '.o. [s -> "/sh" || .#.  _ [t | p] ] \n ; ')
OLD_G = '''["/g?" -> "/g" || .#. _ , _ stressVowelMap.l] 
.o. ["/g?" -> "/g" || _ "/ax0"]  '''
assert OLD_G in src
def G(cluster, schwa):
    return ('["/g?" -> "/g" || .#. _ , _ stressVowelMap.l'+(' , _ ["/r"|"/l"] pVowel' if cluster else '')+'] \n'
            + ('.o. ["/g?" -> "/g" || _ "/ax0"]  ' if schwa else ''))
OLD_P = 'g -> "/g" || .#. [ [u] | [o n] | [a u s]]  _   ,,'
assert OLD_P in src
V = {
 'v0_current': src,
 'v1_s_rf':     src.replace(OLD_S, S(True, False, False)),
 'v2_s_prefix': src.replace(OLD_S, S(True, True, False)),
 'v3_st_default_s': src.replace(OLD_S, S(False, True, False)),
 'v4a_z_pk': src.replace(OLD_S, S(False, True, 'pk')),
 'v4b_z_pkt': src.replace(OLD_S, S(False, True, 'pkt')),
 'v4c_z_pktf': src.replace(OLD_S, S(False, True, 'pktf')),
 'v4d_z_wide': src.replace(OLD_S, S(False, True, 'all')),
}
base = V['v4a_z_pk']
V['v5_g_cluster'] = base.replace(OLD_G, G(True, True))
V['v6_g_cluster_noschwa'] = base.replace(OLD_G, G(True, False))
V['v7_g_noschwa_only'] = base.replace(OLD_G, G(False, False))
V['v8_g_cluster_particles'] = V['v5_g_cluster'].replace(OLD_P, 'g -> "/g" || .#. [ [u] | [o n] | [a u s] | [z o u] | [o f] | [o p] | [e r a u s]]  _   ,,')
V['v9_g_cluster_noschwa_particles'] = V['v6_g_cluster_noschwa'].replace(OLD_P, 'g -> "/g" || .#. [ [u] | [o n] | [a u s] | [z o u] | [o f] | [o p] | [e r a u s]]  _   ,,')
FR = {
 'a_gie':   'g -> "/zh" || _ i e (n) .#. ',
 'b_gei':   'g -> "/zh" || _ é i ',
 'c_dge':   'g -> "/zh" || d _ e ',
 'd_dj':    'j -> "/zh" || d _ ',
 'e_majo':  'j -> "/zh" || a _ o r ',
 'f_gement':'g -> "/zh" || _ e [m e n t | n t | n c e ] ',
 'g_jou':   'j -> "/zh" || [b | a | n] _ o u ',
}
b9 = V['v9_g_cluster_noschwa_particles']
for k, rule in FR.items():
    V['w_' + k] = b9.replace('.o. misc1 ', '.o. misc1 \n.o. [' + rule + '] ', 1)
V['w_all'] = b9.replace('.o. misc1 ', '.o. misc1 \n' + ''.join('.o. [' + r + '] \n' for r in FR.values()), 1)
only = sys.argv[4:] 
for name, text in V.items():
    if only and name not in only: continue
    d = os.path.join(work, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for f in os.listdir(repo):
        if f.endswith(('.foma', '.txt', '.tree')) and f != 'g2p.foma': os.symlink(os.path.join(repo, f), os.path.join(d, f))
    open(os.path.join(d, 'g2p.foma'), 'w', encoding='utf8').write(text)
    r = subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'g2pcheck.py'), d, xml, os.path.join(d, 'out')], capture_output=True, text=True)
    print(name, r.stdout.split('\n')[0][:90], r.stderr[-200:] if r.returncode else '')
