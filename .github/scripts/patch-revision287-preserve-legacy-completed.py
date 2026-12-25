from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()

def read(rel: str) -> str:
    return (root / rel).read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    (root / rel).write_text(content, encoding="utf-8", newline="")

# R286 removed the Completed runtime UI and IPC commands, but the ordinary full-backup
# restore path still cleared every legacy Completed row before re-importing the backup.
# Because this feature no longer has a user-facing manager, there is no reason for a restore
# that is missing an old Completed entry to silently destroy it. Preserve existing rows and
# add only backup rows with IDs not already present; current database rows win on ID conflict.
path = "src-tauri/src/lib.rs"
s = read(path)
delete_clause = ' tx.execute("DELETE FROM completed",[]).map_err(|e|e.to_string())?;'
if delete_clause in s:
    if s.count(delete_clause) != 1:
        raise SystemExit(f"Revision287: expected one Completed-table DELETE, found {s.count(delete_clause)}")
    s = s.replace(delete_clause, "", 1)
elif 'tx.execute("DELETE FROM completed",[]).map_err(|e|e.to_string())?;' in s:
    delete_clause = 'tx.execute("DELETE FROM completed",[]).map_err(|e|e.to_string())?;'
    if s.count(delete_clause) != 1:
        raise SystemExit(f"Revision287: expected one Completed-table DELETE, found {s.count(delete_clause)}")
    s = s.replace(delete_clause, "", 1)
elif 'DELETE FROM completed' in s:
    raise SystemExit("Revision287: unrecognized Completed-table DELETE form")
# All Completed backup rows go through a single compatibility helper with INSERT OR IGNORE.
loop = 'for c in b.completed.iter(){tx.execute("INSERT INTO completed(id,name,positive,negative,trigger_prompt,lora_prompt,updated_at) VALUES(?1,?2,?3,?4,?5,?6,?7)",params![c.id,c.name,c.positive,c.negative,c.trigger,c.lora,c.updated_at]).map_err(|e|e.to_string())?;}'
if loop in s:
    if s.count(loop) != 1:
        raise SystemExit(f"Revision287: expected one legacy Completed import loop, found {s.count(loop)}")
    s = s.replace(loop, "merge_legacy_completed_records(&tx, &b.completed)?;", 1)
elif "merge_legacy_completed_records(&tx, &b.completed)?;" not in s:
    raise SystemExit("Revision287: legacy Completed import loop was not found")

helper = '''fn merge_legacy_completed_records(conn: &Connection, records: &[CompletedPrompt]) -> Result<(), String> {
    for record in records {
        conn.execute(
            "INSERT OR IGNORE INTO completed(id,name,positive,negative,trigger_prompt,lora_prompt,updated_at) VALUES(?1,?2,?3,?4,?5,?6,?7)",
            params![record.id, record.name, record.positive, record.negative, record.trigger, record.lora, record.updated_at],
        ).map_err(|error| error.to_string())?;
    }
    Ok(())
}

'''
anchor = "fn all_completed(conn: &Connection) -> Result<Vec<CompletedPrompt>, String> {"
if "fn merge_legacy_completed_records(" not in s:
    if s.count(anchor) != 1:
        raise SystemExit("Revision287: all_completed helper insertion anchor mismatch")
    s = s.replace(anchor, helper + anchor, 1)
write(path, s)

