#!/usr/bin/env python3
"""Mine word beginnings/endings with consistent stress position, from LOD IPA. Train/test split by word hash.
usage: stress_mine.py LOD_XML"""
import sys, re, zlib, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
V='aeiouyɑæɛɜɔəɐʊɪœø'
def nuclei(ipa):
    ipa=ipa.replace('ˌ','')
    return ['ˈ' in m.group(0) for m in re.finditer(r'ˈ?['+V+r']+[ːɐ̯ɪʊ̃]*',ipa)]
data=[]
for ev,el in ET.iterparse(sys.argv[1],events=('end',)):
    if el.tag=='entry':
        ipa=el.find('ipa'); w=el.find('lemma').text
        if ipa is not None and w and re.fullmatch(r"[a-zëéäöü]+",w):
            n=nuclei(ipa.text)
            if sum(n)==1: data.append((w,n.index(True),len(n)))
        el.clear()
tr=[d for d in data if zlib.crc32(d[0].encode())%2==0]; te=[d for d in data if zlib.crc32(d[0].encode())%2==1]
print(len(tr),len(te))
def report(kind,keyf,posf,minn=8,thr=.8):
    st=defaultdict(Counter)
    for w,i,L in tr:
        k=keyf(w)
        if k and len(w)>len(k)+1: st[k][posf(i,L)]+=1
    out=[]
    for k,c in st.items():
        n=sum(c.values()); pos,m=c.most_common(1)[0]
        if n>=minn and m/n>=thr: out.append((k,pos,n,m/n))
    # validate on test
    print(f'--- {kind}')
    for k,pos,n,r in sorted(out,key=lambda x:-x[2])[:40]:
        t=[(i,L) for w,i,L in te if keyf(w)==k and len(w)>len(k)+1]
        ok=sum(posf(i,L)==pos for i,L in t)
        print(f'{k:8s} -> {pos:>8}  train {n:4d} {100*r:.0f}%   test {ok}/{len(t)}')
fromend=lambda i,L:L-1-i   # 0 = final syllable
report('suffix, stress on FINAL syllable',lambda w:next((w[-n:] for n in (5,4,3,2) if False),None) or w[-4:],lambda i,L:'final' if i==L-1 else 'other',minn=8,thr=.85)
for n in (2,3,4,5):
    report(f'suffix[{n}] final stress',lambda w,n=n:w[-n:] if len(w)>n+1 else None,lambda i,L:'final' if i==L-1 else 'other',thr=.85)
for n in (2,3,4):
    report(f'prefix[{n}] first-syllable stress',lambda w,n=n:w[:n] if len(w)>n+1 else None,lambda i,L:'first' if i==0 else 'other',thr=.85)
    report(f'prefix[{n}] NOT first (second) stress',lambda w,n=n:w[:n] if len(w)>n+1 else None,lambda i,L:'second' if i==1 else 'other',thr=.85)
