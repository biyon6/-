#!/usr/bin/env python3
from __future__ import annotations
import json, sys
from pathlib import Path

OLD, NEW = "0.3.264", "0.3.265"
root = Path(sys.argv[1]).resolve()

def read(rel):
    path = root / rel
    if not path.is_file():
        raise SystemExit(f"Revision303 required file missing: {rel}")
    return path.read_text(encoding="utf-8")

def write(rel, content):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")

def once(value, old, new, label):
    count = value.count(old)
    if count != 1:
        raise SystemExit(f"Revision303 {label}: expected one anchor, found {count}")
    return value.replace(old, new, 1)

marker = "/* Revision303: align Library neutral surfaces to the input-window palette only. */"
css = read("src/app.css")
if marker in css:
    raise SystemExit("Revision303 is already applied")
css += r"""

/* Revision303: align Library neutral surfaces to the input-window palette only. */
.app-shell.library-shell {
  --library-frame: #212121;
  --library-content: #1f1f1f;
  --library-control: #272727;
  --library-divider: #303030;
  --library-border: #3a3a3a;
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
.app-shell.library-shell .pane-count-toggle {
  background-color: var(--library-frame);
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
  background-color: var(--library-frame);
  border-color: var(--library-border);
}
.app-shell.library-shell .library-controls .mode-switch {
  background-color: var(--library-frame) !important;
  border-color: var(--library-divider);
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
    raise SystemExit(f"Revision303 package version must be {OLD}")
pkg["version"] = NEW
scripts = pkg.get("scripts", {})
name = "check:revision303-library-palette"
if name in scripts:
    raise SystemExit("Revision303 test command already exists")
scripts[name] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision303-library-palette.mjs"
pkg["scripts"] = dict(sorted(scripts.items()))
write("package.json", json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD or lock.get("packages", {}).get("", {}).get("version") != OLD:
    raise SystemExit("Revision303 package-lock version mismatch")
lock["version"] = NEW
lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri = json.loads(read("src-tauri/tauri.conf.json"))
if tauri.get("version") != OLD:
    raise SystemExit("Revision303 Tauri version mismatch")
tauri["version"] = NEW
write("src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo = once(read("src-tauri/Cargo.toml"), f'version = "{OLD}"', f'version = "{NEW}"', "Cargo.toml version")
write("src-tauri/Cargo.toml", cargo)
cargo_lock = once(read("src-tauri/Cargo.lock"), f'name = "prompt-studio"\nversion = "{OLD}"',
                  f'name = "prompt-studio"\nversion = "{NEW}"', "Cargo.lock version")
write("src-tauri/Cargo.lock", cargo_lock)

for rel in ("src/lib/Library.svelte", "src/lib/Editor.svelte"):
    write(rel, once(read(rel), f'>{OLD}</span>', f'>{NEW}</span>', rel + " version badge"))

# Bound earlier palette checks to their own revision, so this extension does not break them.
for rel in ("scripts/check-revision300-library-frame-palette.mjs",
            "scripts/check-revision301-library-window-chrome.mjs",
            "scripts/check-revision302-mode-switch-backing.mjs"):
    test = read(rel)
    anchor = "const patch = css.slice(start);"
    if anchor in test:
        test = once(test, anchor,
          "const nextPalette = css.indexOf('" + marker + "', start);\nconst patch = css.slice(start, nextPalette === -1 ? undefined : nextPalette);",
          rel + " revision boundary")
    if rel.endswith(("revision301-library-window-chrome.mjs", "revision302-mode-switch-backing.mjs")):
        if OLD not in test:
            raise SystemExit(f"Revision303 old version literal missing in {rel}")
        test = test.replace(OLD, NEW)
    write(rel, test)

# Update inherited version assertions without dropping or skipping regression checks.
script_dir = root / "scripts"
updated_tests = []
for path in sorted(script_dir.glob("check-revision*.mjs")):
    content = path.read_text(encoding="utf-8")
    migrated = (content.replace(OLD, NEW)
                .replace(OLD.replace(".", r"\."), NEW.replace(".", r"\."))
                .replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\.")))
    if migrated != content:
        path.write_text(migrated, encoding="utf-8", newline="\n")
        updated_tests.append(path.name)
if not updated_tests:
    raise SystemExit("Revision303 did not find any inherited stale version assertions")

check = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(p, 'utf8').replace(/\r\n?/g, '\n');
const css = read('src/app.css');
const pkg = JSON.parse(read('package.json'));
const lock = JSON.parse(read('package-lock.json'));
const tauri = JSON.parse(read('src-tauri/tauri.conf.json'));
const cargo = read('src-tauri/Cargo.toml');
const cargoLock = read('src-tauri/Cargo.lock');
const editor = read('src/lib/Editor.svelte');
const library = read('src/lib/Library.svelte');
const marker = '/* Revision303: align Library neutral surfaces to the input-window palette only. */';
const start = css.lastIndexOf(marker);
assert.notEqual(start, -1, 'Revision303 palette exists');
const patch = css.slice(start);
for (const token of [
  '--library-frame: #212121;', '--library-content: #1f1f1f;',
  '--library-control: #272727;', '--library-divider: #303030;',
  '--library-border: #3a3a3a;', 'background-color: #333333;',
  'background-color: var(--library-content);', 'border-color: #485523;',
]) assert.ok(patch.includes(token), 'palette token: ' + token);
for (const selector of patch.split('\n').filter(line => line.trim().startsWith('.'))) {
  assert.ok(selector.startsWith('.app-shell.library-shell'), 'unscoped selector: ' + selector);
}
for (const selector of [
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
assert.doesNotMatch(patch, /(?:^|[;{\n])\s*(?:display|position|width|height|min-width|max-width|min-height|max-height|flex|grid-template-columns|grid-auto-rows|gap|padding|margin|overflow|z-index|cursor|pointer-events|transition|transform|animation)\s*:/i,
  'palette patch must not alter geometry or behavior');
assert.doesNotMatch(patch, /\.editor-shell|\.field-body|\.field-heading|\.prompt-tab|\.positive|\.negative/,
  'input-window UI must not be targeted');
assert.doesNotMatch(patch, /\.category-tile-wrap\.selected|\.part-row\.selected|\.part-row\.favorite-part|\.mode-switch button\.(?:active|selected)|\.mode-switch button:hover|\.toolbar-icon-action:hover/,
  'selected states, favorites and existing mode tab states must remain untouched');
assert.match(css, /\.editor-shell\s*\{[^}]*background:\s*#151515;/s);
assert.match(css, /\.field-body\s*\{[^}]*background:\s*#1f1f1f;/s);
assert.match(css, /\.library-controls \.toolbar-icon-action:hover\s*\{[^}]*background:\s*#2B321B;/s, 'existing lime toolbar hover remains unchanged');
for (const accent of ['#D7F83A', '#E3FF59', '#293018', '#F0128B', '#FF3C9D', '#351527', '#FF83BF'])
  assert.ok(css.includes(accent), 'accent preserved: ' + accent);
for (const file of [pkg, lock, tauri]) assert.equal(file.version, '0.3.265');
assert.equal(lock.packages[''].version, pkg.version);
assert.ok(cargo.includes('version = "' + pkg.version + '"'));
assert.ok(cargoLock.includes('name = "prompt-studio"\nversion = "' + pkg.version + '"'));
assert.ok(editor.includes('<span class="version-tag" data-tauri-drag-region>' + pkg.version + '</span>'));
assert.ok(library.includes('<span class="version-tag" data-tauri-drag-region>' + pkg.version + '</span>'));
assert.equal(pkg.scripts['check:revision303-library-palette'],
 'node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision303-library-palette.mjs');
console.log('Revision303 PASS: Library palette aligned; layout, accents, selection and input-window UI unchanged.');
'''
write("scripts/check-revision303-library-palette.mjs", check)

doc = """# Revision303 — Library palette aligned with the input window

