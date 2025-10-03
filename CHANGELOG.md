- # CHANGELOG

  All notable changes to this project will be documented here.  
  This project is currently in the **alpha** phase; features and CLI syntax may change.

  ---

  ## [0.2.0-alpha] - 2025-10-03
  ### Added
  - New `--in` (`-i`) flag for specifying input file.  
  - New `--out` (`-o`) flag for specifying output file.  
  - Hidden legacy `--file` flag remains as a deprecated alias for backward compatibility.  

  ### Changed
  - Documentation updated (README.md) to reflect new I/O flags.  
  - Output path resolution prioritizes `--out`; if absent, falls back to auto-naming.  

  ### Fixed
  - Improved argument parsing to prevent `unrecognized arguments` errors.  
  - Backs now render correctly when using `--flip-backs-180` after transform order fix.  

  ---

  ## [0.1.1-alpha] - 2025-09-30
  ### Added
  - Cut marks feature with `--cut-marks` option: `grid`, `ticks`, or `none`.  
  - Adjustable stroke width (`--mark-width-pt`) and tick length (`--mark-len-pt`).  

  ### Changed
  - Unified back rotation logic to resolve upside-down issue.  

  ---

  ## [0.1.0-alpha] - 2025-09-28
  ### Added
  - Core imposition logic for arranging book-format PDFs into duplex-ready grids.  
  - Support for page selection ranges (`--pages`).  
  - Support for 9-up (3×3) and 4-up (2×2) layouts.  
  - Duplex alignment options: `--flip long` and `--flip short`.  
  - Scaling modes: `--scale fit` (default) and `--scale exact`.  
  - Order control: `--order per-batch` or `--order all-fronts-then-backs`.  