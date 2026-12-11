#!/usr/bin/env python3
"""Fetch LOD entry recordings (a speaker reading the lemma and its inflected forms, e.g. 'Ballon, Ballonen').
usage: lod_audio.py LOD_XML OUTDIR LEMMA [LEMMA ...]
Looks up the entry ids in the XML export, calls https://lod.lu/api/lb/entry/<id> (cached, >= 1 s between requests),
downloads entry.audioFiles.ogg and converts it to 16-bit WAV (needs the 'soundfile' module).
Writes OUTDIR/<id>.json, OUTDIR/<id>.ogg, OUTDIR/<id>.wav and appends OUTDIR/index.tsv (id, lemma, audioString)."""
import sys, os, json, time, urllib.request, xml.etree.ElementTree as ET
xml, out = sys.argv[1], sys.argv[2]; want = {w.lower() for w in sys.argv[3:]}
os.makedirs(out, exist_ok=True)
ids = []
for ev, el in ET.iterparse(xml, events=('end',)):
    if el.tag == 'entry':
        w = el.find('lemma').text
        if w and w.lower() in want: ids.append((el.get('id'), w))
        el.clear()
last = 0.0
def get(url):
    global last
    time.sleep(max(0, 1.0 - (time.time() - last))); last = time.time()
    req = urllib.request.Request(url, headers={'User-Agent': 'lex-pronunciation-check/0.1'})
    with urllib.request.urlopen(req, timeout=60) as r: return r.read()
done = set()
idx = os.path.join(out, 'index.tsv')
if os.path.exists(idx): done = {l.split('\t')[0] for l in open(idx, encoding='utf8')}
for i, w in ids:
    if i in done: continue
    jp = os.path.join(out, i + '.json')
    if not os.path.exists(jp): open(jp, 'wb').write(get(f'https://lod.lu/api/lb/entry/{i}'))
    e = json.load(open(jp, encoding='utf8'))['entry']
    a = (e.get('audioFiles') or {}).get('ogg')
    if not a: print(i, w, 'no audio'); continue
    op = os.path.join(out, i + '.ogg')
    if not os.path.exists(op): open(op, 'wb').write(get(a))
    import soundfile as sf
    data, sr = sf.read(op); sf.write(os.path.join(out, i + '.wav'), data, sr, subtype='PCM_16')
    with open(idx, 'a', encoding='utf8') as f: f.write(f"{i}\t{w}\t{e.get('audioString', '')}\n")
    print(i, w, repr(e.get('audioString')))
print('missing lemmas:', sorted(want - {w.lower() for _, w in ids}))
