# Revision305 — Correct Library palette against the real input-window surfaces

Updated: 2026-12-30 JST

## Cause
Revision303 used #212121 for Library frame/header surfaces, #1f1f1f for results, and #272727 for controls. The actual input-window references are .editor-shell #151515, .field-body #1f1f1f, and .field-actions button #272727. The previous frame color was the wrong direction and did not follow the input window.

## Correction
- Library window background, title row, toolbar row, category pane and pane headers: #151515.
- Results/list canvas and search field: #1f1f1f.
- Ordinary controls and non-selected category cards: #272727.
- Hover surfaces: #333333; dividers #303030; borders #3a3a3a.

## Scope and preservation
Only color/background/border declarations are changed. No layout, sizing, spacing, overflow, pointer behavior, state logic, persistence, IPC or input-window CSS is changed. Selected categories/parts, multi-selected pane headers, favorites, lime/pink accents and existing hover-state rules remain unchanged.

## Verification
The dedicated Revision305 regression test compares the Library declarations against the actual input-window CSS and confirms the Library root selector. Full regression/build/package verification is required in CI. Manual visual acceptance on the user's desktop is not claimed.
