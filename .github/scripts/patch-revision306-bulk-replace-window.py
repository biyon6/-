#!/usr/bin/env python3
from __future__ import annotations
import json, sys
from pathlib import Path

OLD, NEW = "0.3.267", "0.3.268"
root = Path(sys.argv[1]).resolve()

def read(rel):
    p = root / rel
    if not p.is_file():
        raise SystemExit(f"Revision306 required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8", newline="\n")

def once(value, before, after, label):
    count = value.count(before)
    if count != 1:
        raise SystemExit(f"Revision306 {label}: expected exactly one anchor, found {count}")
    return value.replace(before, after, 1)

# Change only the second interval rule's default end marker. The first rule,
# saved records, and runtime replacement algorithm are intentionally untouched.
window_path = "src/lib/BulkReplaceWindow.svelte"
window = read(window_path)
marker = "/* Revision306: bulk window identity and lime-yellow controls. */"
if marker in window:
    raise SystemExit("Revision306 styling is already applied")

window = once(
    window,
    "return { id: 'interval-rule-' + intervalRuleSequence, startMarker: '【女の服】', endMarker: '【女の表情】', replacement: '' };",
    "return { id: 'interval-rule-' + intervalRuleSequence, startMarker: '【女の服】', endMarker: '【女の', replacement: '' };",
    "second interval rule default end marker",
)

window = once(
    window,
    """<button type="button" class="row-icon-button danger-hover bulk-replace-remove" onclick={() => removeIntervalRule(rule.id)} aria-label="区間ルールを削除" disabled={running || intervalRules.length <= 1} data-tooltip={intervalRules.length <= 1 ? '最後のルールは削除できません' : 'この区間ルールを削除'}>×</button>""",
    """<button type="button" class="row-icon-button danger-hover bulk-replace-remove" onclick={() => removeIntervalRule(rule.id)} aria-label="区間ルールを削除" disabled={running || intervalRules.length <= 1} data-tooltip={intervalRules.length <= 1 ? '最後のルールは削除できません' : 'この区間ルールを削除'}><Icon name="trash" size={13}/></button>""",
    "interval rule delete icon",
)

style_addition = r"""
  /* Revision306: bulk window identity and lime-yellow controls. */
  .bulk-replace-window-titlebar {
    background: var(--accent-lime, #D7F83A);
    color: #000000;
    border-bottom-color: rgba(0, 0, 0, .32);
  }
  .bulk-replace-window-title { color: #000000; }
  .bulk-replace-window-close {
    border-color: rgba(0, 0, 0, .42);
    color: #000000;
  }
  .bulk-replace-window-close:hover { background: rgba(0, 0, 0, .10); }
  .bulk-replace-check input { accent-color: var(--accent-lime, #D7F83A); }
  .bulk-replace-window .bulk-replace-rules-heading .subtle-button.compact {
    border-color: var(--accent-lime, #D7F83A);
  }
  .bulk-operation-mode button.chosen {
    border-color: var(--accent-lime, #D7F83A);
  }
"""
window = once(window, "</style>", style_addition + "\n</style>", "scoped CSS insertion")
write(window_path, window)

# Keep version metadata synchronized without changing app identity or schemas.
pkg = json.loads(read("package.json"))
if pkg.get("version") != OLD:
    raise SystemExit(f"Revision306 package version must be {OLD}")
pkg["version"] = NEW
scripts = pkg.get("scripts", {})
name = "check:revision306-bulk-replace-window-appearance"
if name in scripts:
    raise SystemExit("Revision306 test command already exists")
