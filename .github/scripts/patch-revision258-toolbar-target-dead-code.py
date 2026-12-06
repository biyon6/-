# Revision258 validation: patch target is verified against Editor.svelte before changing CSS.
from pathlib import Path
import json, re, sys, tomllib
root=Path(sys.argv[1]); OLD="0.3.224"; NEW="0.3.225"
def read(p):
    f=root/p
    if not f.is_file(): raise RuntimeError(f"Required file missing: {p}")
    return f.read_text(encoding="utf-8")
def write(p,s):
    f=root/p; f.parent.mkdir(parents=True,exist_ok=True); f.write_text(s,encoding="utf-8",newline="\n")
def find_char(s,target,start=0):
    i=start; quote=None; esc=False; comment=False
    while i<len(s):
        c=s[i]; n=s[i+1] if i+1<len(s) else ""
        if comment:
            if c=="*" and n=="/": comment=False; i+=2; continue
            i+=1; continue
        if quote:
            if esc: esc=False
            elif c=="\\": esc=True
            elif c==quote: quote=None
            i+=1; continue
        if c=="/" and n=="*": comment=True; i+=2; continue
        if c in ("'",'"'): quote=c
        elif c==target: return i
        i+=1
    return -1
def close_brace(s,k):
    depth=1; i=k+1; quote=None; esc=False; comment=False
    while i<len(s):
        c=s[i]; n=s[i+1] if i+1<len(s) else ""
        if comment:
            if c=="*" and n=="/": comment=False; i+=2; continue
            i+=1; continue
        if quote:
            if esc: esc=False
            elif c=="\\": esc=True
            elif c==quote: quote=None
            i+=1; continue
        if c=="/" and n=="*": comment=True; i+=2; continue
        if c in ("'",'"'): quote=c
        elif c=="{": depth+=1
        elif c=="}":
            depth-=1
            if depth==0: return i
        i+=1
    raise RuntimeError("Unbalanced CSS braces")
def split_selectors(s):
    out=[]; st=0; par=br=0; quote=None; esc=False; comment=False; i=0
    while i<len(s):
        c=s[i]; n=s[i+1] if i+1<len(s) else ""
        if comment:
            if c=="*" and n=="/": comment=False; i+=2; continue
            i+=1; continue
        if quote:
            if esc: esc=False
            elif c=="\\": esc=True
            elif c==quote: quote=None
            i+=1; continue
        if c=="/" and n=="*": comment=True; i+=2; continue
        if c in ("'",'"'): quote=c
        elif c=="(": par+=1
        elif c==")": par=max(0,par-1)
        elif c=="[": br+=1
        elif c=="]": br=max(0,br-1)
        elif c=="," and not par and not br: out.append(s[st:i].strip()); st=i+1
        i+=1
    if s[st:].strip(): out.append(s[st:].strip())
    return out
def strip_leading_comments(s):
    i=0
    while i<len(s):
        if s[i].isspace(): i+=1; continue
        if s.startswith("/*",i):
            e=s.find("*/",i+2)
            if e<0: raise RuntimeError("Unclosed CSS comment")
            i=e+2; continue
        break
    return s[:i],s[i:]
def obsolete(sel):
    return ".set-panel-import" in sel or re.search(r"\[\s*aria-label\s*=\s*(['\"])保管庫で一括登録\1\s*\]",sel) is not None
def clean_css(css):
    out=[]; pos=0; removed=0
    while pos<len(css):
        op=find_char(css,"{",pos)
        if op<0: out.append(css[pos:]); break
        pre=css[pos:op]; cl=close_brace(css,op); body=css[op+1:cl]
        is_at=re.sub(r"/\*[\s\S]*?\*/","",pre).lstrip().startswith("@")
        if is_at:
            body,n=clean_css(body); removed+=n; out.append(pre+"{"+body+"}")
        else:
            leading,txt=strip_leading_comments(pre); sels=split_selectors(txt)
            drop=[x for x in sels if obsolete(x)]
            if not drop: out.append(pre+"{"+body+"}")
            else:
                removed+=len(drop); kept=[x for x in sels if not obsolete(x)]
                if kept: out.append(leading+",\n".join(kept)+"{"+body+"}")
        pos=cl+1
    return "".join(out),removed

