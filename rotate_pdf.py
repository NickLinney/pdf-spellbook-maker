#!/usr/bin/env python3
# rotate_pdf.py
#
# v0.3.0-alpha — Companion utility for the PDF Spellbook Maker toolchain.
# Purpose: Rotate selected/all pages of a PDF (90/180/270 deg) and optionally trim to a page subset.
#
# Key behaviors (per project plan):
# - I/O flags: --in/-i (input), --out/-o (output). Legacy --file retained as hidden alias.
# - Page selection uses 1-based indices and comma/range syntax: "10-14,20,33-48".
# - Rotation:
#     * --angle in {90,180,270}; default 90 when rotation is requested.
#     * --direction {right,left}; default right (clockwise). Ignored for 180°.
#     * Clockwise -> negative degrees for pypdf; Counterclockwise -> positive degrees.
# - Trim:
#     * --trim "<ranges>" keeps only those pages AFTER rotation.
#     * If --trim is provided WITHOUT --angle, perform trim-only (no rotation).
#
# Dependencies:
#   pip install pypdf
#
# Examples:
#   python rotate_pdf.py --in input.pdf --out output_rotated.pdf \
#     --pages "10-14,20,33-48" --direction left --angle 90
#
#   python rotate_pdf.py --in input.pdf --out output_rotated.pdf --angle 180
#
#   python rotate_pdf.py --in input.pdf --out output_trimmed.pdf --trim "25-50,60-62"
#
# Notes:
# - Page numbering is 1-based in the CLI; internally we convert to 0-based indices for PdfReader.pages.
# - If both --in and legacy --file are provided, --in takes precedence (emits a warning).

import argparse
import os
import re
import sys
from typing import List, Set, Optional

from pypdf import PdfReader, PdfWriter


# ---------- Range parsing (1-based) ----------

RANGE_RE = re.compile(r"^\s*(\d+)\s*-\s*(\d+)\s*$")
NUM_RE = re.compile(r"^\s*(\d+)\s*$")


def parse_ranges(spec: Optional[str], page_count: int) -> List[int]:
    """
    Parse a ranges string like "1-3,6,10-12" into a sorted, unique 1-based page list,
    clipped to [1, page_count]. Returns an empty list if spec is falsy.
    """
    if not spec:
        return []
    pages: Set[int] = set()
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
        raise ValueError(f"Invalid token in page list: {tok}")
    return sorted(pages)


# ---------- Rotation resolution ----------

def resolve_signed_angle(angle: int, direction: Optional[str]) -> int:
    """
    Map (angle, direction) -> signed angle for pypdf's PageObject.rotate(),
    where positive = counterclockwise, negative = clockwise.

    Rules:
      - angle must be in {90,180,270}
      - angle == 180 => +180 (direction ignored)
      - angle in {90,270}:
          * direction "right" => negative
          * direction "left"  => positive
          * direction None    => default to "right" (clockwise)
    """
    if angle not in (90, 180, 270):
        raise ValueError("angle must be one of: 90, 180, 270")

    if angle == 180:
        return 180

    dir_norm = (direction or "right").lower()
    if dir_norm not in ("right", "left"):
        raise ValueError("direction must be 'right' or 'left'")

    return -angle if dir_norm == "right" else angle


# ---------- Core operation ----------

