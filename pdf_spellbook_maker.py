#!/usr/bin/env python3
# pdf_spellbook_maker.py
#
# Update: Implement visible "cut lines" (grid or ticks) using a lightweight
# overlay PDF generated on-the-fly with ReportLab and merged onto each sheet.
#
# New flags:
#   --cut-marks {none,grid,ticks}   # default: grid
#   --mark-width-pt FLOAT           # default: 0.6
#   --mark-len-pt FLOAT             # default: 8 (only for ticks)
#
# Additional Update:
#   - Replace --file/-f with --in/-i for input path
#   - Add optional --out/-o for output path (falls back to default naming if omitted)
#   - Keep legacy --file hidden (help-suppressed) for backward compatibility
#
# Notes:
# - If ReportLab is not installed and cut marks are requested, you'll get a
#   helpful error message. Install it with:  pip install reportlab
# - Grid lines are drawn along the cell boundaries using the same layout math
#   (margins, bleed, gutter, rows/cols) so they align with the placed cards.
#
# Dependencies:
#   pip install pypdf reportlab
#
# Examples:
#   python pdf_spellbook_maker.py --in input.pdf --pages "1-8" --grid 4 \
#       --flip long --flip-backs-180 --cut-marks grid --mark-width-pt 0.6
#
#   python pdf_spellbook_maker.py --in input.pdf --out imposed.pdf --pages "1-18" --grid 9 \
#       --flip long --cut-marks ticks --mark-width-pt 0.8 --mark-len-pt 10

import argparse
import io
import os
import re
import sys
from typing import List, Tuple

from pypdf import PdfReader, PdfWriter, PageObject, Transformation

# ---------- Optional drawing backend (ReportLab) ----------
def ensure_reportlab():
    try:
        # Lazy import so users without cut marks don't need reportlab installed
        from reportlab.pdfgen import canvas  # noqa: F401
        from reportlab.lib.colors import black  # noqa: F401
    except Exception as e:
        raise RuntimeError(
            "ReportLab is required for cut marks. Install it with: pip install reportlab"
        ) from e

def build_cutmarks_overlay(page_w: float, page_h: float,
                           rows: int, cols: int,
                           margins_mm: float, bleed_mm: float, gutter_mm: float,
                           mode: str = "grid", line_w_pt: float = 0.6, tick_len_pt: float = 8.0) -> bytes:
    """
    Build a single-page PDF (bytes) containing either:
      - a full grid ("grid") along cell boundaries, or
      - short tick marks ("ticks") at boundaries.
    Uses the same geometry as the imposition to ensure alignment.

    Returns: PDF bytes to be merged atop the sheet.
    """
    ensure_reportlab()
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import black

    # Units
    PT_PER_IN = 72.0
    PT_PER_MM = PT_PER_IN / 25.4
    def mm(val: float) -> float:
        return float(val) * PT_PER_MM

    margin = mm(margins_mm)
    bleed = mm(bleed_mm)
    gutter = mm(gutter_mm)

    left = margin + bleed
    right = page_w - (margin + bleed)
    bottom = margin + bleed
    top = page_h - (margin + bleed)

    avail_w = right - left
    avail_h = top - bottom

    total_gutter_w = gutter * (cols - 1)
    total_gutter_h = gutter * (rows - 1)

    cell_w = (avail_w - total_gutter_w) / cols if cols > 0 else avail_w
    cell_h = (avail_h - total_gutter_h) / rows if rows > 0 else avail_h

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(page_w, page_h))
    c.setStrokeColor(black)
    c.setLineWidth(line_w_pt)

    # Compute boundary positions
    x_positions: List[float] = [left]
    for cidx in range(1, cols):
        x_positions.append(left + cidx * (cell_w + gutter))
    x_positions.append(right)

    y_positions: List[float] = [bottom]
    for ridx in range(1, rows):
        y_positions.append(bottom + ridx * (cell_h + gutter))
    y_positions.append(top)

    if mode == "grid":
        # Vertical lines
        for x in x_positions:
            c.line(x, bottom, x, top)
        # Horizontal lines
        for y in y_positions:
            c.line(left, y, right, y)

    elif mode == "ticks":
        L = tick_len_pt
        # Vertical ticks at top/bottom edges
        for x in x_positions:
            # bottom ticks
            c.line(x, bottom, x, bottom + L)
            # top ticks
            c.line(x, top - L, x, top)
        # Horizontal ticks at left/right edges
        for y in y_positions:
            # left ticks
            c.line(left, y, left + L, y)
            # right ticks
            c.line(right - L, y, right, y)
    else:
        # Unknown mode: produce empty overlay
        pass

    c.showPage()
    c.save()
    return buf.getvalue()

