from pathlib import Path
import json
import re
import sys
import tomllib

root = Path(sys.argv[1])
OLD = "0.3.221"
NEW = "0.3.222"


def read(rel):
    return (root / rel).read_text(encoding="utf-8")


def write(rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="\n")


def once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one exact anchor, found {count}")
    return source.replace(old, new, 1)


# Normal marquee selection must behave like an ordinary click: only one pane remains
# selected. Ctrl/Meta-drag is an intentional cross-pane multiselect and stays additive.
path = "src/lib/Library.svelte"
src = read(path)
old_anchor = """    const current=[...(paneSelectedPartIds[paneId]??[])];
    const hasModifier=event.ctrlKey||event.metaKey;
    const selectionMode: 'replace'|'add'|'subtract'=hasModifier&&event.altKey?'subtract':hasModifier?'add':'replace';
"""
new_anchor = """    const current=[...(paneSelectedPartIds[paneId]??[])];
    const hasModifier=event.ctrlKey||event.metaKey;
    if(!hasModifier){
      // Ordinary drag-selection is library-wide single-selection, just like a plain click.
      // Clear stale selections in other panes before the first pointer-move updates the lasso.
      // Ctrl/Meta-drag intentionally bypasses this branch and preserves cross-pane selection.
      paneSelectedPartIds=setPanePartSelection(paneSelectedPartIds,paneId,current,true);
      syncSelectedPartIdsFromPanes();
    }
    const selectionMode: 'replace'|'add'|'subtract'=hasModifier&&event.altKey?'subtract':hasModifier?'add':'replace';
"""
src = once(src, old_anchor, new_anchor, "clear cross-pane selections when ordinary marquee starts")
write(path, src)

test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { collectPanePartSelectionIds, selectOnlyPartInPane, setPanePartSelection, togglePanePartSelection } from '../src/lib/libraryPartSelection.ts';

const read = (path) => readFileSync(path, 'utf8').replace(/\r\n?/g, '\n');
const pkg = JSON.parse(read('package.json'));
const library = read('src/lib/Library.svelte');
assert.equal(pkg.version, '0.3.222');

const initial = { 1: ['left-a', 'left-b'], 2: ['center-a'], 3: ['right-a'] };

// Regression: ordinary drag-to-select on pane 2 clears selections in every other pane.
// Keep the current pane's interim state until the first lasso move replaces it.
assert.deepEqual(
  setPanePartSelection(initial, 2, initial[2], true),
  { 1: [], 2: ['center-a'], 3: [] },
  'plain drag selection must clear all other pane selections at gesture start',
);
assert.deepEqual(
  setPanePartSelection(initial, 2, ['center-a', 'center-b'], true),
  { 1: [], 2: ['center-a', 'center-b'], 3: [] },
  'ordinary multi-selection remains scoped to the pane being dragged in',
);

// Ctrl/Meta-drag remains explicitly additive and does not erase any other pane.
assert.deepEqual(
  setPanePartSelection(initial, 2, ['center-a', 'center-b'], false),
  { 1: ['left-a', 'left-b'], 2: ['center-a', 'center-b'], 3: ['right-a'] },
  'Ctrl/Meta-drag preserves selections in other panes',
);
assert.deepEqual(
  togglePanePartSelection(initial, 2, 'center-b'),
  { 1: ['left-a', 'left-b'], 2: ['center-a', 'center-b'], 3: ['right-a'] },
  'Ctrl/Meta-click preserves selections in other panes',
);
assert.deepEqual(
  selectOnlyPartInPane(initial, 2, 'center-b'),
  { 1: [], 2: ['center-b'], 3: [] },
  'ordinary click remains a library-wide single selection',
);
assert.deepEqual(
  collectPanePartSelectionIds(setPanePartSelection(initial, 2, ['center-a', 'center-b'], true)),
  ['center-a', 'center-b'],
  'the global selected-ID cache agrees with the surviving pane selections',
);

