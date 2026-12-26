from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def write(rel, value):
    (root / rel).write_text(value, encoding="utf-8", newline="")

def replace_once(rel, old, new, label):
    path = root / rel
    source = path.read_text(encoding="utf-8")
    n = source.count(old)
    if n != 1:
        raise SystemExit(f"R289 regression migration: {rel}: {label}: expected one anchor, found {n}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8", newline="")

# Revise historical source-contract checks to test current safety/UX behavior instead of
# re-requiring the obsolete LoRA-row "Library management" control removed by R289.
replace_once(
    "scripts/check-revision213-content-slot-delete-mode.mjs",
    r"assert.match(editor, /if\(isDeletedContentSlotLabel\(activeWindowLabel\)\)return;/);",
    r"assert.match(editor, /function writePrivateEditorStateFor\(label:PromptContentSlotLabel,value:PrivateEditorState,advanceRevision=true\):string\{\s*if\(isDeletedContentSlotLabel\(label\)\)return JSON\.stringify\(value\);/);",
    "deleted content-slot persistence guard",
)
replace_once(
    "scripts/check-revision244-durable-editor-state.mjs",
    "call('save_editor_private_state',{contentWindowLabel:activeWindowLabel,privateStateJson:privateStateJson!})",
    "queuePrivateEditorStateSave(activeWindowLabel,privateStateJson!)",
    "per-slot queued durable save",
)
replace_once(
    "scripts/check-revision244-durable-editor-state.mjs",
    "await call('save_editor_private_state',{contentWindowLabel:activeWindowLabel,privateStateJson:privateState})",
    "await queuePrivateEditorStateSave(activeWindowLabel,JSON.stringify(readPrivateEditorState()),true)",
    "explicit restore persistence",
)
replace_once(
    "scripts/check-revision245-complete-backup-restore.mjs",
    "assert.ok(editor.includes('if(hadImportedTitles&&titlesRestored)delete (value as PrivateEditorState'));",
    r"assert.match(editor, /if\(hadImportedTitles&&titlesRestored\)\{\s*delete \(value as PrivateEditorState/);",
    "block-based imported title reconciliation",
)
replace_once(
    "scripts/check-revision245-complete-backup-restore.mjs",
    "void call('save_editor_private_state',{contentWindowLabel:label,privateStateJson:normalizedRaw})",
    "void queuePrivateEditorStateSave(label,normalizedRaw)",
    "serialized title reconciliation save",
)

