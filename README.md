# PDF Spellbook Maker

A **command-line prototype** for assembling spell card decks from existing PDFs.  
This script is a quick, local stand-in for the planned full web app (vanilla JS + Vite) and lets you validate the imposition logic, duplex alignment, and paper settings today.

It accepts “book-format” PDFs (front page N, back page N+1) and arranges them into **3×3 (9-up)** or **2×2 (4-up)** sheets, ready for duplex printing and cutting. Optional cut marks (grid or ticks) are generated with a lightweight ReportLab overlay.

---

## Features

- **Page selection**: numbers and ranges; validates even count (front/back pairs).
- **Imposition**: 3×3 (9-up) or 2×2 (4-up).
- **Duplex alignment**:
  - `--flip long` (mirror columns)
  - `--flip short` (mirror rows)
- **Back orientation controls**:
  - `--flip-backs-180` (rotate each back 180° within its cell)
  - `--mirror-backs` (horizontal mirror)
- **Scaling**:
  - `--scale fit` (default) or `--scale exact` (centers into 63×88 mm card box)
- **Cut marks**:
  - `--cut-marks grid` (full grid) or `--cut-marks ticks` (short marks)
  - Adjustable stroke width and tick length
- **Paper + layout**:
  - `letter` / `a4`, configurable margins, bleed, and gutters
- **Output ordering**:
  - `per-batch` (Front_k then Back_k) or `all-fronts-then-backs`
- **I/O flags**:
  - `--in` (`-i`) for input PDF
  - `--out` (`-o`) for output PDF
  - Legacy `--file` remains as a hidden, deprecated alias

---

## Installation

Requires **Python 3.8+**.

First, download the repository from GitHub:

```bash
git clone https://github.com/NickLinney/pdf-spellbook-maker.git
cd pdf-spellbook-maker
```

It is recommended to create and activate a **Python virtual environment** inside the repository directory:

```bash
python3 -m venv venv
source venv/bin/activate   # On macOS/Linux
venv\Scripts\activate      # On Windows PowerShell
```

Once inside the virtual environment, install dependencies:

```bash
pip install pypdf reportlab
```

> Note: `reportlab` is required only if you enable cut marks (`--cut-marks grid|ticks`). Without it, you can still impose pages; requesting cut marks without ReportLab will raise a clear error.

**Reminder**: Don't forget to deactivate your Virtual Environment when you are done.

```bash
deactivate
```

------

## Quick Start

```bash
# 9-up, long-edge duplex, include cut grid, rotate backs 180°:
python pdf_spellbook_maker.py --in input.pdf --pages "1-18" \
  --grid 9 --flip long --flip-backs-180 \
  --cut-marks grid --mark-width-pt 0.6

# 4-up, short-edge duplex, custom output filename:
python pdf_spellbook_maker.py --in deck.pdf --out mydeck_4up.pdf \
  --pages "1-8" --grid 4 --flip short --flip-backs-180
```

Output defaults to:
 `{basename}_imposed_{grid}up.pdf` (overridden by `--out`).

------

## Usage Guide

### Command

```bash
python pdf_spellbook_maker.py [options]
```

### I/O

- `--in, -i <path>`
   Input PDF. If omitted, you will be prompted.
- `--out, -o <path>`
   Output PDF. If omitted, defaults to `{basename}_imposed_{grid}up.pdf`.
- (Legacy, hidden) `--file` acts like `--in`; prefer `--in`.

### Selection & Layout

- `--pages, -p "<list>"`
   Page numbers and ranges. Example: `"10-25, 28, 30-32"`.
   Default: all pages. Must resolve to an **even** count (front/back pairs).
- `--grid, -g {9,4}`
   `9` → 3×3 (9-up), `4` → 2×2 (4-up). Default: `9`.
- `--paper {auto,letter,a4}`
   Default: `letter`. (`auto` currently maps to `letter`.)

### Duplex Alignment & Backs

- `--flip {long,short}`
   Duplex flip edge. Default: `long`.
  - `long`: mirrors columns (portrait long-edge)
  - `short`: mirrors rows (portrait short-edge)
- `--flip-backs-180`
   Rotate each back 180° within its cell (fixes upside-down when flipping cards).
- `--mirror-backs`
   Mirror backs horizontally within each cell (rare).

### Scaling

- `--scale {fit,exact}`
  - `fit` (default): scale to cell bounds while preserving aspect ratio.
  - `exact`: center into a **63×88 mm** box (scaled uniformly).

### Output Ordering

- `--order {per-batch,all-fronts-then-backs}`
  - `per-batch` (default): Front_k → Back_k → Front_{k+1} → Back_{k+1}
  - `all-fronts-then-backs`: all front sheets first, then all back sheets

### Margins & Spacing

- `--margins-mm <float>` (default: `5.0`)
- `--bleed-mm <float>` (default: `0.0`)
- `--gutter-mm <float>` (default: `2.0`)

### Cut Marks

- `--cut-marks {none,grid,ticks}` (default: `grid`)
  - `grid`: full lines on cell boundaries
  - `ticks`: short marks at boundaries
  - `none`: disable cut marks
- `--mark-width-pt <float>` stroke width (default: `0.6`)
- `--mark-len-pt <float>` tick length (default: `8.0`, only for `ticks`)

------

## Examples

**All pages, 9-up, grid marks, letter paper**

```bash
python pdf_spellbook_maker.py --in cards.pdf --grid 9 --paper letter --cut-marks grid
```

**Subset, 4-up, short-edge duplex, rotate backs, ticks**

```bash
python pdf_spellbook_maker.py --in deck.pdf --out deck_4up_shortedge.pdf \
  --pages "11-22" --grid 4 --flip short --flip-backs-180 \
  --cut-marks ticks --mark-width-pt 0.8 --mark-len-pt 10
```

**Exact 63×88 mm placement**

```bash
python pdf_spellbook_maker.py --in deck.pdf --grid 9 --scale exact
```

------

## Troubleshooting

### Nothing on backs / backs blank

- Ensure you are on the current script version (includes center-based transform).
- If using `--flip-backs-180`, keep `--scale` consistent with your front settings.
- Some viewers cache previews; reopen the PDF or try another viewer.

### Backs upside-down

- Add `--flip-backs-180`.

### Backs mirrored incorrectly

- Toggle `--mirror-backs`.
- If still misaligned, switch `--flip long` ↔ `--flip short`.

### Front/back misregistration on paper

- Printers vary in duplex handling; try the other `--flip` mode.
- Ensure your driver is set to **portrait** and the same paper size used for imposition.
- Disable any “fit to printable area” in the print dialog; use 100% / actual size.

### Cut marks not visible

- Verify `reportlab` is installed: `pip install reportlab`.
- Increase stroke width: `--mark-width-pt 0.8` or `1.0`.
- If using `ticks`, increase `--mark-len-pt` (e.g., `12`).

### Margins/gutter clipping artwork

- Reduce `--margins-mm` or `--gutter-mm`.
- Use `--scale fit` (default) rather than `exact` if art aspect ratio differs.

### Environment issues

- **Python**: use 3.8+.
- **OS**: macOS, Windows, Linux supported.
- **Permissions**: confirm write access to the output directory.
- **Corrupt PDFs**: try re-exporting originals or flattening via a PDF editor.

------

## License

This project is licensed under the terms of the MIT License.
 See the [LICENSE.md](https://github.com/NickLinney/pdf-spellbook-maker/LICENSE.md) file for details.