# Confirm and target the actual Editor button; do not assume the Library wrapper.
editor=read("src/lib/Editor.svelte")
button_re=re.compile(r'<button\s+class="set-panel-import"\s+onclick=\{openBulkImportInLibrary\}[^>]*aria-label="保管庫で一括登録"[^>]*>')
if len(button_re.findall(editor))!=1 or '<div class="editor-shell"' not in editor: raise RuntimeError("Actual Editor-side bulk-import button/shell did not match expectations")
if "function openBulkImportInLibrary()" not in editor or "await call('open_main_bulk_import')" not in editor: raise RuntimeError("Bulk-import handler changed; refusing patch")
css,removed=clean_css(read("src/app.css"))
if removed<25: raise RuntimeError(f"Expected duplicate import selectors to consolidate; removed {removed}")
executable=re.sub(r"/\*[\s\S]*?\*/","",css)
if ".set-panel-import" in executable or 'aria-label="保管庫で一括登録"' in executable: raise RuntimeError("Old bulk-import selectors remain")
css += r"""

/* Revision258: global rules for the real Editor-side control (it is inside .editor-shell).
   Keep the fill identical to the dark Library action; retain text/border hover feedback. */
button.set-panel-import,
button.set-panel-import:not(:hover):not(:focus):not(:focus-visible):not(:active) {
  color: #c4ccd8 !important; background: #1e232b !important;
  background-color: #1e232b !important; background-image: none !important;
  border-color: var(--border) !important; box-shadow: none !important;
  filter: none !important; opacity: 1 !important; text-shadow: none !important; transform: none !important;
}
button.set-panel-import:hover,
button.set-panel-import:focus,
button.set-panel-import:focus-visible,
button.set-panel-import:active {
  color: #f3f6fa !important; background: #1e232b !important;
  background-color: #1e232b !important; background-image: none !important;
  border-color: #435164 !important; box-shadow: none !important;
  filter: none !important; opacity: 1 !important; text-shadow: none !important; transform: none !important;
}
"""
write("src/app.css",css.rstrip()+"\n")

# Remove one verified orphan: no runtime imports/usages, and the old two-window helper
# is superseded by the active multi-slot miniControllerPartnerWindow in Editor.svelte.
legacy=root/"src/lib/miniControllerRouting.js"
if not legacy.is_file(): raise RuntimeError("Expected orphan miniControllerRouting.js missing")
for f in (root/"src").rglob("*"):
    if f.is_file() and f!=legacy and f.suffix in (".ts",".js",".svelte"):
        t=f.read_text(encoding="utf-8",errors="ignore")
        if "miniControllerRouting" in t or "miniControllerInsertionTarget" in t: raise RuntimeError(f"Legacy helper still referenced by {f.relative_to(root)}")
if "function miniControllerPartnerWindow(label:PromptEditorWindowLabel):PromptEditorWindowLabel" not in editor: raise RuntimeError("Live multi-slot mini-controller logic missing")
legacy.unlink()

