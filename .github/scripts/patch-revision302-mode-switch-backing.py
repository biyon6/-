#!/usr/bin/env python3
from __future__ import annotations
import json, sys
from pathlib import Path

OLD = "0.3.263"
NEW = "0.3.264"
root = Path(sys.argv[1]).resolve()

def read(rel):
    p = root / rel
    if not p.is_file():
        raise SystemExit(f"Revision302 required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")

def once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Revision302 {label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)

css_path = root / "src/app.css"
css = read("src/app.css")
marker = "/* Revision302: the visible background directly behind the Default/Compact tabs. */"
if marker in css:
    raise SystemExit("Revision302 CSS already exists")
# Revision301 targeted .library-controls, whose parent canvas was already #212121;
# that produced no visual change. The visible backing surface is .mode-switch itself.
css += r'''

/* Revision302: the visible background directly behind the Default/Compact tabs. */
.app-shell.library-shell .library-controls .mode-switch {
  background-color: #212121 !important;
}
'''
write("src/app.css", css)

p300 = read("scripts/check-revision300-library-frame-palette.mjs")
p300 = once(p300, "assert.equal((patch.match(/background-color:\\s*#212121;/g) ?? []).length, 2);",
            "assert.equal((patch.match(/background-color:\\s*#212121(?:\\s*!important)?;/g) ?? []).length, 3);",
            "Revision300 target count")
p300 = once(p300,
            "assert.match(patch, /\\.app-shell\\.library-shell > \\.library-controls\\s*\\{\\s*background-color:\\s*#212121;\\s*\\}/);",
            "assert.match(patch, /\\.app-shell\\.library-shell > \\.library-controls\\s*\\{\\s*background-color:\\s*#212121;\\s*\\}/);\nassert.match(css.slice(css.lastIndexOf('/* Revision302: the visible background directly behind the Default/Compact tabs. */')), /\\.app-shell\\.library-shell \\.library-controls \\.mode-switch\\s*\\{\\s*background-color:\\s*#212121 !important;\\s*\\}/);",
            "Revision300 mode switch target assertion")
p300 = once(p300, r"assert.doesNotMatch(patch, /\.library-layout|\.library-target-pane|\.part-row|\.category-tile|\.mode-switch/);",
            r"assert.doesNotMatch(patch, /\.library-layout|\.library-target-pane|\.part-row|\.category-tile/);",
            "Revision300 allowed mode-switch backing")
write("scripts/check-revision300-library-frame-palette.mjs", p300)

p301 = read("scripts/check-revision301-library-window-chrome.mjs")
p301 = once(p301, "assert.equal((patch.match(/background-color:\\s*#212121;/g) ?? []).length, 2, 'exactly two target surfaces receive #212121');",
            "assert.equal((patch.match(/background-color:\\s*#212121(?:\\s*!important)?;/g) ?? []).length, 3, 'exactly three target surfaces receive #212121');",
            "Revision301 target count")
p301 = once(p301,
            "assert.match(patch, /^\\/\\* Revision301:[\\s\\S]*?\\.app-shell\\.library-shell > \\.topbar\\s*\\{\\s*background-color:\\s*#212121;\\s*\\}\\s*\\.app-shell\\.library-shell > \\.library-controls\\s*\\{\\s*background-color:\\s*#212121;\\s*\\}\\s*$/);",
            "assert.match(patch, /\\.app-shell\\.library-shell > \\.topbar\\s*\\{\\s*background-color:\\s*#212121;\\s*\\}/);\nassert.match(patch, /\\.app-shell\\.library-shell > \\.library-controls\\s*\\{\\s*background-color:\\s*#212121;\\s*\\}/);\nassert.match(css.slice(css.lastIndexOf('/* Revision302: the visible background directly behind the Default/Compact tabs. */')), /\\.app-shell\\.library-shell \\.library-controls \\.mode-switch\\s*\\{\\s*background-color:\\s*#212121 !important;\\s*\\}/);",
            "Revision301 exact selectors")
p301 = once(p301, r"assert.doesNotMatch(patch, /\.library-layout|\.library-target-pane|\.part-row|\.category-tile|\.mode-switch/);",
            r"assert.doesNotMatch(patch, /\.library-layout|\.library-target-pane|\.part-row|\.category-tile/);",
            "Revision301 allowed mode-switch backing")
