# Versioning Strategy

This project uses a **semantic versioning–inspired scheme** with explicit pre-release tags to indicate development maturity. The structure is:

**Where**:

- **MAJOR**: Increments only at major public releases with breaking changes.  
- **MINOR**: Increments when new features are added in a backward-compatible way.  
- **PATCH**: Increments for bug fixes or refinements that do not add new features.  
- **QUALIFIER**: Indicates development phase: `-alpha`, `-beta`, `-rcN`, or `-stable`.

---

## Development Phases

### Alpha
- Versions: `0.x.x-alpha`  
- Purpose: Early development, rapid iteration, features are experimental.  
- All current versions (e.g., `0.2.0-alpha`) are in this stage.  
- CLI syntax and internal APIs may change frequently.  

### Beta
- Versions: `0.x.x-beta`  
- Purpose: Feature-complete, preparing for stabilization.  
- Minor versions increment for added features.  
- Patch versions increment for bug fixes.  

### Release Candidate
- Versions: `1.0.0-rc1`, `1.0.0-rc2`, etc.  
- Purpose: Final testing before stable release.  
- Only bug fixes and critical adjustments are allowed.  

### Stable
- Versions: `1.0.0-stable` and onward.  
- Purpose: First official stable release.  
- Follows semantic versioning strictly:  
  - **MAJOR**: Breaking changes.  
  - **MINOR**: Backward-compatible feature additions.  
  - **PATCH**: Bug fixes and minor changes.  

---

## Example Roadmap (Illustrative Only)

- `0.1.0-alpha`: Initial alpha release (basic imposition logic).  
- `0.1.1-alpha`: Incremental fixes and enhancements (cut marks).  
- `0.2.0-alpha`: Input/output flag updates and bug fixes.  
- `0.3.0-alpha`: Next planned alpha milestone (if any).  
- …  
- `0.9.x-beta`: Transition to beta.  
- `1.0.0-rc1`: First release candidate.  
- `1.0.0-stable`: Official stable release.  

---

## Notes
- No promises are made regarding release cadence or roadmap.  
- This document reflects versioning strategy only.  