scripts[name] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision306-bulk-replace-window-appearance.mjs"
pkg["scripts"] = dict(sorted(scripts.items()))
write("package.json", json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD or lock.get("packages", {}).get("", {}).get("version") != OLD:
    raise SystemExit("Revision306 package-lock version mismatch")
lock["version"] = NEW
lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri = json.loads(read("src-tauri/tauri.conf.json"))
if tauri.get("version") != OLD:
    raise SystemExit("Revision306 Tauri version mismatch")
tauri["version"] = NEW
write("src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo = once(read("src-tauri/Cargo.toml"), f'version = "{OLD}"', f'version = "{NEW}"', "Cargo.toml version")
write("src-tauri/Cargo.toml", cargo)
cargo_lock = once(
    read("src-tauri/Cargo.lock"),
    f'name = "prompt-studio"\nversion = "{OLD}"',
    f'name = "prompt-studio"\nversion = "{NEW}"',
    "Cargo.lock version",
)
write("src-tauri/Cargo.lock", cargo_lock)

for rel in ("src/lib/Library.svelte", "src/lib/Editor.svelte"):
    write(rel, once(read(rel), f'>{OLD}</span>', f'>{NEW}</span>', rel + " version badge"))

# Version literals in inherited regression contracts move forward; no checks
# are removed or skipped. Handle literal and both regex-escaped spellings.
for path in sorted((root / "scripts").glob("check-revision*.mjs")):
    content = path.read_text(encoding="utf-8")
    migrated = (
        content.replace(OLD, NEW)
        .replace(OLD.replace(".", r"\."), NEW.replace(".", r"\."))
        .replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\."))
    )
    if migrated != content:
        path.write_text(migrated, encoding="utf-8", newline="\n")

# Revision208 also guards the interval-rule default. Update its expected value
# to the new requested default; do not remove or skip that existing regression.
interval_check = once(
    read("scripts/check-revision208-display-focus-interval-autoclose.mjs"),
    "endMarker: '【女の表情】'",
    "endMarker: '【女の'",
    "Revision208 default end-marker assertion",
)
write("scripts/check-revision208-display-focus-interval-autoclose.mjs", interval_check)

check = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(p, 'utf8').replace(/\r\n?/g, '\n');
const window = read('src/lib/BulkReplaceWindow.svelte');
const pkg = JSON.parse(read('package.json'));
const lock = JSON.parse(read('package-lock.json'));
const tauri = JSON.parse(read('src-tauri/tauri.conf.json'));
const cargo = read('src-tauri/Cargo.toml');
const cargoLock = read('src-tauri/Cargo.lock');
const intervalTest = read('scripts/check-revision208-display-focus-interval-autoclose.mjs');
const marker = '/* Revision306: bulk window identity and lime-yellow controls. */';
const start = window.lastIndexOf(marker);
assert.notEqual(start, -1, 'Revision306 color block exists');
const style = window.slice(start, window.lastIndexOf('</style>'));

assert.match(window, /startMarker: '【女の服】', endMarker: '【女の', replacement: ''/,
  'only interval rule 2 defaults to the requested end marker');
assert.ok(intervalTest.includes("endMarker: '【女の'"),
  'Revision208 existing regression expects the new second-rule default');
assert.ok(!intervalTest.includes("endMarker: '【女の表情】'"),
  'Revision208 no longer asserts the superseded second-rule default');
assert.match(window, /aria-label="区間ルールを削除"[^>]*><Icon name="trash" size=\{13\}\/><\/button>/,
  'interval rule deletion uses the same trash icon as literal-string rules');
assert.equal((window.match(/<Icon name="trash" size=\{13\}\/>/g) || []).length, 2,
  'both rule types retain the same trash icon');
assert.match(style, /\.bulk-replace-window-titlebar\s*\{[^}]*background:\s*var\(--accent-lime,\s*#D7F83A\);[^}]*color:\s*#000000;/s,
  'bulk window titlebar has lime-yellow background and black text');
assert.match(style, /\.bulk-replace-window-title\s*\{\s*color:\s*#000000;\s*\}/,
  'bulk window title remains black');
assert.match(style, /\.bulk-replace-check input\s*\{\s*accent-color:\s*var\(--accent-lime,\s*#D7F83A\);\s*\}/,
  'all bulk-window feature checkboxes use the lime-yellow accent');
const addButton = style.match(/\.bulk-replace-window \.bulk-replace-rules-heading \.subtle-button\.compact\s*\{([^}]*)\}/);
assert.ok(addButton, 'rule-add button border override exists');
assert.match(addButton[1], /border-color:\s*var\(--accent-lime,\s*#D7F83A\)/,
  'rule-add buttons receive lime-yellow border only');
assert.doesNotMatch(addButton[1], /(?:^|[;{]\s*)(?:background|color)\s*:/,
  'rule-add button background and text colors are unchanged');
const selectedTab = style.match(/\.bulk-operation-mode button\.chosen\s*\{([^}]*)\}/);
assert.ok(selectedTab, 'selected operation-tab override exists');
assert.match(selectedTab[1], /border-color:\s*var\(--accent-lime,\s*#D7F83A\)/,
  'selected operation tab receives lime-yellow border');
assert.doesNotMatch(selectedTab[1], /(?:^|[;{]\s*)(?:background|color)\s*:/,
  'selected operation tab background and text colors are unchanged');

assert.equal(pkg.version, '0.3.268');
assert.equal(lock.version, pkg.version);
assert.equal(lock.packages[''].version, pkg.version);
assert.equal(tauri.version, pkg.version);
assert.ok(cargo.includes('version = "' + pkg.version + '"'));
assert.ok(cargoLock.includes('name = "prompt-studio"\nversion = "' + pkg.version + '"'));
assert.equal(pkg.scripts['check:revision306-bulk-replace-window-appearance'],
  'node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision306-bulk-replace-window-appearance.mjs');
console.log('Revision306 PASS: lime-yellow window titlebar, checkbox accents, outline-only buttons/tabs, trash icon consistency and interval-rule-2 default are present.');
'''
write("scripts/check-revision306-bulk-replace-window-appearance.mjs", check)

doc = """# Revision306 — Bulk processing window visual identity and interval rule default

## Purpose
Give the separate bulk-processing window a clear visual identity when several LotPrompt windows are open, and align rule deletion controls with one consistent icon.

## Changes
- The bulk-processing titlebar uses the existing lime-yellow accent with black title text and a black close control.
- Checkboxes use the existing lime-yellow accent.
- Both rule-add buttons receive only a lime-yellow border; their background and text styling are preserved.
- Only the selected 「一括置換／一括補正」 tab receives a lime-yellow border. Its background, text and operation state stay unchanged.
- The interval-rule delete action uses the same trash icon already used by arbitrary-string replacement rules.
- Rule 2's default end marker becomes 【女の. Rule 1's default, saved user data, the number/order of rules, and replacement processing are unchanged.

## Cause and prevention
The bulk window used neutral colors close to other windows, its selected-tab and checkbox accents were grayscale, and interval deletion used a text glyph while the neighboring rule type used an icon. The patch is scoped to BulkReplaceWindow.svelte and uses exact single-match anchors. A dedicated patch contract and source regression check guard the intended color-only selectors, button background preservation, shared delete icon, default value, and version synchronization.

## Impact and data safety
No changes to replacement algorithms, validation, rule execution order, window routing, persistence formats, IPC, library insertion, Undo/Redo, layout, sizing, scrolling, or background processing. The new default applies only when a new second interval rule is created; existing user-entered/saved rule contents are not overwritten. No additional timer, cache, dependency, or event listener is added.

## Verification
The build workflow runs the Revision306 patch contract, the Revision203–306 regression suite, source redundancy/dead-code audit, production frontend build and lazy-chunk checks, Rust unit tests, Windows NSIS packaging, seeded data-migration/startup smoke tests, and published-installer SHA-256 read-back. Source assertions are not equivalent to visual acceptance in the user's Windows desktop; that remains a separate manual check.
"""
doc_marker = "## v0.3.268 — Revision306: 一括処理ウィンドウの視認性改善"
changelog = read("CHANGELOG.md")
if doc_marker in changelog:
    raise SystemExit("Revision306 changelog entry already exists")
entry = """## v0.3.268 — Revision306: 一括処理ウィンドウの視認性改善

- 一括処理ウィンドウのタイトルバーをライムイエロー＋黒文字にし、チェックボックスをライムイエローへ統一。
- ルール追加ボタンと選択中タブは枠線のみライムイエローに変更し、背景・文字色やタブ操作状態は維持。
- 区間ルール削除アイコンを任意文字列置換と同じゴミ箱アイコンに統一。
- 区間ルール2の終了文字列の初期値を 【女の に変更。保存済みルール、置換処理、ウィンドウ構造、データ形式は変更しない。
- 専用回帰チェックを追加し、既存チェックを維持したままバージョン契約を移行。

"""
write("CHANGELOG.md", entry + changelog)
write("docs/REVISION306_BULK_REPLACE_WINDOW_APPEARANCE.md", doc)
print("Revision306 patch applied.")
