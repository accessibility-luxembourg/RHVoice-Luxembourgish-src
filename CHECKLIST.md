# Pronunciation fixes: checklist

Status on 2026-12-10. Each category follows the same steps: candidates → test audio (`examples/<category>/`) → your decision → patch (`tools/reports/<category>_patch/`) → applied. Not proposed: stress-only and voicing-only differences, and English loans from `enwords.txt` (decisions of 2026-12-10). The counts in "To do" date from before the latest patches and will be recomputed before each step.

## To do

### Housekeeping
- [ ] Commit the lexicon fixes.

## Done
- [x] Build check (2026-12-11): `lex.foma` and `downcase.foma` compile from the current lex.txt (310,216 entries); the voice files are built in the separate language-pack repository
- [x] `g2p.foma` rule experiment: committed on branch `experiment-g2p-extension` (3272f2e); reverted here, g2p.foma is the master version (2026-12-11)
- [x] lex.lex brought in line with lex.txt (Luxembourgish section: 246 outdated duplicates removed, 33 values replaced, 38 entries added), applied 2026-12-11
- [x] Words of LOD multi-word expressions (92 keys proposed, cut out of the expressions' IPA): not applied (decision 2026-12-11); patch kept in `tools/reports/multiword_patch/`
- [x] Vowel differences in inflected forms (46 vowel errors: Bagele, Genen, Accueile…; 48 separable participles `zz` → `g`), applied 2026-12-11; pasteuriséiert kept as it was; minor length/schwa-quality changes not fixed
- [x] Remaining consonant / mixed / missing-extra errors (53: `opgedeckt` ge-, `Modullen` ü + schwa, `nervt` r r, `jäiz`, `Gendaarmen`…), applied 2026-12-11; 54 others reviewed and left out
- [x] LOD lemmas: ondugend (`uu`), Playoff (`ei`, + Playoffe), ragoût = Ragoût (`r a1 g uu0`, + plurals), applied 2026-12-10; stattfannen and Vioul kept as they are
- [x] `au`/`aeu` (6) and nasal vowels (4) in inflected forms (Austeren, opgetaucht, Antennen, Brigangen…), applied 2026-12-10; `bau`, `haus`… are verb forms with `au` and stay as they are
- [x] Plurals of nouns in -u (29: ü lost `Menuen` → `yy1 ax0 n`, `-ue` → `uu ax0`, as for -i), applied 2026-12-10; LOD recordings have the schwa in all 17
- [x] Sounds missing or doubled (50: `Atheisten` t, `Proteinne` n, `Quizze` ts ts, `vermurks` s s…), applied 2026-12-10. About 180 other cases were bugs in the derivation rules (now fixed); lex.txt was right
- [x] `chs` read as `ks` or the reverse (60: `sichs = … k s` → `… ch s`, `Béchse = … ch z` → `… k z`), applied 2026-12-10
- [x] Plurals missing the schwa, with voicing (83: `Ambassaden = … t n` → `… d ax0 n`, option B, as in the 883 other plurals), applied 2026-12-10
- [x] r missing before the ending (146: `Frisure = … uu1 ax0` → `… uu1 r ax0`), applied 2026-12-10; LOD recordings have the r in 64 of 65
- [x] Single decisions, applied 2026-12-10: `si` = `z i1`; the capitalised key `Si` (note, `s ii1`) removed so sentence-initial "Si" is the pronoun; `Maische` = `m ai1 s j ax0` (n-rule form of `Maischen`)
- [x] User dictionary (`dict.txt`) items: dropped from the list (decision 2026-12-10)
- [x] Separable participles (241: `ge-` after the particle `zz` → `g`), applied 2026-12-10
- [x] `-éier` verb stem (66: `ei1 ax0` → `ei1 er0`), applied 2026-12-10
- [x] Devoicing before s/t (226) and s after a voiceless consonant (67): not to be applied, lex.txt kept as it is (decision 2026-12-10; patch kept in `tools/reports/devoicing_patch/`)
- [x] Stress (double or missing main stress, about 580 entries): not to be fixed (decision 2026-12-10)
- [x] Clear errors (616: plurals and n-rule forms missing the schwa, truncated forms), applied 2026-12-10
- [x] Luxembourgish words that are also English: 115 keys added 2026-12-10, then 29 clearly English loans removed (cool, sexy, style, Internet…; `tools/reports/english_collisions_patch/removed_keys.txt`) because the language switch counts LB/EN words. 86 kept (net, es, an, national, total, digital…)
- [x] Invalid phones (101: `ː` in French courir-type forms, `Bassengen`, `browser`), applied 2026-12-10; the voice no longer stops on them
- [x] `-ie`/`-ien` plurals of nouns in `-i` (216 + 2 Jacuzzi), `ü` in inflected forms (34)
- [x] `-on` plurals (97) and missing schwa in Chutten/Lacunnen (5)
- [x] `-an`/`-in` plurals (33), Parfume, Pronomen
- [x] Luxembourgish nouns read with the French/German pronunciation (42 capitalised keys)
- [x] Words missing from lex.txt (333 + 47 chosen + sauge/moule/turbot), broken interpolated forms (122 + x-belibege)
- [x] Hyphenated words (6 keys: shirt, oeuvre, chef-d', Pluriels)
- [x] LOD single words missing from the voice (47 keys, 6 changes); abbreviations moved to `dict.txt`
- [x] Letter U in spelling: kept short (decision)
