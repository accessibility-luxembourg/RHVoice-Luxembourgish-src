"""LOD IPA -> lex.lex phone string with stress digits (reproduces 99.7% of the lex.lex lemma entries that match LOD)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lodcheck import lod_phones, VOW

def to_lex(ipa):
    ph, unk = lod_phones(ipa)
    if unk: return None
    hasstress = any(st for _, st in ph); out = []; pend = False; first = True
    for p, st in ph:
        if st: pend = True
        if VOW.match(p):
            out.append(p + ('1' if (pend or (not hasstress and first)) else '0')); pend = False; first = False
        else: out.append(p)
    return ' '.join(out)

def is_vowel(p): return bool(VOW.match(p.rstrip('01')))
