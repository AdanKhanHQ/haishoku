<div align="center">

# 🎨 配色 Haishoku

**A dictionary of colour combinations, on your own machine.**

Built with [Tauri 2](https://tauri.app) • Rust + plain ES modules • macOS & Windows

<img src="https://codeberg.org/AdanKhanHQ/Haishoku/raw/branch/main/src-tauri/icon-src.png" width="180" alt="Three colour bands on paper">

*Find an ink → its printed combinations → harmonies the book never printed.*

![Haishoku in 26 seconds: the plate of 159 inks, a colour's printed combinations, and its ranked harmonies](haishoku-launch.webp)

</div>

---

## 📑 Table of contents

- [🎯 What is Haishoku?](#what-is-haishoku)
- [✨ Features](#features)
  - [🔎 Find a colour](#find-a-colour)
  - [📖 Combinations from the book](#combinations-from-the-book)
  - [🌈 Harmonies](#harmonies)
  - [🖥️ Screen picker](#screen-picker)
  - [🖼️ Photo](#photo)
  - [📋 Copy and export](#copy-and-export)
  - [💾 Favourites](#favourites)
  - [🧠 The engine](#the-engine)
- [📥 Download and run](#download-and-run)
  - [🍎 macOS — step by step](#macos-step-by-step)
  - [🪟 Windows — step by step](#windows-step-by-step)
  - [🚀 First run](#first-run)
- [🔐 Privacy & your data](#privacy-your-data)
- [🗂️ Project structure](#project-structure)
- [🧑‍💻 Development](#development)
- [🔬 The engine, measured](#the-engine-measured)
- [🔄 How releases work](#how-releases-work)
- [🛠️ Tech stack](#tech-stack)
- [📚 Data and attribution](#data-and-attribution)
- [📜 Licence](#licence)

---

## 🎯 What is Haishoku?

*配色* (haishoku) means "colour scheme". This is a desktop dictionary built from
**Sanzo Wada's *A Dictionary of Color Combinations*** — the **159 named inks**
and the **348 combinations** printed in the book.

The book is a beautiful object and a slow lookup. You have a colour in your
hand — a swatch, a photo, a hex from a stylesheet — and you want to know which
of the book's printed sets it belongs to, and what else would sit beside it.
Haishoku answers that in a keystroke:

1. **Find the ink** from what you have: a name, a hex, an RGB or CMYK value, or
   the book's own index number.
2. **See its combinations** — every printed set the ink appears in, numbered as
   in the book.
3. **See its harmonies** — the sets the book never printed, built from the
   book's own 159 pigments and ranked by a small on-device engine.
4. **Pick a colour off your screen**, or **read a palette out of a photo**.
5. **Keep the ones you like.**

Everything runs on your own computer. There is no account, no server, no
network call and no telemetry — the dictionary and the engine are compiled into
the binary.

---

## ✨ Features

### 🔎 Find a colour

One search box, and it does not need to be exact:

| You type | What happens |
|----------|--------------|
| `corinthian pink` | the ink, even misspelled or partially typed |
| `#ffa6d9` | the ink nearest that hex |
| an RGB or CMYK triple | the ink nearest that value |
| `2` | index 2 — the book's own numbering, 1–159 |

Press `/` to jump to the box and `Esc` to clear it. A colour's index *is* its
identity, so the app addresses it the same way the book does.

### 📖 Combinations from the book

Every combination the selected ink appears in, numbered 1–348, with the other
inks in the set.

Combinations are **authored**. A combination exists because the book published
it; the app never invents one, never renumbers one, and never presents a harmony
as though it were printed.

### 🌈 Harmonies

Six families, each built by rotating hue in LCh around the selected ink:

| Family | 日本語 | Rotation |
|--------|--------|----------|
| **Complementary** | 補色 | 0° / 180° |
| **Analogous** | 類似色 | −30° / 0° / +30° |
| **Split-complementary** | 分裂補色 | 0° / 150° / 210° |
| **Triadic** | 三角配色 | 0° / 120° / 240° |
| **Tetradic** | 四角配色 | 0° / 90° / 180° / 270° |
| **Monochromatic** | 単色配色 | same hue, lightness stepped ±20 |

Each rotated target is then **snapped to the nearest of the book's 159 inks**,
so a harmony always looks printed rather than computed — and each snap has to
be at least ΔE 7 from the inks already chosen, so a set never repeats itself.
(The selected ink is never traded away to improve the score; that invariant is
covered by a test.)

The engine then ranks the sets and a local search nudges them. What you see is
the engine's **order**, never a number — see [the engine](#the-engine-measured)
for why.

### 🖥️ Screen picker

The **画面** button opens the macOS system magnifier. Hover a colour anywhere on
screen, click, and Haishoku matches the sample to the nearest ink in the book.
macOS only, because it uses `NSColorSampler` rather than a screenshot.

### 🖼️ Photo

The **写真** button reads a palette out of an image: **k-means** over the pixels
gives the dominant colours, and each one is matched to the book by **ΔE2000**.
No vision model, no upload — the file is read from disk and never leaves the
machine.

### 📋 Copy and export

- Copy one colour's codes — hex, RGB, CMYK.
- Copy a whole palette as text, ready to paste into a stylesheet or a document.
- Save a palette as a **PNG**.

### 💾 Favourites

Star colours and combinations as you browse, then flip the **★** filter to see
only what you kept. Stored in a plain JSON file on your machine.

### 🧠 The engine

A 23,329-parameter net, 91 KB of weights, trained offline with numpy and
compiled into the binary — no runtime, no model download, no ONNX. It ranks
harmonies by how much they look like they belong in the book. It is a thin
prior, not a verdict, and the interface says so. The measurements are
[below](#the-engine-measured).

---

## 📥 Download and run

| OS | File | Size |
|----|------|------|
| **macOS** (Apple Silicon) | [`Haishoku_0.1.0_aarch64.dmg`](https://codeberg.org/AdanKhanHQ/Haishoku/releases/download/v0.1.0/Haishoku_0.1.0_aarch64.dmg) | ~3.2 MB |
| **Windows** (64-bit) | [`Haishoku_0.1.0_x64-setup.exe`](https://codeberg.org/AdanKhanHQ/Haishoku/releases/download/v0.1.0/Haishoku_0.1.0_x64-setup.exe) | ~2.3 MB |
| **Windows** (64-bit, alternative) | [`Haishoku_0.1.0_x64_en-US.msi`](https://codeberg.org/AdanKhanHQ/Haishoku/releases/download/v0.1.0/Haishoku_0.1.0_x64_en-US.msi) | ~3.4 MB |

[All releases on Codeberg →](https://codeberg.org/AdanKhanHQ/Haishoku/releases)

> **The app is not code-signed.** Apple and Microsoft both require a paid
> developer certificate to remove this warning, and Haishoku has not paid for
> one. Your operating system will warn you on first launch. This is expected
> and explained below — **it does not mean the app is unsafe**.

> **Intel Macs:** there is no Intel or universal build yet. If you are on an
> x86_64 Mac, build one yourself in about five minutes — see
> [Development](#development).

### 🍎 macOS — step by step

1. Open the downloaded `.dmg` file.
2. Drag the **Haishoku** icon into your **Applications** folder.
3. Eject the disk image.
4. Open **Applications → Haishoku**.
5. macOS will say it cannot verify the developer. Click **OK**.
6. Now **right-click** (or Control-click) the Haishoku icon in **Applications**
   → choose **Open** → click **Open** again in the dialog.

   You only have to do this once. After that it launches normally by
   double-clicking.

   <details>
   <summary>Alternative: clear the quarantine flag from Terminal</summary>

   ```bash
   xattr -cr /Applications/Haishoku.app
   ```
   </details>

> If macOS offers to **Move to Trash**, dismiss it and use the right-click →
> **Open** route instead. Moving to Trash is not necessary.

### 🪟 Windows — step by step

1. Double-click the downloaded `Haishoku_0.1.0_x64-setup.exe`.
2. Follow the installer wizard and click **Install**.
3. If **Windows SmartScreen** appears with *"Windows protected your PC"*:
   click **More info**, then **Run anyway**.
4. Launch Haishoku from the Start menu.

The `.msi` works too if you prefer Windows Installer — double-click it and it
behaves the same way.

### 🚀 First run

1. **The plate loads itself.** All 159 inks and 348 combinations are compiled
   into the app; there is nothing to download and no first-run wizard.
2. **Search something.** A name, a hex, or just `12`.
3. **Click an ink.** Its printed combinations and its harmonies open beside it.
4. **Star what you like**, and press **★** to filter down to it.

From there the app is one screen: **search** (find the ink) → **combinations**
(what the book printed) → **harmonies** (what else sits beside it) →
**copy/export** (take it out).

---

## 🔐 Privacy & your data

| | |
|---|---|
| **The dictionary** | 159 colours and 348 combinations, compiled into the binary. |
| **Your favourites** | A local JSON file. Never synced, never uploaded. |
| **Your photos** | Opened from disk, read in memory, never copied or transmitted. |
| **Screen picker** | Uses the macOS system sampler. No screenshot is saved or sent. |
| **Network** | The app makes no network requests at all; the content security policy forbids them. |
| **Analytics** | None. There is no telemetry code in the repository. |

Everything lives in your operating system's application data folder, under the
identifier `app.haishoku.desktop`:

| Platform | Path |
|----------|------|
| macOS | `~/Library/Application Support/app.haishoku.desktop/favourites.json` |
| Windows | `%APPDATA%\app.haishoku.desktop\favourites.json` |

---

## 🗂️ Project structure

```
Haishoku/
├── colors.json                   # the dictionary: 159 colours, 348 combinations
├── haishoku-launch.webp          # the 26-second demo embedded at the top
├── src/                          # front end — no bundler, no framework, no build step
│   ├── index.html
│   ├── app.js                    # DOM, panels, IPC calls
│   ├── view.js                   # pure view logic: ranking, formatting
│   ├── view.test.js              # node --test
│   └── styles.css
├── src-tauri/
│   ├── src/
│   │   ├── lib.rs                # commands and app setup
│   │   ├── dataset.rs            # colors.json compiled in with include_str!
│   │   ├── color.rs              # sRGB / Lab / LCh, CIEDE2000, hue rotation
│   │   ├── search.rs             # name, hex, value and index lookup
│   │   ├── harmonies.rs          # six families, snapping, local optimisation
│   │   ├── engine.rs             # DeepSets scorer; weights.bin compiled in
│   │   ├── photo.rs              # k-means extraction + ΔE2000 matching
│   │   ├── picker.rs             # NSColorSampler (macOS)
│   │   ├── export.rs             # palette PNG and text
│   │   └── favourites.rs         # local JSON store
│   ├── tauri.conf.json
│   └── Cargo.toml
├── engine/
│   ├── train.py                  # trains and exports weights.bin (numpy)
│   ├── collect_metrics.py        # reproduces the tables in reports/
│   └── weights.bin               # 91 KB, shipped, compiled into the binary
├── docs/adr/                     # 0001 Tauri shell · 0002 engine · 0003 book index
├── reports/                      # publishing walkthrough + engine paper (.qmd → PDF)
├── CONTEXT.md                    # the vocabulary the code uses
└── .github/workflows/build.yml   # macOS + Windows bundles → Codeberg release
```

---

## 🧑‍💻 Development

Requires a [Rust toolchain](https://tauri.app/start/prerequisites/). **Node is
not needed to build or run the app** — the front end is plain HTML, CSS and ES
modules served straight from `src/`. Node ≥ 18 is only for the front-end test.

On macOS the **Command Line Tools are enough**; Xcode is not required.

```bash
npx @tauri-apps/cli@^2 dev      # hot-reloading desktop app
npx @tauri-apps/cli@^2 build    # .app + .dmg (or .msi + .exe on Windows)
```

If you already have the Tauri CLI installed, `cargo tauri dev` and
`cargo tauri build` are the same thing.

```bash
cd src-tauri && cargo test      # colour science, dictionary, search, harmonies, engine, favourites
node --test src/view.test.js    # front-end view logic
```

Intel or universal macOS build:

```bash
npx @tauri-apps/cli@^2 build --target x86_64-apple-darwin
```

Retraining the engine (needs `numpy`):

```bash
python3 engine/train.py            # prints 5-fold cross-validation, rewrites engine/weights.bin
python3 engine/collect_metrics.py  # rewrites reports/data/scores.csv, folds.csv, summary.json
```

---

## 🔬 The engine, measured

Harmonies are sets the book never printed, so something has to say which of them
look like they belong in it. That something is a **DeepSets scorer**: each
palette member through a 4→48→48 encoder, mean+max pooled, then 96→128→64→1.
23,329 parameters, 91 KB of f32 weights, compiled into the binary, no runtime
dependency.

Measured with 5-fold cross-validation over the 348 combinations
(`python3 engine/train.py`, seed 3, 30 random negatives per held-out set):

| Scorer | Held-out ranking |
|--------|------------------|
| Hand-written heuristic | 0.565 |
| **23,329-parameter DeepSets** | **0.598** |

It loses to the heuristic on 2 of the 5 folds, so most of its edge is a thin,
noisy prior. That is why the interface calls it a guess at the book's taste
rather than a rating, and why harmonies are never numbered or presented as
combinations.

It also explains what you see on screen: out of fold, the net's raw outputs sit
near zero — median 0.003, with 69% below 0.10 — while the same weights score
their own training palettes at a median of 1.000. Showing "0.02" would read as
"2% good", which is not what the number means. So the app shows the **order**.

Considered and rejected:

- **A ~1.06M-parameter flat MLP on ONNX Runtime** — scored 0.588 on the same
  split where this net scored 0.591. No gain for 4 MB of weights plus a runtime.
- **Hard negatives** (a book palette with one ink swapped for a perceptual
  neighbour) — 0.585, worse. Tried, measured, reverted.
- **A text model for queries like "warm autumn"** — a 23K net cannot read; that
  needs hand-written palette tags or a local LLM, and neither is in this build.

The full reasoning is in [`docs/adr/0002-harmony-engine.md`](docs/adr/0002-harmony-engine.md)
and the paper in [`reports/02-harmony-engine-paper.pdf`](reports/02-harmony-engine-paper.pdf).

---

## 🔄 How releases work

**Codeberg is the source of truth and the only host that publishes installers.**
The GitHub repository is a **public mirror** whose only job is to run the build,
because Codeberg's CI only offers Linux runners and a macOS `.app` cannot be
cross-compiled from Linux. Public matters: macOS minutes are free on public
repositories and billed at roughly ten times the Linux rate on private ones.

`.github/workflows/build.yml` runs on a `v*` tag, builds both platforms with
[`tauri-action`](https://github.com/tauri-apps/tauri-action), then creates the
Codeberg release for that tag through the Codeberg API and uploads the `.dmg`,
`.msi` and `-setup.exe` straight to it. **Nothing is stored on GitHub** — no
Actions artifacts, no GitHub release — so the mirror never accumulates build
storage.

To cut a release:

1. Bump `version` in `src-tauri/tauri.conf.json` and `src-tauri/Cargo.toml`.
2. Commit and push to **Codeberg**.
3. Tag `vX.Y.Z` and push the tag. The push mirror carries it to GitHub, which
   starts the build.
4. Watch **Actions → build**. Both jobs create the release; whichever arrives
   second finds it already there and just uploads its own bundle.

The workflow needs one repository secret on GitHub: **`CODEBERG_TOKEN`**, a
Codeberg API token with `repository: Read and write`.

> **If the release step fails with `404 The target couldn't be found`**, the
> repository's Releases unit is switched off. Codeberg disables Releases by
> default on new repositories: **Settings → Units → Overview → Enable repository
> releases → Save settings**. The API answers `404` for the whole `/releases`
> subtree until that box is ticked.

---

## 🛠️ Tech stack

- **Desktop:** Tauri 2
- **Backend:** Rust — `serde`, `image`/`png`, `rfd`, `objc2` + AppKit for the screen sampler
- **Front end:** plain HTML, CSS and ES modules — no framework, no bundler, no build step
- **Colour:** CIELAB / LCh, CIEDE2000, hue rotation, k-means
- **Engine:** numpy offline → 91 KB of f32 weights compiled into the binary; no ONNX, no runtime
- **Data:** `colors.json`, compiled in with `include_str!`

---

## 📚 Data and attribution

The colours and combinations are transcribed from *A Dictionary of Color
Combinations* (Sanzo Wada, Seigensha). This project is not affiliated with or
endorsed by the publisher or the author, and the transcribed data may still be
subject to copyright in your jurisdiction. If you are the rights holder and
want the data removed, open an issue.

The harmonies, the engine and the interface are original work.

---

## 📜 Licence

**The repository does not have a licence file yet**, so the code is
all-rights-reserved by default. MIT or Apache-2.0 are the usual picks for a
project like this; choose one and add it as `LICENSE` before anyone relies on
the source.

The transcribed dictionary data is covered by the attribution note above, not by
whatever licence the code ends up with.
