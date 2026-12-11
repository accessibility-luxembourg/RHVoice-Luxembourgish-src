# Changes to the pronunciation lexicon (lex.lex / lex.txt), December 2026

This document describes the corrections made to the Luxembourgish pronunciation lexicon between 2026-12-06 and 2026-12-11: what was changed, why, on what evidence, and what was deliberately left alone. Nothing here has been committed yet.

## 1. Background

- **Two files.** `lex.lex` (one `word<TAB>phones` line per entry) is the source lexicon. `lex.txt` (spaced Foma format, `lex.foma`) is what is compiled into `lex.fst`, so **`lex.txt` is what the voice actually uses**. `convert-lexicon.py` was meant to generate `lex.txt` from `lex.lex`, but it does not reproduce the current `lex.txt` (it even stops on the comment lines of `lex.lex`), so every fix was made in both files.
- **Luxembourgish part only.** In `lex.lex`, Luxembourgish entries end at the line `# German words`; German, French and English entries follow. Only the part before that line was corrected, except for the invalid phones (section 3.6).
- **Lookup and case.** `lex.txt` keys are case-sensitive. Keys are lowercase, except where a Luxembourgish noun has the same spelling as a French or German word: then the noun gets a capitalised key (`Land`) and the other language keeps the lowercase key (`land`). Capitalised text uses the capitalised key if there is one, otherwise the lowercase key. This works through `downcase.fst`, which is built from `lex.txt`, so **`downcase.fst` must be rebuilt together with `lex.fst`**. All-caps keys make the voice fail ("Unknown phoneme"), so abbreviations cannot be handled in the lexicon.
- **Words missing from `lex.txt`** go to the compound splitter and then the letter-to-sound rules (`g2p.foma`).

## 2. Method

1. **Reference.** The LOD (Lëtzebuerger Online Dictionnaire): the IPA of the lemmas (XML export), the audio recordings of the entries (a speaker reading the lemma and its plural, through the LOD API), and the inflection tables (data.public.lu dataset). The Sproochmaschinn TTS was used as a second reference at the start.
2. **Derivation.** LOD gives IPA only for lemmas. Inflected forms were derived from the lemma's LOD pronunciation with regular endings (`tools/patterns/paradigm.py`): verb forms, participles, n-rule forms, plurals, adjective endings. On forms already in `lex.txt` the derivation agrees for 89–99.8 % of forms, depending on the type.
3. **Candidates.** Forms whose `lex.txt` value differs from the derivation, grouped by type of error. Each group was reviewed by hand; differences due to the limits of the derivation rules were left out.
4. **Check.** For each group: audio samples with the full voice ("now" vs "proposed", RHVoice Mil, rate 65, in `examples/<group>/`), the phones the voice really says (`tools/transcribe.py`, built on `RHVoice-transcribe-sentences`), and where possible the LOD recordings, analysed with a phoneme recogniser.
5. **Decision and patch.** Each group was decided by the maintainer after listening; the patch (`tools/reports/<group>_patch/`: diffs of both files and `changes.tsv`) was applied only after explicit approval. A change in `lex.lex` was made only on lines that held exactly the old value.

**Minimal changes.** Only the faulty part of a pronunciation was changed; everything else kept the `lex.txt` value. In particular, stress, voicing (e.g. `zz`/`ch` before -s/-t) and notation variants (`ie r` / `ier r`) were not touched (decisions in section 4).

## 3. Changes, by type

Counts are entries (lines of `lex.lex`, keys of `lex.txt`). "lex.txt only" means the entry is new in `lex.txt`; the matching `lex.lex` lines were aligned later (section 3.9).

### 3.1 Plurals and n-rule forms

| Change | Entries | Example (before → after) | Evidence |
|---|---|---|---|
| `-ien`/`-ie` plurals of nouns in `-i`: diphthong `ie` → lemma vowel + schwa | 216 + 2 (Jacuzzi) | `Safarien = … r ie0 n` → `… r ii0 ax0 n` | LOD plurals; Sproochmaschinn; decision B |
| Plurals of nouns in `-on`: nasal kept + schwa | 97 | `Ballonen = b a1 l oo0 ax0 n` → `b a1 l on0 ax0 n` | LOD recordings; decision B |
| Schwa missing in Chutten, Lacunnen (+ n-rule forms) | 5 | `Chutten = sh y1 t n` → `sh y1 t ax0 n` | LOD recordings |
| Plurals of nouns in `-an`/`-in`: nasal of the lemma restored | 33 | `Cousinen = k u1 z ii0 ax0 n` → `k u1 z in0 ax0 n` | LOD recordings |
| Plurals and n-rule forms missing the schwa, or truncated | 616 | `Galaxien = … ii1 n` → `… ii1 ax0 n`; `Grouppe = g r u1 p` → `… p ax0`; `Taillen = t a1 j n` → `t a1 j l ax0 n` | LOD recordings (467 of 502 fit the proposed form) |
| Missing schwa with voicing of the consonant (as in 883 other plurals) | 83 | `Ambassaden = … aa1 t n` → `… aa1 d ax0 n` | lex.txt convention; option B |
| r missing before the ending | 146 | `Frisure = … z uu1 ax0` → `… z uu1 r ax0` | LOD recordings (r heard in 64 of 65) |
| Plurals of nouns in `-u`: ü lost / diphthong `ue` → vowel + schwa | 29 | `Menuen = … n ue1 n` → `… n yy1 ax0 n`; `Kanuen = … n ue0 n` → `… n uu0 ax0 n` | LOD recordings (schwa in all 17) |
| `Parfume` | 1 | `p a1 r f uu0 ax0` → `p a1 r f in0 ax0` | decision B |

