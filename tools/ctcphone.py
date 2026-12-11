"""Shared code: lex.lex phones -> phoneme-model tokens, and CTC scoring of phone sequences against audio
(facebook/wav2vec2-xlsr-53-espeak-cv-ft). Needs torch, transformers, soundfile, scipy."""
import numpy as np, soundfile as sf, torch
from scipy.signal import resample_poly
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
M = 'facebook/wav2vec2-xlsr-53-espeak-cv-ft'
proc = Wav2Vec2Processor.from_pretrained(M); model = Wav2Vec2ForCTC.from_pretrained(M).eval()
vocab = proc.tokenizer.get_vocab(); inv = {i: t for t, i in vocab.items()}; BLANK = vocab['<pad>']
P = {  # lex.lex phone (without stress digit) -> model tokens
 'a': ['ɑ'], 'aa': ['aː'], 'ae': ['æ'], 'aae': ['ɛ'], 'aei': ['æi'], 'aeu': ['æ', 'ʊ'], 'ai': ['aɪ'], 'an': ['ɑ̃'], 'au': ['aʊ'],
 'ax': ['ə'], 'e': ['e'], 'ee': ['eː'], 'ei': ['əɪ'], 'er': ['ɐ'], 'i': ['i'], 'ie': ['iə'], 'ier': ['iː', 'ɐ'], 'ii': ['iː'],
 'in': ['ɛ̃'], 'o': ['o'], 'oi': ['ɔɪ'], 'on': ['ɔ̃'], 'oo': ['oː'], 'ooe': ['œː'], 'oce': ['œ'], 'u': ['u'], 'ue': ['u', 'ə'], 'uer': ['uː', 'ɐ'],
 'uu': ['uː'], 'y': ['y'], 'yy': ['yː'], 'aer': ['ɛː', 'ɐ'], 'oer': ['œː', 'ɐ'], 'yer': ['yː', 'ɐ'], 'ear': ['ɛ', 'ɐ'],
 'b': ['b'], 'ch': ['ɕ'], 'd': ['d'], 'f': ['f'], 'g': ['ɡ'], 'h': ['h'], 'j': ['j'], 'jw': ['j'], 'k': ['k'], 'l': ['l'], 'm': ['m'],
 'n': ['n'], 'ng': ['ŋ'], 'nh': ['ɲ'], 'p': ['p'], 'r': ['ʁ'], 'rh': ['ɣ'], 's': ['s'], 'sh': ['ʃ'], 't': ['t'], 'ts': ['ts'],
 'v': ['v'], 'w': ['w'], 'xh': ['χ'], 'z': ['z'], 'zh': ['ʒ'], 'zz': ['ʑ'], 'dh': ['ð'], 'th': ['θ'], 'dz': ['d', 'z'], 'dzh': ['dʒ']}
CONF = [['s', 'ʃ', 'z', 'ʒ'], ['ɡ', 'ɣ', 'ʁ', 'ʑ', 'ɕ', 'j', 'ʒ', 'χ', 'k'], ['ɕ', 'ʃ', 'χ', 'k'], ['f', 'v'], ['t', 'd'], ['p', 'b'],
        ['ɑ', 'aː', 'æ'], ['æ', 'ɛ', 'e', 'ə'], ['o', 'oː', 'ɔ'], ['e', 'eː', 'ɛ'], ['i', 'iː', 'iə'], ['u', 'uː'], ['y', 'yː', 'u', 'i'],
        ['ə', 'ɐ', 'e', 'æ'], ['əɪ', 'aɪ', 'eː', 'æi'], ['aʊ', 'æ'], ['œː', 'yː', 'eː', 'ə'], ['ɑ̃', 'ɑ'], ['ɔ̃', 'o'], ['ɛ̃', 'ɛ', 'i']]
ALT = {}
for grp in CONF:
    for a in grp: ALT.setdefault(a, set()).update(x for x in grp if x != a)
def toks(phones):
    out = []
    for p in phones.split():
        b = p.rstrip('0123456789')
        out += P.get(b, ['<unk>'])
    return out
def logprobs(path):
    a, sr = sf.read(path, dtype='float32')
    if a.ndim > 1: a = a.mean(1)
    if sr != 16000: a = resample_poly(a, 16000, sr).astype('float32')
    with torch.no_grad():
        x = proc(a, sampling_rate=16000, return_tensors='pt').input_values
        return torch.log_softmax(model(x).logits[0], -1)
def nll(lp, seq):
    ids = [vocab.get(t, vocab['<unk>']) for t in seq]
    if not ids: return float('inf')
    return torch.nn.functional.ctc_loss(lp[:, None, :], torch.tensor([ids]), torch.tensor([lp.shape[0]]), torch.tensor([len(ids)]),
                                        blank=BLANK, reduction='sum', zero_infinity=False).item()
def greedy(lp):
    ids = lp.argmax(-1).tolist(); out = []; prev = None
    for i in ids:
        if i != prev and i != BLANK: out.append(inv[i])
        prev = i
    return out