# ---------- Units & Paper ----------
PT_PER_IN = 72.0
PT_PER_MM = PT_PER_IN / 25.4

LETTER = (8.5 * PT_PER_IN, 11.0 * PT_PER_IN)   # 612 x 792
A4 = (210 * PT_PER_MM, 297 * PT_PER_MM)        # ~595 x 842

def mm(val: float) -> float:
    return float(val) * PT_PER_MM

def paper_size(paper: str):
    p = paper.lower()
    if p == "a4":
        return A4
    if p == "letter":
        return LETTER
    if p == "auto":
        # simple default
        return LETTER
    raise ValueError("paper must be one of: auto, letter, a4")

# ---------- Selection parsing (1-based) ----------
RANGE_RE = re.compile(r"^\s*(\d+)\s*-\s*(\d+)\s*$")
NUM_RE = re.compile(r"^\s*(\d+)\s*$")

def parse_selection(spec: str, page_count: int):
    if not spec or spec.strip().lower() in ("all", "all pages", "*"):
        return list(range(1, page_count + 1))
    pages = set()
    tokens = [t for t in spec.split(",") if t.strip()]
    for tok in tokens:
        tok = tok.strip()
        m = RANGE_RE.match(tok)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                a, b = b, a
            for x in range(a, b + 1):
                if 1 <= x <= page_count:
                    pages.add(x)
            continue
        m = NUM_RE.match(tok)
        if m:
            x = int(m.group(1))
            if 1 <= x <= page_count:
                pages.add(x)
            continue
        raise ValueError(f"Invalid token in --pages: {tok}")
    res = sorted(pages)
    if not res:
        raise ValueError("Selection resolved to no pages.")
    return res

def pair_book_pages(pages_1based: List[int]) -> List[Tuple[int,int]]:
    if len(pages_1based) % 2 != 0:
        raise ValueError("Selection length is odd; need front/back pairs. Add/remove one page.")
    return [(pages_1based[i], pages_1based[i + 1]) for i in range(0, len(pages_1based), 2)]

# ---------- Grid & Back mapping ----------
def grid_dims(grid: int):
    if grid == 9:
        return (3, 3)  # rows, cols
    if grid == 4:
        return (2, 2)
    raise ValueError("grid must be 9 or 4")

def capacity(grid: int) -> int:
    r, c = grid_dims(grid)
    return r * c

def back_index_mapping_long_edge(grid: int, front_index: int) -> int:
    rows, cols = grid_dims(grid)
    row = front_index // cols
    col = front_index % cols
    back_col = (cols - 1) - col
    return row * cols + back_col

def back_index_mapping_short_edge(grid: int, front_index: int) -> int:
    rows, cols = grid_dims(grid)
    row = front_index // cols
    col = front_index % cols
    back_row = (rows - 1) - row
    return back_row * cols + col

# ---------- Layout math ----------
def compute_layout(page_w, page_h, margins_mm, bleed_mm, gutter_mm, grid: int):
    rows, cols = grid_dims(grid)
    margin = mm(margins_mm)
    bleed = mm(bleed_mm)
    gutter = mm(gutter_mm)

    left = margin + bleed
    right = page_w - (margin + bleed)
    bottom = margin + bleed
    top = page_h - (margin + bleed)

    avail_w = right - left
    avail_h = top - bottom

    total_gutter_w = gutter * (cols - 1)
    total_gutter_h = gutter * (rows - 1)

    cell_w = (avail_w - total_gutter_w) / cols if cols > 0 else avail_w
    cell_h = (avail_h - total_gutter_h) / rows if rows > 0 else avail_h

    cells = []
    for r in range(rows):
        for c in range(cols):
            x = left + c * (cell_w + gutter)
            y_top = top - r * (cell_h + gutter)
            y = y_top - cell_h
            cells.append((x, y, cell_w, cell_h))
    return cells, (left, bottom, right, top)

# ---------- Placement helpers ----------
CARD_W_PT = 63.0 * PT_PER_MM
CARD_H_PT = 88.0 * PT_PER_MM

def fit_transform_centered(src_w, src_h, dst_x, dst_y, dst_w, dst_h,
                           mode="fit", rotate180=False, mirrorX=False) -> Transformation:
    """
    Build a SINGLE center-based transform:
      1) Uniform scale 's' to fit (or exact 63×88mm).
      2) Center at origin, apply signed scales (mirror/rotate), then translate to cell center.
    """
    if mode == "exact":
        target_w, target_h = CARD_W_PT, CARD_H_PT
    else:
        target_w, target_h = float(src_w), float(src_h)

    s = min(dst_w / target_w, dst_h / target_h)
    cx = dst_x + dst_w / 2.0
    cy = dst_y + dst_h / 2.0

    t = Transformation().translate(-target_w / 2.0, -target_h / 2.0)
    sx = s * (-1.0 if (mirrorX ^ rotate180) else 1.0)
    sy = s * (-1.0 if rotate180 else 1.0)
    t = t.scale(sx, sy).translate(cx, cy)
    return t

