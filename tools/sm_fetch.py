#!/usr/bin/env python3
"""Fetch Sproochmaschinn TTS audio for a word list, politely: one TTS request at a time, >= 6.5 s apart
(documented limit: 10 TTS requests per minute per session), backoff on HTTP 429, results cached on disk.
usage: sm_fetch.py WORDS_TSV OUTDIR [MODEL=claude]
Writes OUTDIR/<n>.wav and appends to OUTDIR/index.tsv (n, word, model, duration, status)."""
import sys, os, json, time, base64, csv, urllib.request, urllib.error
BASE = 'https://sproochmaschinn.lu'
words_tsv, out = sys.argv[1], sys.argv[2]; model = sys.argv[3] if len(sys.argv) > 3 else 'claude'
os.makedirs(out, exist_ok=True)
def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Content-Type': 'application/json', 'User-Agent': 'lex-pronunciation-check/0.1'})
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
idx = os.path.join(out, 'index.tsv'); done = set()
if os.path.exists(idx):
    done = {(r[1], r[2]) for r in csv.reader(open(idx, encoding='utf8'), delimiter='\t') if len(r) > 4 and r[4] == 'ok'}
words = [r['word'] for r in csv.DictReader(open(words_tsv, encoding='utf8'), delimiter='\t')]
sid = call('POST', '/api/session')['session_id']; last = 0.0
for n, w in enumerate(words):
    if (w, model) in done: continue
    for attempt in range(6):
        wait = 6.5 - (time.time() - last)
        if wait > 0: time.sleep(wait)
        last = time.time()
        try:
            rid = call('POST', f'/api/tts/{sid}', {'text': w, 'model': model})['request_id']
            for _ in range(90):
                time.sleep(1.5)
                res = call('GET', f'/api/result/{rid}')
                if res.get('status') in ('completed', 'failed', 'error'): break
            if res.get('status') != 'completed': raise RuntimeError(res.get('status'))
            r = res['result']; open(os.path.join(out, f'{n:04d}.wav'), 'wb').write(base64.b64decode(r['data']))
            with open(idx, 'a', encoding='utf8') as f: f.write(f"{n:04d}\t{w}\t{model}\t{r.get('duration', 0):.2f}\tok\n")
            print(n, w, 'ok', flush=True); break
        except urllib.error.HTTPError as e:
            if e.code == 429: print('429, backing off', flush=True); time.sleep(30 * (attempt + 1)); continue
            if e.code == 404: sid = call('POST', '/api/session')['session_id']; continue   # session expired
            print(n, w, 'HTTP', e.code, flush=True); time.sleep(10)
        except Exception as e:
            print(n, w, 'error', e, flush=True); time.sleep(10)
    else:
        with open(idx, 'a', encoding='utf8') as f: f.write(f"{n:04d}\t{w}\t{model}\t0\tfailed\n")
print('done', flush=True)