def rotate_and_trim(
    in_path: str,
    out_path: str,
    pages_spec: Optional[str],
    angle: Optional[int],
    direction: Optional[str],
    trim_spec: Optional[str],
) -> None:
    """
    Load, rotate (optionally), and trim (optionally) a PDF, then write to out_path.
    """
    # Load input
    reader = PdfReader(in_path)
    n_pages = len(reader.pages)

    # Determine rotation set (1-based)
    rotate_pages_1b = parse_ranges(pages_spec, n_pages)
    rotate_all = False
    if not rotate_pages_1b and pages_spec:
        # User provided a spec but it resolved to nothing => warn; no rotation will happen.
        print("Warning: --pages resolved to no valid pages within the document; no pages will be rotated.", file=sys.stderr)
    elif not pages_spec:
        # Default selection is all pages IF rotation is requested (angle provided).
        rotate_all = True

    # Determine trim set (1-based)
    trim_pages_1b = parse_ranges(trim_spec, n_pages)

    # Decide if we're rotating at all:
    # - If trim_spec provided and angle is None => trim-only
    # - Else if angle is None and NOT trim-only => default angle = 90 (clockwise by default)
    do_rotation = angle is not None
    if trim_spec and angle is None:
        # Trim-only path
        do_rotation = False
    elif angle is None:
        # Rotation requested implicitly (no --angle), default 90°
        angle = 90
        do_rotation = True

    # Resolve signed angle if rotating
    signed_angle = None
    if do_rotation:
        try:
            signed_angle = resolve_signed_angle(angle, direction)
            if angle == 180 and direction:
                print("Note: --direction is ignored for --angle 180.", file=sys.stderr)
        except ValueError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            sys.exit(2)

    # Build rotate index set (0-based)
    rotate_idx_set: Set[int] = set()
    if do_rotation:
        if rotate_all:
            rotate_idx_set = set(range(n_pages))
        else:
            # Convert 1-based to 0-based
            rotate_idx_set = {p - 1 for p in rotate_pages_1b}

    # Build trim index set (0-based). If none provided, keep all.
    if trim_pages_1b:
        trim_idx_set = {p - 1 for p in trim_pages_1b}
    else:
        trim_idx_set = set(range(n_pages))

    # Perform operations
    writer = PdfWriter()

    for idx, page in enumerate(reader.pages):
        # Rotate if applicable
        if do_rotation and idx in rotate_idx_set:
            # pypdf rotate: positive=CCW, negative=CW
            page.rotate(signed_angle)  # type: ignore[attr-defined]

        # Keep if in trim set
        if idx in trim_idx_set:
            writer.add_page(page)

    # Write output
    with open(out_path, "wb") as f:
        writer.write(f)


# ---------- CLI ----------

def main():
    ap = argparse.ArgumentParser(
        description="Rotate and/or trim pages of a PDF (90/180/270 deg), producing a new PDF."
    )
    # Preferred I/O
    ap.add_argument("--in", "-i", dest="infile", help="Path to input PDF")
    ap.add_argument("--out", "-o", dest="outfile", help="Path to output PDF (optional)")
    # Legacy (hidden)
    ap.add_argument("--file", dest="infile_deprecated", help=argparse.SUPPRESS)

    # Selection
    ap.add_argument("--pages", "-p",
                    help='1-based page list for rotation, e.g. "10-14,20,33-48". If omitted, and rotation is requested, all pages are rotated.')

    # Rotation
    ap.add_argument("--angle", type=int, choices=[90, 180, 270],
                    help="Rotation angle in degrees. Default 90 if rotation is requested without specifying --angle. If omitted AND --trim is present, runs trim-only.")
    ap.add_argument("--direction", choices=["right", "left"],
                    help="Rotation direction for 90/270 (clockwise='right', counterclockwise='left'). Ignored for 180. Default 'right' if not provided.")

    # Trim
    ap.add_argument("--trim",
                    help='Keep-only page list applied after rotation, e.g. "25-50,60-62". If provided without --angle, performs trim-only.')

    args = ap.parse_args()

    # Resolve input path (prefer --in over legacy --file)
    in_path = None
    if args.infile:
        in_path = args.infile
    elif getattr(args, "infile_deprecated", None):
        in_path = args.infile_deprecated
        print("Warning: --file is deprecated; use --in/-i instead.", file=sys.stderr)
    else:
        in_path = input("Enter path to input PDF: ").strip()

    if not in_path or not os.path.isfile(in_path):
        print(f"ERROR: File not found: {in_path}", file=sys.stderr)
        sys.exit(1)

    # Resolve output path
    if args.outfile:
        out_path = args.outfile
    else:
        base, _ = os.path.splitext(os.path.basename(in_path))
        out_path = f"{base}_rotated.pdf"

    # Execute
    try:
        rotate_and_trim(
            in_path=in_path,
            out_path=out_path,
            pages_spec=args.pages,
            angle=args.angle,
            direction=args.direction,
            trim_spec=args.trim,
        )
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(3)

    print(f"Done. Wrote: {out_path}")


if __name__ == "__main__":
    main()
