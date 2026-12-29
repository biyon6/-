#!/usr/bin/env python3
from __future__ import annotations
import json, sys
from pathlib import Path

OLD, NEW = "0.3.266", "0.3.267"
root = Path(sys.argv[1]).resolve()

def read(rel):
    p = root / rel
    if not p.is_file():
        raise SystemExit(f"Revision305 required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8", newline="\n")

def once(value, before, after, label):
    count = value.count(before)
    if count != 1:
        raise SystemExit(f"Revision305 {label}: expected exactly one anchor, found {count}")
    return value.replace(before, after, 1)

# Use the actual source colors from the input window, not a visual approximation.
marker = "/* Revision305: match Library surfaces to the actual input-window palette. */"
css = read("src/app.css")
if marker in css:
    raise SystemExit("Revision305 palette correction is already applied")
css += r"""

/* Revision305: match Library surfaces to the actual input-window palette. */
.app-shell.library-shell {
  --library-frame: #151515;
  --library-content: #1f1f1f;
  --library-control: #272727;
  --library-divider: #303030;
  --library-border: #3a3a3a;
  background-color: #151515;
}
.app-shell.library-shell > .topbar,
.app-shell.library-shell > .library-controls {
  background-color: var(--library-frame);
  border-color: var(--library-divider);
}
.app-shell.library-shell .library-target-pane {
  background-color: var(--library-frame);
  border-color: var(--library-border);
}
.app-shell.library-shell .pane-browser,
.app-shell.library-shell .pane-category-panel {
  background-color: var(--library-frame);
}
.app-shell.library-shell .pane-category-panel {
  border-right-color: var(--library-divider);
}
.app-shell.library-shell .pane-category-panel .panel-head.category-head,
.app-shell.library-shell .pane-category-panel .breadcrumbs,
.app-shell.library-shell .target-pane-head,
.app-shell.library-shell .pane-results-head:not(.multi-selected),
.app-shell.library-shell .pane-search-sort-toolbar,
.app-shell.library-shell .pane-list-footer {
  background-color: var(--library-frame);
  border-color: var(--library-divider);
}
.app-shell.library-shell .pane-results,
.app-shell.library-shell .pane-part-list {
  background-color: var(--library-content);
}
.app-shell.library-shell .pane-count-toggle,
.app-shell.library-shell .library-controls .mode-switch {
  background-color: var(--library-frame) !important;
  border-color: var(--library-divider);
}
.app-shell.library-shell .pane-search-sort-select,
.app-shell.library-shell .pane-search-sort-direction {
  background-color: var(--library-control);
  border-color: var(--library-border);
}
.app-shell.library-shell .pane-part-list .part-row {
  border-bottom-color: var(--library-divider);
}
.app-shell.library-shell .pane-part-list .part-row:not(.selected):hover {
  background-color: var(--library-control);
  border-color: var(--library-border);
}
.app-shell.library-shell .pane-part-list .pane-search-category-section {
  background-color: var(--library-control);
  border-color: var(--library-border);
}
.app-shell.library-shell .library-controls .search-box {
  background-color: var(--library-content);
  border-color: var(--library-border);
}
.app-shell.library-shell .category-tile-wrap:not(.selected) .category-tile {
  background-color: var(--library-control);
  border-color: var(--library-border);
}
.app-shell.library-shell .category-tile-wrap:not(.selected) .category-tile:hover {
  background-color: #333333;
  border-color: #485523;
}
.app-shell.library-shell .library-controls .toolbar-icon-action {
  background-color: var(--library-control);
  border-color: var(--library-border);
}
"""
write("src/app.css", css)

pkg = json.loads(read("package.json"))
if pkg.get("version") != OLD:
    raise SystemExit(f"Revision305 package version must be {OLD}")
pkg["version"] = NEW
scripts = pkg.get("scripts", {})
name = "check:revision305-library-palette-correction"
if name in scripts:
    raise SystemExit("Revision305 test command already exists")