common_remove = """assert.ok(!editor.includes('set-panel-import') && !editor.includes('openBulkImportInLibrary'), 'do not add a Library management/import button to the LoRA input row');
assert.ok(library.includes('class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"'), 'Library bulk import stays available independently');"""
replace_once(
    "scripts/check-revision247-restore-and-popout-safety.mjs",
    """assert.ok(editor.includes('aria-label="保管庫で一括登録"'),'confirm the bulk-import control has not silently changed');
assert.ok(editor.includes('class="set-panel-import"'),'restore dark background for the reported bulk-import control');""",
    common_remove,
    "remove unrequested Editor-side import CTA expectation",
)
replace_once(
    "scripts/check-revision247-restore-and-popout-safety.mjs",
    "for(const selector of ['.set-panel-import:hover','.set-panel-import:focus','.library-controls .editor-open:hover','.library-controls .editor-open:focus-visible'])",
    "for(const selector of ['.library-controls .editor-open:hover','.library-controls .editor-open:focus-visible'])",
    "only retain selectors for extant Library controls",
)
replace_once(
    "scripts/check-revision249-backup-flush-and-undo.mjs",
    """assert.ok(editor.includes('class="set-panel-import"'));""",
    """assert.ok(!editor.includes('set-panel-import') && !editor.includes('openBulkImportInLibrary'), 'LoRA input must not gain a Library-management button');""",
    "no unrequested Editor control",
)
replace_once(
    "scripts/check-revision249-backup-flush-and-undo.mjs",
    """assert.ok(editor.includes('class="set-panel-import"') && css.includes('button.set-panel-import:hover') && css.includes('background: #1e232b !important;'),""",
    """assert.ok(!editor.includes('set-panel-import') && library.includes('class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"') && css.includes('button.batch-import-trigger:hover'),""",
    "Library control remains distinct",
)
replace_once(
    "scripts/check-revision250-backup-restore-exit-snapshot.mjs",
    "  'button.set-panel-import:hover',\n",
    "",
    "remove retired Editor button from neutral-state list",
)
replace_once(
    "scripts/check-revision250-backup-restore-exit-snapshot.mjs",
    """assert.ok(!editor.includes("subscribe('backup-restored'"));""",
    """assert.ok(!editor.includes("subscribe('backup-restored'"));
assert.ok(!editor.includes('set-panel-import') && !editor.includes('openBulkImportInLibrary'), 'no unrequested LoRA-row management button');
assert.ok(library.includes('class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"'), 'Library bulk-import remains a separate control');""",
    "assert removal of unrequested control",
)
replace_once(
    "scripts/check-revision251-manual-backup-merge.mjs",
    """assert.ok(editor.includes('class="set-panel-import"') && css.includes('button.set-panel-import:focus-visible') && css.includes('background: #1e232b !important;'), "bulk-register control is dark in focused/hover states through the real Editor selector");""",
    """assert.ok(!editor.includes('set-panel-import') && !editor.includes('openBulkImportInLibrary'), 'Editor LoRA row contains no unrequested Library management control');
assert.ok(library.includes('class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"') && css.includes('button.batch-import-trigger:focus-visible'), 'Library bulk-import remains a separate control with its own focus styling');""",
    "R251 control expectations",
)
replace_once(
    "scripts/check-revision252-trigger-tab-name-part-save.mjs",
    "assert.ok(css.includes('button.set-panel-import:hover'));",
    """assert.ok(!editor.includes('set-panel-import') && !css.includes('button.set-panel-import:hover'));
assert.ok(css.includes('button.batch-import-trigger:hover'), 'the separate Library bulk-import control retains its hover feedback');""",
    "R252 extra CTA expectation",
)
replace_once(
    "scripts/check-revision253-neutral-aux-colors.mjs",
    "assert.ok(executableCss.includes('button.set-panel-import:hover'), 'actual Editor-side selector is required');",
    """assert.ok(!executableCss.includes('button.set-panel-import') && !read('src/lib/Editor.svelte').includes('set-panel-import'), 'do not reintroduce the unrequested Editor LoRA-row CTA');
assert.ok(executableCss.includes('button.batch-import-trigger:hover'), 'the independent Library import button retains its interaction styling');""",
    "R253 selector expectation",
)
replace_once(
    "scripts/check-revision256-toolbar-hover-pane-title.mjs",
    """assert.ok(editor.includes('class="set-panel-import"')&&css.includes('button.set-panel-import:hover'), 'bulk-register styling targets the real Editor control');
assert.ok(css.includes('button.set-panel-import:focus-visible')&&css.includes('background: #1e232b !important;'), 'bulk-register remains dark in keyboard focus');""",
    """assert.ok(!editor.includes('set-panel-import') && !editor.includes('openBulkImportInLibrary'), 'the Editor LoRA row must not add a Library management button');
assert.ok(css.includes('button.batch-import-trigger:hover') && css.includes('button.batch-import-trigger:focus-visible'), 'the separate Library bulk import retains its hover/focus styling');""",
    "R256 control expectation",
)
replace_once(
    "scripts/check-revision257-bulk-register-background.mjs",
    """assert.ok(editor.includes('class="set-panel-import"')&&plain.includes('button.set-panel-import:hover'), 'the current component-aware selector replaces the older R257 wrapper assumption');
assert.ok(plain.includes('button.set-panel-import:focus-visible')&&plain.includes('background: #1e232b !important;')&&plain.includes('background-color: #1e232b !important;'), 'bulk-register background must remain dark in active states');""",
    """assert.ok(!editor.includes('set-panel-import') && !editor.includes('openBulkImportInLibrary'), 'the LoRA row contains no unrequested bulk-management CTA');
assert.ok(plain.includes('button.batch-import-trigger:hover') && plain.includes('button.batch-import-trigger:focus-visible'), 'the independent Library bulk-import button retains its state styling');""",
    "R257 control expectation",
)
replace_once(
    "scripts/check-revision258-toolbar-target-and-dead-code.mjs",
    """const buttons=editor.match(/<button\\s+class="set-panel-import"\\s+onclick=\\{openBulkImportInLibrary\\}[^>]*aria-label="保管庫で一括登録"[^>]*>/g)||[];
assert.equal(buttons.length,1,'actual Editor bulk-import button and click action remain exactly once');
assert.ok(editor.includes('<div class="editor-shell"')&&editor.includes("await call('open_main_bulk_import')"),'actual button shell/handler must remain');""",
    """assert.ok(!editor.includes('set-panel-import') && !editor.includes('openBulkImportInLibrary') && !editor.includes('aria-label="保管庫で一括登録"'), 'the unrequested LoRA-row CTA must be absent');
assert.ok(library.includes('class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"'), 'the separate Library bulk-import flow remains available');""",
    "R258 DOM control contract",
)
replace_once(
    "scripts/check-revision258-toolbar-target-and-dead-code.mjs",
    """const rules=[...plain.matchAll(/([^{}]+)\\{([^{}]*)\\}/g)].filter(([,s])=>s.includes('.set-panel-import'));
assert.equal(rules.length,2,'exactly two canonical rules must replace overlapping legacy overrides');
assert.ok(rules.every(([,s])=>s.trim().split(',').every(x=>x.trim().startsWith('button.set-panel-import'))),'actual control must be targeted globally, not under .app-shell');
assert.ok(!rules.some(([,s])=>s.includes('.app-shell')),'Editor-side target must not require Library wrapper');
const rest=rules.find(([,s])=>s.includes(':not(:hover)'));
const interactive=rules.find(([,s])=>s.includes('button.set-panel-import:hover'));
assert.ok(rest&&interactive,'both idle and interactive rules are required');
for(const [, , d] of [rest,interactive]){
  assert.match(d,/background:\\s*#1e232b\\s*!important;/); assert.match(d,/background-color:\\s*#1e232b\\s*!important;/); assert.match(d,/background-image:\\s*none\\s*!important;/);
  assert.ok(!/background(?:-color)?\\s*:\\s*(?:#272f3a|#293544|var\\(--accent-lime\\))/i.test(d),'bright hover fill must not return');
}
assert.ok(interactive[2].includes('border-color: #435164 !important;')&&interactive[2].includes('color: #f3f6fa !important;'),'hover border/text feedback remains');""",
    """assert.equal((plain.match(/\\.set-panel-import/g)||[]).length,0, 'removed Editor CTA must not have residual CSS');
assert.ok(plain.includes('button.batch-import-trigger:hover') && plain.includes('button.batch-import-trigger:focus-visible'), 'the separate Library button owns its hover/focus rules');""",
    "R258 residual CSS contract",
)
replace_once(
    "scripts/check-revision259-library-batch-import-button.mjs",
    """assert.ok(editor.includes('onclick={openBulkImportInLibrary}')&&editor.includes('aria-label="保管庫で一括登録"'),'separate Editor-side completed-set import action remains intact');""",
    """assert.ok(!editor.includes('openBulkImportInLibrary') && !editor.includes('set-panel-import'), 'no unrequested Editor LoRA-row import CTA is present');""",
    "R259 explicit no-extra-CTA contract",
)
replace_once(
    "scripts/check-revision260-library-batch-import-background.mjs",
    """assert.ok(editor.includes('onclick={openBulkImportInLibrary}')&&editor.includes('aria-label="保管庫で一括登録"'),'separate Editor-side import control remains intact');""",
    """assert.ok(!editor.includes('openBulkImportInLibrary') && !editor.includes('set-panel-import'), 'no unrequested Editor LoRA-row import control is present');""",
    "R260 explicit no-extra-CTA contract",
)
replace_once(
    "scripts/check-revision265-pane-context-menu-and-symbol-color.mjs",
    """assert.match(field, /class:symbol-color-active=\\{!!validPromptSymbolColor\\}/);""",
    """assert.match(field, /class:symbol-color-active=\\{!!validPromptSymbolColor\\s*&&\\s*currentEnd\\s*<=\\s*currentStart\\}/, 'symbol overlay is disabled while a text range is selected');""",
    "PromptField selection paint contract",
)
replace_once(
    "scripts/check-revision265-pane-context-menu-and-symbol-color.mjs",
    """assert.match(field, /class:prompt-symbol=\\{!!validPromptSymbolColor&&segment\\.symbol\\}/);""",
    """assert.match(field, /class:prompt-symbol=\\{!!validPromptSymbolColor\\s*&&\\s*currentEnd\\s*<=\\s*currentStart\\s*&&\\s*segment\\.symbol\\}/);""",
    "PromptField overlay segment contract",
)
replace_once(
    "scripts/check-revision265-pane-context-menu-and-symbol-color.mjs",
    """assert.match(editor, /class:symbol-color-active=\\{!!effectivePromptSymbolColor\\}/);""",
    """assert.match(editor, /class:symbol-color-active=\\{!!effectivePromptSymbolColor\\s*&&\\s*!loraHasTextSelection\\}/, 'LoRA uses native glyph painting during selection');""",
    "LoRA selection paint contract",
)
replace_once(
    "scripts/check-revision265-pane-context-menu-and-symbol-color.mjs",
    """assert.match(editor, /onscroll=\\{syncLoraSymbolOverlay\\}/);""",
    """assert.match(editor, /onscroll=\\{syncLoraSymbolOverlay\\}/);
assert.match(editor, /function syncLoraTextSelection\\(\\)[\\s\\S]*?publishPromptInsertionSelection\\('lora'\\)/, 'selection handler preserves LoRA insertion routing');""",
    "LoRA selection event contract",
)
replace_once(
    "scripts/check-revision278-lora-insertion-routing.mjs",
    """assert.match(editor,/onselect=\\{\\(\\)=>void publishPromptInsertionSelection\\('lora'\\)\\}/);""",
    """assert.match(editor,/onselect=\\{syncLoraTextSelection\\}/);
assert.match(editor,/function syncLoraTextSelection\\(\\)[\\s\\S]*?publishPromptInsertionSelection\\('lora'\\)/);""",
    "LoRA onselect routing",
)

