"""Segment LOD IPA strings into units and map them to lex.lex phone bases."""
import re
# longest-match first
SEGS = ['æːʊ','æːɪ','ɛːɐ̯','ɜɪ','ɑɪ','ɑʊ','ɐ̯','iə','uə','ɛːɐ','iːɐ̯','uːɐ̯','ɔ̃ː','ɑ̃ː','ɛ̃ː','œ̃ː','ɔ̃','ɑ̃','ɛ̃','œ̃','ɔɪ','ɛɪ']
def segment(ipa):
    ipa = ipa.replace('ˌ','').replace('ˑ','')
    out=[];i=0;stress=False
    while i<len(ipa):
        c=ipa[i]
        if c=='ˈ': stress=True; i+=1; continue
        for s in sorted(SEGS,key=len,reverse=True):
            if ipa.startswith(s,i):
                out.append((s,stress));stress=False;i+=len(s);break
        else:
            j=i+1
            while j<len(ipa) and ipa[j] in 'ː̯̥̃': j+=1
            out.append((ipa[i:j],stress));stress=False;i=j
    return out
LB_END_MARKER = '# German words'   # lex.lex: everything from this line on is German/French/English, not Luxembourgish

def read_lex(path, lb_only=True):
    """lex.lex -> {word: [phone lists]}. By default stops at LB_END_MARKER (Luxembourgish entries only)."""
    from collections import defaultdict
    lex=defaultdict(list)
    for l in open(path,encoding='utf8'):
        if lb_only and l.startswith(LB_END_MARKER): break
        if l.startswith('#') or '\t' not in l: continue
        w,p=l.rstrip('\n').split('\t'); lex[w].append(p.split())
    return lex
def base(p): return re.sub(r'\d$','',p)

def read_lex_ci(path, lb_only=True):
    """Case-folded view: lower(word) -> list of distinct pronunciations (token lists)."""
    from collections import defaultdict
    ci=defaultdict(list)
    for w,ps in read_lex(path, lb_only).items():
        for p in ps:
            if p not in ci[w.lower()]: ci[w.lower()].append(p)
    return ci
