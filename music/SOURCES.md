# Sources

All compositions are public domain (composers died more than 70 years ago). The licence below is the licence of the **encoding/edition** used.

## Converted pieces

| File | Piece | Source URL | Edition | Encoding licence |
|---|---|---|---|---|
| `bach-prelude-c-bwv846.json` | J. S. Bach, Prelude in C major, BWV 846 (WTC I) | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=5 | Mutopia Project LilyPond typesetting, Mutopia-2011/09/12-5. Source edition: "Unknown". File `ftp/BachJS/BWV846/wtk1-prelude1/wtk1-prelude1.ly` in https://github.com/MutopiaProject/MutopiaProject | CC0-1.0 |
| `beethoven-fur-elise-woo59.json` | L. van Beethoven, Für Elise, WoO 59 | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=931 | Mutopia-2015/08/18-931, after Breitkopf & Härtel 1888. File `ftp/BeethovenLv/WoO59/fur_Elise_WoO59/fur_Elise_WoO59.ly`. Repeats are written out in playing order (125 bars, bar 0 = pickup) | CC0-1.0 |

## Pending: Handel, Passacaglia (Passacaille) from Suite No. 7 in G minor, HWV 432

- **Not converted yet.** No machine-readable keyboard encoding was reachable from this environment.
  - It is not in the Mutopia collection (checked the whole `ftp/HandelGF` tree).
  - It is not in the music21 corpus.
  - No suitable GitHub, OpenScore or KernScores encoding was found.
  - imslp.org is blocked by this workspace's network policy.
- **Best licensed source** is IMSLP: https://imslp.org/wiki/Suite_in_G_minor,_HWV_432_(Handel,_George_Frideric)
  - Pierre Gouin's harpsichord MIDI of the Passacaille, CC BY-SA 4.0: https://imslp.org/images/b/b5/PMLP29691-Handel_432_Suite_7_Passacaille.mid
  - Gouin's matching engraved PDF (CC BY-SA 4.0), to check the bars against: https://imslp.org/images/c/c8/WIMA.c5cb-Handel_Suite7_Passacaille.pdf
  - Alain Brunet's complete suite (HG II text, CC BY-SA 4.0) as a second PDF reference.
- **Licence consequence:** derived JSON stays CC BY-SA 4.0. Credit Pierre Gouin and share alike.
- **To build once the MIDI is in `music/raw/imslp/gouin-passacaille.mid`** (download it, or allow imslp.org):

```
python3 -I tools/score_to_json.py music/raw/imslp/gouin-passacaille.mid \
  -o music/handel-passacaglia-hwv432.json --id handel-passacaglia-hwv432 \
  --title "Passacaglia (Passacaille) from Suite No. 7 in G minor, HWV 432" \
  --composer "George Frideric Handel" --year 1720 \
  --source-url "https://imslp.org/wiki/Suite_in_G_minor,_HWV_432_(Handel,_George_Frideric)" \
  --edition "Pierre Gouin (Les Éditions Outremontaises) MIDI, IMSLP PMLP29691" \
  --license "CC BY-SA 4.0 (music public domain)" --key "G minor" --time-sig 3/4 --tempo 72
python3 -I tools/validate_json.py music/handel-passacaglia-hwv432.json \
  --source-midi music/raw/imslp/gouin-passacaille.mid --render music/build/handel-first8.png
```

  - Add `--parts 0,1` if the MIDI has extra tracks.
  - Add `--pickup` if it begins with an upbeat.
  - Then compare the rendered bars with Gouin's PDF.

## Stage 2 candidates (all in the Mutopia git repo, `ftp/...`; licence read from each .ly header)