# Behavioral Rust test: restoration preserves an existing row on an ID conflict and adds a
# legacy row that exists only in the backup. This protects compatibility without restoring UI.
rust_test = '''
#[cfg(test)]
mod legacy_completed_backup_merge_tests {
    use super::{merge_legacy_completed_records, CompletedPrompt};
    use rusqlite::Connection;

    #[test]
    fn restore_preserves_existing_legacy_rows_and_merges_missing_backup_rows() {
        let conn = Connection::open_in_memory().expect("in-memory database");
        conn.execute_batch(
            "CREATE TABLE completed (
                id TEXT PRIMARY KEY NOT NULL,
                name TEXT NOT NULL,
                positive TEXT NOT NULL,
                negative TEXT NOT NULL,
                trigger_prompt TEXT NOT NULL DEFAULT '',
                lora_prompt TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );",
        ).expect("create legacy table");
        conn.execute(
            "INSERT INTO completed(id,name,positive,negative,trigger_prompt,lora_prompt,updated_at)
             VALUES(?1,?2,?3,?4,?5,?6,?7)",
            rusqlite::params!["existing", "Current row", "current text", "", "", "", "2026-12-25"],
        ).expect("seed existing row");

        let backup = vec![
            CompletedPrompt {
                id: "existing".into(),
                name: "Older backup row".into(),
                positive: "older backup text".into(),
                negative: "older negative".into(),
                trigger: "older trigger".into(),
                lora: "older lora".into(),
                updated_at: "2025-01-01".into(),
            },
            CompletedPrompt {
                id: "backup-only".into(),
                name: "Legacy row from backup".into(),
                positive: "backup text".into(),
                negative: "backup negative".into(),
                trigger: String::new(),
                lora: String::new(),
                updated_at: "2025-01-02".into(),
            },
        ];
        merge_legacy_completed_records(&conn, &backup).expect("merge legacy backup rows");

        let preserved: (String, String) = conn.query_row(
            "SELECT name, positive FROM completed WHERE id='existing'",
            [],
            |row| Ok((row.get(0)?, row.get(1)?)),
        ).expect("existing row");
        assert_eq!(preserved, ("Current row".into(), "current text".into()));
        let added: (String, String) = conn.query_row(
            "SELECT name, positive FROM completed WHERE id='backup-only'",
            [],
            |row| Ok((row.get(0)?, row.get(1)?)),
        ).expect("backup-only row");
        assert_eq!(added, ("Legacy row from backup".into(), "backup text".into()));
        let count: i64 = conn.query_row("SELECT COUNT(*) FROM completed", [], |row| row.get(0))
            .expect("row count");
        assert_eq!(count, 2);
    }
}
'''
if "mod legacy_completed_backup_merge_tests" not in s:
    s = s.rstrip() + "\n\n" + rust_test.lstrip()
write(path, s)

# Update the R286 source contract to prevent this data-loss regression from returning.
path = "scripts/check-revision286-completed-removal.mjs"
s = read(path)
retention = """
assert.doesNotMatch(rust, /DELETE FROM completed/, 'general backup restore must not clear legacy Completed records');
assert.match(rust, /fn merge_legacy_completed_records\\(conn: &Connection, records: &\\[CompletedPrompt\\]\\)/, 'legacy records use the compatibility merge helper');
assert.match(rust, /merge_legacy_completed_records\\(&tx, &b\\.completed\\)\\?;/, 'backup restore merges legacy rows without deleting the existing table');
assert.match(rust, /mod legacy_completed_backup_merge_tests/, 'Rust test covers existing-row preservation and backup-only row merging');
"""
marker = "assert.match(rust, /fn get_draft\\(state: State<'_, AppState>\\)/, 'ordinary draft-load IPC must remain');"
if "general backup restore must not clear legacy Completed records" not in s:
    if s.count(marker) != 1:
        raise SystemExit("Revision287: R286 regression contract insertion anchor mismatch")
    s = s.replace(marker, marker + "\n" + retention.strip(), 1)
write(path, s)

# Retained schema and backup serialization are intentional legacy-data compatibility, not a UI.
doc = """# Revision287 — Preserve legacy Completed records during backup restore

Date: 2026-12-25
Base: LotPrompt v0.3.250 / Revision286
Target: LotPrompt v0.3.251 / Revision287

## Root cause
Revision286 removed the user-facing Completed feature and its runtime IPC commands, but the full-backup restore transaction still issued `DELETE FROM completed` before importing the backup. A backup with no legacy Completed rows (or one made before those rows existed) would therefore clear the locally retained archive. The table was kept for backward compatibility, so deleting its contents during ordinary restore contradicted that retention goal.

## Correction
- Remove the Completed-table-wide delete from the general backup restore transaction.
- Route legacy backup rows through `merge_legacy_completed_records`, which uses `INSERT OR IGNORE`.
- Existing local rows win if the same ID is present in both the current DB and backup; missing records found only in an old backup are added.
- Do not restore any Completed UI, search, editing, save, delete, autosave, or IPC runtime paths. The hidden SQLite table and backup serialization stay solely for compatibility.

## Data safety and regression prevention
- Add a Rust behavioral test that seeds a current legacy row, merges a conflicting older backup row and a backup-only row, verifies the current row was not overwritten, verifies the backup-only row was added, and verifies the final row count.
- Add the same contract assertions to Revision286's source regression test.
- This adjustment applies only to the removed legacy Completed table. Current categories, parts, Negative sets, draft restoration, pre-restore safety backup creation, and the normal restore transaction semantics for supported data remain unchanged.
- No old prompt records are age-filtered or automatically deleted.

## Verification
Pending the matching Windows CI run: all inherited Revision203–286 source checks, source redundancy audit, Svelte/Vite production build, Rust unit tests (including the new merge test), NSIS packaging, seeded migration/repeat-startup smoke tests, and public installer read-back/hash verification.

Memory RSS is not claimed below 300 MiB until measured on a representative Windows desktop session. GUI acceptance must still cover all existing window, tab-set, input, backup/restore, Undo/Redo and IME paths.
"""
doc_path = root / "docs/REVISION287_LEGACY_COMPLETED_BACKUP_RETENTION.md"
if not doc_path.exists():
    doc_path.write_text(doc, encoding="utf-8")
