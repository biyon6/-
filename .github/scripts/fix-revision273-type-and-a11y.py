# Release workflow now applies verified Revision274-276 migration, executable identity and input context-menu patch after this unchanged Revision273 fixup.
#!/usr/bin/env python3
"""Revision273 follow-up: close strict Svelte typing and accessibility findings without changing runtime behavior."""
from pathlib import Path
import json, sys

root=Path(sys.argv[1]).resolve()

def once(rel, old, new, label):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    n=s.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected exactly one source anchor, got {n}")
    p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")

defaults="editor:false,'editor-right':false,'editor-3':false,'editor-4':false,'editor-5':false,'editor-6':false,'editor-7':false,'editor-8':false,'editor-9':false"
once("src/lib/backend.ts",
    "d.settings.miniAlwaysOnTop={...(d.settings.miniAlwaysOnTop??{}),[windowLabel]:Boolean(args.alwaysOnTop)};",
    "d.settings.miniAlwaysOnTop={" + defaults + ",...(d.settings.miniAlwaysOnTop??{}),[windowLabel]:Boolean(args.alwaysOnTop)};",
    "backend Mini pin record completeness")
once("src/lib/Editor.svelte",
    "miniAlwaysOnTop:{...(settings.miniAlwaysOnTop??{}),[physicalWindowLabel]:next}",
    "miniAlwaysOnTop:{" + defaults + ",...(settings.miniAlwaysOnTop??{}),[physicalWindowLabel]:next}",
    "Editor Mini pin record completeness")

groups = [
    ('src/lib/Editor.svelte','<div class="tab-control-group positive-tab-controls" oncontextmenu=', '<div class="tab-control-group positive-tab-controls" role="group" aria-label="Positiveタブ操作" oncontextmenu='),
    ('src/lib/Editor.svelte','<div class="tab-control-group negative-tab-controls" oncontextmenu=', '<div class="tab-control-group negative-tab-controls" role="group" aria-label="Negativeタブ操作" oncontextmenu='),
    ('src/lib/Editor.svelte','<div class="tab-control-group trigger-tab-controls" oncontextmenu=', '<div class="tab-control-group trigger-tab-controls" role="group" aria-label="トリガータブ操作" oncontextmenu='),
    ('src/lib/Library.svelte','<div class="library-controls" oncontextmenu={suppressNativeLibraryBlankContextMenu}', '<div class="library-controls" role="group" aria-label="保管庫表示切替" oncontextmenu={suppressNativeLibraryBlankContextMenu}')
]
for rel,old,new in groups:
    once(rel,old,new,f"{rel} accessible context-menu guard")

memory_rel="scripts/check-revision273-memory-regression-audit.mjs"
memory_path=root/memory_rel
memory=memory_path.read_text(encoding="utf-8")
old_memory="assert.ok(editor.includes('miniAlwaysOnTop:{...(settings.miniAlwaysOnTop??{}),[physicalWindowLabel]:next}'));"
new_memory="""assert.ok(editor.includes("miniAlwaysOnTop:{editor:false,'editor-right':false,'editor-3':false,'editor-4':false,'editor-5':false,'editor-6':false,'editor-7':false,'editor-8':false,'editor-9':false,...(settings.miniAlwaysOnTop??{}),[physicalWindowLabel]:next}"));"""
if memory.count(old_memory)!=1:
    raise RuntimeError(f"update Mini pin memory audit: expected one old contract, got {memory.count(old_memory)}")
memory_path.write_text(memory.replace(old_memory,new_memory,1),encoding="utf-8",newline="\n")

test_rel="scripts/check-revision273-tab-blank-context-menu.mjs"
test_path=root/test_rel
test=test_path.read_text(encoding="utf-8")
test_lines=test.splitlines()
matching=[i for i,line in enumerate(test_lines) if "library.includes(" in line and "suppressNativeLibraryBlankContextMenu" in line and "library-controls" in line]
if len(matching)!=1:
    raise RuntimeError(f"update Library context-menu regression assertion: expected one anchor, got {len(matching)}")
test_lines[matching[0]]='assert.ok(/<div class="library-controls"[^>]*role="group"[^>]*oncontextmenu=\\{suppressNativeLibraryBlankContextMenu\\}/.test(library));'
test_path.write_text("\n".join(test_lines)+"\n",encoding="utf-8",newline="\n")