# Markup-aware UI and dead-code regression contract.
test=r'''import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
const read=p=>readFileSync(p,'utf8').replace(/\r\n?/g,'\n');
const pkg=JSON.parse(read('package.json')), css=read('src/app.css'), editor=read('src/lib/Editor.svelte'), library=read('src/lib/Library.svelte');
assert.equal(pkg.version,'0.3.225');
const buttons=editor.match(/<button\s+class="set-panel-import"\s+onclick=\{openBulkImportInLibrary\}[^>]*aria-label="保管庫で一括登録"[^>]*>/g)||[];
assert.equal(buttons.length,1,'actual Editor bulk-import button and click action remain exactly once');
assert.ok(editor.includes('<div class="editor-shell"')&&editor.includes("await call('open_main_bulk_import')"),'actual button shell/handler must remain');
const plain=css.replace(/\/\*[\s\S]*?\*\//g,'');
assert.ok(!plain.includes('aria-label="保管庫で一括登録"'),'obsolete aria-label selectors must be removed');
const rules=[...plain.matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter(([,s])=>s.includes('.set-panel-import'));
assert.equal(rules.length,2,'exactly two canonical rules must replace overlapping legacy overrides');
assert.ok(rules.every(([,s])=>s.trim().split(',').every(x=>x.trim().startsWith('button.set-panel-import'))),'actual control must be targeted globally, not under .app-shell');
assert.ok(!rules.some(([,s])=>s.includes('.app-shell')),'Editor-side target must not require Library wrapper');
const rest=rules.find(([,s])=>s.includes(':not(:hover)'));
const interactive=rules.find(([,s])=>s.includes('button.set-panel-import:hover'));
assert.ok(rest&&interactive,'both idle and interactive rules are required');
for(const [, , d] of [rest,interactive]){
  assert.match(d,/background:\s*#1e232b\s*!important;/); assert.match(d,/background-color:\s*#1e232b\s*!important;/); assert.match(d,/background-image:\s*none\s*!important;/);
  assert.ok(!/background(?:-color)?\s*:\s*(?:#272f3a|#293544|var\(--accent-lime\))/i.test(d),'bright hover fill must not return');
}
assert.ok(interactive[2].includes('border-color: #435164 !important;')&&interactive[2].includes('color: #f3f6fa !important;'),'hover border/text feedback remains');
assert.ok(library.includes('class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"'),'neighboring bulk-add action unchanged');
assert.ok(library.includes('class="subtle-button editor-open" onclick={openPromptEditorWindowFromLibrary} aria-label="入力ウィンドウを開く"'),'window-expand action unchanged');
assert.equal(existsSync('src/lib/miniControllerRouting.js'),false,'unreferenced legacy helper must be removed');
const paths=[]; function walk(dir){for(const e of readdirSync(dir,{withFileTypes:true})){const p=join(dir,e.name);if(e.isDirectory())walk(p);else if(/\.(?:ts|js|svelte)$/.test(e.name))paths.push(p);}}
walk('src');for(const p of paths){const t=read(p);assert.ok(!t.includes('miniControllerInsertionTarget')&&!t.includes('miniControllerRouting.js'),p+' must not reference deleted helper');}
assert.ok(editor.includes('function miniControllerPartnerWindow(label:PromptEditorWindowLabel):PromptEditorWindowLabel'),'live multi-slot window routing remains');
assert.ok(editor.includes("if(label==='editor-3')return 'editor-4';if(label==='editor-4')return 'editor-3'"),'multi-window pairing remains');
console.log('Revision258 PASS: actual Editor-side control target, consistent dark background, preserved hover feedback and neighboring handlers, consolidated styles, and removal of unreferenced helper.');
'''
write("scripts/check-revision258-toolbar-target-and-dead-code.mjs",test)

# Migrate historical regression contracts that previously asserted obsolete CSS selectors.
# These tests keep protecting their original behavior without requiring the dead .app-shell/aria-label selector.
def replace_once(rel, old, new, label):
    content = read(rel)
    count = content.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one old assertion, found {count}")
    write(rel, content.replace(old, new, 1))

replace_once(
    "scripts/check-revision249-backup-flush-and-undo.mjs",
    """for (const selector of [
  'button[aria-label="保管庫で一括登録"]:hover',
  '.editor-open:hover',
  '.backup-restore-undo:hover'
]) assert.ok(css.includes(selector),'missing direct visual-state selector: '+selector);""",
    """for (const selector of [
  '.editor-open:hover',
  '.backup-restore-undo:hover'
]) assert.ok(css.includes(selector),'missing direct visual-state selector: '+selector);
assert.ok(editor.includes('class="set-panel-import"') && css.includes('button.set-panel-import:hover') && css.includes('background: #1e232b !important;'),
  'Revision258 verifies the real Editor bulk-import control and its consistent background');""",
    "Revision249 actual bulk-import target assertion",
)
replace_once(
    "scripts/check-revision250-backup-restore-exit-snapshot.mjs",
    "  '.app-shell button.set-panel-import:hover',",
    "  'button.set-panel-import:hover',",
    "Revision250 actual bulk-import target assertion",
)
replace_once(
    "scripts/check-revision251-manual-backup-merge.mjs",
    "assert.ok(css.includes('button[aria-label=\"保管庫で一括登録\"]:focus-visible'), \"bulk-register control is dark in focused/hover states\");",
    "assert.ok(editor.includes('class=\"set-panel-import\"') && css.includes('button.set-panel-import:focus-visible') && css.includes('background: #1e232b !important;'), \"bulk-register control is dark in focused/hover states through the real Editor selector\");",
    "Revision251 actual bulk-import target assertion",
)

