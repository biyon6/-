# Revision260 CI trigger after release workflow wiring; change is intentional and harmless.
from pathlib import Path
import json, re, sys, tomllib

root = Path(sys.argv[1])
OLD, NEW = "0.3.226", "0.3.227"

def read(rel):
    p = root / rel
    if not p.is_file():
        raise RuntimeError(f"Required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, body):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8", newline="\n")

# Confirm the exact target and neighbors before changing styles.
library = read("src/lib/Library.svelte")
bulk = '<button class="icon-button bulk-replace-trigger" onclick={openBulkReplaceDialog} aria-label="作品別パーツ一括置換"'
target = '<button class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"'
expand = '<button class="subtle-button editor-open" onclick={openPromptEditorWindowFromLibrary} aria-label="入力ウィンドウを開く"'
for fragment, label in [(bulk, "preceding bulk-process button"), (target, "target button"), (expand, "following input-window button")]:
    if library.count(fragment) != 1:
        raise RuntimeError(f"Expected exactly one {label}, found {library.count(fragment)}")
a, b, c = library.index(bulk), library.index(target), library.index(expand)
if not a < b < c:
    raise RuntimeError("Library toolbar order changed; refusing to style the wrong button")

# Revision259 used the correct element but gave it a permanent filled background.
css_path = "src/app.css"
css = read(css_path)
old_marker = "/* Revision259: keep the button immediately right of the Library bulk-process control dark."
if css.count(old_marker) != 1:
    raise RuntimeError("Expected one Revision259 target-specific CSS block")
start = css.index(old_marker)
old_block = css[start:]
if "button.batch-import-trigger:hover" not in old_block or not old_block.rstrip().endswith("}"):
    raise RuntimeError("Revision259 CSS block is not the expected final block")
if old_block.count("button.batch-import-trigger") < 6:
    raise RuntimeError("Revision259 CSS block did not contain expected state selectors")

new_css = r"""/* Revision260: match the neighboring Library icon controls in each interaction state.
   A permanent filled background made this button look hovered while idle. */
.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger,
.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger:not(:hover):not(:focus):not(:focus-visible):not(:active) {
  color: var(--text-soft) !important;
  background: transparent !important;
  background-color: transparent !important;
  background-image: none !important;
  border-color: transparent !important;
  box-shadow: none !important;
  filter: none !important;
  opacity: 1 !important;
  text-shadow: none !important;
  transform: none !important;
}
.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger:hover,
.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger:focus,
.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger:focus-visible,
.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger:active {
  color: var(--text) !important;
  background: #272e38 !important;
  background-color: #272e38 !important;
  background-image: none !important;
  border-color: transparent !important;
  box-shadow: none !important;
  filter: none !important;
  opacity: 1 !important;
  text-shadow: none !important;
  transform: none !important;
}
"""
write(css_path, css[:start].rstrip() + "\n\n" + new_css.strip() + "\n")


# Update the inherited Revision259 test: keep its markup/action checks but do not preserve
# the old incorrect assumption that a permanently filled background is the desired state.
legacy_test_path = "scripts/check-revision259-library-batch-import-button.mjs"
legacy_test = read(legacy_test_path)
start_marker = "const marker='/* Revision259: keep the button immediately right of the Library bulk-process control dark.';"
end_marker = "const wrongTargetBlock=block.includes('button.set-panel-import');\nassert.equal(wrongTargetBlock,false,'Revision259 must not style the separate Editor completed-set button');"
if legacy_test.count(start_marker) != 1 or legacy_test.count(end_marker) != 1:
    raise RuntimeError("Revision259 test contract changed; refusing an unsafe migration")
