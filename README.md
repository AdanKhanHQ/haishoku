# 配色 Haishoku

A local desktop dictionary of colour combinations: the 159 named inks and 348 printed
combinations from *A Dictionary of Color Combinations* (Sanzo Wada), plus harmonies the app
derives from them and ranks with a small on-device engine.

Everything is offline. There is no account, no network call, and no telemetry.

![three colour bands on paper](src-tauri/icon-src.png)

## Run it

```bash
cargo tauri dev      # from the repo root
cargo tauri build    # .app / .dmg (and .msi / .exe on Windows)
```

Requirements: Rust (stable) and Node is *not* needed — the front end is plain HTML, CSS and
ES modules served from `src/`, with no bundler and no framework. On macOS, the Command Line
Tools are enough; Xcode is not.

## What it does

- **Find a colour** by name (typos and partials included), `#hex`, `rgb`, `cmyk`, or the
  book's index number 1–159. `/` focuses the search, `Esc` clears it.
- **Its combinations** — every printed set the colour appears in, numbered as in the book.
- **Its harmonies** — complementary, analogous, split-complementary, triadic, tetradic and
  monochromatic, built by rotating hue in LCh and snapping each result to the nearest of the
  book's own 159 inks, so a harmony always looks printed. Ranked by the engine, then locally
  optimised.
- **Screen picker** (画面, macOS only): the system magnifier, then the nearest ink.
- **Photo** (写真): k-means on the image, and each extracted colour matched to the book by
  ΔE2000. No vision model.
- **Copy** a colour's codes, copy a whole palette as text, save a palette as PNG.
- **Favourites** — colours and combinations, stored in
  `~/Library/Application Support/app.haishoku.desktop/favourites.json`.

## The engine

23,329 parameters, 91 KB, trained offline with numpy and compiled into the binary. Held-out
ranking: 0.598 versus 0.565 for a hand-written heuristic — a thin prior, not a verdict, and
the interface says so. Train it yourself:

```bash
python3 engine/train.py   # prints 5-fold cross-validation, rewrites engine/weights.bin
```

The score is a learned guess at the book's taste. A larger (1.06M-parameter) model with ONNX
Runtime was measured and did not beat it; see `docs/adr/0002-harmony-engine.md`.

## Checks

```bash
cargo test          # from src-tauri: colour science, dictionary, search, harmonics, engine, favourites
node --test src/view.test.js   # front-end view logic (dev only; the app needs no Node)
```

## Layout

```
colors.json              the dictionary: 159 colours, 348 combinations
src/                     front end: index.html, app.js, styles.css
src-tauri/src/           dataset, colour science, search, harmonies, engine, photo, picker, export
engine/train.py          trains and exports weights.bin
engine/collect_metrics.py  reproduces the evaluation tables in the reports
engine/weights.bin       the shipped engine
reports/                 publishing walkthrough and engine paper (.qmd -> PDF)
docs/adr/                why the app is shaped this way
CONTEXT.md               the vocabulary the code uses
```

## Data and attribution

The colours and combinations are transcribed from *A Dictionary of Color Combinations*
(Sanzo Wada, Seigensha). This project is not affiliated with or endorsed by the publisher or
the author, and the transcribed data may still be subject to copyright in your jurisdiction.
If you are the rights holder and want the data removed, open an issue.

The code has no licence file yet — choose one (MIT or Apache-2.0 are the usual picks) before
publishing.

## Builds

`.github/workflows/build.yml` bundles macOS and Windows releases on a `v*` tag. Codeberg's
Woodpecker agents are Linux-only and cannot produce a `.app` or a signed `.exe`, so the build
runs on a GitHub push mirror and uploads the `.dmg` and `.msi` back to the Codeberg release for
that tag; the Codeberg repo remains the home of the source and of every download.