elif "Revision287 — Preserve legacy Completed records during backup restore" not in doc_path.read_text(encoding="utf-8"):
    doc_path.write_text(doc, encoding="utf-8")

# Bump app package metadata after R286's fixed patch pipeline so this follow-up is a unique release.
# Touch only the application's own version fields; never mass-replace dependency versions in locks.
replacements = {
    "package.json": [
        ('"version": "0.3.250"', '"version": "0.3.251"'),
    ],
    "package-lock.json": [
        ('"version": "0.3.250"', '"version": "0.3.251"'),
    ],
    "src-tauri/tauri.conf.json": [
        ('"version": "0.3.250"', '"version": "0.3.251"'),
    ],
    "src-tauri/Cargo.toml": [
        ('version = "0.3.250"', 'version = "0.3.251"'),
    ],
}
for rel, pairs in replacements.items():
    text = read(rel)
    for before, after in pairs:
        count = text.count(before)
        if count == 0 and after not in text:
            raise SystemExit(f"Revision287: no application version token found in {rel}")
        if count > 1 and rel in {"package.json", "src-tauri/tauri.conf.json", "src-tauri/Cargo.toml"}:
            raise SystemExit(f"Revision287: unexpected duplicate app version tokens in {rel}")
        if count:
            text = text.replace(before, after)
    write(rel, text)
# Cargo.lock contains many third-party package versions; change only the LotPrompt package stanza.
path = "src-tauri/Cargo.lock"
s = read(path)
pattern = r'(name = "lot-prompt"\nversion = ")0\\.3\\.250(")'
s2, count = re.subn(pattern, r'\g<1>0.3.251\2', s, count=1)
if count == 0 and 'name = "lot-prompt"\nversion = "0.3.251"' not in s:
    raise SystemExit("Revision287: Cargo.lock LotPrompt package version stanza not found")
write(path, s2)