const rangeHandler = library.match(/function beginPartRangeSelection\([\s\S]*?(?=\n  function beginCategoryRangeSelection\()/)?.[0] ?? '';
assert.ok(rangeHandler, 'the part marquee handler exists');
assert.match(rangeHandler, /const hasModifier=event\.ctrlKey\|\|event\.metaKey;/);
assert.match(
  rangeHandler,
  /if\(!hasModifier\)\{[\s\S]*?paneSelectedPartIds=setPanePartSelection\(paneSelectedPartIds,paneId,current,true\);[\s\S]*?syncSelectedPartIdsFromPanes\(\);[\s\S]*?\}/,
  'plain marquee starts by clearing other panes and synchronizing the shared selection cache',
);
assert.ok(
  rangeHandler.indexOf('if(!hasModifier)') < rangeHandler.indexOf('const selectionMode:'),
  'cross-pane selections are cleared before gesture mode is calculated and before drag movement',
);
assert.match(library, /paneSelectedPartIds=togglePanePartSelection\(paneSelectedPartIds,paneId,part\.id\)/, 'Ctrl/Meta-click keeps its additive/toggle path');
assert.match(library, /paneSelectedPartIds=selectOnlyPartInPane\(paneSelectedPartIds,paneId,part\.id\)/, 'plain click still clears other panes');
assert.match(library, /paneSelectedPartIds=setPanePartSelection\(paneSelectedPartIds,paneId,picked,true\)/, 'plain part pointer-down still clears other panes for row drags');

console.log('Revision255 PASS: ordinary marquee selection clears other panes; Ctrl/Meta drag and click preserve deliberate cross-pane selections; selected-ID cache remains synchronized.');
'''

write("scripts/check-revision255-library-cross-pane-drag-selection.mjs", test)

pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != OLD:
    raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"] = NEW
pkg.setdefault("scripts", {})["check:revision255-library-cross-pane-drag-selection"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision255-library-cross-pane-drag-selection.mjs"
write(pkg_path, json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD:
    raise RuntimeError(f"Expected package-lock v{OLD}, got {lock.get('version')!r}")
lock["version"] = NEW
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict):
    lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = "src-tauri/tauri.conf.json"
tauri = json.loads(read(tauri_path))
if tauri.get("version") != OLD:
    raise RuntimeError(f"Expected Tauri v{OLD}, got {tauri.get('version')!r}")
tauri["version"] = NEW
write(tauri_path, json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo_path = "src-tauri/Cargo.toml"
cargo = read(cargo_path)
cargo_data = tomllib.loads(cargo)
cargo_name = cargo_data.get("package", {}).get("name")
if cargo_data.get("package", {}).get("version") != OLD:
    raise RuntimeError(f"Expected Cargo v{OLD}, got {cargo_data.get('package', {}).get('version')!r}")
cargo, count = re.subn(
    r'(?m)^(\s*version\s*=\s*")' + re.escape(OLD) + r'("\s*)$',
    r'\g<1>' + NEW + r'\2',
    cargo,
    count=1,
)
if count != 1:
    raise RuntimeError("Could not bump src-tauri/Cargo.toml")
write(cargo_path, cargo)

lock_path = "src-tauri/Cargo.lock"
segments = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read(lock_path))
updated = 0
for index, segment in enumerate(segments):
    if not re.search(r'(?m)^name\s*=\s*"' + re.escape(cargo_name or "") + r'"\s*$', segment):
        continue
    segments[index], count = re.subn(
        r'(?m)^version\s*=\s*"' + re.escape(OLD) + r'"\s*$',
        'version = "' + NEW + '"',
        segment,
        count=1,
    )
    updated += count
if updated != 1:
    raise RuntimeError(f"Expected one root Cargo.lock package version to change, changed {updated}")
write(lock_path, "".join(segments))

# Keep existing source version checks and UI metadata aligned with the package version.
for path in (root / "src").rglob("*.svelte"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    if after != before:
        write(path.relative_to(root).as_posix(), after)
for path in (root / "scripts").glob("*.mjs"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    after = re.sub(
        r'0(\\*)\.3(\\*)\.221',
        lambda match: "0" + match.group(1) + ".3" + match.group(2) + ".222",
        after,
    )
    if after != before:
        write(path.relative_to(root).as_posix(), after)

changelog = read("CHANGELOG.md")
entry = """## v0.3.222 — Revision255: consistent cross-pane selection on Library drag
- Start ordinary drag-to-select (marquee/lasso) as a library-wide single-selection action, matching ordinary part click behavior. Any stale selections in other panes are cleared as soon as the gesture starts.
- Preserve cross-pane selections when Ctrl/Meta is held for drag or click; keep Ctrl/Meta additive/subtractive range-selection behavior intact.
- Synchronize the shared selected-ID state immediately after clearing other panes, avoiding stale global selection state during a drag.
- Add executable regression coverage and a dedicated cause/fix/prevention record. Revisions250–254 remain in the same patch chain and continue to run in CI.

### Revision255 cause and prevention
- Cause: beginPartRangeSelection() replaced only the dragged pane's selection on pointer movement. Unlike ordinary click/pointer-down paths, an unmodified marquee never requested clearOtherPanes, so selections from previous panes remained active.
- Fix: at the start of a non-Ctrl/Meta marquee gesture, retain the current pane's interim selection while clearing all other pane selections via setPanePartSelection(..., true), then immediately call syncSelectedPartIdsFromPanes(). Ctrl/Meta gestures bypass this clearing branch.
- Prevention: check:revision255-library-cross-pane-drag-selection covers ordinary drag replacement, multi-select, Ctrl/Meta preservation, click semantics, and shared-cache synchronization. Keep this as a distinct gesture-start rule; do not apply the clearing to modifier-based selection.

"""
if "Revision255: consistent cross-pane selection on Library drag" in changelog:
    raise RuntimeError("Revision255 CHANGELOG entry already exists")
write("CHANGELOG.md", entry + "\n" + changelog)

handoff_path = "docs/REVISION252-REGRESSION-LOG.md"
handoff = read(handoff_path)
if "Revision255 follow-up: Library cross-pane drag selection" in handoff:
    raise RuntimeError("Revision255 follow-up already exists")
addendum = """

## Revision255 follow-up: Library cross-pane drag selection

- Cause: beginPartRangeSelection() changed only paneSelectedPartIds[paneId] as the lasso moved. Plain clicks already used selectOnlyPartInPane(), and ordinary part pointer-down used setPanePartSelection(..., true), but a plain marquee drag did neither; old selected IDs in other panes remained active.
- Fix: when beginPartRangeSelection() starts without Ctrl/Meta, first preserve the current pane's interim IDs while clearing every other pane with setPanePartSelection(paneSelectedPartIds, paneId, current, true), then synchronize selectedPartIds/selectedId through syncSelectedPartIdsFromPanes(). Keep Ctrl/Meta drag on the existing additive/subtractive branch.
- Required interaction matrix: plain click clears other panes; plain drag/lasso clears other panes; plain drag multi-selection is confined to the active pane; Ctrl/Meta-click toggles selection while preserving other panes; Ctrl/Meta-drag preserves cross-pane selections. Row drag/drop and category-selection gestures remain separate and unchanged.
- Regression prevention: check:revision255-library-cross-pane-drag-selection tests both pure selection maps and the actual Library.svelte gesture handler. Run this with inherited Revision203–255 checks before packaging. Do not move the clear-other-panes operation into shared pointer-move code, because that would destroy deliberate Ctrl/Meta multi-selection.
"""
write(handoff_path, handoff.rstrip() + addendum + "\n")

notes = """# LotPrompt Revision255 — Library cross-pane drag-selection regression record

## Reported behavior
Selecting parts in one Library pane, then using drag selection in another pane, left the old pane selection active. An ordinary click in the second pane cleared the first pane, so click and drag-selection had inconsistent scope. Ctrl/Meta multi-selection across panes is intentional and must remain supported.

## Root cause
- Ordinary click calls selectOnlyPartInPane(), which clears selections in other panes.
- Ordinary part-row pointer-down calls setPanePartSelection(..., true), which also clears other panes for that drag gesture.
- The marquee/lasso path begins in beginPartRangeSelection(). It computed replacement/add/subtract mode, but in the unmodified path only the target pane was replaced later by onPartPointerMove(). It never asked setPanePartSelection() to clear other panes, leaving stale selection IDs behind.
- selectedPartIds is a shared aggregate cache, so the map and aggregate must be synchronized together when other pane IDs are cleared.

## Fix
At the start of beginPartRangeSelection(), immediately after determining Ctrl/Meta state and before computing selection mode, the non-modifier path now:
1. Calls setPanePartSelection(paneSelectedPartIds, paneId, current, true), retaining the current pane's interim state while emptying every other pane.
2. Calls syncSelectedPartIdsFromPanes() so selectedPartIds, selectedId and selectedKind agree with the remaining selection.
3. Continues with the unchanged replace-mode lasso logic. Ctrl/Meta gestures bypass this branch, so additive/subtractive selection across panes is preserved.

## Regression matrix
- Plain click: clears other pane selections (existing behavior preserved).
- Plain row pointer-down / drag: clears other pane selections (existing behavior preserved).
- Plain blank-space drag/lasso: clears other pane selections at gesture start.
- Plain lasso multi-selection: all selected parts remain in the pane where the gesture started.
- Ctrl/Meta-click: toggles only the clicked item and preserves other pane selections.
- Ctrl/Meta-drag: preserves other pane selections and retains existing add/subtract selection mode.
- Category selection, row reorder/move, selection auto-scroll, drag ghost and cross-window drag-and-drop are not changed.

## Prevention rules
- Treat regular selection as single-pane by default; only Ctrl/Meta explicitly enables cross-pane selection retention.
- Perform pane selection clearing at gesture start, not unconditionally during pointer-move, so modifier gestures cannot lose their prior selections.
- Keep the pure selection-helper assertions and Library.svelte call-site assertions in check:revision255-library-cross-pane-drag-selection.
- Run inherited Revision203–255 regression checks, Svelte production build, Rust tests, installer size/SHA-256 checks and release-asset read-back before distributing the EXE.
- CI source tests do not replace a manual Windows UI acceptance test with preselected rows, a non-modifier lasso into another pane, then Ctrl/Meta-click and Ctrl/Meta-lasso to confirm the selection matrix.

"""
write("docs/REVISION255-REGRESSION-LOG.md", notes)

print("Revision255 applied: plain Library marquee selection clears stale cross-pane selections; Ctrl/Meta selection remains cross-pane; regression tests and handoff notes added.")
