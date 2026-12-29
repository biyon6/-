# Revision301 — Library titlebar and mode-tab backdrop

## Scope correction
Revision300's CSS override recolored the Library workspace and panes, beyond the requested target. Revision301 removes that broad override.

## Exact target
Only these top-level Library surfaces are set to #212121:
- the titlebar (.app-shell.library-shell > .topbar)
- the row behind the Default/Compact controls (.app-shell.library-shell > .library-controls)

The mode-switch itself and its active/hover fills are preserved. Pane, category, result and part-card backgrounds, input-window styling, search, selection, ordering, drag/drop, geometry, persistence, IPC and memory behavior are outside the change.

## Verification contract
Revision301's source test asserts exactly two targeted overrides and checks preserved tab/pane/input colors and version metadata. The release workflow must pass the inherited regression suite, source audit, production build, Rust tests, Windows packaging, migration/restart smoke tests and release asset SHA-256 read-back. CI does not substitute for manual Windows GUI acceptance.

## Final result — 2026-12-30 JST

- GitHub Actions run: PASS — https://github.com/biyon6/-/actions/runs/52562192044
- 117 regression checks, source redundancy audit, Svelte/Vite production build, lazy-chunk checks, Rust tests, NSIS packaging, migration/restart smoke tests and release asset SHA-256 read-back: all PASS.
- Published installer: https://github.com/biyon6/-/releases/download/v0.3.263/Lot.Prompt_0.3.263_x64-setup.exe
- Size: 54,141,286 bytes.
- SHA-256: c6baf2f91a4032370f785a9d6bb51091586659e8dc696e18e7b0611879100fb3
- Manual visual verification on the user's Windows desktop was not performed. The fix is limited to two CSS backgrounds; memory/CPU improvements were not measured or claimed.

## User-reported no-op and final correction — Revision302

Revision301's .library-controls target did not visibly change the dark rectangle behind Default/Compact because that row already inherited #212121 from the shell. The correct visible element is .mode-switch, which was #1c1c1c. Revision302 sets only that backing to #212121 and preserves active/hover button fills. v0.3.264 supersedes this ineffective target selection. Full CI and release asset verification passed: https://github.com/biyon6/-/actions/runs/52566828301