write("scripts/check-revision301-library-window-chrome.mjs", p301)

new_check = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(p, 'utf8').replace(/\r\n?/g, '\n');
const css = read('src/app.css');
const pkg = JSON.parse(read('package.json'));
const library = read('src/lib/Library.svelte');
const editor = read('src/lib/Editor.svelte');
const titlebar = /\.app-shell\.library-shell > \.topbar\s*\{\s*background-color:\s*#212121;\s*\}/;
const tabRow = /\.app-shell\.library-shell > \.library-controls\s*\{\s*background-color:\s*#212121;\s*\}/;
const marker = '/* Revision302: the visible background directly behind the Default/Compact tabs. */';
const start = css.lastIndexOf(marker);
assert.notEqual(start, -1, 'Revision302 override exists');
const patch = css.slice(start);
assert.match(css, titlebar, 'Library topbar has explicit #212121');
assert.match(css, tabRow, 'Library controls row has explicit #212121');
assert.match(patch, /\.app-shell\.library-shell \.library-controls \.mode-switch\s*\{\s*background-color:\s*#212121 !important;\s*\}/, 'actual Default/Compact tab backing uses #212121');
assert.equal((patch.match(/background-color:\s*#212121/g) ?? []).length, 1, 'Revision302 changes only one additional visible surface');
assert.doesNotMatch(patch, /\.library-layout|\.library-target-pane|\.part-row|\.category-tile|\.mode-switch button/, 'pane and individual tab states are untouched');
assert.match(css, /\.mode-switch button:hover\s*\{[^}]*background:\s*#2c2c2c;/, 'tab hover color is retained');
assert.match(css, /\.mode-switch button\.active\s*\{[^}]*background:\s*#383838;/, 'active tab color is retained');
assert.ok(library.includes('class="mode-switch"') && library.includes('デフォルト') && library.includes('コンパクト'));
assert.match(css, /\.editor-shell\s*\{[^}]*background:\s*#151515;/s, 'input window palette unchanged');
assert.match(css, /\.field-body\s*\{[^}]*background:\s*#1f1f1f;/s, 'input fields unchanged');
for (const accent of ['#D7F83A', '#E3FF59', '#293018', '#F0128B', '#FF3C9D', '#351527', '#FF83BF']) assert.ok(css.includes(accent), 'accent preserved: ' + accent);
assert.equal(pkg.version, '0.3.264');
assert.ok(editor.includes('<span class="version-tag" data-tauri-drag-region>0.3.264</span>'));
assert.ok(library.includes('<span class="version-tag" data-tauri-drag-region>0.3.264</span>'));
assert.equal(pkg.scripts['check:revision302-mode-switch-backing'], 'node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision302-mode-switch-backing.mjs');
console.log('Revision302 PASS: the visible backing behind Default/Compact tabs is #212121; button states, panes, cards and input window are unchanged.');
'''
write("scripts/check-revision302-mode-switch-backing.mjs", new_check)

pkg = json.loads(read("package.json"))
if pkg.get("version") != OLD:
    raise SystemExit(f"Revision302 package.json version mismatch: {pkg.get('version')}")
pkg["version"] = NEW
check_name = "check:revision302-mode-switch-backing"
if check_name in pkg.get("scripts", {}):
    raise SystemExit("Revision302 check script already exists")
pkg["scripts"][check_name] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision302-mode-switch-backing.mjs"
write("package.json", json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD or lock.get("packages", {}).get("", {}).get("version") != OLD:
    raise SystemExit("Revision302 package-lock version mismatch")
lock["version"] = NEW
lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri = json.loads(read("src-tauri/tauri.conf.json"))
if tauri.get("version") != OLD:
    raise SystemExit("Revision302 Tauri version mismatch")
tauri["version"] = NEW
write("src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

for rel in ("src-tauri/Cargo.toml", "src-tauri/Cargo.lock"):
    content = read(rel)
    write(rel, once(content, f'version = "{OLD}"', f'version = "{NEW}"', rel + " version"))

for rel in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    content = read(rel)
    write(rel, once(content, f'<span class="version-tag" data-tauri-drag-region>{OLD}</span>', f'<span class="version-tag" data-tauri-drag-region>{NEW}</span>', rel + " version tag"))

for path in (root / "scripts").glob("*.mjs"):
    content = path.read_text(encoding="utf-8")
    if OLD in content:
        content = (content.replace(OLD, NEW)
                   .replace(r"0\.3\.263", r"0\.3\.264")
                   .replace(r"0\\.3\\.263", r"0\\.3\\.264"))
        path.write_text(content, encoding="utf-8", newline="\n")

changelog = read("CHANGELOG.md")
heading = "## 0.3.264 — Library mode-tab backing color correction"
if heading not in changelog:
    write("CHANGELOG.md", heading + """

- Correct the Revision301 target: the visible backing directly behind the Default/Compact buttons is .mode-switch, not the full .library-controls row.
- Set that backing to #212121 while retaining the existing active-tab (#383838) and hover-tab (#2c2c2c) backgrounds.
- Keep pane, category, result and part-card surfaces, input-window styling, interaction logic and stored data unchanged.
- Add Revision302 regression coverage to ensure the actual backing surface is targeted and button states remain intact.

""" + changelog)

history = read("docs/REVISION257-REGRESSION-LOG.md")
history_heading = "## Revision302 correction — target the visible Default/Compact tab backing"
if history_heading not in history:
    history += """

""" + history_heading + """

- Cause: Revision301 recolored .library-controls, the row behind the toolbar. That row inherited the already-#212121 shell background, so the visible dark surface directly surrounding the Default/Compact controls (.mode-switch, previously #1c1c1c) remained unchanged.
- Fix: add a specific .app-shell.library-shell .library-controls .mode-switch override to #212121. Preserve the button's active #383838 and hover #2c2c2c fills.
- Scope: one additional visible background only. No pane/card/category/result backgrounds, input-window styling, behavior, data, sorting, search, drag/drop, layout, persistence or IPC changes.
- Prevention: new check:revision302-mode-switch-backing requires the exact selector and asserts the pane/card selectors and tab buttons are not targeted. Existing Revision300/301 palette tests are updated to recognize the corrected narrow scope.
- Verification required: full regression suite, source redundancy audit, production frontend build, lazy-chunk checks, Rust tests, Windows installer, migration/restart smoke tests and published asset SHA-256 read-back. Manual GUI acceptance must be reported separately.
"""
write("docs/REVISION257-REGRESSION-LOG.md", history)

write("docs/REVISION302_MODE_SWITCH_BACKING.md", """# Revision302 — Actual Default/Compact backing surface

## Cause
Revision301 set .library-controls to #212121, but that toolbar row already displayed its parent shell's #212121 through transparency. The visibly darker rectangular backing behind Default/Compact is .mode-switch, which remained #1c1c1c, so the requested area looked unchanged.

## Fix
Set only .app-shell.library-shell .library-controls .mode-switch to #212121. Keep its child buttons' #383838 active and #2c2c2c hover states unchanged. The titlebar remains explicitly #212121.

## Non-regression boundary
Do not recolor pane/category/result/card surfaces. Do not change input-window colors, behavior, search, sorting, selection, drag/drop, geometry, persistence, IPC or cache lifecycle.

## Verification
check:revision302-mode-switch-backing verifies the exact target selector and confirms button fills, panes/cards, input style and brand accents remain intact. Full CI and publication verification are required. Manual visual acceptance is not inferred from source tests.
""")

handoff = read("DEVELOPMENT-HANDOFF-REVISION173.md")
hhead = "## Revision302 — actual mode-tab backing correction"
if hhead not in handoff:
    handoff += """

---

""" + hhead + """

- User reported that Revision301 appeared unchanged. Root cause: .library-controls was already transparent over the shell's #212121, while the visible dark panel behind the Default/Compact buttons was .mode-switch (#1c1c1c).
- Revision302 changes the actual .mode-switch backing to #212121 only. Active/hover button fills remain #383838/#2c2c2c; panes, cards, category/result surfaces and input-window styling remain out of scope.
- Run check:revision302-mode-switch-backing plus the inherited suite. Do not state that the user-side GUI was visually verified unless a real screenshot/manual check was performed.
"""
write("DEVELOPMENT-HANDOFF-REVISION173.md", handoff)

print("Revision302 applied: the visible Default/Compact tab backing, not just its toolbar row, now uses #212121.")
