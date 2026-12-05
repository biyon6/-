from pathlib import Path

root = Path(__file__).resolve().parents[1]
patch250 = (root / ".github/scripts/patch-revision250-backup-restore-exit-snapshot.py").read_text(encoding="utf-8")
patch251 = (root / ".github/scripts/patch-revision251-manual-backup-merge.py").read_text(encoding="utf-8")
patch252 = (root / ".github/scripts/patch-revision252-trigger-tab-name-part-save.py").read_text(encoding="utf-8")
patch253 = (root / ".github/scripts/patch-revision253-neutral-aux-colors.py").read_text(encoding="utf-8")
patch254 = (root / ".github/scripts/patch-revision254-pane-hierarchy-startup.py").read_text(encoding="utf-8")
patch255 = (root / ".github/scripts/patch-revision255-library-cross-pane-drag-selection.py").read_text(encoding="utf-8")
patch256 = (root / ".github/scripts/patch-revision256-toolbar-hover-pane-title.py").read_text(encoding="utf-8")

required_250 = [
    'wrong_undo_guard = "revision250UndoInProgress = false;"',
    'editor = editor.replace(wrong_undo_guard, "settingsBackupRestoreInProgress = false;", 1)',
    'Editor Undo does not reset the guard it acquires; refusing to package a no-op Undo button.',
    "if editor.count(wrong_undo_guard) > 1:",
    "assert.ok(!panel.includes('window.confirm')",
    'if(written!==true)throw new Error',
    'RunEvent::Exit',
]
for needle in required_250:
    if needle not in patch250:
        raise SystemExit(f"Revision250 source patch is missing required guard: {needle}")

required_251 = [
    'Editor Undo must not reset an undeclared/different guard',
    'Editor Undo must release the same guard it acquires',
    'the shared SettingsPanel modal must be the only Undo confirmation',
    'Mini-mode Undo must restore content without importing presentation state',
    'Undo must not overwrite the rolling recovery backup file',
    'manual update merges staged snapshots from all windows',
    'native per-slot tab bodies override stale UI mirrors',
    'dark rule targets the actual Library wrapper',
]
for needle in required_251:
    if needle not in patch251:
        raise SystemExit(f"Revision251 regression contract is missing: {needle}")

required_252 = [
    'target.manualNameOverride=false;',
    "assert.ok(!types.includes('namePinned'));",
    'target.name_pinned = false;',
    'promptTabVisibleTitle(positiveTab).trim()',
    "defaultAuxPartSaveName('trigger',triggerTabs,activeTriggerTabId)",
    'border-left: 0 !important;',
    'check:revision252-trigger-tab-name-part-save',
    'Selection-range save continues to use the selected non-empty substring as both default name and saved text.',
]
for needle in required_252:
    if needle not in patch252:
        raise SystemExit(f"Revision252 regression guard is missing: {needle}")

required_253 = [
    'Revision253: use Negative as the neutral visual contract',
    '.aux-fields-row > .lora-section:not(.expanded)',
    '.aux-fields-row > .trigger-section:not(.expanded)',
    'background: #20252d !important;',
    'background: #2a313c !important;',
    'button[aria-label="保管庫で一括登録"]',
    '.app-shell .library-controls button.editor-open',
    'check:revision253-neutral-aux-colors',
    'docs/REVISION253-REGRESSION-LOG.md',
]
for needle in required_253:
    if needle not in patch253:
        raise SystemExit(f"Revision253 palette regression guard is missing: {needle}")

required_254 = [
    'resolvePaneLayoutRestoreSource',
    'paneLayoutStorageKey',
    'defaultPaneLayoutBackupStorageKey',
    'check:revision254-pane-hierarchy-startup',
    'docs/REVISION254-REGRESSION-LOG.md',
    'restorePaneCountModeSelection();',
    'restoreLibraryPaneLayout();',
]
for needle in required_254:
    if needle not in patch254:
        raise SystemExit(f"Revision254 startup hierarchy regression guard is missing: {needle}")

required_255 = [
    'clear cross-pane selections when ordinary marquee starts',
    'beginPartRangeSelection',
    'setPanePartSelection(paneSelectedPartIds, paneId, current, true)',
    'syncSelectedPartIdsFromPanes();',
    'check:revision255-library-cross-pane-drag-selection',
    'docs/REVISION255-REGRESSION-LOG.md',
    'Ctrl/Meta-drag',
]
for needle in required_255:
    if needle not in patch255:
        raise SystemExit(f"Revision255 cross-pane selection regression guard is missing: {needle}")

required_256 = [
    'Revision256: separate Library toolbar base and hover states',
    '.app-shell button.set-panel-import:hover',
    'background: #1e232b !important;',
    'background: #272f3a !important;',
    '.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:hover',
    'background: #272e38 !important;',
    "paneCategoryPathsById[pane.id]?.[paneCategoryPathsById[pane.id].length-1]?.name??'すべてのパーツ'",
    'check:revision256-toolbar-hover-pane-title',
    'docs/REVISION256-REGRESSION-LOG.md',
]
for needle in required_256:
    if needle not in patch256:
        raise SystemExit(f"Revision256 toolbar/pane-title regression guard is missing: {needle}")

print("Revision256 static contract PASS: backup/restore guards, tab names, auxiliary palettes, pane hierarchy restoration, cross-pane selection, toolbar hover states, and reactive pane titles.")
