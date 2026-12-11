#!/usr/bin/env python3
"""Infer the pronunciation of a Luxembourgish word form from its LOD lemma.

derive(word) returns a list of (home_lemma, kind, phones). kind is one of: lemma, nrule, plural, plural_nrule,
pp (past participle), verb (present / imperative forms), adj (declined adjective).
Lemma phones come from the LOD IPA (lexphones.to_lex). Forms add regular endings to the stem, with final devoicing
(fügen 'f yy1 zz ax0 n' -> füg 'f yy1 ch') and voicing before a vowel ending (Airbag 'k' -> Airbaggen 'g').
Irregular forms (behäls, behält) are not derived: derive() returns nothing for them."""
import os, sys, re, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lexphones import to_lex, is_vowel

DEVOICE = {'zz': 'ch', 'rh': 'xh', 'v': 'f', 'z': 's', 'b': 'p', 'd': 't', 'g': 'k', 'zh': 'sh', 'dzh': 'tsh'}
ENDING = {'': '', 's': 's', 't': 't', 'st': 's t', 'e': 'ax0', 'en': 'ax0 n', 'er': 'er0', 'es': 'ax0 s', 'em': 'ax0 m',
          'n': 'n'}

def norm(s):
    """Spelling key: lower case, collapse doubled letters (füüg ~ füg, Airbagg ~ Airbag), ck -> k."""
    s = s.lower().replace('ck', 'k')
    return re.sub(r'(.)\1+', r'\1', s)

def devoice(ph):
    t = ph.split()
    if t and t[-1] in DEVOICE: t[-1] = DEVOICE[t[-1]]
    return ' '.join(t)

def voice(ph, spelling):
    """Final consonant of a lemma before a vowel ending, according to its spelling."""
    t = ph.split(); last = spelling.rstrip('e')[-1:].lower() if spelling else ''
    if not t: return ph
    m = {('ch', 'g'): 'zz', ('xh', 'g'): 'rh', ('k', 'g'): 'g', ('p', 'b'): 'b', ('t', 'd'): 'd', ('f', 'v'): 'v',
         ('f', 'w'): 'v', ('sh', 'g'): 'zh', ('s', 's'): 'z'}
    v = m.get((t[-1], last))
    # single s between a vowel or r/l/n/m and a vowel ending -> z (diversen, Metastasen); ss stays s
    if v == 'z' and (spelling.lower().rstrip('e').endswith('ss') or len(t) < 2
                     or not (is_vowel(t[-2]) or t[-2] in ('r', 'l', 'n', 'm'))): v = None
    if v: t[-1] = v
    if v == 'zh' and len(t) >= 2 and t[-2] == 't': t[-2] = 'd'          # Badge 't sh' -> Badgen 'd zh' 
    return ' '.join(t)

def schwa_r(ph):
    """Stem ending in schwa + r is said with vocalised r: zementéier 'ei1 er0' (from 'ei1 ax0 r ax0 n')."""
    t = ph.split()
    if len(t) >= 2 and t[-1] == 'r' and t[-2] == 'ax0': t[-2:] = ['er0']
    elif len(t) >= 2 and t[-1] == 'r' and re.sub(r'\d', '', t[-2]) in ('ier', 'uer', 'aer', 'yer'): t = t[:-1]   # beschmier
    return ' '.join(t)

def join(*parts): return ' '.join(p for p in parts if p)

