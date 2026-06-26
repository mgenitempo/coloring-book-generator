# Coloring Book Toolkit

A small pipeline for producing **reverse / paper-cut style adult coloring books** end to
end — from prompt packages to printable page variants. Everything is local Python (plus
an optional Affinity vector path); no paid image credits required for the conversion and
gradient tools.

## The pipeline

```
1. PROMPTS    bookgen.py        theme + style  -> one markdown package (cover + N page prompts)
2. ART        (your image gen)  paste prompts into Leonardo / OpenART / ChatGPT / Gemini
3. CONVERT    cbconvert.py      line art -> monochrome master -> reverse / gray / dotted
              reversify.py      quick one-shot color/lineart -> reverse master
4. BACKDROPS  meshgrad.py       pastel mesh-gradient backgrounds (for the reverse variant)
5. (vector)   affinity/         editable vector batch pipeline spec + scripts
```

You don't have to use every piece — each tool stands alone.

## Install

```bash
pip install -r requirements.txt
```
Python 3.10+ (developed on 3.14). Core deps: `openai`, `numpy`, `Pillow`, `scipy`.

## Configuration (text generation only)

`bookgen.py` / `generator.py` call an OpenAI-compatible chat API. The default is
**Featherless**.

- Set your key once as an environment variable: **`FEATHERLESS_KEY`** (or `OPENAI_API_KEY`).
- The endpoint comes from `.env` (`OPENAI_BASE_URL=https://api.featherless.ai/v1`) or the
  `.bat` launchers set it for you. Copy `.env.example` to `.env` if you want to keep it there.
- The image tools (`meshgrad.py`, `cbconvert.py`, `reversify.py`) need **no keys**.

> Never commit real keys. `.env` is git-ignored.

---

## 1. `bookgen.py` — prompt package generator

Generates one markdown file per book: title, subtitle, KDP/Etsy description, 7 SEO
keywords, a cover prompt, and N interior page prompts. Each image prompt is **fully
self-contained** — the script stamps the style's fixed "style tail" + an `[AR]` aspect tag
onto every prompt, because image generators have no memory between prompts.

```bash
python bookgen.py --style velvet-reverse --theme "A Day at the Carnival" --count 12
```

| Flag | Default | Notes |
|------|---------|-------|
| `--style` | (required) | template name in `styles/` (`velvet-reverse`, `cozy`) |
| `--theme` | (required) | book theme |
| `--count` | 12 | interior pages |
| `--out` | `books` | output folder |
| `--openai-model` | `Qwen/Qwen3-30B-A3B-Instruct-2507` | use a strong model for good packages |

**Easy launchers (no terminal):**
- `make-book.bat` — double-click, type a theme, press Enter. Interactive.
- `book.bat` — `book --style velvet-reverse --theme "..."` (sets the endpoint/key for you).

### Style templates (`styles/*.md`)
Each template has four marker blocks the script parses:
`<!-- DEFAULT_AR -->`, `<!-- STYLE_TAIL -->`, `<!-- NEGATIVE -->`, `<!-- INSTRUCTION -->`.
The LLM writes **scenes only**; the script appends `STYLE_TAIL` to every `[AR ..]` line.
- **`velvet-reverse`** — bold paper-cut / linocut reverse-coloring (black fills, thick white
  carved lines). Square pages.
- **`cozy`** — cute medium-detail black-and-white line coloring. 3:4 pages.

Aspect tags used: `[AR 2:1]` (spreads), `[AR 1:1]` (square), `[AR 3:4]` (letter ≈ default).

---

## 2. `meshgrad.py` — pastel mesh-gradient backgrounds

Clean, bright pastel gradients (for compositing under the white linework in the reverse
variant). Uses an **ordered color-ramp swept along a randomized flow** (diagonal / radial /
swirl) so a batch never looks like one template, and adjacent hues only blend into adjacent
hues (no muddy mixing). No keys, no cost.

```bash
python meshgrad.py --family all --count 50 --out gradients
python meshgrad.py --family pastel-rainbow --count 30 --saturation 1.25
```

| Flag | Default | Notes |
|------|---------|-------|
| `--family` | `pastel-rainbow` | or `all`. Families: pastel-rainbow, warm-garden, peach-mint, ocean-lavender, sunset-sherbet, vintage-nursery |
| `--palette` | – | custom comma hex list, overrides `--family` |
| `--count` | 10 | how many |
| `--width/--height` | 2400×3200 | 3:4 print size |
| `--swirl` | 0.6 | 0 = straighter, higher = wavier |
| `--saturation`/`--brightness`/`--grain` | 1.0 / 1.0 / 0 | tone controls |
| `--seed` | random | pass to reproduce a specific one |

Edit the `PALETTES` dict to add/adjust families (use 6+ colors per family for best results).

---

## 3. `cbconvert.py` — staged conversion (line art → variants)

Three independent steps, each batchable over a file **or a folder**, saving to its own
stage folder with suffix naming. Run steps whenever; files persist between stages.

```bash
python cbconvert.py lineart  assets/             --out build      # color -> line art
python cbconvert.py mono     build/line-art/     --out build      # line art -> monochrome master
python cbconvert.py variants build/monochrome/   --out build      # master -> reverse/gray/dotted
```

Outputs: `build/line-art/<name>_line-art.png`, `build/monochrome/<name>_monochrome.png`,
`build/variants/<name>_{reverse,gray,dotted}.png`.

- **Step 1** `lineart`: `--method sketch` (gradient, default) or `edges` (flat clipart);
  `--thresh`, `--transparent`. *Best-effort* for painterly sources — for those, drop an
  AI-generated line art into `line-art/` and run steps 2–3.
- **Step 2** `mono`: `--thickness` (white line weight), `--solid` (no white background).
- **Step 3** `variants`: `--which reverse,gray,dotted`, `--dot-spacing`, `--dot-radius`.
  The `_reverse` variant pulls a gradient from `meshgrad.py`.

## 3b. `reversify.py` — quick one-shot converter

A single-step version of the above for fast experiments.

```bash
python reversify.py page.png  --mode lineart  --thickness 3 --out out
python reversify.py clip.png  --mode clipart  --colors 8 --smooth 3 --out out
```
`lineart` is reliable (deterministic); `clipart` works best on flat art (use `--smooth`).

---

## 4. Affinity vector pipeline (optional, editable batch)

For **editable** vector output (so you can hand-tweak pages), the new Affinity (v3.2, Canva)
has a JS scripting API + Claude connector. See **`affinity-reverse-pipeline.md`** for the
full spec and **`affinity/script1-trace-classify.js`** (vectorize + classify). These run
inside Affinity via its Scripting panel, not from this repo.

---

## 5. `generator.py` (+ `cbf.bat`) — legacy single-prompt tool

The original single-page prompt generator (one theme → one prompt). Superseded by
`bookgen.py` for books, kept for quick one-offs.

```bash
python generator.py --theme "friendly forest animals" --complexity medium
cbf.bat --theme "space dinosaurs" --count 5
```

---

## Output folders (git-ignored by default)
`build/`, `gradients/`, `out/`, `dist/`, `__pycache__/`, `.env`. Generated `books/*.md`
are kept (they're your deliverables) — delete or ignore as you prefer.
