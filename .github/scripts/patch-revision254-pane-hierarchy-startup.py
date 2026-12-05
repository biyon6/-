from pathlib import Path
import json
import re
import sys
import tomllib

root = Path(sys.argv[1])
OLD = "0.3.220"
NEW = "0.3.221"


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


# The pane-mode restoration routine chooses the active mode's layout key first. The
# generic paneLayoutStorageKey is synchronized to that key immediately before restore.
helper = """/**
 * Select the layout snapshot intended for the current display mode.
 *
 * The active pane-layout key is authoritative: restorePaneCountModeSelection() copies
 * the selected fixed/free mode snapshot into it before startup restoration. The default
 * backup is only a recovery fallback, because it can be an older snapshot.
 */
export function resolvePaneLayoutRestoreSource(
  compactMode: boolean,
  paneLayoutRaw: string | null,
  defaultBackupRaw: string | null,
  compactLayoutRaw: string | null,
): string | null {
  return compactMode ? compactLayoutRaw : (paneLayoutRaw ?? defaultBackupRaw);
}
"""
write("src/lib/libraryPaneLayoutRestoreSource.ts", helper)

path = "src/lib/Library.svelte"
src = read(path)
src = once(src,
    "  import { categoryPathFor } from './categoryPath';",
    "  import { categoryPathFor } from './categoryPath';\n  import { resolvePaneLayoutRestoreSource } from './libraryPaneLayoutRestoreSource';",
    "import pane layout restore source selector")
src = once(src,
    "const raw=rawOverride??(compactMode?window.localStorage.getItem(compactPaneLayoutStorageKey):(window.localStorage.getItem(defaultPaneLayoutBackupStorageKey)??window.localStorage.getItem(paneLayoutStorageKey)));if(!raw)return;",
    "const raw=rawOverride??resolvePaneLayoutRestoreSource(compactMode,window.localStorage.getItem(paneLayoutStorageKey),window.localStorage.getItem(defaultPaneLayoutBackupStorageKey),window.localStorage.getItem(compactPaneLayoutStorageKey));if(!raw)return;",
    "make the selected mode-specific pane layout authoritative at startup")
write(path, src)

test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolvePaneLayoutRestoreSource } from '../src/lib/libraryPaneLayoutRestoreSource.ts';

const read = (path) => readFileSync(path, 'utf8');
const pkg = JSON.parse(read('package.json'));
const library = read('src/lib/Library.svelte');
assert.equal(pkg.version, '0.3.220');

const currentModeLayout = JSON.stringify({ categoryIds: { 1: 'restored-parent', 2: 'restored-child', 3: null } });
const staleBackupLayout = JSON.stringify({ categoryIds: { 1: null, 2: null, 3: null } });
const compactLayout = JSON.stringify({ categoryIds: { 1: 'compact-category' } });

// Regression: active fixed/free layout wins over an old generic backup snapshot.
assert.equal(resolvePaneLayoutRestoreSource(false, currentModeLayout, staleBackupLayout, compactLayout), currentModeLayout);
assert.deepEqual(JSON.parse(resolvePaneLayoutRestoreSource(false, currentModeLayout, staleBackupLayout, compactLayout)).categoryIds, {
  1: 'restored-parent', 2: 'restored-child', 3: null,
});

// The backup is only a fallback if the active-mode key is missing.
assert.equal(resolvePaneLayoutRestoreSource(false, null, staleBackupLayout, compactLayout), staleBackupLayout);
assert.equal(resolvePaneLayoutRestoreSource(false, currentModeLayout, null, compactLayout), currentModeLayout);

// Compact mode is independent and must not import normal-mode category hierarchy.
assert.equal(resolvePaneLayoutRestoreSource(true, currentModeLayout, staleBackupLayout, compactLayout), compactLayout);
assert.equal(resolvePaneLayoutRestoreSource(true, currentModeLayout, staleBackupLayout, null), null);

// Startup first synchronizes the mode-specific key, then resolves the breadcrumb selection
// from that active key. This prevents the displayed path falling back to "all parts" until
// the first manual category navigation.
assert.ok(library.includes('restorePaneCountModeSelection();\n      restoreLibraryPaneLayout();'));
assert.ok(library.includes('resolvePaneLayoutRestoreSource(compactMode,window.localStorage.getItem(paneLayoutStorageKey),window.localStorage.getItem(defaultPaneLayoutBackupStorageKey),window.localStorage.getItem(compactPaneLayoutStorageKey))'));
assert.ok(library.includes('pane.id, categoryPathFor(paneCategoryIds[pane.id] ?? null, categories)'));
assert.ok(library.includes('paneCategoryIds=repaired;'));

