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
