#!/usr/bin/env python3
"""Tier 1: compare lex.lex pronunciations against LOD IPA for lemmas (and LOD plural forms).

usage: lodcheck.py LOD_XML LEX_LEX OUT_TSV
"""
import sys, os, re, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
from ipa_seg import segment, read_lex_ci, base

MAP = {'ə':'ax','n':'n','t':'t','ʀ':'r','l':'l','ɑ':'a','i':'i','s':'s','k':'k','f':'f','ʃ':'sh','m':'m','p':'p',
 'ɐ':'er','o':'o','d':'d','æ':'ae','b':'b','aː':'aa','u':'u','ɕ':'ch','v':'v','ɡ':'g','g':'g','ɜɪ':'ei','oː':'oo','eː':'ee',
 'z':'z','ŋ':'ng','e':'e','h':'h','iː':'ii','ʊ':'w','i̯':'j','ɑɪ':'ai','æːʊ':'aeu','iːɐ̯':'ier','χ':'xh','iə':'ie',
 'æːɪ':'aei','ʑ':'zz','uːɐ̯':'uer','ʒ':'zh','ɑʊ':'au','ɛː':'aae','uə':'ue','ɛ':'aae','ɔ':'o','y':'y','uː':'uu','j':'j',
 'ɛːɐ̯':'aer','yː':'yy','œː':'ooe','øː':'yy','ʁ':'rh','ɔː':'oo','ɹ':'r','œ':'ooe','ɥ':'jw','ø':'y','æː':'aae','ɲ':'nh',
 'ɑ̃':'an','ɔ̃':'on','ɛ̃':'in','ɑ̃ː':'an','ɔ̃ː':'on','ɛ̃ː':'in','ɔɪ':'oi','ɛɪ':'ei','θ':'th','ɪ':'i','ɑː':'a','ð':'dh','w':'w','r':'r','a':'a','aɪ':'ai','ɛɐ̯':'aer','ɐ̯':'er'}
VOW = re.compile(r'^(a|aa|ae|aae|aei|aer|aeu|ai|an|au|ax|e|ee|ei|er|i|ie|ier|ii|in|o|oce|oi|on|oo|ooe|u|ue|uer|uu|y|yy|ier|yer)$')
# phones that count as "close enough" (length / quality neighbours), cost 0.4 instead of 1
CLOSE = [{'a','aa'},{'ae','aae'},{'o','oo','on'},{'e','ee'},{'i','ii'},{'u','uu'},{'y','yy'},{'ax','er'},{'ax','e'},{'rh','r'},{'rh','xh'},{'g','rh'},{'ch','sh'},{'xh','ch'},{'zz','zh'},{'ei','ee'}]
def cost(a,b):
    if a==b: return 0
    if any(a in s and b in s for s in CLOSE): return .4
    return 1

def lod_phones(ipa):
    segs=segment(ipa.replace('əʊ','ə ʊ').replace(' ',''))  # əʊ -> o w handled below
    out=[]; unk=[]
    i=0
    raw=segment(ipa)
    k=0
    while k<len(raw):
        s,st=raw[k]
        if s=='ə' and k+1<len(raw) and raw[k+1][0]=='ʊ':
            out.append(('o',st)); out.append(('w',False)); k+=2; continue
        p=MAP.get(s)
        if p is None: unk.append(s); p='?'+s
        out.append((p,st)); k+=1
    m=[]
    for p,st in out:
        if p=='s' and m and m[-1][0]=='t' and not st: m[-1]=('ts',m[-1][1])
        else: m.append((p,st))
    return m, unk

def align(a,b):
    d,ops,_=align_full(a,b); return d,ops

def align_full(a,b):
    n,m=len(a),len(b); D=[[0]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1): D[i][0]=i
    for j in range(1,m+1): D[0][j]=j
    for i in range(1,n+1):
        for j in range(1,m+1):
            D[i][j]=min(D[i-1][j]+1,D[i][j-1]+1,D[i-1][j-1]+cost(a[i-1],b[j-1]))
    # backtrace into edit ops
    ops=[];pairs={};i,j=n,m
    while i or j:
        if i and j and abs(D[i][j]-D[i-1][j-1]-cost(a[i-1],b[j-1]))<1e-9:
            if a[i-1]!=b[j-1]: ops.append(f'{a[i-1]}>{b[j-1]}')
            pairs[i-1]=j-1
            i-=1;j-=1
        elif i and abs(D[i][j]-D[i-1][j]-1)<1e-9: ops.append(f'-{a[i-1]}'); i-=1
        else: ops.append(f'+{b[j-1]}'); j-=1
    return D[n][m], ops[::-1], pairs

def stress_idx(phones):  # index of first vowel carrying stress digit 1
    for i,p in enumerate(phones):
        if p.endswith('1'): return i
    return None

def compare(ipa, lexprons):
    ref,unk=lod_phones(ipa)
    refb=[p for p,_ in ref]
    refs=next((i for i,(_,s) in enumerate(ref) if s),None)
    best=None
    for lp in lexprons:
        lb=[base(p) for p in lp]
        d,ops,pairs=align_full(refb,lb)
        # stress is wrong if the stressed reference vowel aligns to a lex phone that is not stressed
        # (or is not aligned at all) while the lex form carries stress elsewhere / nowhere.
        sflag=False
        if refs is not None:
            k=next((i for i in range(refs,len(refb)) if VOW.match(refb[i])),None)
            if k is not None:
                j=pairs.get(k)
                lex_has=any(p.endswith('1') for p in lp)
                sflag = (j is None and lex_has) or (j is not None and not lp[j].endswith('1') and lex_has)
                if not lex_has: sflag=True
        if best is None or d+(.5 if sflag else 0)<best[0]: best=(d+(.5 if sflag else 0),ops,sflag,lp)
    return best,unk

def main(xml,lexf,out):
    lex=read_lex_ci(lexf)
    rows=[]; unkc=Counter()
    for ev,el in ET.iterparse(xml,events=('end',)):
        if el.tag!='entry': continue
        lemma=el.find('lemma').text; ipa=el.find('ipa'); pos=el.find('.//partOfSpeech')
        if ipa is not None and lemma:
            ipa=ipa.text
            keys=[lemma,lemma.lower()]
            lp=next((lex[k] for k in keys if k in lex),None)
            if lp is None: rows.append(('MISSING',lemma,ipa,'', 99,'','',pos.text if pos is not None else ''))
            else:
                best,unk=compare(ipa,lp); unkc.update(unk)
                d,ops,sf,pr=best
                rows.append(('OK' if d==0 else 'DIFF',lemma,ipa,' '.join(pr),round(d,2),' '.join(ops)+(' STRESS' if sf else ''),'',pos.text if pos is not None else ''))
        el.clear()
    with open(out,'w',encoding='utf8') as f:
        f.write('status\tlemma\tlod_ipa\tlex_phones\tdist\tops\t\tpos\n')
        for r in sorted(rows,key=lambda r:(-r[4],r[1])): f.write('\t'.join(map(str,r))+'\n')
    c=Counter(r[0] for r in rows); print(c, 'unmapped IPA:',unkc.most_common(10))
    print('dist histogram',Counter(min(int(r[4]*2)/2,5) for r in rows if r[0]=='DIFF'))
if __name__=='__main__': main(*sys.argv[1:4])