start = legacy_test.index(start_marker)
end = legacy_test.index(end_marker, start) + len(end_marker)
replacement = r"""const marker260='/* Revision260: match the neighboring Library icon controls in each interaction state.';
const start=css.lastIndexOf(marker260);
assert.ok(start>=0,'Revision260 state-specific override must supersede Revision259');
assert.equal(css.includes('/* Revision259: keep the button immediately right of the Library bulk-process control dark.'),false,'obsolete permanent-fill override must be removed');
const block=css.slice(start).replace(/\/\*[\s\S]*?\*\//g,'');
const rules=[...block.matchAll(/([^{}]+)\{([^{}]*)\}/g)];
const targetRules=rules.filter(([,selector])=>selector.includes('button.batch-import-trigger'));
assert.equal(targetRules.length,2,'Revision260 must explicitly define only idle and interactive state rule groups');
const idle=targetRules.find(([,selectors])=>selectors.includes(':not(:hover)'));
const interactive=targetRules.find(([,selectors])=>selectors.includes('button.batch-import-trigger:hover'));
assert.ok(idle&&interactive,'idle and hover/focus states must be separated');
for(const [,selectors,declarations] of targetRules){
  for(const sel of selectors.split(',')) assert.ok(sel.trim().includes('button.batch-import-trigger'),'only the actual target may be affected');
  assert.match(declarations,/background-image:\s*none\s*!important;/);
}
assert.match(idle[2],/background:\s*transparent\s*!important;/);
assert.match(idle[2],/background-color:\s*transparent\s*!important;/);
assert.match(interactive[2],/background:\s*#272e38\s*!important;/);
assert.match(interactive[2],/background-color:\s*#272e38\s*!important;/);
assert.ok(!/background(?:-color)?\s*:\s*#1e232b\s*!important/i.test(block),'permanent dark fill must not return');
const wrongTargetBlock=block.includes('button.set-panel-import');
assert.equal(wrongTargetBlock,false,'Revision260 must not style the separate Editor completed-set button');"""
legacy_test = legacy_test[:start] + replacement + legacy_test[end:]
legacy_test = legacy_test.replace(
    "Revision259 PASS: exact Library toolbar target identified by DOM/order; background remains #1e232b across all states; neighboring actions and separate Editor control remain unchanged; dead-code checks pass.",
    "Revision259 compatibility PASS: target markup/order and neighboring actions remain guarded; Revision260 now owns the corrected transparent/hover palette."
)
write(legacy_test_path, legacy_test)

test = r'''import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
const read=p=>readFileSync(p,'utf8').replace(/\r\n?/g,'\n');
const pkg=JSON.parse(read('package.json'));
const library=read('src/lib/Library.svelte');
const editor=read('src/lib/Editor.svelte');
const css=read('src/app.css');
assert.equal(pkg.version,'0.3.227');
const bulk='<button class="icon-button bulk-replace-trigger" onclick={openBulkReplaceDialog} aria-label="作品別パーツ一括置換"';
const target='<button class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"';
const expand='<button class="subtle-button editor-open" onclick={openPromptEditorWindowFromLibrary} aria-label="入力ウィンドウを開く"';
for(const [fragment,label] of [[bulk,'preceding bulk-process button'],[target,'actual target'],[expand,'following input-window button']]) assert.equal(library.split(fragment).length-1,1,label+' must remain exactly once');
const bi=library.indexOf(bulk), ti=library.indexOf(target), ei=library.indexOf(expand);
assert.ok(bi<ti&&ti<ei,'target must stay between bulk-process and input-window buttons');
assert.ok(library.slice(ti,ei).includes('onclick={()=>bulkImportOpen=true}'),'bulk-import action is unchanged');
assert.ok(library.includes('aria-label="一括追加"'),'target accessible name remains unchanged');
assert.ok(library.includes('onclick={openPromptEditorWindowFromLibrary}'),'input-window action is unchanged');
assert.ok(library.includes('onclick={openBulkReplaceDialog}'),'bulk-process action is unchanged');
const marker='/* Revision260: match the neighboring Library icon controls in each interaction state.';
const start=css.lastIndexOf(marker);
assert.ok(start>=0,'Revision260 final state override must exist');
assert.equal(css.includes('/* Revision259: keep the button immediately right of the Library bulk-process control dark.'),false,'wrong permanent-fill override must be removed');
const block=css.slice(start).replace(/\/\*[\s\S]*?\*\//g,'');
const rules=[...block.matchAll(/([^{}]+)\{([^{}]*)\}/g)];
const targetRules=rules.filter(([,selector])=>selector.includes('button.batch-import-trigger'));
assert.equal(targetRules.length,2,'only idle and interaction rule groups may be appended');
const idle=targetRules.find(([,selectors])=>selectors.includes(':not(:hover)'));
const interactive=targetRules.find(([,selectors])=>selectors.includes('button.batch-import-trigger:hover'));
assert.ok(idle&&interactive,'idle and hover/focus rules must be explicit');
for(const [,selectors,declarations] of targetRules){
  for(const sel of selectors.split(',')) assert.ok(sel.trim().includes('button.batch-import-trigger'),'only the target control may be affected');
  assert.match(declarations,/background-image:\s*none\s*!important;/);
  assert.match(declarations,/box-shadow:\s*none\s*!important;/);
  assert.match(declarations,/filter:\s*none\s*!important;/);
}
assert.match(idle[2],/background:\s*transparent\s*!important;/);
assert.match(idle[2],/background-color:\s*transparent\s*!important;/);
assert.match(idle[2],/border-color:\s*transparent\s*!important;/);
assert.match(idle[2],/color:\s*var\(--text-soft\)\s*!important;/);
assert.match(interactive[2],/background:\s*#272e38\s*!important;/);
assert.match(interactive[2],/background-color:\s*#272e38\s*!important;/);
assert.match(interactive[2],/border-color:\s*transparent\s*!important;/);
assert.match(interactive[2],/color:\s*var\(--text\)\s*!important;/);
assert.ok(!/background(?:-color)?\s*:\s*#(?:1e232b|272f3a)\s*!important/i.test(block),'permanent fill or mismatched hover color must not return');
const expandRest=css.slice(css.lastIndexOf('/* Window expand: transparent at rest'));
assert.ok(expandRest.includes('background: transparent !important;'),'neighboring window-expand button remains transparent at rest');
assert.ok(expandRest.includes('background: #272e38 !important;'),'neighboring window-expand button keeps matching hover fill');
assert.ok(css.includes('.icon-button:hover, .tiny-icon-button:hover { background: #272e38;'),'bulk-process icon button keeps matching hover fill');
assert.ok(editor.includes('onclick={openBulkImportInLibrary}')&&editor.includes('aria-label="保管庫で一括登録"'),'separate Editor-side import control remains intact');
assert.ok(!existsSync('src/lib/miniControllerRouting.js'),'known orphan helper stays removed');
const paths=[];function walk(dir){for(const e of readdirSync(dir,{withFileTypes:true})){const p=join(dir,e.name);if(e.isDirectory())walk(p);else if(/\.(?:ts|js|svelte)$/.test(e.name))paths.push(p);}}
walk('src');
for(const p of paths){const t=read(p);assert.ok(!t.includes('miniControllerRouting.js'),p+' must not reference deleted helper');assert.ok(!t.includes('namePinned'),p+' must not retain removed legacy pin-name logic');}
assert.ok(editor.includes('isSourceAutosaveEnabled')&&editor.includes('scheduleSourcePartAutosave'),'active source-part autosave behavior must remain');
assert.ok(pkg.scripts['check:revision260-library-batch-import-background'],'Revision260 regression test must be registered');
console.log('Revision260 PASS: Library batch-import button is transparent at rest and #272e38 only on hover/focus/active; neighboring actions and live functionality remain unchanged.');
'''
write("scripts/check-revision260-library-batch-import-background.mjs", test)

pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != OLD:
    raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"] = NEW
pkg.setdefault("scripts", {})["check:revision260-library-batch-import-background"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision260-library-batch-import-background.mjs"
write(pkg_path, json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")
lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD:
    raise RuntimeError("package-lock version mismatch")
lock["version"] = NEW
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict):
    lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")
tauri_path = "src-tauri/tauri.conf.json"
tauri = json.loads(read(tauri_path))
if tauri.get("version") != OLD:
    raise RuntimeError("Tauri version mismatch")
tauri["version"] = NEW
write(tauri_path, json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")
cargo_path = "src-tauri/Cargo.toml"
cargo = read(cargo_path)
cargo_data = tomllib.loads(cargo)
cargo_name = cargo_data.get("package", {}).get("name")
if cargo_data.get("package", {}).get("version") != OLD:
    raise RuntimeError("Cargo version mismatch")
cargo, n = re.subn(r'(?m)^(\s*version\s*=\s*")' + re.escape(OLD) + r'("\s*)$', r'\g<1>' + NEW + r'\2', cargo, count=1)
if n != 1:
    raise RuntimeError("Could not bump Cargo.toml")
write(cargo_path, cargo)
parts = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read("src-tauri/Cargo.lock"))
changed = 0
for i, part in enumerate(parts):
    if re.search(r'(?m)^name\s*=\s*"' + re.escape(cargo_name or "") + r'"\s*$', part):
        parts[i], n = re.subn(r'(?m)^version\s*=\s*"' + re.escape(OLD) + r'"\s*$', 'version = "' + NEW + '"', part, count=1)
        changed += n
if changed != 1:
    raise RuntimeError(f"Expected one root Cargo.lock version update, got {changed}")
write("src-tauri/Cargo.lock", "".join(parts))

# Migrate historic source/test assertions pinning the old package version, including escaped decimal points.
for f in root.rglob("*"):
    if not f.is_file() or f.suffix not in {".mjs", ".js", ".ts", ".svelte"}:
        continue
    if any(part in {"node_modules", ".git", "target", "dist"} for part in f.parts):
        continue
    before = f.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    after = after.replace(re.escape(OLD), re.escape(NEW))
    after = after.replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\."))
    if before != after:
        write(f.relative_to(root).as_posix(), after)

changelog_path = "CHANGELOG.md"
changelog = read(changelog_path)
if "Revision260: match Library toolbar batch-import background" in changelog:
    raise RuntimeError("Revision260 changelog already exists")
new_entry = """## v0.3.227 — Revision260: match Library toolbar batch-import background
- Root cause: Revision259 selected the correct Library button but forced #1e232b for idle and hover/focus/active alike. Its neighbors (bulk-replace-trigger and editor-open) are transparent when idle and use #272e38 only during pointer/focus interaction, so the target looked permanently highlighted.
- Fix: replace the incorrect permanent-fill override. The actual Library.svelte .batch-import-trigger is now transparent at rest and uses #272e38 for hover, focus, focus-visible and active states, matching both adjacent controls.
- Preserve the bulkImportOpen=true click action, accessible label, neighboring bulk-process and input-window-expand handlers, and the separate Editor-side set-panel-import action.
- Add check:revision260-library-batch-import-background to assert real markup/order, both matching states, no permanent filled color, neighboring state rules and preserved handlers; keep all inherited Revision203–259 checks.
- Keep the dead-code audit boundary: miniControllerRouting.js and legacy namePinned behavior stay removed; live multi-slot routing and source-part autosave remain.

"""
write(changelog_path, new_entry + changelog)

rev259_path = "docs/REVISION259-REGRESSION-LOG.md"
rev259 = read(rev259_path)
correction = """
\n## Revision260 correction — palette state, not just selector targeting

Revision259 corrected the DOM target but kept #1e232b for every state. This remained visibly different from the neighboring Library icon controls. The adjacent bulk-replace-trigger and editor-open are transparent at rest and use #272e38 only while hovered/focused/active. Revision260 adopts that palette behavior for batch-import-trigger. The test asserts transparent at rest and #272e38 during interaction, preventing another correct-selector/wrong-background release.
"""
if "Revision260 correction — palette state" in rev259:
    raise RuntimeError("Revision260 correction already present in Revision259 log")
write(rev259_path, rev259.rstrip() + correction + "\n")
rev258_path = "docs/REVISION258-REGRESSION-LOG.md"
rev258 = read(rev258_path)
if "Revision260 corrects the permanent-fill palette mistake" not in rev258:
    write(rev258_path, rev258.rstrip() + "\n\nRevision260 corrects the permanent-fill palette mistake from Revision259: the real Library target is transparent at rest and uses #272e38 only on hover/focus/active, matching neighboring controls. See docs/REVISION260-REGRESSION-LOG.md for the exact regression contract.\n")
topic = """# LotPrompt Revision260 regression log — match Library toolbar button states

## Exact target and root cause
The target is src/lib/Library.svelte button.batch-import-trigger, between button.bulk-replace-trigger and button.editor-open. Revision259 correctly targeted the element but set a permanent #1e232b fill in every state. The adjacent bulk-process icon and input-window-expand button are transparent when idle and use #272e38 when hovered/focused, so the target looked perpetually hovered because its state palette was wrong.

## Fix
Revision260 replaces the trailing Revision259 CSS block. Idle/not-hovered uses transparent background/color and transparent border; hover/focus/focus-visible/active uses #272e38, matching adjacent controls. Background image, shadow, filter, opacity, text shadow and transform are neutralized in both state groups.

## Existing behavior preserved
The bulkImportOpen=true click handler, accessible label, preceding bulk-process handler, following input-window-open handler and separate Editor-side set-panel-import button are checked and unchanged. No behavior refactor was made.

## Regression prevention and dead-code audit
check:revision260-library-batch-import-background.mjs validates markup and DOM order, idle/interacting colors, absence of the wrong always-filled background, preservation of neighboring handlers and adjacent controls' palette contracts. It retains inherited Revision203–259 checks. Previously removed unused miniControllerRouting.js remains absent, namePinned remains absent, and active multi-slot routing and source-part autosave remain.

## Validation gate
Require inherited Revision203–260 checks, Svelte/Vite production build, Rust tests, Windows NSIS packaging, and downloaded release EXE size/SHA-256 comparison before claiming completion. Automated CI does not substitute for manual desktop mouse-interaction acceptance testing.
"""
write("docs/REVISION260-REGRESSION-LOG.md", topic + "\n")

print("Revision260 patched the actual Library button's state palette and wrote tests, manifest, changelog, and regression notes.")
