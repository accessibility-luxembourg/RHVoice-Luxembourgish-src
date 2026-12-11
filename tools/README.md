# Pronunciation audit tools

Detect lexicon pronunciations in `lex.lex` that disagree with LOD (IPA) or with their own lemma.

1. Download the LOD export (data.public.lu, resource 2d20bba9-5073-48a4-aae5-f0d5c9a0d955) and unzip `new_lod-art.xml` into an untrusted data dir.
2. `python3 -I tools/lodcheck.py LOD.xml lex.lex tier1.tsv`  - lemma vs LOD IPA (status OK / DIFF / MISSING).
3. `python3 -I tools/derivcheck.py LOD.xml lex.lex tier2.tsv` - inflected forms (lemma+suffix): do the stem phones still match the LOD lemma?
4. `python3 -I tools/sample_for_review.py tier1.tsv tier2.tsv out` - stratified list for listening review.

`ipa_seg.py` holds IPA segmentation and lex.lex readers. The IPA->phone map is in `lodcheck.py` (`MAP`) and was derived by aligning the two sources.
Known noise in tier 2: French loanwords in lex.lex (nasals, r->rh) are flagged although their pronunciation is intended.

## Fallback-path benchmark (needs `foma`, `apt install foma`)

The runtime order for a word is: lexicon, then compound split (`compounds.foma`), then rules (`g2p.foma`).

- `g2pfoma.py` builds `.foma` sources into `.fst` and runs them in batch (`apply down`). `flookup` runs out of memory on `g2p.fst`, so the foma CLI is used.
- `g2pcheck.py REPO LOD_XML OUTDIR` runs the rules alone on all LOD lemmas.
- `heldout.py REPO LOD_XML OUTDIR [FRACTION] [SEED]` removes a random fraction of lemmas (plus inflections) from `lex.txt`/`heads.txt`/`mods.txt`, rebuilds the compound splitter in a temp copy of the repo, runs the real fallback chain and scores it against LOD IPA. `reports/heldout_seed0.tsv` is the result for FRACTION=0.1, SEED=0.

Seed 0 result: compound path 69% exact (n=639), rules path 27.5% exact, 48% within one phone edit (n=1996).
Stress is the largest rule error (790/1996). It is worst for final stress (-ie, -iv, -ent: 74-100% wrong) and for stress 3+ syllables from the end.
Caveat: distances count legitimate variation (vowel length, ae/ax) as errors, so they measure agreement with LOD, not audible badness.

## Learned stress rules (g2p.foma)

`stress_mine.py LOD_XML` finds word beginnings/endings with a consistent stress position in LOD (train/test split by word hash).
`g2p.foma` now applies the validated ones through its own mark (`learnedMark`), before the default penultimate-stress guesses, which skip words that carry it:

- unstressed prefixes ver- er- be- ze- ge-: stress on the next syllable
- stressed particles of- op- ub- uf- uk- ug- aus- zou-
- final-stressed endings -iv -ell -ant -är

Rules-only G2P over all 27,076 LOD lemmas, stress errors: 11,306 -> 9,734 (-14%); 1,735 words fixed, 163 broken.
The half of the words not used for mining improves as much as the half used (5,606 -> 4,848 vs 5,700 -> 4,886).
Held-out rules path, exact match: seed 0: 27.5 -> 30.0%, seed 1: 30.3%, seed 2: 29.3%. The compound path is unchanged.
Known losses: French loanwords with ge-/be- (gestionnaire, besoin) and -ant words with French nasals.
`ent-`, `us-`, `-éiert` and inflected suffix variants were tried and dropped (no gain or net loss).
The compiled `g2p.att` in RHVoice-Luxembourgish-bin must be rebuilt (`foma -f g2p.foma`) for the change to reach the voices.

## Audio demo of the stress rules