### 3.2 Vowels and consonants in inflected forms

| Change | Entries | Example | Evidence |
|---|---|---|---|
| ü read as u in inflected forms of French loans | 34 | `Procureuren = … k u0 r …` → `… k y0 r …` | lemma in LOD and lex.lex |
| `-éier` verb stem without the vocalised r | 66 | `abdiquéier = … ei1 ax0` → `… ei1 er0` | 3,221 other forms in lex.txt |
| `chs` read as `ks`, or `ks` as `chs` | 60 | `sichs = z i1 k s` → `z i1 ch s`; `Béchse = … ch z ax0` → `… k z ax0` | lemma (LOD) |
| Sounds missing or doubled | 50 | `Atheisten = … s ax0 n` → `… s t ax0 n`; `Quizze = … ts ts ax0` → `… ts ax0`; `vermurks = … k s s` → `… k s` | lemma (LOD) |
| `au`/`aeu` and nasal vowels | 10 | `Austeren = aeu1 …` → `au1 …`; `Antennen = an0 n t …` → `a0 n t …` | LOD IPA and recordings |
| Mixed errors: `ge-` mangled, ü + schwa lost, doubled or wrong final sounds, wrong consonants | 53 | `opgedeckt = o1 p zz ae0 d ax0 k t` → `o1 p g ax0 d ae0 k t`; `Modullen = … u1 l n` → `… y1 l ax0 n`; `jäiz = zz aei1 ts` → `j aei1 ts` | lemma (LOD) |
| Vowel different from the lemma (mostly loans read by their spelling) | 46 | `Bagele = b a1 …` → `b ei1 …`; `Genen = g ax1 …` → `g ee1 …`; `Accueile = … ii1 …` → `… ooe1 …` | lemma (LOD) |
| Broken interpolated forms (truncated, sounds dropped) | 122 | `kooperéiert = k oo1 o0 p e0 t` → `k oo0 o0 p e0 r ei1 er0 t`; `checkt = t sh t` → `t sh ae1 k t` | derivation from the lemma |

### 3.3 Separable participles

`ge-` after the particle was written `zz` [ʑ] in about half of the participles and `g` in the other half. Decision: `g` everywhere.

| Change | Entries | Example |
|---|---|---|
| `zz` → `g` after the particle | 241 + 48 (with the vowel patch) + 4 (with the au/aeu patch) | `opgemaach = o1 p zz ax0 m aa0 xh` → `o1 p g ax0 m aa0 xh` |

### 3.4 Words that were missing from lex.txt (the rules read them)

Most of these words had several conflicting pronunciations in `lex.lex` (for example from separable-verb paradigms with the stress on the particle) and had been left out of `lex.txt`.

| Change | lex.txt keys | Example |
|---|---|---|
| Missing words, pronunciation derived from the LOD lemma and checked against the lex.lex candidates | 333 | `füg = f yy1 ch`, `zementéier = ts ax0 m ae0 n t ei1 er0`, `Portugal` |
| Ambiguous words and manual cases, chosen by the maintainer (including `turbot` with `u`) | 47 | `ënnerstellen`, `Kristall`, `feminin`, `mech`, `dech`, `turbot = t u1 r b oo0` |
| LOD single words missing from the voice (common verbs, stress, case-separated homographs) | 47 + 6 changed | `stellen = sh t ae1 l ax0 n` (rules: `ax1`), `rechent`, `Maischen` / `maischen` |
| Luxembourgish words that are also in `enwords.txt`, misread by the rules | 86 (115 added, 29 English loans removed again) | `net = n ax1 t` (rules: `n ae1 t`), `es = ax1 s`, `an = a1 n`, `national` |
| Hyphenated and apostrophe words: the voice splits them, so the parts need keys | 6 + 2 | `shirt` (T-Shirt), `chef-d'` + `oeuvre`, `Pluriels`, `belibege` (x-belibege) |
| Pronomen: forms with m removed, forms without m added | lex.lex −2, lex.txt +2 | `pronomen = p r o1 n on0 ax0 n` |
| Single decisions | 3 | `si = z i1`; capitalised key `Si` (the note, `s ii1`) removed so that sentence-initial "Si" is the pronoun; `Maische = m ai1 s j ax0` |
| LOD lemmas | 7 changed + 3 added | `ondugend` (`uu`), `Playoff` (`ei`, + `Playoffe`), `ragoût = Ragoût = r a1 g uu0` |