console.log('Revision254 PASS: restored pane hierarchy comes from the active fixed/free layout at startup; stale generic backup is fallback only; compact layout remains isolated.');
'''
write("scripts/check-revision254-pane-hierarchy-startup.mjs", test)

pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != OLD:
    raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"] = NEW
pkg.setdefault("scripts", {})["check:revision254-pane-hierarchy-startup"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision254-pane-hierarchy-startup.mjs"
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

# Keep the window title and historical version assertions in sync with the packaged version.
for path in (root / "src").rglob("*.svelte"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    if after != before:
        write(path.relative_to(root).as_posix(), after)
for path in (root / "scripts").glob("*.mjs"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    after = re.sub(
        r'0(\\*)\.3(\\*)\.220',
        lambda match: "0" + match.group(1) + ".3" + match.group(2) + ".221",
        after,
    )
    if after != before:
        write(path.relative_to(root).as_posix(), after)

changelog_path = "CHANGELOG.md"
changelog = read(changelog_path)
entry = """## v0.3.221 — Revision254: restore the correct pane hierarchy on startup
- Make the currently selected fixed/free pane-layout snapshot authoritative when restoring pane category IDs. The generic default-layout backup is now a fallback only, preventing stale category IDs from resetting the breadcrumb to the root until the first manual navigation.
- Keep compact-mode layout selection independent from normal-mode category hierarchy.
- Add a pure restore-source selector and executable regression tests for current-layout precedence, backup fallback and compact-mode isolation.
- Keep the Revision253 Negative-based auxiliary palette and separate Library toolbar button baselines in the same release.

### Revision254 cause and prevention
- Cause: startup calls restorePaneCountModeSelection(), which copies the selected fixed/free layout into paneLayoutStorageKey. restoreLibraryPaneLayout() then preferred defaultPaneLayoutBackupStorageKey instead, so an older generic snapshot could override current pane category IDs; the breadcrumb only corrected itself after manual navigation.
- Fix: select paneLayoutStorageKey first, then fall back to defaultPaneLayoutBackupStorageKey. Compact mode continues to use its own snapshot; explicit raw overrides remain higher priority.
- Prevention: check:revision254-pane-hierarchy-startup tests stale-backup vs current-layout conflicts and compact-mode isolation. Do not change startup restore order or source precedence without running this test alongside the inherited Revision203–254 checks.

"""
if "Revision254: restore the correct pane hierarchy on startup" in changelog:
    raise RuntimeError("Revision254 CHANGELOG entry already exists")
write(changelog_path, entry + "\n" + changelog)

handoff_path = "docs/REVISION252-REGRESSION-LOG.md"
handoff = read(handoff_path)
if "Revision254 follow-up: startup pane hierarchy" in handoff:
    raise RuntimeError("Revision254 follow-up already exists")
addendum = """


## Revision254 follow-up: startup pane hierarchy

- Cause: startup first runs restorePaneCountModeSelection(), which copies the active fixed/free mode's snapshot into paneLayoutStorageKey. restoreLibraryPaneLayout() then incorrectly preferred defaultPaneLayoutBackupStorageKey over this active key. A stale backup could therefore restore null category IDs and show the root/all-parts breadcrumb until the user manually navigated.
- Fix: use the active paneLayoutStorageKey first, the default-layout backup only when the active key is missing, and the compact-specific snapshot when compact mode is active. An explicitly supplied raw override retains the previous highest priority.
- Regression prevention: check:revision254-pane-hierarchy-startup covers current mode snapshot precedence, stale backup fallback, compact-mode isolation and the startup restoration sequence. Preserve the separate compact snapshot and run the test whenever pane layout restore order changes.
"""
write(handoff_path, handoff.rstrip() + addendum + "\n")

notes = """# LotPrompt Revision254 startup pane hierarchy regression record

## Problem
At application launch, the pane breadcrumb could show the root/all-parts state even though the last selected category should have been restored. Navigating into a category once corrected the breadcrumb. The persisted pane view and the generic fallback snapshot could disagree.

## Cause
Startup calls restorePaneCountModeSelection() first. That function copies the active fixed/free mode-specific layout snapshot into paneLayoutStorageKey. However, restoreLibraryPaneLayout() preferred defaultPaneLayoutBackupStorageKey over paneLayoutStorageKey. If the backup contained older categoryIds, it overrode the active view's selected categories and made breadcrumbs resolve as root until another navigation action.

## Fix
- Normal mode: restore paneLayoutStorageKey first, and use defaultPaneLayoutBackupStorageKey only when the active key is missing.
- Compact mode: continue to restore compactPaneLayoutStorageKey exclusively.
- Explicit rawOverride: keep as highest priority for callers restoring a known snapshot.
- The breadcrumb's reactive categoryPathFor logic remains unchanged. No category IDs, prompt content, sort settings or other panes are overwritten by the fix.

## Regression prevention
- check:revision254-pane-hierarchy-startup proves the active layout wins against a stale backup, the backup works as fallback, and compact mode remains independent.
- Do not reverse source precedence without updating the test and confirming restorePaneCountModeSelection() semantics.
- Run inherited Revision203-254 regressions, Svelte production build, Rust tests, installer size/hash verification and public-release readback before distributing the EXE.
- This is a static/pure-function startup contract. A manual cold-start smoke test in Windows remains useful to verify the actual UI breadcrumb after a full app exit/relaunch.

"""
write("docs/REVISION254-REGRESSION-LOG.md", notes)

print("Revision254 applied: active pane hierarchy is restored at startup, with stale default backup only as fallback; compact-mode isolation and regression record added.")