# Preserve the Negative/LoRA/Trigger assertions in the old Revision253 test, but delegate toolbar styling to the DOM-aware contract.
rel = "scripts/check-revision253-neutral-aux-colors.mjs"
t = read(rel)
start_marker = "assert.ok(revision253.includes('button[aria-label=\"保管庫で一括登録\"]'));"
end_marker = "assert.ok(!revision253.includes('.positive-section'), 'keep Positive styling distinct');"
start = t.find(start_marker)
end = t.find(end_marker, start)
if start < 0 or end < start:
    raise RuntimeError("Revision253 obsolete toolbar assertion region could not be located")
end += len(end_marker)
replacement = """// Toolbar styling is asserted against the real Editor control in Revision258.
const executableCss = css.replace(/\/\*[\s\S]*?\*\//g, '');
assert.ok(executableCss.includes('button.set-panel-import:hover'), 'actual Editor-side selector is required');
assert.ok(!executableCss.includes('aria-label="保管庫で一括登録"'), 'obsolete aria-label CSS selectors must remain removed');
assert.ok(!revision253.includes('.positive-section'), 'keep Positive styling distinct');"""
t = t[:start] + replacement + t[end:]
write(rel, t)

# Preserve Revision256's pane-title and input-window expand checks; reference the actual Editor-side button, not a rule scoped to another window.
write("scripts/check-revision256-toolbar-hover-pane-title.mjs", r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read=(p)=>readFileSync(p,'utf8').replace(/\r\n?/g,'\n');
const pkg=JSON.parse(read('package.json'));
const css=read('src/app.css');
const editor=read('src/lib/Editor.svelte');
const library=read('src/lib/Library.svelte');
assert.equal(pkg.version,'0.3.225');
assert.ok(editor.includes('class="set-panel-import"')&&css.includes('button.set-panel-import:hover'), 'bulk-register styling targets the real Editor control');
assert.ok(css.includes('button.set-panel-import:focus-visible')&&css.includes('background: #1e232b !important;'), 'bulk-register remains dark in keyboard focus');
assert.ok(library.includes('onclick={openPromptEditorWindowFromLibrary}'), 'the window-open click action remains unchanged');
assert.ok(library.includes('class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"'), 'the adjacent bulk-add click action remains unchanged');
assert.ok(library.includes('$: paneCategoryPathsById = Object.fromEntries(libraryPanes.map(pane => ['), 'the pane category path remains reactive to loaded categories');
assert.ok(library.includes("paneCategoryPathsById[pane.id]?.[paneCategoryPathsById[pane.id].length-1]?.name??'すべてのパーツ'"), 'pane title reads the active leaf from the reactive category path');
assert.ok(!library.includes("(paneCategory(pane.id)?.name??'すべてのパーツ')"), 'avoid hidden dependency in the pane title template');
assert.ok(library.includes('restorePaneCountModeSelection();\n      restoreLibraryPaneLayout();'), 'mode snapshot restoration order remains intact');
assert.ok(library.includes('resolvePaneLayoutRestoreSource(compactMode,window.localStorage.getItem(paneLayoutStorageKey),window.localStorage.getItem(defaultPaneLayoutBackupStorageKey),window.localStorage.getItem(compactPaneLayoutStorageKey))'), 'active layout source retains priority over stale backup');
console.log('Revision256 compatibility PASS: real bulk-register target, neighboring bulk-add and window-open handlers, and reactive pane-title restore behavior remain guarded.');
''')

# Revision257 describes the historical patch; after Revision258 consolidates CSS, its test must check the current invariant rather than obsolete comments/scopes.
write("scripts/check-revision257-bulk-register-background.mjs", r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read=(p)=>readFileSync(p,'utf8');
const pkg=JSON.parse(read('package.json'));
const css=read('src/app.css');
const plain=css.replace(/\/\*[\s\S]*?\*\//g,'');
const editor=read('src/lib/Editor.svelte');
assert.equal(pkg.version,'0.3.225');
assert.ok(editor.includes('class="set-panel-import"')&&plain.includes('button.set-panel-import:hover'), 'the current component-aware selector replaces the older R257 wrapper assumption');
assert.ok(plain.includes('button.set-panel-import:focus-visible')&&plain.includes('background: #1e232b !important;')&&plain.includes('background-color: #1e232b !important;'), 'bulk-register background must remain dark in active states');
assert.ok(!plain.includes('button[aria-label="保管庫で一括登録"]'), 'deprecated selector is removed after DOM target correction');
assert.ok(pkg.scripts['check:revision258-toolbar-target-and-dead-code'], 'DOM-aware replacement contract must be registered');
console.log('Revision257 compatibility PASS: the historical background requirement is enforced by the actual target rules and the Revision258 contract.');
''')