### 3.5 Luxembourgish words read with the French or German pronunciation

When a Luxembourgish noun has the same spelling as a French or German word, it needs a capitalised key in `lex.txt`. For 42 nouns that key was missing, so the voice used the foreign entry ("Dat Land ass schéin" was read with French [lɑ̃]). 42 capitalised keys were added (lex.txt only), with the lex.lex pronunciation (`Land = l a1 n t`, `Statut`, `Job`, `Monsieur`…).

### 3.6 Invalid phones

101 entries contained symbols that are not phones of the voice (`ː` in 99 French forms of `courir`-type verbs, `e10` in `Bassengen`, `ʊ` in `browser`). RHVoice stops reading the whole text on such a word. Fixed in both files (the only changes outside the Luxembourgish part of `lex.lex`): `accourra = a0 k u0 rh ː a1` → `a0 k u0 rh a1`.

### 3.7 Abbreviations

Abbreviations are spelled by the tokenizer or need all-caps keys, which break the voice, so they were not put in the lexicon. Their LOD pronunciations are in `dict.txt` (user-dictionary format, not deployed) and `tools/reports/abbreviations_for_dict.tsv`.

### 3.8 Totals

Compared with the last commit:

- **lex.txt:** 570 keys added, 1 removed (`Si`), 2,059 values changed.
- **lex.lex** (Luxembourgish part): 68,500 → 68,290 entries; 2,234 lines removed and 2,024 added (corrected values, duplicates removed, entries added). Outside the Luxembourgish part: 100 lines (invalid phones).

### 3.9 Aligning lex.lex with lex.txt

At the end, the Luxembourgish part of `lex.lex` was brought in line with `lex.txt`: 246 outdated duplicate lines removed (a word with several values, one of which is the `lex.txt` value), 33 values replaced, and 38 entries added (words that only `lex.txt` had), in a block `# Added 2026-12` just before `# German words`. Since then no Luxembourgish word of `lex.lex` differs from `lex.txt`. Where `lex.lex` had two readings of a homograph with the same case (separable and inseparable verbs such as `ëmstellen`), only the reading chosen for `lex.txt` was kept. 314 words that only the rules handle are unchanged.

## 4. Deliberately not changed

| What | Entries | Reason |
|---|---|---|
| Stress only (two main stresses, a stressed final `ë`, missing stress) | about 580 | barely audible; decision 2026-12-10 |
| Devoicing before -s/-t (`beweegs = … zz s`) and `z` after a voiceless consonant (`Luchse = … k z ax0`) | 293 | kept as in lex.txt after listening; patch kept in `tools/reports/devoicing_patch/` |
| Notation variants (`ie r` / `ier r`, `yer` / `yy er0`) | about 500 | not errors |
| Minor unstressed length or schwa-quality differences | about 100 | too subtle |
| Words of LOD multi-word expressions (place and species names, Latin phrases) | 92 proposed | not applied; patch kept in `tools/reports/multiword_patch/` |
| English loans (cool, sexy, style, Internet…) | 29 | the language switch counts Luxembourgish and English words in a sentence |
| Individual cases kept as they were | – | `stattfannen`/`stattfonnt` (LOD recording has `ʃt`), `Vioul`, `pasteuriséiert`, `Salomonen`, the verb forms `bau`, `haus`… (they have `au`, unlike the nouns) |
| Spelled letters (letter U short, E/T in E-Mail, T-Shirt) | – | spelling rules, not the lexicon; U kept short (decision) |
| User dictionary overrides (`david`, `sam`) | – | outside the lexicon |
| Words in `enwords.txt` other than those of section 3.4 | – | for example `checks` keeps its broken value `t sh s` |

## 5. Where to find everything

- `examples/<group>/README.md`: for each group, the issue, the decision, and audio before/after (git-ignored LOD recordings in `lod_reference/`).
- `tools/reports/<group>_patch/`: `lex.lex.patch`, `lex.txt.patch`, `changes.tsv` (old and new value of each entry).
- `tools/`: `paradigm.py` and `missing_words.py` (derivation from LOD), `add_entries.py` and `make_patch.py` (patches), `transcribe.py` (phones the voice really says), `voice_ab_audio.py` and `now_vs_lex_audio.py` (audio), `lod_audio.py` and `lod_score.py` (LOD recordings), `lexphones.py` (LOD IPA to lex phones).
- `CHECKLIST.md`: status of each category.

## 6. Still to do

- Rebuild `lex.fst` and `downcase.fst` from `lex.txt` and test the voices: none of these changes is audible in an installed voice before that.
- The `g2p.foma` rule experiment is kept on the branch `experiment-g2p-extension` (commit 3272f2e) and is not part of these changes. The rules only affect words missing from the lexicon; 28,822 LOD words (mostly inflected adjective forms, plurals and lemmas) are in that situation.
- Commit `lex.lex` and `lex.txt` (and, if wanted, `tools/`, `examples/` and this document).