# Apply the width fix at the very end of app.css. R288 left a later .prompt-field-heading flex-grow
# rule that overrode its earlier content-sized rule and pushed + to the far right.
css_path = root / "src/app.css"
css = css_path.read_text(encoding="utf-8")
marker = "/* Revision289: final input tab width and + placement override (must remain last). */"
final_rules = """
/* Revision289: final input tab width and + placement override (must remain last). */
.field-heading > .tab-control-group,
.trigger-heading > .trigger-tab-controls,
.prompt-field-heading > .tab-control-group {
  flex: 0 1 auto !important;
  width: auto !important;
  max-width: calc(100% - 190px) !important;
  min-width: 0 !important;
  gap: 6px !important;
}
.field-heading > .tab-control-group > .prompt-tab-strip,
.trigger-heading > .trigger-tab-controls > .prompt-tab-strip,
.prompt-field-heading > .tab-control-group > .prompt-tab-strip {
  flex: 0 1 auto !important;
  width: max-content !important;
  max-width: calc(100% - 40px) !important;
  min-width: 0 !important;
  overflow-x: auto !important;
}
.field-heading > .tab-control-group > .pinned-tab-add,
.trigger-heading > .trigger-tab-controls > .pinned-tab-add {
  flex: 0 0 34px !important;
  margin: 0 !important;
}
.field-heading > .field-actions,
.prompt-field-heading > .field-actions,
.trigger-heading > .trigger-field-actions {
  margin-left: auto !important;
  flex: 0 0 auto !important;
}
"""
css = css.replace(marker, "").rstrip() + "\n\n" + final_rules.strip() + "\n"
css_path.write_text(css, encoding="utf-8", newline="")