def draw_cutmarks_onto_page(page: PageObject, overlay_bytes: bytes):
    """
    Merge a one-page overlay (cut marks) onto the given page.
    """
    overlay_reader = PdfReader(io.BytesIO(overlay_bytes))
    overlay_page = overlay_reader.pages[0]
    page.merge_page(overlay_page)

# ---------- Core imposition ----------
def impose_batch(writer: PdfWriter, reader: PdfReader, pairs, grid, page_w, page_h,
                 margins_mm, bleed_mm, gutter_mm, back_flip="long",
                 rotate_backs=False, mirror_backs=False, scale_mode="fit",
                 cutmarks_mode="grid", mark_width_pt=0.6, mark_len_pt=8.0):
    cells, bounds = compute_layout(page_w, page_h, margins_mm, bleed_mm, gutter_mm, grid)
    rows, cols = grid_dims(grid)

    # Prebuild overlay once per sheet (front/back share geometry)
    overlay_bytes = None
    if cutmarks_mode and cutmarks_mode != "none":
        overlay_bytes = build_cutmarks_overlay(
            page_w, page_h,
            rows, cols,
            margins_mm, bleed_mm, gutter_mm,
            mode=cutmarks_mode, line_w_pt=mark_width_pt, tick_len_pt=mark_len_pt
        )

    # FRONT sheet
    front_page = PageObject.create_blank_page(width=page_w, height=page_h)
    for i, (f, b) in enumerate(pairs):
        if i >= len(cells): break
        dst_x, dst_y, dst_w, dst_h = cells[i]
        src = reader.pages[f - 1]
        src_w = float(src.mediabox.width)
        src_h = float(src.mediabox.height)
        t = fit_transform_centered(src_w, src_h, dst_x, dst_y, dst_w, dst_h,
                                   mode=scale_mode, rotate180=False, mirrorX=False)
        front_page.merge_transformed_page(src, t)
    if overlay_bytes:
        draw_cutmarks_onto_page(front_page, overlay_bytes)
    writer.add_page(front_page)

    # BACK sheet
    back_page = PageObject.create_blank_page(width=page_w, height=page_h)
    for i, (f, b) in enumerate(pairs):
        if i >= len(cells): break
        j = (back_index_mapping_short_edge(grid, i)
             if back_flip == "short"
             else back_index_mapping_long_edge(grid, i))
        dst_x, dst_y, dst_w, dst_h = cells[j]
        src = reader.pages[b - 1]
        src_w = float(src.mediabox.width)
        src_h = float(src.mediabox.height)
        t = fit_transform_centered(src_w, src_h, dst_x, dst_y, dst_w, dst_h,
                                   mode=scale_mode, rotate180=rotate_backs, mirrorX=mirror_backs)
        back_page.merge_transformed_page(src, t)
    if overlay_bytes:
        draw_cutmarks_onto_page(back_page, overlay_bytes)
    writer.add_page(back_page)

def impose_document(in_path: str, out_path: str, pages_spec: str, grid: int,
                    paper: str, margins_mm: float, bleed_mm: float, gutter_mm: float,
                    flip: str, rotate_backs: bool, mirror_backs: bool,
                    scale_mode: str, fronts_backs_order: str,
                    cutmarks_mode: str, mark_width_pt: float, mark_len_pt: float):
    reader = PdfReader(in_path)
    page_count = len(reader.pages)

    pages = parse_selection(pages_spec, page_count)
    pairs = pair_book_pages(pages)

    cap = capacity(grid)
    batches = [pairs[i:i + cap] for i in range(0, len(pairs), cap)]

    page_w, page_h = paper_size(paper)
    writer = PdfWriter()

    if fronts_backs_order == "all-fronts-then-backs":
        back_sheets = []
        for batch in batches:
            tmp_writer = PdfWriter()
            impose_batch(tmp_writer, reader, batch, grid, page_w, page_h,
                         margins_mm, bleed_mm, gutter_mm, back_flip=flip,
                         rotate_backs=rotate_backs, mirror_backs=mirror_backs,
                         scale_mode=scale_mode,
                         cutmarks_mode=cutmarks_mode, mark_width_pt=mark_width_pt, mark_len_pt=mark_len_pt)
            writer.add_page(tmp_writer.pages[0])  # front
            back_sheets.append(tmp_writer.pages[1])
        for back in back_sheets:
            writer.add_page(back)
    else:
        for batch in batches:
            impose_batch(writer, reader, batch, grid, page_w, page_h,
                         margins_mm, bleed_mm, gutter_mm, back_flip=flip,
                         rotate_backs=rotate_backs, mirror_backs=mirror_backs,
                         scale_mode=scale_mode,
                         cutmarks_mode=cutmarks_mode, mark_width_pt=mark_width_pt, mark_len_pt=mark_len_pt)

    with open(out_path, "wb") as f:
        writer.write(f)