# Bump metadata, with strict guards against editing an unexpected baseline.
p=json.loads(read("package.json"))
if p.get("version")!=OLD: raise RuntimeError(f"Expected package {OLD}, got {p.get('version')}")
p["version"]=NEW;p.setdefault("scripts",{})["check:revision258-toolbar-target-and-dead-code"]="node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision258-toolbar-target-and-dead-code.mjs"
write("package.json",json.dumps(p,ensure_ascii=False,indent=2)+"\n")
lock=json.loads(read("package-lock.json"))
if lock.get("version")!=OLD: raise RuntimeError("package-lock version mismatch")
lock["version"]=NEW
if isinstance(lock.get("packages"),dict) and isinstance(lock["packages"].get(""),dict): lock["packages"][""]["version"]=NEW
write("package-lock.json",json.dumps(lock,ensure_ascii=False,indent=2)+"\n")
tauri_path="src-tauri/tauri.conf.json"; tauri=json.loads(read(tauri_path))
if tauri.get("version")!=OLD: raise RuntimeError("Tauri version mismatch")
tauri["version"]=NEW;write(tauri_path,json.dumps(tauri,ensure_ascii=False,indent=2)+"\n")
cargo_path="src-tauri/Cargo.toml"; cargo=read(cargo_path); cargo_data=tomllib.loads(cargo); cargo_name=cargo_data.get("package",{}).get("name")
if cargo_data.get("package",{}).get("version")!=OLD: raise RuntimeError("Cargo version mismatch")
cargo,n=re.subn(r'(?m)^(\s*version\s*=\s*")'+re.escape(OLD)+r'("\s*)$',r'\g<1>'+NEW+r'\2',cargo,count=1)
if n!=1: raise RuntimeError("Could not bump Cargo.toml")
write(cargo_path,cargo)
parts=re.split(r'(?m)(?=^\[\[package\]\]\s*$)',read("src-tauri/Cargo.lock")); changed=0
for i,part in enumerate(parts):
    if re.search(r'(?m)^name\s*=\s*"'+re.escape(cargo_name or "")+r'"\s*$',part):
        parts[i],n=re.subn(r'(?m)^version\s*=\s*"'+re.escape(OLD)+r'"\s*$','version = "'+NEW+'"',part,count=1);changed+=n
if changed!=1: raise RuntimeError(f"Expected one Cargo.lock root package version update, got {changed}")
write("src-tauri/Cargo.lock","".join(parts))
for f in (root/"src").rglob("*.svelte"):
    s=f.read_text(encoding="utf-8"); t=s.replace(OLD,NEW)
    if s!=t: write(f.relative_to(root).as_posix(),t)
for f in (root/"scripts").glob("*.mjs"):
    s=f.read_text(encoding="utf-8"); t=s.replace(OLD,NEW)
    t=re.sub(r'0(\\*)\.3(\\*)\.224',lambda m:"0"+m.group(1)+".3"+m.group(2)+".225",t)
    if s!=t: write(f.relative_to(root).as_posix(),t)