# Assert the true last, more-specific rule so another earlier declaration cannot silently win.
replace_once(
    "scripts/check-revision288-input-tab-layout.mjs",
    """assert.match(css, /@media\\s*\\(max-width:\\s*700px\\)\\s*\\{[\\s\\S]*?\\.field-heading\\s+\\{\\s*flex-wrap:\\s*nowrap\\s*!important/s,
  'narrow input headings stay in one horizontal row');""",
    """assert.match(css, /@media\\s*\\(max-width:\\s*700px\\)\\s*\\{[\\s\\S]*?\\.field-heading\\s+\\{\\s*flex-wrap:\\s*nowrap\\s*!important/s,
  'narrow input headings stay in one horizontal row');
const lateGroup = [...css.matchAll(/\\.prompt-field-heading\\s*>\\s*\\.tab-control-group\\s*\\{([^}]*)\\}/g)].at(-1)?.[1] ?? '';
assert.match(lateGroup, /flex:\\s*0\\s+1\\s+auto\\s*!important/, 'the final override must beat the older flex-grow rule');
assert.match(lateGroup, /width:\\s*auto\\s*!important/);
const lateStrip = [...css.matchAll(/\\.prompt-field-heading\\s*>\\s*\\.tab-control-group\\s*>\\s*\\.prompt-tab-strip\\s*\\{([^}]*)\\}/g)].at(-1)?.[1] ?? '';
assert.match(lateStrip, /width:\\s*max-content\\s*!important/);
assert.match(lateStrip, /overflow-x:\\s*auto\\s*!important/);
assert.ok(!editor.includes('set-panel-import') && !editor.includes('openBulkImportInLibrary'), 'no unrequested LoRA-row CTA');
assert.ok(library.includes('class="subtle-button compact batch-import-trigger" onclick={()=>bulkImportOpen=true} aria-label="一括追加"'), 'Library bulk-import remains separate');""",
    "late specific CSS override regression contract",
)
replace_once(
    "scripts/check-revision289-input-layout-selection-data-guard.mjs",
    "assert.doesNotMatch(editor, /privateEditorStateContentScore/, 'content length is not a recency marker');",
    """assert.doesNotMatch(editor, /privateEditorStateContentScore/, 'content length is not a recency marker');
assert.doesNotMatch(editor, /set-panel-import|openBulkImportInLibrary/, 'no unrequested LoRA management button is allowed');
assert.match(css, /Revision289: final input tab width and \\+ placement override \\(must remain last\\)/, 'explicit final layout override exists');""",
    "R289 UI/data safety assertions",
)

print("R289 contract migration and final CSS fix applied: original + placement, no extra LoRA CTA, stable selection painting, and queued/stale-write guards.")