# Bump test literals that validate the app/package version. Do not touch dependency versions.
for rel in [
    "scripts/check-revision204-copy-undo-tab-sets.mjs",
    "scripts/check-revision205-tab-context-copy-rename.mjs",
    "scripts/check-revision206-field-scoped-tab-undo.mjs",
    "scripts/check-revision207-scroll-and-bulk-list-focus.mjs",
    "scripts/check-revision208-display-focus-interval-autoclose.mjs",
    "scripts/check-revision209-unchanged-part-highlights.mjs",
    "scripts/check-revision210-display-presets-library-ui.mjs",
    "scripts/check-revision211-dropdown-create-behavior.mjs",
    "scripts/check-revision212-compact-part-sort-dropdown.mjs",
    "scripts/check-revision213-content-slot-delete-mode.mjs",
    "scripts/check-revision214-preserve-tab-titles-on-part-save.mjs",
    "scripts/check-revision215-tab-rename-editing.mjs",
    "scripts/check-revision216-inline-rename-caret-paste.mjs",
    "scripts/check-revision217-inline-rename-event-guard.mjs",
    "scripts/check-revision218-part-name-outside-click.mjs",
    "scripts/check-revision219-focused-input-font-wheel.mjs",
    "scripts/check-revision220-focused-input-font-wheel-capture.mjs",
    "scripts/check-revision221-focused-input-font-wheel-active-field.mjs",
    "scripts/check-revision222-font-setting-sync-trigger-lora.mjs",
    "scripts/check-revision223-tab-drag-autoscroll-and-bulk-list-stability.mjs",
    "scripts/check-revision224-tab-click-focus-recovery.mjs",
    "scripts/check-revision225-tab-double-click-rename.mjs",
    "scripts/check-revision226-tab-double-click-rename.mjs",
    "scripts/check-revision227-tab-rename-close-state.mjs",
    "scripts/check-revision228-remove-tab-pin-title-width.mjs",
    "scripts/check-revision229-startup-pane-scroll-focus.mjs",
    "scripts/check-revision230-tab-rename-source-caption.mjs",
    "scripts/check-revision231-character-count-tab-labels.mjs",
    "scripts/check-revision232-character-counter-tab-readability.mjs",
    "scripts/check-revision233-tab-drag-popout.mjs",
    "scripts/check-revision234-tab-popout-reliability.mjs",
    "scripts/check-revision236-tab-popout-pointer-wiring.mjs",
    "scripts/check-revision237-tab-popout-window-safety.mjs",
    "scripts/check-revision238-capability-preservation.mjs",
    "scripts/check-revision239-popout-close-titlebar.mjs",
    "scripts/check-revision240-popout-position-insertion-routing.mjs",
    "scripts/check-revision241-backup-restore-persistence.mjs",
    "scripts/check-revision242-safe-backup-restore.mjs",
    "scripts/check-revision243-backup-tabset-authority.mjs",
    "scripts/check-revision244-durable-editor-state.mjs",
    "scripts/check-revision245-complete-backup-restore.mjs",
    "scripts/check-revision246-nonempty-tab-merge.mjs",
    "scripts/check-revision247-restore-and-popout-safety.mjs",
    "scripts/check-revision249-backup-flush-and-undo.mjs",
    "scripts/check-revision250-backup-restore-exit-snapshot.mjs",
    "scripts/check-revision252-trigger-tab-name-part-save.mjs",
    "scripts/check-revision253-neutral-aux-colors.mjs",
    "scripts/check-revision254-pane-hierarchy-startup.mjs",
    "scripts/check-revision255-library-cross-pane-drag-selection.mjs",
    "scripts/check-revision256-toolbar-hover-pane-title.mjs",
    "scripts/check-revision257-bulk-register-background.mjs",
    "scripts/check-revision258-toolbar-target-and-dead-code.mjs",
    "scripts/check-revision259-library-batch-import-button.mjs",
    "scripts/check-revision260-library-batch-import-background.mjs",
    "scripts/check-revision261-window-content-slot-routing.mjs",
    "scripts/check-revision262-titlebar-cursor-and-editor-reopen.mjs",
    "scripts/check-revision263-bulk-list-undo-overwrite-and-search-category-sort.mjs",
    "scripts/check-revision264-search-sort-scroll-and-bulk-copy-result.mjs",
    "scripts/check-revision265-context-menu-and-symbol-color.mjs",
    "scripts/check-revision266-editor-context-menu-lora-text-color.mjs",
    "scripts/check-revision267-all-parts-bulk-replace.mjs",
    "scripts/check-revision267-free-pane-group-resize.mjs",
    "scripts/check-revision268-pane-layout-undo-redo.mjs",
    "scripts/check-revision269-memory-audit.mjs",
    "scripts/check-revision270-memory-audit.mjs",
    "scripts/check-revision270-search-behavior-ime-highlights-layout-mini-resize.mjs",
    "scripts/check-revision271-library-mode-scroll-guard.mjs",
    "scripts/check-revision271-titlebar-search-responsive-mini.mjs",
    "scripts/check-revision272-free-pane-offscreen.mjs",
    "scripts/check-revision272-mini-geometry-persistence.mjs",
    "scripts/check-revision272-pane-zindex-containment.mjs",
    "scripts/check-revision272-search-toggle-drag-region.mjs",
    "scripts/check-revision273-center-pane-and-ctrlw.mjs",
    "scripts/check-revision273-hidden-library-scrollbars.mjs",
    "scripts/check-revision273-memory-regression-audit.mjs",
    "scripts/check-revision273-mini-topmost-state.mjs",
    "scripts/check-revision273-tab-blank-context-menu.mjs",
    "scripts/check-revision275-process-name-preserve-identifier.mjs",
    "scripts/check-revision277-pane-geometry.mjs",
    "scripts/check-revision280-pane-geometry-safety.mjs",
    "scripts/check-revision281-editor-tab-blank-context-menu.mjs",
    "scripts/check-revision281-storage-locked-webview-cache.mjs",
    "scripts/check-revision282-live-cookie-settings-layout.mjs",
    "scripts/check-revision283-rightclick-live-cookie.mjs",
    "scripts/check-revision284-storage-mutable-webview.mjs",
    "scripts/check-revision285-memory-audit.mjs",
    "scripts/check-revision286-completed-removal.mjs",
]:
    p = root / rel
    if not p.exists():
        continue
    text = p.read_text(encoding="utf-8")
    text = text.replace("0.3.250", "0.3.251")
    p.write_text(text, encoding="utf-8", newline="")

print("Revision287 legacy Completed restore now merges safely; application version advanced to 0.3.251.")