change="""## v0.3.225 — Revision258: fix the actual bulk-import target and remove stale code
- Lock the actual Editor-side button.set-panel-import background to #1e232b for rest, hover, focus, and active states. Foreground/border hover feedback remains.
- Remove duplicate/contradictory selector arms for the control; preserve styles for unrelated controls and leave the neighboring 一括追加 and input-window expand actions unchanged.
- Delete the verified unreferenced src/lib/miniControllerRouting.js; the active multi-slot miniControllerPartnerWindow implementation remains.
- Root cause: previous CSS was scoped under .app-shell, but the actual button lives inside .editor-shell. Previous tests checked CSS text, not whether it matched the rendered control. The new test verifies both DOM markup and selector targeting.
- The first Revision258 CI run revealed six inherited tests that still required the obsolete selectors or expected the old CSS blocks to remain last. Revision258 migrates only those visual assertions to the actual DOM target while preserving their unrelated backup/restore, field-color, neighboring-control and startup-title checks.
- Prevention: check:revision258-toolbar-target-and-dead-code covers button/action identity, uniform background, retained text/border hover response, unchanged neighboring handlers, CSS consolidation, and dead-code removal. Run inherited Revision203–258 tests, production build, Rust tests and remote installer size/SHA-256 comparison before publishing.
- CI migration finding: the initial Revision258 run exposed six historical test assertions that pinned old .app-shell/aria-label selector text or required Revision256/257 CSS blocks to remain the final CSS rules. Those assertions are updated to verify the real Editor-side selector, and tests retain their original non-toolbar checks. The DOM-aware Revision258 contract is the authoritative target/background/dead-code regression test.

"""
changelog=read("CHANGELOG.md")
if "Revision258: fix the actual bulk-import target" in changelog: raise RuntimeError("Revision258 CHANGELOG exists already")
write("CHANGELOG.md",change+"\n"+changelog)
log="""# LotPrompt Revision258 regression log — bulk-import targeting and dead-code audit

## Root cause
The visible 保管庫・一括登録 button is button.set-panel-import inside Editor.svelte / .editor-shell. Several prior overrides incorrectly required .app-shell, and tests asserted stylesheet strings without checking that selectors matched the actual element. The CSS also accumulated contradictory/duplicate .set-panel-import rules.

## Fix
All old selector arms for .set-panel-import and the stale aria-label selector are removed while unrelated selectors/declarations remain. Exactly two global button.set-panel-import rules keep background/background-color at #1e232b in rest/hover/focus/active states; border/text still respond to hover. Neighboring 一括追加 and window-expand handlers are unchanged.

## Dead-code audit
src/lib/miniControllerRouting.js was not imported or referenced from runtime source and only implemented obsolete first-pair routing; Editor.svelte's live miniControllerPartnerWindow handles the current multi-slot layout. The orphan file was deleted. Active autosave, tabs, backup/restore, selection, and window logic are unchanged.

## Prevention
check:revision258-toolbar-target-and-dead-code binds test assertions to the real button markup and action, validates both canonical CSS rules and adjacent actions, and confirms the dead helper is absent with live multi-slot logic retained. Never accept a style fix based only on selector text; verify real DOM ownership and test regressions before release.
"""
write("docs/REVISION258-REGRESSION-LOG.md",log+"\n")
oldlog=read("docs/REVISION257-REGRESSION-LOG.md")
add="""\n\n## Revision258 correction — actual control target\n
Revision257's CSS scope was wrong for the actual button: 保管庫・一括登録 is button.set-panel-import under .editor-shell, not .app-shell. Prior tests checked CSS strings but not selector-to-markup matching. Revision258 consolidates duplicate rules into two global selectors and adds markup-aware regression assertions. It also removes the unreferenced old miniControllerRouting.js helper; the active multi-slot partner-window function remains.
"""
if "Revision258 correction — actual control target" in oldlog: raise RuntimeError("Revision258 note already exists")
write("docs/REVISION257-REGRESSION-LOG.md",oldlog.rstrip()+add+"\n")
print(f"Revision258 applied: actual Editor-side CSS target fixed; consolidated {removed} stale selector arms; deleted orphan miniControllerRouting.js; test and notes added.")