`make_stress_demo.py` builds before/after audio (output in `examples/stress-rules/`). It needs a dev build of RHVoice (`scons dev=yes languages=none`; with system Boost, the bundled Boost submodules are not needed), the `RHVoice-Luxembourgish-bin` language pack and the `RHVoice-Mil` voice laid out under RHVoice's `data/`.
`rhfst.py` converts foma `write att` output to RHVoice's binary `.fst` format (and reads/writes it); the converter was validated by producing audio identical to the shipped `g2p.fst`.
Caveat: when a word has several valid outputs, the arc order differs between foma versions, so ambiguous words (0.6% of lemmas) may differ from the shipped file.

## Consonant rules (g2p.foma)

`cons_mine.py LOD_XML G2P_LEMMAS_TSV s|g|j` tabulates LOD vs rule consonant by letter context (single-occurrence words).
`variants.py` builds cumulative variants of `g2p.foma` in a scratch directory and scores each (`opscore.py` prints exact matches and selected consonant error counts).
Applied, each measured as a net gain over all 27,076 LOD lemmas:

- `s` before `t`/`p` is [sh] after r/f and after be- ge- ze- an- ab- op- u- a-; elsewhere (vowel + st) it stays [s]. s after p/k before a vowel stays [s]. (s>sh errors 853 -> 114)
- `g` before r/l is a plosive; the old rule "g before schwa is [g]" was removed (it was wrong after front vowels; zz>g errors 415 -> 31); g after the particles zou- of- op- is [g].
- small loanword families with [zh]: -gie, dge, dj, ajor.
Exact match on all lemmas: 27.2% originally, 29.3% with the stress rules, 30.7% with the consonant rules (train and test halves agree).
Tried and dropped: `géi` -> zh (net loss), `a`+`ge` -> g (breaks agent/agence).
Known remaining: sh>s 520 (compound boundaries such as bau|steen, beispill), g>zz 475, s>z 459.
`make_consonant_demo.py` builds the before/after audio in `examples/consonant-rules/`.

## Reference-audio check with Sproochmaschinn (pilot)

- `sm_select.py` picks pilot words: known-good (lex = LOD), known-bad (user-dictionary corrections), tier-2 flags.
- `sm_fetch.py WORDS_TSV OUTDIR [MODEL]` gets Sproochmaschinn TTS audio. It makes one request every 6.5 s or more (documented limit: 10/min/session), backs off on 429, and caches results.
- `sm_score.py WORDS_TSV AUDIO_DIR OUT_TSV` scores lex.lex phones against the audio with the CTC phoneme model facebook/wav2vec2-xlsr-53-espeak-cv-ft. It reports the fit gap against the model's free decoding and the single phone edits that improve the fit most. It needs torch and transformers.
- `sm_report.py SCORE_TSV` separates known-good from known-bad entries and discounts edit types that are frequent on known-good words (recogniser or voice biases).

Pilot results (200 words, voice "claude") are in `reports/sproochmaschinn_pilot/`. The audio is not stored in the repo.
- As a stand-alone detector it is weak: good-vs-bad AUC is 0.61-0.65. At 10% false positives it flags 6/21 known-bad entries. False positives come from systematic biases (æi>aɪ, r dropped, ɕ>ʃ, initial d>t, schwa dropped).
- As confirmation of lexicon-internal candidates (tier 2) it is useful: 39/79 tier-2 words are flagged. Of those, 24 are forms of lemmas ending in -i (Profi -> Profie, Safari -> Safarie). lex.lex has the diphthong [iə] there, while the reference says [i(ː)], in agreement with the lemma.

## Checking what the voice really says

- `transcribe.py RHVOICE_DIR LANGPACK_DIR [LEX_ATT DOWNCASE_ATT] < texts`: phones from `RHVoice-transcribe-sentences` (the full voice, one `<s>` per line of input). It can install a rebuilt `lex.fst`/`downcase.fst` for the run. This is more reliable than the CTC recogniser.
- Hyphenated words (`tools/reports/hyphen_*`): the voice looks most of them up whole. A single-letter first part is split off and spelled (E-Mail, T-Shirt, U-Boot, x-belibege), and an apostrophe splits the word (`chef-d'` + `oeuvre`), so those parts need their own lex.txt keys.
