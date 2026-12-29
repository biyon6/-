# Revision302 — Actual Default/Compact mode-switch backing correction

Updated: 2026-12-30 JST

## Cause
Revision301 changed the full Library toolbar row (.library-controls) to #212121. That row was already showing the parent #212121 surface through transparency, so the visible backing behind the Default/Compact controls (.mode-switch, originally #1c1c1c) did not change. The user's report that the UI looked unchanged was correct.

## Fix
Set .app-shell.library-shell .library-controls .mode-switch to #212121 !important. The custom Library titlebar remains explicitly #212121. The active tab background (#383838) and hover background (#2c2c2c) remain untouched.

## Explicit non-regression scope
- No changes to pane, category, results or part-card backgrounds.
- No changes to input-window palette.
- No changes to active/hover button fills or interaction logic.
- No changes to search, sort, selection, drag/drop, geometry, persistence, IPC or memory/cache lifecycle.

## Verification
- Exact generated source ZIP extracted and verified locally.
- Regression tests Revision203–302: 118/118 passed locally.
- GitHub Actions run passed: https://github.com/biyon6/-/actions/runs/52566828301
- CI: 118 regression checks, source redundancy/dead-code audit, Svelte/Vite production build, lazy-chunk checks, Rust unit tests, Windows NSIS installer, legacy migration/stale-lock/restart smoke tests, and release asset read-back all passed.
- Published installer size: 54,142,148 bytes.
- Published SHA-256: 10397501698339ebf5d67a7c3c492b166990309a9507e30663f93ce03db3d96e
- Installer URL: https://github.com/biyon6/-/releases/download/v0.3.264/Lot.Prompt_0.3.264_x64-setup.exe
- Local PE installer extracted from the workflow artifact has the same size and SHA-256 as the published asset.
- Manual visual acceptance on the user's desktop was not performed. The correction is validated by source regression tests and CI, not a live GUI screenshot.
- No memory or CPU improvement is claimed; this is a CSS-only correction.
