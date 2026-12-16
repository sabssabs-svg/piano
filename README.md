# Piano sight-reading practice

A plain, black-and-white page for practising reading sheet music on the piano.

- **Single notes:** random notes on the treble or bass staff, or both mixed. Note names fade as you learn them. Notes you miss come back more often, and a Review button drills them.
  Tick **From a piece** to get the notes in order from a random piece instead: the melody for the right hand, the bass line for the left. Sharps and flats are shown, any octave counts, and it moves to another random piece at the end (or tap **Another piece**).
- **Pieces:** 21 public-domain classical pieces (Bach, Beethoven, Burgmüller, Chopin, Handel, Haydn, Mozart, Satie, Scarlatti, Tchaikovsky) on a grand staff. The next note to play is highlighted. Practise left hand, right hand or both, one passage on repeat or the whole piece.
- **Input:** a one-octave computer keyboard (A W S E D F T G Y H U J K = C to C) or the on-screen keys. MIDI keyboard support is planned.
- Works on phones and tablets. The settings menu (⚙) switches individual features on and off, and has dark and high-contrast modes.
- Profiles (⚙): **Albert** and **Test** are always there; **+ New** adds more. Each profile has its own progress and settings. Any profile can have its progress reset (settings stay). Profiles you added can also be renamed or deleted.
- **Progress** (tap the Correct counter, or ⚙ → Progress) is a record, not a plan. It shows minutes practised today and this week, days in a row, a 14-day chart, which single notes you've learned, and bars played in each piece.

## Run it

Serve the folder with any static web server and open `index.html`, for example:

```
python3 -m http.server 8000
```

Then go to http://localhost:8000. Opening `index.html` straight from disk won't load the pieces, because browsers block loading files that way.

To host it on GitHub Pages: Settings → Pages → Deploy from branch → `main`, folder `/`.

## Install it on an Android phone

1. Open the GitHub Pages address in **Chrome**.
2. Tap **⋮ → Add to Home screen → Install**.
3. It now opens full screen like an app, and works offline after the first visit. Pieces you've opened before stay available offline.

## Layout

| Path | What it is |
|---|---|
| `index.html` | The app |
| `sw.js`, `manifest.webmanifest`, `icon-*.png` | Offline use and installing to a phone's home screen |
| `samples.js` | Piano samples (embedded) and clef glyphs |
| `vexflow.js` | VexFlow 4.2.5, which draws the notation |
| `pieces/` | Pieces in the compact format the app reads |
| `music/` | Full converted scores and `SOURCES.md` (where each piece came from, and its licence) |
| `tools/` | Converters: score → JSON (`score_to_json.py`), checks (`validate_json.py`), JSON → app format (`to_app.py`) |
| `tests/` | Unit test (`node tests/core.test.js`) and Playwright browser tests |
| `research/` | Notes on learning-science evidence behind the features |

## Credits and licences

- **Piano sound:** [Salamander Grand Piano V3](https://archive.org/details/SalamanderGrandPianoV3) by Alexander Holm, CC BY 3.0 (trimmed, mono).
- **Clef glyphs:** Noto Music, SIL Open Font License 1.1.
- **Notation:** [VexFlow](https://github.com/0xfe/vexflow), MIT.
- **Scores:**
  - Mutopia Project editions, CC0 or CC BY-SA (2.5 or 4.0), as listed in `music/SOURCES.md`.
  - Handel's Passacaglia comes from Pierre Gouin's MIDI on IMSLP, CC BY-SA 4.0.
  - The music itself is public domain. The files derived from CC BY-SA sources keep that licence.