scripts[name] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision305-library-palette-correction.mjs"
pkg["scripts"] = dict(sorted(scripts.items()))
write("package.json", json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD or lock.get("packages", {}).get("", {}).get("version") != OLD:
    raise SystemExit("Revision305 package-lock version mismatch")
lock["version"] = NEW
lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri = json.loads(read("src-tauri/tauri.conf.json"))
if tauri.get("version") != OLD:
    raise SystemExit("Revision305 Tauri version mismatch")
tauri["version"] = NEW
write("src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo = once(read("src-tauri/Cargo.toml"), f'version = "{OLD}"', f'version = "{NEW}"', "Cargo.toml version")
write("src-tauri/Cargo.toml", cargo)
cargo_lock = once(read("src-tauri/Cargo.lock"), f'name = "prompt-studio"\nversion = "{OLD}"',
                  f'name = "prompt-studio"\nversion = "{NEW}"', "Cargo.lock version")
write("src-tauri/Cargo.lock", cargo_lock)

for rel in ("src/lib/Library.svelte", "src/lib/Editor.svelte"):
    write(rel, once(read(rel), f'>{OLD}</span>', f'>{NEW}</span>', rel + " version badge"))

# Keep every inherited revision contract aligned; never delete or skip checks.
for path in sorted((root / "scripts").glob("check-revision*.mjs")):
    content = path.read_text(encoding="utf-8")
    # Rewrite bare versions plus both one- and two-backslash JavaScript regex spellings.
    migrated = (content.replace(OLD, NEW)
                .replace(OLD.replace(".", r"\."), NEW.replace(".", r"\."))
                .replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\.")))
    if migrated != content:
        path.write_text(migrated, encoding="utf-8", newline="\n")

check = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(p, 'utf8').replace(/\r\n?/g, '\n');
const css = read('src/app.css');
const library = read('src/lib/Library.svelte');
const editor = read('src/lib/Editor.svelte');
const pkg = JSON.parse(read('package.json'));
const lock = JSON.parse(read('package-lock.json'));
const tauri = JSON.parse(read('src-tauri/tauri.conf.json'));
const cargo = read('src-tauri/Cargo.toml');
const cargoLock = read('src-tauri/Cargo.lock');
const marker = '/* Revision305: match Library surfaces to the actual input-window palette. */';
const start = css.lastIndexOf(marker);
assert.notEqual(start, -1, 'Revision305 palette correction exists');
const patch = css.slice(start);
for (const token of [
  '--library-frame: #151515;', '--library-content: #1f1f1f;',
  '--library-control: #272727;', '--library-divider: #303030;',
  '--library-border: #3a3a3a;', 'background-color: #151515;',
  'background-color: var(--library-content);', 'background-color: #333333;',
  'border-color: #485523;',
]) assert.ok(patch.includes(token), 'palette token: ' + token);
for (const selector of patch.split('\n').filter(line => line.trim().startsWith('.'))) {
  assert.ok(selector.startsWith('.app-shell.library-shell'), 'unscoped selector: ' + selector);
}
for (const selector of [
  '.app-shell.library-shell > .topbar',
  '.app-shell.library-shell > .library-controls',
  '.app-shell.library-shell .library-target-pane',
  '.app-shell.library-shell .pane-category-panel',
  '.app-shell.library-shell .pane-results',
  '.app-shell.library-shell .pane-part-list',
  '.app-shell.library-shell .pane-results-head:not(.multi-selected)',
  '.app-shell.library-shell .pane-part-list .part-row:not(.selected):hover',
  '.app-shell.library-shell .pane-search-sort-toolbar',
  '.app-shell.library-shell .category-tile-wrap:not(.selected) .category-tile',
  '.app-shell.library-shell .library-controls .search-box',
  '.app-shell.library-shell .library-controls .toolbar-icon-action',
]) assert.ok(patch.includes(selector), 'missing Library surface: ' + selector);
assert.match(library, /class="app-shell library-shell"/, 'scope must match the actual Library root element');
assert.match(css, /\.editor-shell\s*\{[^}]*background:\s*#151515;/s, 'source input window frame color remains the reference');
assert.match(css, /\.field-body\s*\{[^}]*background:\s*#1f1f1f;/s, 'source input surface color remains the reference');
assert.match(css, /\.field-actions button\s*\{[^}]*background:\s*#272727;/s, 'source input button color remains the reference');
assert.doesNotMatch(patch, /(?:^|[;{\n])\s*(?:display|position|width|height|min-width|max-width|min-height|max-height|flex|grid-template-columns|grid-auto-rows|gap|padding|margin|overflow|z-index|cursor|pointer-events|transition|transform|animation)\s*:/i,
  'palette correction must not alter geometry or behavior');
assert.doesNotMatch(patch, /\.editor-shell|\.field-body|\.field-heading|\.prompt-tab|\.positive|\.negative/,
  'input-window UI must not be targeted');
assert.doesNotMatch(patch, /\.category-tile-wrap\.selected|\.part-row\.selected|\.part-row\.favorite-part|\.pane-results-head\.multi-selected|\.mode-switch button\.(?:active|selected)|\.toolbar-icon-action:hover/,
  'selected category/parts, favorites, multi-selected pane headers and interaction hover states must remain untouched');
for (const accent of ['#D7F83A', '#E3FF59', '#293018', '#F0128B', '#FF3C9D', '#351527', '#FF83BF'])
  assert.ok(css.includes(accent), 'accent preserved: ' + accent);
assert.equal(pkg.version, '0.3.267');
assert.equal(lock.version, pkg.version);
assert.equal(lock.packages[''].version, pkg.version);
assert.equal(tauri.version, pkg.version);
assert.ok(cargo.includes('version = "' + pkg.version + '"'));
assert.ok(cargoLock.includes('name = "prompt-studio"\nversion = "' + pkg.version + '"'));
assert.ok(editor.includes('<span class="version-tag" data-tauri-drag-region>' + pkg.version + '</span>'));
assert.ok(library.includes('<span class="version-tag" data-tauri-drag-region>' + pkg.version + '</span>'));
assert.equal(pkg.scripts['check:revision305-library-palette-correction'],
 'node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision305-library-palette-correction.mjs');
console.log('Revision305 PASS: Library frame/content/control colors now match input-window palette; layout, behavior, selected states and accents are isolated.');
'''
write("scripts/check-revision305-library-palette-correction.mjs", check)

doc = """# Revision305 — Correct Library palette against the real input-window surfaces

Updated: 2026-12-30 JST

## Cause
Revision303 used #212121 for Library frame/header surfaces, #1f1f1f for results, and #272727 for controls. The actual input-window references are .editor-shell #151515, .field-body #1f1f1f, and .field-actions button #272727. The earlier #212121 frame was the wrong direction for the title row and still left the visible frame surfaces almost indistinguishable from their original #1b1b1b/#1c1c1c values.

## Correction
- Library window background, title row, toolbar row, category pane and pane headers: #151515.
- Results/list canvas and search field: #1f1f1f.
- Ordinary controls and non-selected category cards: #272727.
- Hover surfaces: #333333; dividers #303030; borders #3a3a3a.
- Override the previous Revision301/302 title and mode-row colors so these visible surfaces use the input-window frame color.

## Scope and preservation
Only color/background/border declarations are changed, scoped below .app-shell.library-shell. No layout, sizing, spacing, overflow, pointer behavior, state logic, persistence, IPC or input-window CSS is changed. Selected categories/parts, multi-selected pane headers, favorites, lime/pink accents and existing hover-state rules are excluded from the new selectors.

## Verification
- Dedicated Revision305 regression checks compare the new values against the actual input-window selectors and confirm the Library root selector exists.
- Full inherited regression suite, frontend build, Rust tests, migration smoke tests, Windows GUI startup, installer packaging and release-asset readback are required in CI. Automated source tests do not replace final on-desktop visual acceptance.
"""
write("docs/REVISION305_LIBRARY_PALETTE_CORRECTION.md", doc)
print("Revision305 patch applied.")
