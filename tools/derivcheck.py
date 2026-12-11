#!/usr/bin/env python3
"""Tier 2: for every lex.lex word that is NOT a LOD lemma, find a LOD lemma it extends
(w = lemma + suffix, with optional final-e/-en stem trimming) and check that the form's phones
begin with the lemma's phones (stress digits ignored).  Failures = candidate interpolation errors.

usage: derivcheck.py LOD_XML LEX_LEX OUT_TSV
"""
import sys, os, re, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter, defaultdict
from ipa_seg import read_lex_ci, base
from lodcheck import lod_phones, cost as _cost
VOICE=[{'t','d'},{'k','g'},{'s','z'},{'f','v'},{'p','b'},{'ch','zz'},{'xh','rh'},{'r','rh'},{'o','oo'},{'a','aa'},{'ts','dz'},{'ng','n'}]
def cost(a,b):
    if a==b: return 0
    if any(a in v and b in v for v in VOICE): return .15
    return _cost(a,b)

def prefix_align(exp, got):
    """edit distance of exp against the best PREFIX of got (semi-global). returns (cost, ops, end_index)."""
    n,m=len(exp),len(got); D=[[0]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1): D[i][0]=i
    for j in range(1,m+1): D[0][j]=j
    for i in range(1,n+1):
        for j in range(1,m+1):
            D[i][j]=min(D[i-1][j]+1,D[i][j-1]+1,D[i-1][j-1]+cost(exp[i-1],got[j-1]))
    j=min(range(m+1),key=lambda j:(D[n][j],j)); best=D[n][j]; end=j
    ops=[];i=n
    while i or j:
        if i and j and abs(D[i][j]-D[i-1][j-1]-cost(exp[i-1],got[j-1]))<1e-9:
            if exp[i-1]!=got[j-1]: ops.append(f'{exp[i-1]}>{got[j-1]}')
            i-=1;j-=1
        elif i and abs(D[i][j]-D[i-1][j]-1)<1e-9: ops.append(f'-{exp[i-1]}'); i-=1
        else: ops.append(f'+{got[j-1]}'); j-=1
    return best, ops[::-1], end

def load_lemmas(xml, lex):
    """lemma(lower) -> (base phones from LOD, pos).  Uses LOD IPA, not lex.lex."""
    L={}
    for ev,el in ET.iterparse(xml,events=('end',)):
        if el.tag!='entry': continue
        ipa=el.find('ipa'); pos=el.find('.//partOfSpeech')
        if ipa is not None and el.find('lemma').text:
            ph,unk=lod_phones(ipa.text)
            if not unk: L.setdefault(el.find('lemma').text.lower(),([p for p,_ in ph],pos.text if pos is not None else ''))
        el.clear()
    return L

LB_SUFFIXES={'e','en','er','es','s','t','te','ten','st','ste','sten','ter','tem','ter','n','m','nen','ner','ne','ung','ungen','chen','cher','chens','heet','heeten','keet','keeten','isch','esch','lech','lecher','leche','bar','los','sam','haft','ig','eg','eger','ege','egen','em','ert','eren','ere','erer','erem','eres','ter','ste','ts','ters'}
def stem_variants(w, L):
    """yield (lemma, suffix, lemma_phones_to_expect_as_prefix)."""
    for cut in range(0, 5):
        stem = w[:len(w)-cut] if cut else w
        # w == lemma + suffix  (suffix = w[len(lemma):])
    for n in range(len(w)-1, 2, -1):
        l = w[:n]
        if l in L and len(w)-n <= 5:
            yield l, w[n:], L[l][0]
    # lemma ending in 'e' dropped before suffix (schoul|e -> schoul|en is fine; 'ruff|en' etc.)
    for n in range(len(w)-1, 2, -1):
        l = w[:n]+'e'
        if l in L and len(w)-n <= 4 and w[n:n+1]!='e':
            yield l, '~'+w[n:], L[l][0][:-1]   # drop final schwa phone

def main(xml, lexf, out):
    lex=read_lex_ci(lexf)
    L=load_lemmas(xml, lex)
    rows=[]; stat=defaultdict(Counter)
    for w,prons in lex.items():
        if w.lower()!=w or w in L or not re.fullmatch(r"[a-zëéäöü]+",w): continue
        cand=next((c for c in stem_variants(w,L) if c[1].lstrip('~') in LB_SUFFIXES),None)
        if not cand: continue
        l,suf,exp=cand
        ok=False; best=None
        for p in prons:
            b=[base(x) for x in p]
            # compare prefix with tolerance: close phones & final-syllable devoicing handled by edit threshold
            d,ops,end=prefix_align(exp,b)
            if best is None or d<best[0]: best=(d,p,ops,b[end:])
        d,p,ops,rest=best
        stat[suf][ 'ok' if d<0.9 else 'bad']+=1
        if d>=0.9: rows.append((suf,w,l,' '.join(exp),' '.join(p),round(d,2),' '.join(ops),' '.join(rest)))
    with open(out,'w',encoding='utf8') as f:
        f.write('suffix\tform\tlemma\texpected_prefix\tlex_phones\tdist\tops\tsuffix_phones\n')
        for r in sorted(rows,key=lambda r:(r[0],-r[5],r[1])): f.write('\t'.join(map(str,r))+'\n')
    tot=Counter()
    for s,c in sorted(stat.items(),key=lambda x:-sum(x[1].values()))[:30]:
        print(f'{s:10s} ok={c["ok"]:6d} bad={c["bad"]:5d}  {100*c["bad"]/(c["ok"]+c["bad"]):.1f}%')
    print('total forms',sum(sum(c.values()) for c in stat.values()),'bad',len(rows))
if __name__=='__main__': main(*sys.argv[1:4])