Updated: 2026-12-30 JST

The user's request is to borrow the input-window's neutral color language for the Library window, while retaining the Library's own layout and controls. This revision changes colors only; it does not copy the Positive/Negative/Trigger/LoRA layout.

## Palette mapping
- Library frame, category-panel base, toolbar row and pane headers: #212121.
- Pane results and part-list canvas: #1f1f1f.
- Toolbar/search-sort controls and ordinary category tiles: #272727.
- Section separators: #303030.
- Pane/control outlines: #3a3a3a.
- Ordinary category-tile hover: #333333 with its existing muted lime border. Toolbar-icon hover preserves the existing lime-tinted treatment.

## Preserved
- Library layout, pane dimensions, position, scrolling, stacking, resizing and interactions.
- Lime and pink accents, selected-category fills, selected part rows, favorite outlines and tab states. Selected-part hover and group-selected pane headers retain their state colors.
- Input-window CSS and layout.

Revision301/302 only affected the titlebar and mode-switch backing, not the content surfaces shown in the screenshot. Revision303 corrects the actual Library frame, category, result, search and toolbar surfaces.

check:revision303-library-palette verifies palette values, Library-only selectors, no geometry/behavior declarations, input-window isolation, and accent/state preservation. CI runs the inherited regression checks and builds the Windows installer. Manual visual acceptance on the user's desktop is not claimed.
"""
write("docs/REVISION303_LIBRARY_PALETTE_ALIGNMENT.md", doc)
print("Revision303 patch applied.")
