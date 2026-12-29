# Revision303 — Library palette aligned with the input window

Updated: 2026-12-30 JST

The user's request is to borrow the input-window's neutral color language for the Library window, while retaining the Library's own layout and controls. This revision changes colors only; it does not copy the Positive/Negative/Trigger/LoRA layout.

## Palette mapping
- Library frame, category-panel base, toolbar row and pane headers: #212121.
- Pane results and part-list canvas: #1f1f1f.
- Toolbar/search-sort controls and ordinary category tiles: #272727.
- Section separators: #303030.
- Pane/control outlines: #3a3a3a.
- Hover: #333333 with #555555 outline.

## Preserved
- Library layout, pane dimensions, position, scrolling, stacking, resizing and interactions.
- Lime and pink accents, selected-category fills, selected part rows, favorite outlines and tab states.
- Input-window CSS and layout.

Revision301/302 only affected the titlebar and mode-switch backing, not the content surfaces shown in the screenshot. Revision303 corrects the actual Library frame, category, result, search and toolbar surfaces.

The regression check verifies palette values, Library-only selectors, no geometry/behavior declarations, input-window isolation, and accent/state preservation. CI runs the inherited regression checks and builds the Windows installer. Manual visual acceptance on the user's desktop is not claimed.