class Lod:
    def __init__(self, pkl):
        E = pickle.load(open(pkl, 'rb'))
        self.lem = collections.defaultdict(list); self.form = collections.defaultdict(list)
        for e in E:
            if not e['ipa']: continue
            e['ph'] = to_lex(e['ipa'])
            if not e['ph']: continue
            self.lem[e['lemma']].append(e)
            for f, nr in e['plural']:
                if f: self.form[f].append(('plural', e))
                if nr: self.form[nr].append(('plural_nrule', e))
            for p in e['pp']:
                if p: self.form[p].append(('pp', e))
            if e['nrule']: self.form[e['nrule']].append(('nrule', e))
        self.lower = collections.defaultdict(list)
        for k, v in self.lem.items(): self.lower[k.lower()] += v

    # ---- verbs
    def verb_stem(self, e):
        w, ph = e['lemma'], e['ph']
        if w.endswith('en') and ph.endswith(' ax0 n'): return w[:-2], schwa_r(ph[:-6])
        if w.endswith('n') and ph.endswith(' n'): return w[:-1], ph[:-2]
        return None

    def split_particle(self, e):
        """Separable verb: (particle spelling, particle phones, base entry), e.g. anchecken -> ('an', 'a1 n', checken)."""
        w, ph = e['lemma'], e['ph'].split()
        for k in range(2, len(w) - 3):
            for b in self.lower.get(w[k:], []):
                if b['pos'] != 'VRB': continue
                bp = [re.sub(r'\d', '', x) for x in b['ph'].split()]
                if [re.sub(r'\d', '', x) for x in ph[-len(bp):]] == bp and len(ph) > len(bp):
                    return w[:k], ' '.join(ph[:-len(bp)]), ' '.join(ph[-len(bp):]), b
        return None

    def pp(self, e, form):
        st = self.verb_stem(e)
        if not st: return None
        ssp, sph = st
        if norm(form) == norm(e['lemma']): return e['ph']                 # strong pp = infinitive (behalen)
        sp = self.split_particle(e)
        if sp:
            part, pph, bph, b = sp
            rest = form[len(part):] if form.startswith(part) else form[len(part) - 1:] if part.endswith('n') and form.startswith(part[:-1]) else None
            if rest is None: return None
            if part[-1:] == b['lemma'][:1].lower() and part[-1:] in 'fnpsmltk':     # offëllen, annäipen: shared sound
                pph = join(pph, bph.split()[0])
            pph2 = pph if form.startswith(part) else ' '.join(pph.split()[:-1]) if pph.split()[-1:] == ['n'] else pph   # an -> a (n-rule)
            bst = (b['lemma'][:-2], schwa_r(bph[:-6])) if b['lemma'].endswith('en') and bph.endswith(' ax0 n') else None
            if not bst: return None
            if rest.startswith('ge') and norm(rest[2:]).rstrip('t') == norm(bst[0]).rstrip('t'):
                return join(pph2, 'g ax0', devoice(bst[1]), 't' if rest.endswith('t') and not devoice(bst[1]).endswith(' t') else '')
            if rest.startswith('ge') and norm(rest[2:]) == norm(b['lemma']): return join(pph2, 'g ax0', bph)
            return None
        if form.startswith('ge') and norm(form[2:]).rstrip('t') == norm(ssp).rstrip('t'):
            return join('g ax0', devoice(sph), 't' if form.endswith('t') and not devoice(sph).endswith(' t') else '')
        if norm(form).rstrip('t') == norm(ssp).rstrip('t') and form.endswith('t'):   # unstressed prefix / -éieren: no ge
            return join(devoice(sph), 't' if not devoice(sph).endswith(' t') else '')
        return None

    def verb_form(self, e, form):
        st = self.verb_stem(e)
        if not st: return None
        ssp, sph = st
        nf, ns = norm(form), norm(ssp)
        for end in ('st', 's', 't', ''):
            if nf == ns + end or (end and nf == ns + end.lstrip('s') and end == 'st' and ns.endswith('s')):
                base = devoice(sph)
                if end == 't' and base.endswith(' t'): return base
                if end in ('s', 'st') and base.endswith(' s'): return join(base, 't' if end == 'st' else '')
                return join(base, ENDING[end])
        return None

    # ---- adjectives and noun plurals: lemma + ending
    def suffixed(self, e, form, endings):
        w, ph = e['lemma'], e['ph']
        nf, nw = norm(form), norm(w)
        for end in endings:
            if nf == nw + norm(end) if end else nf == nw:
                if end and end[0] in 'ae':
                    if ph.endswith(' er0'):
                        t = ph.split()
                        if len(t) >= 2 and is_vowel(t[-2]) and not re.search(r'[eë]r$', w.lower()):
                            return join(' '.join(t[:-1]), 'r', ENDING[end])   # Broschür -> Broschüren (Mauer keeps its schwa: Maueren)
                        return join(ph[:-4], 'ax0 r', ENDING[end])          # Klibber -> Klibbere
                    t = ph.split()
                    if w.lower().endswith('r') and re.sub(r'\d', '', t[-1]) in ('uer', 'ier', 'aer', 'yer', 'oer'):
                        return join(ph, 'r', ENDING[end])                                          # Buer -> Bueren
                    return join(voice(ph, form[:len(form) - len(end)]), ENDING[end])
                return join(ph, ENDING[end])
            if w.endswith('e') and nf == norm(w[:-1]) + norm(end) and end and end[0] == 'e':   # Bourse -> Boursen
                return join(' '.join(ph.split()[:-1]) if ph.endswith('ax0') else voice(ph, form[:len(form) - len(end)]), ENDING[end])
        return None

    def derive(self, word):
        out = []
        for e in self.lem.get(word, []) or self.lower.get(word.lower(), []):
            out.append((e['lemma'], 'lemma', e['ph']))
        for kind, e in self.form.get(word, []):
            if kind == 'nrule' and e['ph'].endswith(' n'): out.append((e['lemma'], 'nrule', e['ph'][:-2]))
            elif kind == 'plural':
                p = self.suffixed(e, word, ('en', 'e', 'er', 's', 'n', 'es'))
                if p: out.append((e['lemma'], 'plural', p))
            elif kind == 'plural_nrule':
                p = self.suffixed(e, word + 'n', ('en', 'n'))
                if p and p.endswith(' n'): out.append((e['lemma'], 'plural_nrule', p[:-2]))
            elif kind == 'pp':
                p = self.pp(e, word)
                if p: out.append((e['lemma'], 'pp', p))
        if out: return dedupe(out)
        # verb forms: guess the infinitive
        w = word.lower(); guesses = set()
        for cut in ('', 's', 't', 'st'):
            if cut and not w.endswith(cut): continue
            s = w[:len(w) - len(cut)] if cut else w
            for cand in {s + 'en', s + 'n', re.sub(r'([aeiouäëéöü])\1', r'\1', s) + 'en'}:
                guesses.add(cand)
        for g in guesses:
            for e in self.lower.get(g, []):
                if e['pos'] == 'VRB':
                    p = self.verb_form(e, word)
                    if p: out.append((e['lemma'], 'verb', p))
        if out: return dedupe(out)
        # declined adjectives
        for end in ('en', 'er', 'es', 'em', 'e'):
            if w.endswith(end):
                s = w[:-len(end)]
                for g in {s, re.sub(r'(.)\1$', r'\1', s), s + 'e'}:
                    for e in self.lower.get(g, []):
                        if e['pos'] == 'ADJ':
                            p = self.suffixed(e, word, (end,))
                            if p: out.append((e['lemma'], 'adj', p))
        return dedupe(out)

def dedupe(xs):
    seen = set(); out = []
    for x in xs:
        if x[2] not in seen: seen.add(x[2]); out.append(x)
    return out