test_new="""import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(p, 'utf8');
const backend = read('src/lib/backend.ts');
const editor = read('src/lib/Editor.svelte');
const library = read('src/lib/Library.svelte');
assert.match(backend, /miniAlwaysOnTop=\\{editor:false,'editor-right':false,'editor-3':false,'editor-4':false,'editor-5':false,'editor-6':false,'editor-7':false,'editor-8':false,'editor-9':false,\\.\\.\\.\\(d\\.settings\\.miniAlwaysOnTop\\?\\?\\{\\}\\),\\[windowLabel\\]:Boolean\\(args\\.alwaysOnTop\\)\\}/, 'mock Mini pin writes keep every physical-window key');
assert.match(editor, /miniAlwaysOnTop:\\{editor:false,'editor-right':false,'editor-3':false,'editor-4':false,'editor-5':false,'editor-6':false,'editor-7':false,'editor-8':false,'editor-9':false,\\.\\.\\.\\(settings\\.miniAlwaysOnTop\\?\\?\\{\\}\\),\\[physicalWindowLabel\\]:next\\}/, 'UI Mini pin writes keep every physical-window key');
for (const [source, selector, label] of [
  [editor, 'positive-tab-controls', 'Positive tab control group'],
  [editor, 'negative-tab-controls', 'Negative tab control group'],
  [editor, 'trigger-tab-controls', 'Trigger tab control group'],
]) {
  const needle = 'class="tab-control-group ' + selector + '"';
  const at = source.indexOf(needle);
  assert.notEqual(at, -1, label + ' exists');
  const tag = source.slice(at, source.indexOf('>', at) + 1);
  assert.match(tag, /role="group"/, label + ' has an ARIA role');
  assert.match(tag, /oncontextmenu=/, label + ' retains blank-space suppression');
}
assert.match(library, /<div class="library-controls"[^>]*role="group"[^>]*oncontextmenu=\\{suppressNativeLibraryBlankContextMenu\\}/, 'Library controls have a role and retain blank-space suppression');
console.log('Revision273 strict Mini-pin typing and context-menu ARIA roles verified.');
"""
new_path=root/"scripts/check-revision273-pin-types-a11y.mjs"
if new_path.exists():
    raise RuntimeError("new regression test unexpectedly already exists")
new_path.write_text(test_new,encoding="utf-8",newline="\n")
pkg_path=root/"package.json"
pkg=json.loads(pkg_path.read_text(encoding="utf-8"))
scripts=pkg["scripts"]
name="check:revision273-pin-types-a11y"
if name in scripts: raise RuntimeError("new regression check already registered")
scripts[name]="node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision273-pin-types-a11y.mjs"
pkg_path.write_text(json.dumps(pkg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")

doc_path=root/"docs/REVISION273-REGRESSION-LOG.md"
doc=doc_path.read_text(encoding="utf-8")
doc += """
## Build-time type/accessibility findings and prevention

- Strict CI svelte-check with fail-on-warnings found two type errors because the Mini-only pin map was written with a partial spread, leaving all Record<PromptEditorWindowLabel, boolean> keys unguaranteed in the mock backend and Editor settings update. Initialize all nine existing physical-window keys to false before merging saved state and the changed key. This preserves the typed schema and existing per-window behavior.
- The memory regression audit itself contained an old literal assertion for the Mini-pin update object. Its assertion was updated to require the complete per-window map, preserving the memory audit instead of dropping the test.
- The same build found four accessibility warnings on the four blank-area context-menu guards. Add role=group plus a Japanese accessible label to the Positive, Negative, Trigger and Library control groups. The runtime guard remains scoped to blank areas and continues to preserve custom tab menus and input context menus.
- Preserve and update the existing context-menu regression assertion, and add check:revision273-pin-types-a11y to verify full map initialization and all four ARIA roles. Do not weaken the build's fail-on-warnings requirement.
- The first build failure was due to a missing base version marker in the generated manifest. Seed the base-version marker before the Revision273 patch; the workflow regenerates the final hash-complete manifest afterward.
"""
doc_path.write_text(doc,encoding="utf-8",newline="\n")
print("Revision273 build-contract fixups and additional regression test installed.")
