# Revision300 — Library frame palette alignment

## Issue and cause
The previous dark-gray conversion set the global `--bg` token to `#212121`, but many visible Library workspace and pane backgrounds retained hardcoded `#1a1a1a`, `#1b1b1b` and `#1c1c1c` values. The requested base color therefore appeared mainly in limited margins rather than the Library window frame and principal surfaces.

## Fix
A final selector-scoped override sets the Library shell, workspace, pane frames, category browser, result surfaces and panels to `#212121` with `#3b3b3b` borders. Raised cards use `#292929`; hover surfaces use `#303030` to retain visual depth and affordance. Selectors are scoped to `.app-shell.library-shell`; input-window styles are not modified.

## Compatibility and regression prevention
No markup, event handling, persisted data, selection rules, drag/drop target, ordering, search, pane geometry, keyboard shortcuts, memory-cache lifecycle or IPC code changes. Exact lime/magenta accent values and existing semantic selection/drop states remain. `check:revision300-library-frame-palette` verifies target selectors, layered neutral values, input styling, accent values and version synchronization.

## Verification and limitations
The automated regression is included in the Windows release workflow. Manual interactive GUI acceptance and user-PC memory/CPU measurements are not claimed unless actually performed. This visual-only CSS adjustment is not presented as a memory/CPU optimization.

## Superseded by Revision301 — scope correction

This Revision300 change is retained as a historical cause record, not as the final accepted behavior. It changed the Library workspace, pane frames, category browser, results, and cards, which exceeded the user's intended scope. Revision301 removes the appended Revision300 CSS block and applies #212121 only to the Library titlebar and the row behind the Default/Compact controls. Tab fills, pane/card surfaces, input styles, behavior and stored data are left unchanged.

## Superseded scope and final outcome — Revision302

Revision300's broad workspace/pane recoloring was out of scope and was removed by Revision301. Revision301 then targeted the toolbar row instead of the visible dark backing behind the Default/Compact buttons, producing no visible change there. Revision302 corrects the actual target: the .mode-switch backing is #212121; active/hover button fills and pane/card backgrounds are preserved. Do not use Revision300 or v0.3.263 as the accepted visual correction. The final correction is v0.3.264.
