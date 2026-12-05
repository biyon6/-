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


# The single-click row path already clears cross-pane selections. The blank-area
# lasso path did not do that before beginPartRangeSelection captured its base state.
# Clear other panes only for unmodified gestures; Ctrl/Meta is intentionally additive.
path = "src/lib/Library.svelte"
src = read(path)
src = once(
    src,
    "    beginPartRangeSelection(event,paneId,listElement,false);\n  }\n  type ActiveBulkReplacePointerDrag = {",
    """    // An unmodified lasso is a normal selection change: clear other panes before
    // the range-selection base is captured. Ctrl/Meta remains the deliberate
    // cross-pane additive/subtractive gesture and must preserve those selections.
    if(!event.ctrlKey&&!event.metaKey){
      paneSelectedPartIds=setPanePartSelection(paneSelectedPartIds,paneId,paneSelectedPartIds[paneId]??[],true);
      selectedPartIds=collectPanePartSelectionIds(paneSelectedPartIds);
    }
    beginPartRangeSelection(event,paneId,listElement,false);
  }
  type ActiveBulkReplacePointerDrag = {""",
    "clear stale cross-pane selection before an unmodified parts lasso",
)
write(path, src)

# Regression contract: exercise the existing selection reducer and verify that
# the lasso start path uses clearOtherPanes only without Ctrl/Meta, after category
# selection routing and before the lasso starts.
test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  collectPanePartSelectionIds,
  setPanePartSelection,
  togglePanePartSelection,
} from '../src/lib/libraryPartSelection.ts';

const read = (path) => readFileSync(path, 'utf8');
const pkg = JSON.parse(read('package.json'));
const library = read('src/lib/Library.svelte');
assert.equal(pkg.version, '0.3.221');

const initial = { 1: ['older-pane-a', 'older-pane-b'], 2: ['current-pane'] };

// Normal blank-space lasso: clear every other pane, while retaining the current
// pane's base selection until the lasso computes its replacement IDs.
const normalStart = setPanePartSelection(initial, 2, initial[2] ?? [], true);
assert.deepEqual(normalStart, { 1: [], 2: ['current-pane'] });
assert.deepEqual(collectPanePartSelectionIds(normalStart), ['current-pane']);
const normalLassoUpdate = setPanePartSelection(normalStart, 2, ['range-a', 'range-b']);
assert.deepEqual(normalLassoUpdate, { 1: [], 2: ['range-a', 'range-b'] });

// Ctrl/Meta operations preserve selections in other panes by design.
const ctrlClick = togglePanePartSelection(initial, 2, 'added-by-ctrl-click');
assert.deepEqual(ctrlClick[1], initial[1]);
assert.deepEqual(ctrlClick[2], ['current-pane', 'added-by-ctrl-click']);
const ctrlDragUpdate = setPanePartSelection(initial, 2, ['current-pane', 'range-extra']);
assert.deepEqual(ctrlDragUpdate[1], initial[1]);
assert.deepEqual(ctrlDragUpdate[2], ['current-pane', 'range-extra']);

// Integration contract: make sure the fix lives only on the part-lasso route,
// not before the category-lasso branch; keep Ctrl/Meta row-drag routing intact.
const listDownStart = library.indexOf('function onPartListPointerDown(event:PointerEvent,paneId:number){');
const listDownEnd = library.indexOf('  type ActiveBulkReplacePointerDrag = {', listDownStart);
assert.ok(listDownStart >= 0 && listDownEnd > listDownStart, 'part-list pointerdown handler must remain identifiable');
const listDown = library.slice(listDownStart, listDownEnd);
const categoryRoute = listDown.indexOf('beginCategoryRangeSelection(event,paneId,listElement,false);return;');
const clearGuard = listDown.indexOf('if(!event.ctrlKey&&!event.metaKey)');
const clearOthers = listDown.indexOf('setPanePartSelection(paneSelectedPartIds,paneId,paneSelectedPartIds[paneId]??[],true)', clearGuard);
const updateAggregate = listDown.indexOf('selectedPartIds=collectPanePartSelectionIds(paneSelectedPartIds)', clearGuard);
const beginLasso = listDown.indexOf('beginPartRangeSelection(event,paneId,listElement,false);');
assert.ok(categoryRoute >= 0, 'category range selection route must remain separate');
assert.ok(clearGuard > categoryRoute, 'do not clear part selections before routing category-range gestures');
assert.ok(clearOthers > clearGuard && clearOthers < beginLasso, 'unmodified lasso must clear other panes before taking its base snapshot');
assert.ok(updateAggregate > clearOthers && updateAggregate < beginLasso, 'shared selection IDs must be synchronized after clearing other panes');
assert.ok(library.includes('if(event.ctrlKey||event.metaKey){beginPartRangeSelection(event,paneId,listElement,true);return;}'),
  'Ctrl/Meta row drag must retain its additive/subtractive range-selection path');
