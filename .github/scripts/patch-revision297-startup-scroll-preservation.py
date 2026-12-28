from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
library_path = root / 'src/lib/Library.svelte'
if not library_path.is_file():
    raise SystemExit(f'Revision297 scroll-preservation follow-up: source root not found: {root}')


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    content = path.read_text(encoding='utf-8')
    count = content.count(old)
    if count != 1:
        raise SystemExit(f'Revision297 scroll-preservation follow-up anchor mismatch for {label}: expected 1, found {count}')
    path.write_text(content.replace(old, new, 1), encoding='utf-8', newline='')

replace_once(
    library_path,
    """    // Mode switching should follow the pane the user is currently looking at. A previous
    // Compact snapshot can be stale (including scrollTop=0), so always seed it from the
    // current source pane instead of restoring an older Compact position.
    compactModeScrollSnapshot=sourcePaneScrollSnapshot;
""",
    """    // Explicit mode switches should follow the pane the user is currently looking at.
    // Startup is different: preserve a previously persisted Compact snapshot until its pane
    // is rendered, because no live source-pane scroll element exists yet.
    if(!fromStartup||!compactModeScrollSnapshot)compactModeScrollSnapshot=sourcePaneScrollSnapshot;
""",
    'preserve-compact-snapshot-on-startup',
)

replace_once(
    root / 'scripts/check-revision207-scroll-and-bulk-list-focus.mjs',
    "assert.match(enter, /compactModeScrollSnapshot=sourcePaneScrollSnapshot;/, 'explicit mode switch must replace stale Compact offsets with the currently visible source scroll snapshot');",
    "assert.match(enter, /if\\(!fromStartup\\|\\|!compactModeScrollSnapshot\\)compactModeScrollSnapshot=sourcePaneScrollSnapshot;/, 'explicit mode switches inherit the current scroll anchor while startup preserves a saved Compact position');",
    'revision207-explicit-mode-scroll-contract',
)

replace_once(
    root / 'scripts/check-revision297-pane-order-scroll-category-search.mjs',
    "assert.match(enter, /compactModeScrollSnapshot=sourcePaneScrollSnapshot;/,\n  'entering Compact always inherits the currently used default pane scroll anchor, not a stale saved Compact offset');",
    "assert.match(enter, /if\\(!fromStartup\\|\\|!compactModeScrollSnapshot\\)compactModeScrollSnapshot=sourcePaneScrollSnapshot;/,\n  'explicit mode switches inherit the current default-pane anchor while startup preserves an existing Compact snapshot');",
    'revision297-startup-scroll-contract',
)

replace_once(
    root / 'docs/REVISION297_PANE_SORT_SCROLL_AND_SEARCH_CATEGORIES.md',
    "- Entering Compact now seeds its scroll snapshot from the currently active Default pane. Exiting Compact carries the active Compact pane's snapshot into the restored source pane before scroll restoration. Stable category/part anchors and numeric fallback offsets continue to use the existing scroll persistence implementation.",
    '- Explicitly switching into Compact transfers the current default-pane scroll snapshot instead of preferring a stale Compact snapshot; leaving Compact transfers the visible Compact snapshot to the restored active default pane. On startup, an existing persisted Compact snapshot is preserved until the Compact pane is rendered. Existing row anchors and workspace snapshots are reused. No extra timers or caches are introduced.',
    'document-startup-scroll-compatibility',
)

print('Revision297 follow-up applied: preserve the saved Compact scroll snapshot during startup while retaining current-position transfer on explicit mode switches.')
