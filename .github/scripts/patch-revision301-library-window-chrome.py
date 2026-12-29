#!/usr/bin/env python3
from __future__ import annotations
import json
import sys
from pathlib import Path

OLD = "0.3.262"
NEW = "0.3.263"
root = Path(sys.argv[1]).resolve()

def read(rel: str) -> str:
    path = root / rel
    if not path.is_file():
        raise SystemExit(f"Revision301 required file missing: {rel}")
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")

def replace_once(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count != 1:
        raise SystemExit(f"Revision301 {label}: expected exactly one anchor, found {count}")
    return content.replace(old, new, 1)

# Remove Revision300's overbroad palette and apply #212121 only to the two requested
# top-level surfaces: the Library titlebar and the row behind Default/Compact controls.
css = read("src/app.css")
marker = "/* Revision300: Library frame palette."
if css.count(marker) != 1:
    raise SystemExit("Revision301 expected one Revision300 palette block")
start = css.index(marker)
if not css[start:].strip().endswith("}"):
    raise SystemExit("Revision301 expected the Revision300 override at the end of app.css")
css = css[:start].rstrip()
if "/* Revision301: set only the Library window titlebar and mode-tab row backdrop to #212121." in css:
    raise SystemExit("Revision301 CSS already exists")
css += r'''

/* Revision301: set only the Library window titlebar and mode-tab row backdrop to #212121.
   Keep pane/card surfaces and the Default/Compact tab surface colors unchanged. */
.app-shell.library-shell > .topbar {
  background-color: #212121;
}
.app-shell.library-shell > .library-controls {
  background-color: #212121;
}
'''
write("src/app.css", css)

# Synchronize the product version across frontend and native package metadata.
pkg = json.loads(read("package.json"))
if pkg.get("version") != OLD:
    raise SystemExit(f"Revision301 package.json version mismatch: {pkg.get('version')}")
pkg["version"] = NEW
check_name = "check:revision301-library-window-chrome"
if check_name in pkg.get("scripts", {}):
    raise SystemExit("Revision301 check already exists")
pkg["scripts"][check_name] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision301-library-window-chrome.mjs"
write("package.json", json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD or lock.get("packages", {}).get("", {}).get("version") != OLD:
    raise SystemExit("Revision301 package-lock.json version mismatch")
lock["version"] = NEW
lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri = json.loads(read("src-tauri/tauri.conf.json"))
if tauri.get("version") != OLD:
    raise SystemExit(f"Revision301 Tauri version mismatch: {tauri.get('version')}")
tauri["version"] = NEW
write("src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

for rel in ("src-tauri/Cargo.toml", "src-tauri/Cargo.lock"):
    content = read(rel)
    content = replace_once(content, f'version = "{OLD}"', f'version = "{NEW}"', f"{rel} version")
    write(rel, content)

for rel in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    content = read(rel)
    content = replace_once(content, f'<span class="version-tag" data-tauri-drag-region>{OLD}</span>', f'<span class="version-tag" data-tauri-drag-region>{NEW}</span>', f"{rel} visible version")
    write(rel, content)

# Current regression scripts must validate the active release, not stale version literals.
for path in (root / "scripts").glob("*.mjs"):
    content = path.read_text(encoding="utf-8")
    if OLD in content:
        content = (content.replace(OLD, NEW)
                   .replace(r"0\.3\.262", r"0\.3\.263")
                   .replace(r"0\\.3\\.262", r"0\\.3\\.263"))
        path.write_text(content, encoding="utf-8", newline="\n")

# Update the Revision300 compatibility check to assert the corrected final CSS state.
compatibility_check = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const css = readFileSync('src/app.css', 'utf8').replace(/\r\n?/g, '\n');
assert.ok(!css.includes('/* Revision300: Library frame palette.'), 'overbroad Revision300 palette is removed');
const start = css.lastIndexOf('/* Revision301: set only the Library window titlebar and mode-tab row backdrop to #212121.');
assert.notEqual(start, -1, 'Revision301 scoped palette exists');
const patch = css.slice(start);
assert.equal((patch.match(/background-color:\s*#212121;/g) ?? []).length, 2);
assert.match(patch, /\.app-shell\.library-shell > \.topbar\s*\{\s*background-color:\s*#212121;\s*\}/);
assert.match(patch, /\.app-shell\.library-shell > \.library-controls\s*\{\s*background-color:\s*#212121;\s*\}/);
assert.doesNotMatch(patch, /\.library-layout|\.library-target-pane|\.part-row|\.category-tile|\.mode-switch/);
console.log('Revision300 compatibility PASS: only the two requested Library chrome surfaces are overridden.');
'''
write("scripts/check-revision300-library-frame-palette.mjs", compatibility_check)

# Focused regression: the two named surfaces change; tab fills, panes and input styles do not.
focused_check = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = path => readFileSync(path, 'utf8').replace(/\r\n?/g, '\n');
const css = read('src/app.css');
const pkg = JSON.parse(read('package.json'));
const lock = JSON.parse(read('package-lock.json'));
const tauri = JSON.parse(read('src-tauri/tauri.conf.json'));
const cargo = read('src-tauri/Cargo.toml');
const cargoLock = read('src-tauri/Cargo.lock');
const library = read('src/lib/Library.svelte');
const editor = read('src/lib/Editor.svelte');
assert.ok(!css.includes('/* Revision300: Library frame palette.'), 'broad Revision300 override is removed');
const start = css.lastIndexOf('/* Revision301: set only the Library window titlebar and mode-tab row backdrop to #212121.');
assert.notEqual(start, -1);
const patch = css.slice(start);
assert.equal((patch.match(/background-color:\s*#212121;/g) ?? []).length, 2, 'exactly two target surfaces receive #212121');
assert.match(patch, /^\/\* Revision301:[\s\S]*?\.app-shell\.library-shell > \.topbar\s*\{\s*background-color:\s*#212121;\s*\}\s*\.app-shell\.library-shell > \.library-controls\s*\{\s*background-color:\s*#212121;\s*\}\s*$/);
assert.doesNotMatch(patch, /\.library-layout|\.library-target-pane|\.part-row|\.category-tile|\.mode-switch/);
assert.match(css, /\.mode-switch\s*\{[^}]*background:\s*#1c1c1c;/, 'Default/Compact tab container retains its prior fill');
assert.match(css, /\.mode-switch button:hover\s*\{[^}]*background:\s*#2c2c2c;/, 'tab hover fill is unchanged');
assert.match(css, /\.mode-switch button\.active\s*\{[^}]*background:\s*#383838;/, 'base active-tab fill remains in the original rules');
assert.match(library, /<header class="topbar">/);
assert.match(library, /<div class="library-controls" role="group" aria-label="保管庫表示切替"/);
assert.ok(library.includes('デフォルト') && library.includes('コンパクト'));
assert.match(css, /\.editor-shell\s*\{[^}]*background:\s*#151515;/s, 'input shell styling is unchanged');
assert.match(css, /\.field-body\s*\{[^}]*background:\s*#1f1f1f;/s, 'input field styling is unchanged');
for (const accent of ['#D7F83A', '#E3FF59', '#293018', '#F0128B', '#FF3C9D', '#351527', '#FF83BF']) assert.ok(css.includes(accent), 'accent preserved: ' + accent);
assert.equal(pkg.version, '0.3.263');
assert.equal(lock.version, pkg.version);
assert.equal(lock.packages[''].version, pkg.version);
assert.equal(tauri.version, pkg.version);
assert.ok(cargo.includes('version = "' + pkg.version + '"'));
assert.ok(cargoLock.includes('name = "prompt-studio"\nversion = "' + pkg.version + '"'));
assert.ok(editor.includes('<span class="version-tag" data-tauri-drag-region>' + pkg.version + '</span>'));
assert.ok(library.includes('<span class="version-tag" data-tauri-drag-region>' + pkg.version + '</span>'));
assert.equal(pkg.scripts['check:revision301-library-window-chrome'], 'node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision301-library-window-chrome.mjs');
console.log('Revision301 PASS: only Library titlebar and mode-row backdrop use #212121; panes, cards, tab fills and input styles remain unchanged.');
'''
write("scripts/check-revision301-library-window-chrome.mjs", focused_check)

# Record the cause, scope, prevention and verification obligations in the deliverables.
changelog = read("CHANGELOG.md")
heading = "## 0.3.263 — Library titlebar and mode-tab backdrop"
if heading not in changelog:
    changelog = heading + """

- Set only the Library window titlebar and the background row behind the Default/Compact controls to #212121.
- Remove Revision300's wider palette override so established pane, category, result and part-card backgrounds are restored to their previous rules.
- Keep the mode-switch container and active/hover tab colors unchanged. No input-window, search, selection, drag/drop, layout, persistence, IPC or memory behavior changes.
- Add a focused regression for the two exact selectors and for unchanged tab, pane, accent and input-window styles.

""" + changelog
    write("CHANGELOG.md", changelog)

history = read("docs/REVISION257-REGRESSION-LOG.md")
history_heading = "## Revision301 correction — Library titlebar and mode-tab backdrop"
if history_heading not in history:
    history += """

""" + history_heading + """

- Cause: Revision300 treated a request for the Library window frame as a request to recolor workspace and pane internals. This exceeded the requested scope.
- Fix: remove the complete appended Revision300 palette block and set #212121 only on the top-level Library titlebar and the row behind the Default/Compact controls.
- Explicitly unchanged: the mode-switch's own fill and active/hover colors; pane, category, result and part-card surfaces; input-window styling; search, selection, ordering, drag/drop, layout, persistence and IPC behavior.
- Regression prevention: Revision300 compatibility check now verifies the narrow final state; Revision301 check asserts exactly two #212121 overrides and rejects broad internal selectors.
- Verification: source CSS checks run in the workflow. Svelte/Vite, Rust, full inherited regression suite, Windows packaging, installation/migration smoke tests and published-asset hash verification must all pass before the release is accepted. Manual GUI verification is reported separately and is not inferred from CI.
"""
write("docs/REVISION257-REGRESSION-LOG.md", history)

handoff = read("DEVELOPMENT-HANDOFF-REVISION173.md")
handoff_heading = "## Current correction — Revision301 Library window chrome"
if handoff_heading not in handoff:
    handoff += """

---

""" + handoff_heading + """

- Current repository: https://github.com/biyon6/- (main). The prior release v0.3.262 / Revision300 applied a broader palette override than the requested target; do not treat that visual scope as accepted.
- Requested target: only the Library top titlebar and the background row behind the Default/Compact controls must use #212121.
- Implementation: the final CSS overrides only the top-level .topbar and .library-controls elements within .app-shell.library-shell. The Revision300 appended block is removed.
- Non-regression boundary: do not recolor the mode-switch component or its active/hover buttons, pane/category/result/card backgrounds, or any input-window surface. Search, selection, drag/drop, sorting, layout, persistence, IPC and memory behavior are not intentionally changed.
- Validation: scripts/check-revision301-library-window-chrome.mjs checks the two exact targets, absence of the broad override, preserved tab/pane/input styles, accents and synchronized version metadata. CI must still pass the inherited regression checks, source audit, production frontend build, Rust tests, Windows NSIS packaging, migration/restart smoke tests and published installer read-back. Manual Windows GUI acceptance remains a separate uncompleted check until performed.
"""
write("DEVELOPMENT-HANDOFF-REVISION173.md", handoff)

write("docs/REVISION301_LIBRARY_WINDOW_CHROME.md", """# Revision301 — Library titlebar and mode-tab backdrop

## Cause
Revision300 broadened a request about Library chrome into a palette override for inner workspaces and panes. It also changed internal surfaces that were not requested.

## Fix
Remove the appended Revision300 palette block. Apply #212121 only to the top-level Library titlebar and the background row holding the Default/Compact controls.

## Explicitly unchanged
The Default/Compact switch's own fill and hover/active fills, pane/category/results/card backgrounds and input-window styles retain their prior rules. Search, selection, drag/drop, sorting, geometry, persistence, IPC and cache lifecycle are not changed.

## Prevention and verification
Revision300 compatibility coverage now checks the corrected final state. Revision301 verifies exactly two targeted background overrides, preserved internal and input styles, accent colors and version metadata. Full CI/package/install checks and manual Windows GUI acceptance must be reported separately.
""")

print("Revision301 applied: only Library topbar and mode-controls row use #212121.")
