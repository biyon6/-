from pathlib import Path
import json, re, sys, tomllib

root=Path(sys.argv[1])
OLD="0.3.225"
NEW="0.3.226"

def read(rel):
    p=root/rel
    if not p.is_file(): raise RuntimeError(f"Required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, body):
    p=root/rel
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(body,encoding="utf-8",newline="\n")

# Identify the exact button from its live markup and relative toolbar position.
library=read("src/lib/Library.svelte")
bulk_button='<button class="icon-button bulk-replace-trigger" onclick={openBulkReplaceDialog} aria-label="作品別パーツ一括置換"'
target_button='<button class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"'
expand_button='<button class="subtle-button editor-open" onclick={openPromptEditorWindowFromLibrary} aria-label="入力ウィンドウを開く"'
for fragment,label in [(bulk_button,"preceding bulk-process button"),(target_button,"target button"),(expand_button,"neighboring expand button")]:
    if library.count(fragment)!=1: raise RuntimeError(f"Expected one {label}, found {library.count(fragment)}")
a=library.index(bulk_button); b=library.index(target_button); c=library.index(expand_button)
if not a<b<c: raise RuntimeError("Toolbar order changed; refusing to style the wrong button")
if "onclick={()=>bulkImportOpen=true}" not in library[b:b+len(target_button)+500]:
    raise RuntimeError("Target button's bulk-import click behavior changed")

# Add only a Library-toolbar override. The previous revisions targeted an Editor-side
# completed-set button instead; that is a separate control and is not the target here.
css_path="src/app.css"
css=read(css_path)
marker="/* Revision259: keep the button immediately right of the Library bulk-process control dark. */"
if marker in css: raise RuntimeError("Revision259 CSS already exists")
if "button.set-panel-import" not in css: raise RuntimeError("Existing Editor-side action styling unexpectedly absent")
revision_css=r"""
/* Revision259: keep the button immediately right of the Library bulk-process control dark.
   The target is Library.svelte's .batch-import-trigger, not Editor.svelte's .set-panel-import. */
.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger,
.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger:not(:hover):not(:focus):not(:focus-visible):not(:active) {
  color: #c4ccd8 !important;
  background: #1e232b !important;
  background-color: #1e232b !important;
  background-image: none !important;
  border-color: var(--border) !important;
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
  color: #f3f6fa !important;
  background: #1e232b !important;
  background-color: #1e232b !important;
  background-image: none !important;
  border-color: #435164 !important;
  box-shadow: none !important;
  filter: none !important;
  opacity: 1 !important;
  text-shadow: none !important;
  transform: none !important;
}
"""
write(css_path,css.rstrip()+"\n\n"+revision_css.strip()+"\n")

test=r'''import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
const read=p=>readFileSync(p,'utf8').replace(/\r\n?/g,'\n');
const pkg=JSON.parse(read('package.json'));
const library=read('src/lib/Library.svelte');
const editor=read('src/lib/Editor.svelte');
const css=read('src/app.css');
const plain=css.replace(/\/\*[\s\S]*?\*\//g,'');
assert.equal(pkg.version,'0.3.226');
const bulk='<button class="icon-button bulk-replace-trigger" onclick={openBulkReplaceDialog} aria-label="作品別パーツ一括置換"';
const target='<button class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"';
const expand='<button class="subtle-button editor-open" onclick={openPromptEditorWindowFromLibrary} aria-label="入力ウィンドウを開く"';
for(const [fragment,label] of [[bulk,'preceding bulk-process button'],[target,'actual target'],[expand,'neighboring expand button']]) assert.equal(library.split(fragment).length-1,1,label+' must remain exactly once');
const bi=library.indexOf(bulk), ti=library.indexOf(target), ei=library.indexOf(expand);
assert.ok(bi<ti&&ti<ei,'target must remain the button immediately to the right of the bulk-process icon and before window-expand');
assert.ok(library.slice(ti,ei).includes('onclick={()=>bulkImportOpen=true}'),'bulk-import action is unchanged');
assert.ok(library.includes('aria-label="一括追加"'),'target accessible name is unchanged');
assert.ok(library.includes('onclick={openPromptEditorWindowFromLibrary}'),'window-expand action is unchanged');
assert.ok(library.includes('onclick={openBulkReplaceDialog}'),'bulk-process action is unchanged');
const marker='/* Revision259: keep the button immediately right of the Library bulk-process control dark.';
const start=css.lastIndexOf(marker);
assert.ok(start>=0,'Revision259 final target-specific override must exist');
const block=css.slice(start).replace(/\/\*[\s\S]*?\*\//g,'');
const rules=[...block.matchAll(/([^{}]+)\{([^{}]*)\}/g)];
const targetRules=rules.filter(([,selector])=>selector.includes('button.batch-import-trigger'));
assert.equal(targetRules.length,2,'only the rest and interaction rules for the target are appended');
for(const [,selectors,declarations] of targetRules){
  for(const sel of selectors.split(',')) assert.ok(sel.trim().includes('button.batch-import-trigger'),'only actual target selectors may be affected');
  assert.match(declarations,/background:\s*#1e232b\s*!important;/);
  assert.match(declarations,/background-color:\s*#1e232b\s*!important;/);
  assert.match(declarations,/background-image:\s*none\s*!important;/);
  assert.ok(!/background(?:-color)?\s*:\s*(?:#272f3a|#272e38|#293544|var\(--accent-lime\))/i.test(declarations),'bright fill must not return in the target state');
}
const interactive=targetRules.find(([,selectors])=>selectors.includes('button.batch-import-trigger:hover'));
assert.ok(interactive,'hover/focus/active states must have a direct override');
assert.ok(interactive[2].includes('border-color: #435164 !important;')&&interactive[2].includes('color: #f3f6fa !important;'),'text and border feedback remain');
const wrongTargetBlock=block.includes('button.set-panel-import');
assert.equal(wrongTargetBlock,false,'Revision259 must not style the separate Editor completed-set button');
assert.ok(editor.includes('onclick={openBulkImportInLibrary}')&&editor.includes('aria-label="保管庫で一括登録"'),'separate Editor-side completed-set import action remains intact');
assert.ok(!existsSync('src/lib/miniControllerRouting.js'),'known orphan helper stays removed');
const paths=[];function walk(dir){for(const e of readdirSync(dir,{withFileTypes:true})){const p=join(dir,e.name);if(e.isDirectory())walk(p);else if(/\.(?:ts|js|svelte)$/.test(e.name))paths.push(p);}}
walk('src');
for(const p of paths){const t=read(p);assert.ok(!t.includes('miniControllerInsertionTarget')&&!t.includes('miniControllerRouting.js'),p+' must not reference deleted helper');assert.ok(!t.includes('namePinned'),p+' must not retain removed legacy pin-name logic');}
assert.ok(editor.includes('isSourceAutosaveEnabled')&&editor.includes('scheduleSourcePartAutosave'),'keep the live source-part autosave behavior; only obsolete UI is removable');
assert.ok(pkg.scripts['check:revision259-library-batch-import-button'],'Revision259 regression test must be registered');
console.log('Revision259 PASS: exact Library toolbar target identified by DOM/order; background remains #1e232b across all states; neighboring actions and separate Editor control remain unchanged; dead-code checks pass.');
'''
write("scripts/check-revision259-library-batch-import-button.mjs",test)

# Update package and lock metadata with strict preconditions.
pkg_path="package.json"; pkg=json.loads(read(pkg_path))
if pkg.get("version")!=OLD: raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"]=NEW
pkg.setdefault("scripts",{})["check:revision259-library-batch-import-button"]="node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision259-library-batch-import-button.mjs"
write(pkg_path,json.dumps(pkg,ensure_ascii=False,indent=2)+"\n")
lock=json.loads(read("package-lock.json"))
if lock.get("version")!=OLD: raise RuntimeError("package-lock version mismatch")
lock["version"]=NEW
if isinstance(lock.get("packages"),dict) and isinstance(lock["packages"].get(""),dict): lock["packages"][""]["version"]=NEW
write("package-lock.json",json.dumps(lock,ensure_ascii=False,indent=2)+"\n")
tauri_path="src-tauri/tauri.conf.json"; tauri=json.loads(read(tauri_path))
if tauri.get("version")!=OLD: raise RuntimeError("Tauri version mismatch")
tauri["version"]=NEW; write(tauri_path,json.dumps(tauri,ensure_ascii=False,indent=2)+"\n")
cargo_path="src-tauri/Cargo.toml"; cargo=read(cargo_path); cargo_data=tomllib.loads(cargo); cargo_name=cargo_data.get("package",{}).get("name")
if cargo_data.get("package",{}).get("version")!=OLD: raise RuntimeError("Cargo version mismatch")
cargo,n=re.subn(r'(?m)^(\s*version\s*=\s*")'+re.escape(OLD)+r'("\s*)$',r'\g<1>'+NEW+r'\2',cargo,count=1)
if n!=1: raise RuntimeError("Could not bump Cargo.toml")
write(cargo_path,cargo)
parts=re.split(r'(?m)(?=^\[\[package\]\]\s*$)',read("src-tauri/Cargo.lock")); changed=0
for i,part in enumerate(parts):
    if re.search(r'(?m)^name\s*=\s*"'+re.escape(cargo_name or "")+r'"\s*$',part):
        parts[i],n=re.subn(r'(?m)^version\s*=\s*"'+re.escape(OLD)+r'"\s*$','version = "'+NEW+'"',part,count=1); changed+=n
if changed!=1: raise RuntimeError(f"Expected one root Cargo.lock version update, got {changed}")
write("src-tauri/Cargo.lock","".join(parts))
for f in (root/"src").rglob("*.svelte"):
    before=f.read_text(encoding="utf-8"); after=before.replace(OLD,NEW)
    if before!=after: write(f.relative_to(root).as_posix(),after)
for f in root.rglob("*"):
    if not f.is_file() or f.suffix not in {".mjs", ".js", ".ts", ".svelte"}:
        continue
    if any(part in {"node_modules", ".git", "target", "dist"} for part in f.parts):
        continue
    before=f.read_text(encoding="utf-8")
    after=before.replace(OLD,NEW)
    # Migrate old version literals in regex source, including escaped dots and escaped backslashes.
    after=after.replace(re.escape(OLD), re.escape(NEW))
    after=after.replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\."))
    if before!=after: write(f.relative_to(root).as_posix(),after)

changelog="""## v0.3.226 — Revision259: correct Library toolbar bulk-import button
- Root cause of the repeated failure: earlier fixes targeted Editor.svelte's separate \`button.set-panel-import\` in the completed-set panel, not the button the user identified at the top-right of the Library toolbar.
- The requested target is Library.svelte's \`button.batch-import-trigger\`, immediately to the right of \`button.bulk-replace-trigger\` and immediately left of \`button.editor-open\`.
- Keep its background \`#1e232b\` in rest, hover, focus, focus-visible and active states. Preserve its import click action, accessible name, and the adjacent bulk-process/window-expand handlers. The unrelated Editor-side \`set-panel-import\` action is not restyled by this revision.
- The CSS regression contract verifies actual markup and exact control order, not just a selector string. First CI run also caught legacy version assertions written with escaped decimal points and a same-line CSS-comment assumption; both test-maintenance issues are corrected before the next build. The check covers all states, neighboring actions, the separate Editor action, and known removed-helper references.
- Dead-code audit confirmed no references to removed legacy pin-name logic or \`miniControllerRouting.js\`; the unused helper remains deleted. Source-part autosave functions were retained because they remain live behavior, not dead code.
- Run inherited Revision203–259 checks, frontend production build, Rust unit tests, Windows NSIS packaging, and remote release EXE byte-size/SHA-256 comparison before delivery.

"""
changelog_path="CHANGELOG.md"
changelog=read(changelog_path)
if "Revision259: correct Library toolbar bulk-import button" in changelog:
    raise RuntimeError("Revision259 changelog already exists")
write(changelog_path, """## v0.3.226 — Revision259: correct Library toolbar bulk-import button
- Root cause of the repeated failure: earlier fixes targeted Editor.svelte's separate \`button.set-panel-import\` in the completed-set panel, not the button the user identified at the top-right of the Library toolbar.
- The requested target is Library.svelte's \`button.batch-import-trigger\`, immediately to the right of \`button.bulk-replace-trigger\` and immediately left of \`button.editor-open\`.
- Keep its background \`#1e232b\` in rest, hover, focus, focus-visible and active states. Preserve its import click action, accessible name, and the adjacent bulk-process/window-expand handlers. The unrelated Editor-side \`set-panel-import\` action is not restyled by this revision.
- The CSS regression contract verifies actual markup and exact control order, not just a selector string. It checks all states, neighboring actions, the separate Editor action, and known removed-helper references.
- Dead-code audit confirmed no references to removed legacy pin-name logic or \`miniControllerRouting.js\`; the unused helper remains deleted. Source-part autosave functions were retained because they remain live behavior, not dead code.
- Run inherited Revision203–259 checks, frontend production build, Rust unit tests, Windows NSIS packaging, and remote release EXE byte-size/SHA-256 comparison before delivery.

""" + changelog)

# Keep chronological correction details in the prior handoff logs as well.
prev258=read("docs/REVISION258-REGRESSION-LOG.md")
if "Revision259 correction: the target is the Library toolbar button" in prev258:
    raise RuntimeError("Revision259 correction is already in Revision258 log")
appendix="""

## Revision259 correction: the target is the Library toolbar button

The user clarified that the target is the button immediately to the right of the Library's bulk-process control. The exact markup is `button.batch-import-trigger` in `src/lib/Library.svelte`, between `button.bulk-replace-trigger` and `button.editor-open`. Earlier revisions mistakenly treated the separate Editor-side `button.set-panel-import` as the target. Revision259 styles the Library button itself, checks DOM order, and leaves both neighboring handlers and the separate Editor control unchanged. The base `.subtle-button:hover` fill was `#272f3a`; the new state-specific override keeps the target's background `#1e232b` in all states.
"""
write("docs/REVISION258-REGRESSION-LOG.md",prev258.rstrip()+appendix+"\n")
prev257=read("docs/REVISION257-REGRESSION-LOG.md")
if "Revision259 correction: wrong component was targeted" not in prev257:
    addition257="""

## Revision259 correction: wrong component was targeted
The prior v0.3.225 CSS fix targeted Editor.svelte's completed-set import control, not the Library toolbar button right of the bulk-process control. The correct control is `Library.svelte .batch-import-trigger`. Do not accept a fix until its selector is bound to the exact UI element and toolbar order is asserted by the regression test.
"""
    write("docs/REVISION257-REGRESSION-LOG.md",prev257.rstrip()+addition257)

topic="""# LotPrompt Revision259 regression log — actual Library toolbar import button

## Correct target
In \`src/lib/Library.svelte\`, the target is \`button.batch-import-trigger\` with click action \`bulkImportOpen=true\`; it appears immediately after \`button.bulk-replace-trigger\` and before \`button.editor-open\`. The separate Editor-side \`button.set-panel-import\` is not the requested control.

## Root cause
Earlier revisions checked/styled \`Editor.svelte .set-panel-import\`; this was a different control. The actual Library toolbar button used the global \`.subtle-button:hover { background: #272f3a }\` rule and had no state override, so it still brightened on hover. Previous tests matched the wrong component and therefore gave false confidence.

## Fix and non-regression boundary
Revision259 adds a scoped override for only \`.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger\`. Rest, hover, focus, focus-visible and active states all use \`#1e232b\` for background/background-color with background-image disabled. Hover border/text feedback remains. The bulk-process handler, batch-import click handler, input-window-expand handler, and separate Editor-side set-panel-import action are unchanged.

## Existing functionality and dead-code audit
- Regression checks inspect the exact markup, class, click handlers, order of the three toolbar controls and all button background states.
- Re-check confirms the deleted \`miniControllerRouting.js\` helper has no runtime references and removed legacy pin-name logic (\`namePinned\`) is absent.
- Positive source-part autosave routines remain because they implement an active autosave-link feature; they are not the removed autosave button and must not be deleted.
- CI caught test-contract maintenance issues: historical regression tests in the complete source tree pin the previous package version in Cargo.lock assertions, and the CSS test originally assumed a same-line comment. Revision259 now migrates old version literals across the source/test tree and checks the CSS comment prefix. The actual-target test itself passed; the inherited suite must also pass before packaging.
- CI must pass inherited Revision203–259 tests, frontend production build, Rust unit tests, Windows NSIS packaging and remote EXE size/SHA-256 verification.
"""
write("docs/REVISION259-REGRESSION-LOG.md",topic+"\n")
print("Revision259 applied: actual Library toolbar batch-import button is targeted; full-state regression test and correction logs written.")