# ---------- CLI ----------
def main():
    ap = argparse.ArgumentParser(
        description="Impose book-format PDF pages into 3x3 or 2x2 duplex-ready sheets, with optional cut marks."
    )
    # New preferred flags:
    ap.add_argument("--in", "-i", dest="infile", help="Path to input PDF")
    ap.add_argument("--out", "-o", dest="outfile", help="Path to output PDF (optional)")
    # Legacy (hidden) for backward compatibility:
    ap.add_argument("--file", "-f", dest="infile_deprecated", help=argparse.SUPPRESS)

    ap.add_argument("--pages", "-p", default="all",
                    help='Page selection, e.g. "10-25, 28, 30-32" (default: all)')
    ap.add_argument("--grid", "-g", type=int, choices=[9, 4], default=9,
                    help="Grid layout: 9 (3x3) or 4 (2x2). Default: 9")
    ap.add_argument("--paper", choices=["auto", "letter", "a4"], default="letter",
                    help="Paper size. Default: letter")
    ap.add_argument("--margins-mm", type=float, default=5.0,
                    help="Outer margin in mm (default: 5)")
    ap.add_argument("--bleed-mm", type=float, default=0.0,
                    help="Extra outer bleed in mm (default: 0)")
    ap.add_argument("--gutter-mm", type=float, default=2.0,
                    help="Spacing between cells in mm (default: 2)")
    ap.add_argument("--flip", choices=["long", "short"], default="long",
                    help="Duplex flip edge: long (mirror columns) or short (mirror rows). Default: long")

    # Back orientation controls
    ap.add_argument("--flip-backs-180", action="store_true",
                    help="Rotate each back 180° within its cell (fix upside-down backs).")
    ap.add_argument("--rotate-backs", action="store_true",
                    help="Rotate backs 180° (equivalent to --flip-backs-180).")
    ap.add_argument("--mirror-backs", action="store_true",
                    help="Horizontally mirror backs within the cell center.")

    # Scaling & order
    ap.add_argument("--scale", choices=["fit", "exact"], default="fit",
                    help='Scaling: "fit" (fit into cell) or "exact" (center 63×88mm box).')
    ap.add_argument("--order", choices=["per-batch", "all-fronts-then-backs"], default="per-batch",
                    help='Output order: "per-batch" (Front_k then Back_k) or "all-fronts-then-backs".')

    # Cut marks
    ap.add_argument("--cut-marks", choices=["none", "grid", "ticks"], default="grid",
                    help='Draw cut marks along cell boundaries: "grid" (full lines), "ticks" (short marks), or "none". Default: grid')
    ap.add_argument("--mark-width-pt", type=float, default=0.6,
                    help="Stroke width in points for cut marks (default: 0.6)")
    ap.add_argument("--mark-len-pt", type=float, default=8.0,
                    help='Tick length in points (only for --cut-marks ticks). Default: 8')

    args = ap.parse_args()

    # Resolve input path with deprecation handling
    in_path = None
    if args.infile:
        in_path = args.infile
    elif getattr(args, "infile_deprecated", None):
        in_path = args.infile_deprecated
        print("Warning: --file/-f is deprecated; use --in/-i instead.", file=sys.stderr)
    else:
        in_path = input("Enter path to input PDF: ").strip()

    if not os.path.isfile(in_path):
        print(f"ERROR: File not found: {in_path}", file=sys.stderr)
        sys.exit(1)

    # Resolve output path
    if args.outfile:
        out_path = args.outfile
    else:
        base, _ = os.path.splitext(os.path.basename(in_path))
        out_path = f"{base}_imposed_{args.grid}up.pdf"

    rotate_backs_effective = bool(args.rotate_backs or args.flip_backs_180)

    try:
        impose_document(
            in_path=in_path,
            out_path=out_path,
            pages_spec=args.pages,
            grid=args.grid,
            paper=args.paper,
            margins_mm=args.margins_mm,
            bleed_mm=args.bleed_mm,
            gutter_mm=args.gutter_mm,
            flip=args.flip,
            rotate_backs=rotate_backs_effective,
            mirror_backs=args.mirror_backs,
            scale_mode=args.scale,
            fronts_backs_order=args.order,
            cutmarks_mode=args.cut_marks,
            mark_width_pt=args.mark_width_pt,
            mark_len_pt=args.mark_len_pt,
        )
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)

    print(f"Done. Wrote: {out_path}")

if __name__ == "__main__":
    main()