| Composer | Piece | Mutopia path (id) | Source edition | Licence |
|---|---|---|---|---|
| Bach | Invention No. 1 in C, BWV 772 | `BachJS/BWV772/bach-invention-01` (40) | Bach-Gesellschaft | CC BY-SA 4.0 |
| Mozart | Sonata in C, K. 545, I (Sonata facile) | `MozartWA/KV545/K545-1` (998) | IMSLP scan | CC BY-SA 4.0 |
| Beethoven | Für Elise, WoO 59 | done (see above) | Breitkopf 1888 | CC0 |
| Chopin | Prelude in E minor, Op. 28 No. 4 | `ChopinFF/O28/Chop-28-4` (468) | Peters 1879 | CC0 |
| Schumann | Träumerei, Op. 15 No. 7 | `SchumannR/O15/SchumannOp15No07` (504) | 1900 | CC0 |
| Satie | Gymnopédie No. 1 | `SatieE/gymnopedie_1` (37) | Dover | CC0 |
| Clementi | Sonatina Op. 36 No. 1 | `ClementiM/O36/sonatina-1` (804) | Schirmer 1893 | CC0 |
| D. Scarlatti | Sonata K. 11 | `ScarlattiD/K11/sonatensatz` (141) | Tonger, 19th c. | CC0 |
| Haydn | Sonata Hob. XVI:27, I | `HaydnFJ/HOB-XVI-27/hob-xvi-27-i-allegro-con-brio` (185) | Peters 1880s | CC0 |
| Grieg | Albumblad in E minor, Op. 12 No. 7 (Mutopia title "Albumblatt in E minor") | `GriegE/O12/No03_Albumblatt` (2194) | Schirmer 1902 | CC BY-SA 4.0 |
| Debussy | Clair de lune (Suite bergamasque, 1905) | `DebussyC/L75/debussy_Ste_Bergamesq_Clair` (1778) | Fromont 1905 | CC0 |
| Tchaikovsky | March of the Wooden Soldiers, Op. 39 No. 5 | `TchaikovskyPI/O39/05MarchOfTheWoodenSoldiers` (1806) | Schirmer 1904 | CC0 |

- Source URL pattern: `https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=<id>`.
- Alternatives also in Mutopia include:
  - Chopin, Nocturne Op. 9 No. 2
  - Debussy, Arabesque No. 1
  - Satie, Gnossienne No. 1

## Added for Stage 2 (15 Dec 2026)

Converted with `tools/build_stage2.sh` (Schumann and Haydn sources first updated with LilyPond `convert-ly`), checked with `tools/validate_json.py`, then compacted for the app with `tools/to_app.py` → `app/pieces/`.

| File | Mutopia id | Licence | Check |
|---|---|---|---|
| bach-invention-1-bwv772 | 40 | CC BY-SA 4.0 | pass |
| mozart-sonata-k545-1 | 998 | CC BY-SA 4.0 | pass |
| chopin-prelude-op28-4 | 468 | CC0 | pass |
| satie-gymnopedie-1 | 37 | CC0 | pass |
| scarlatti-sonata-k11 | 141 | CC0 | pass |
| haydn-sonata-hob16-27-1 | 185 | CC0 | pass |
| tchaikovsky-wooden-soldiers-op39-5 | 1806 | CC0 | pass |
| schumann-traumerei-op15-7 | 504 | CC0 | FAIL (37 extra notes): not in app |
| grieg-albumblatt-op12-7 | 2194 | CC BY-SA 4.0 | FAIL (8 extra notes): not in app |

## Added 16 Dec 2026

Converted with `tools/build_more.sh`: each source folder is copied and upgraded with LilyPond `convert-ly` first. Every piece passes `tools/validate_json.py`, with the round-trip giving 0 missing and 0 extra notes. Embedded Scheme was reviewed and allowed only where it is layout-only (Invention 8, Chopin Op. 28 No. 20, Moonlight).

| File | Mutopia id | Licence |
|---|---|---|
| bach-minuet-g-anh114 | 75 | CC0 |
| bach-minuet-g-minor-anh115 | 76 | CC0 |
| bach-minuet-g-anh116 | 77 | CC0 |
| bach-prelude-bwv999 (this edition in D minor) | 60 | CC0 |
| bach-invention-8-bwv779 | 61 | CC0 |
| burgmuller-candeur-op100-1 | 202 | CC0 |
| burgmuller-arabesque-op100-2 | 203 | CC0 |
| burgmuller-pastorale-op100-3 | 218 | CC0 |
| burgmuller-innocence-op100-5 | 214 | CC0 |
| chopin-prelude-op28-20 | 472 | CC0 |
| beethoven-moonlight-op27-2-1 (quantised to a 1/12 grid so dotted rhythms over triplets survive) | 276 | CC BY-SA 2.5 |
| chopin-prelude-op28-7 | 470 | CC0. Not used: 23 notes after the grace note in bar 11 came out a beat late |