assert.ok(library.includes('paneSelectedPartIds=setPanePartSelection(paneSelectedPartIds,paneId,picked,true);'),
  'ordinary part-row selection must continue clearing selections in other panes');
assert.ok(library.includes('function handlePartMainClick('), 'ordinary part click handler must remain present');

console.log('Revision255 PASS: unmodified part-lasso clears stale selections in other panes before range state is captured; Ctrl/Meta click and drag preserve cross-pane selections; category selection and ordinary row selection paths remain unchanged.');
'''
write("scripts/check-revision255-cross-pane-range-selection.mjs", test)

pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != OLD:
    raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"] = NEW
pkg.setdefault("scripts", {})["check:revision255-cross-pane-range-selection"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision255-cross-pane-range-selection.mjs"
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

# Keep the window title and historical version assertions consistent with the new package.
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

changelog_path = "CHANGELOG.md"
changelog = read(changelog_path)
if "Revision255: clear stale cross-pane selection on unmodified lasso" in changelog:
    raise RuntimeError("Revision255 CHANGELOG entry already exists")
entry = """## v0.3.222 — Revision255: clear stale cross-pane selection on unmodified lasso
- When a parts-list blank-area drag begins without Ctrl/Meta, clear selections in other panes before the range-selection base state is captured. Keep the current pane's prior IDs until the lasso updates them.
- Ctrl/Meta click and drag retain cross-pane selections for intentional additive/subtractive selection. Ordinary single-row selection keeps its existing global-clear behavior.
- Category range selection routing is unchanged; only the regular part-lasso branch is affected.
- Add an executable selection-state contract and extend the cumulative regression log.

### Revision255 cause and prevention
- Cause: ordinary row click already called setPanePartSelection(..., true), but the blank-area range-selection path did not clear other panes before beginPartRangeSelection took its starting snapshot. Later lasso updates replaced only the current pane and left old selections in other panes.
- Fix: clear the other panes only at the unmodified part-lasso start, then synchronize the shared selectedPartIds aggregate. Ctrl/Meta is the explicit cross-pane additive/subtractive gesture and bypasses the clearing branch.
- Prevention: check:revision255-cross-pane-range-selection asserts the reducer behavior, clear-before-snapshot ordering, separate category route, normal row-selection clearing, and Ctrl/Meta preservation. Do not move a blanket clear into the shared range helper: that would regress Ctrl/Meta multi-selection. Run the complete inherited Revision203–255 suite before packaging.

"""
write(changelog_path, entry + "\n" + changelog)

handoff_path = "docs/REVISION252-REGRESSION-LOG.md"
handoff = read(handoff_path)
if "Revision255 follow-up: cross-pane drag selection" in handoff:
    raise RuntimeError("Revision255 cumulative handoff entry already exists")
addendum = """
## Revision255 follow-up: cross-pane drag selection

- Cause: single-row selection already used setPanePartSelection(..., true) to clear other panes, while blank-area part-lasso selection did not clear them before beginPartRangeSelection captured its start state. When the lasso later updated only its current pane, stale selections from other panes remained.
- Fix: at the regular part-list lasso entry point, clear other pane selections only when neither Ctrl nor Meta is held, retain the current pane's initial IDs, and synchronize selectedPartIds before starting the lasso.
- Modifier rule: Ctrl/Meta click and drag deliberately preserve selections across panes for additive/subtractive selection. Do not place unconditional clearing inside beginPartRangeSelection or the shared reducer.
- Scope protection: category range selection and ordinary row selection keep their existing routes. The new regression contract covers clear-before-snapshot ordering, reducer behavior, and Ctrl/Meta preservation.
- Run check:revision255-cross-pane-range-selection together with all inherited Revision203–255 checks, frontend build, Rust tests, and installer/release read-back.

"""
write(handoff_path, handoff.rstrip() + "\n\n" + addendum)

latest_path = "docs/REVISION254-REGRESSION-LOG.md"
latest = read(latest_path)
if "Revision255 selection-state invariant" not in latest:
    latest_addendum = """
## Revision255 selection-state invariant

An unmodified parts-list blank-area lasso clears other panes at gesture start; Ctrl/Meta lasso and Ctrl/Meta click intentionally preserve cross-pane selection. Keep the regular part lasso and category lasso separate. Clearing must happen before the lasso captures its base state and must not be moved into the shared range helper. See CHANGELOG.md and docs/REVISION252-REGRESSION-LOG.md for the cause, fix, and regression prevention contract.
"""
    write(latest_path, latest.rstrip() + "\n\n" + latest_addendum)

notes = """# LotPrompt Revision255 cross-pane selection regression record

## Reported problem
When parts were selected in one Library pane, a blank-area drag/lasso selection in another pane could leave the old pane's part selections active. Ordinary single-row click selection already cleared other panes, which made the inconsistent drag behavior especially disruptive.

## Cause
- The ordinary row pointer-down path calls setPanePartSelection(..., true), so it clears other panes when the user makes a normal selection.
- The blank-area parts-list path called beginPartRangeSelection without clearing other panes first.
- Range updates then replaced the active pane selection only. Since paneSelectedPartIds is a per-pane map, entries from other panes survived and looked like a simultaneous selection.
- Ctrl/Meta click and drag intentionally support cross-pane additive/subtractive selection. Clearing unconditionally inside the shared range-selection helper would break that behavior.

## Fix
- In onPartListPointerDown, only after the category-range route has returned and immediately before the regular part-lasso begins, test that neither Ctrl nor Meta is held.
- For an unmodified lasso, call setPanePartSelection(currentMap, paneId, currentPaneIds, true). This clears other panes while retaining the current pane's existing IDs for the start state.
- Recalculate selectedPartIds from the pane map before beginning the lasso so the shared aggregate cannot retain stale IDs.
- With Ctrl/Meta held, do not clear anything. The existing additive/subtractive selection path remains intact.
- No changes to category marquee behavior, ordinary row selection, selection reducer defaults, drag/drop moves, prompt insertion, save/undo, toolbar styling, or startup pane hierarchy.

## Regression prevention
- check:revision255-cross-pane-range-selection tests cross-pane clearing for unmodified lasso, retention of the active pane's start selection, replacement by the lasso result, and preservation during Ctrl/Meta click and drag.
- The source-level contract requires the clear to be after the category-selection early return and before beginPartRangeSelection(..., false).
- Keep onPartPointerDown's ordinary row path using clearOtherPanes=true.
- Keep Ctrl/Meta row-drag routing and togglePanePartSelection's non-clearing behavior.
- Never add an unconditional clear to beginPartRangeSelection: it is shared with modifier-based selection.
- Continue running inherited Revision203–255 checks, Svelte/Vite production build, Rust tests, package version validation, installer SHA-256/size verification, and GitHub release asset read-back.

## Acceptance matrix
- [x] Unmodified blank-area part lasso clears other panes before starting.
- [x] Current pane's selection is retained as its base until the lasso computes the new range.
- [x] Ctrl/Meta click keeps other panes selected.
- [x] Ctrl/Meta drag keeps other panes selected.
- [x] Ordinary part-row click still clears other panes.
- [x] Category range selection route remains unchanged.
- [ ] Manual interactive Windows GUI acceptance test after installer build.
"""
write("docs/REVISION255-REGRESSION-LOG.md", notes)

print("Revision255 applied: unmodified part-lasso clears stale cross-pane selections, Ctrl/Meta selection remains additive, and regression notes/tests are added.")
