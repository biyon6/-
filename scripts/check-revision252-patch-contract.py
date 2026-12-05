from pathlib import Path

root = Path(__file__).resolve().parents[1]
patch250 = (root / ".github/scripts/patch-revision250-backup-restore-exit-snapshot.py").read_text(encoding="utf-8")
patch251 = (root / ".github/scripts/patch-revision251-manual-backup-merge.py").read_text(encoding="utf-8")
patch252 = (root / ".github/scripts/patch-revision252-trigger-tab-name-part-save.py").read_text(encoding="utf-8")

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

print("Revision252 static contract PASS: backup/restore guards, legacy tab locks across native/frontend/mock paths, title-based part-save defaults, selection preservation, Trigger divider removal, and neutral Library toolbar states.")
