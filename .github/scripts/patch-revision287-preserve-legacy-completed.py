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
assert.doesNotMatch(rust, /DELETE FROM completed["']\s*,\s*\[\]/, 'general backup restore must not clear the legacy Completed table');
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

# Update the pre-existing R286 contract: preserving legacy rows no longer imports with a raw loop.
old_import_assert = "assert.match(rust, /for c in b\\.completed\\.iter\\(\\)/);"
new_import_assert = "assert.match(rust, /merge_legacy_completed_records\\(&tx, &b\\.completed\\)\\?/);"
if old_import_assert in s:
    if s.count(old_import_assert) != 1: raise SystemExit("Revision287: old Completed import assertion appears more than once")
    s = s.replace(old_import_assert, new_import_assert, 1)
elif new_import_assert not in s:
    raise SystemExit("Revision287: old R286 Completed import assertion was not found")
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
old_stanza = 'name = "prompt-studio"\nversion = "0.3.250"'
new_stanza = 'name = "prompt-studio"\nversion = "0.3.251"'
if old_stanza in s:
    if s.count(old_stanza) != 1:
        raise SystemExit("Revision287: unexpected duplicate LotPrompt package stanzas in Cargo.lock")
    s = s.replace(old_stanza, new_stanza, 1)
elif new_stanza not in s:
    raise SystemExit("Revision287: Cargo.lock LotPrompt package version stanza not found")
write(path, s)

# Update only the app-version assertions in the source regression scripts, then source comments
# and the preceding R286 note. Dependency lock entries are never mass-replaced.
for p in (root / "scripts").glob("check-revision*.mjs"):
    text = p.read_text(encoding="utf-8")
    updated = text.replace("0.3.250", "0.3.251").replace(r"0\.3\.250", r"0\.3\.251").replace(r"0\\.3\\.250", r"0\\.3\\.251")
    if updated != text:
        p.write_text(updated, encoding="utf-8", newline="")
for rel in ["src/lib/Editor.svelte", "src/lib/Library.svelte", "docs/REVISION286_COMPLETED_REMOVAL.md", "SOURCE-PATCH-MANIFEST.txt"]:
    p = root / rel
    if p.exists():
        text = p.read_text(encoding="utf-8")
        if "0.3.250" in text:
            p.write_text(text.replace("0.3.250", "0.3.251"), encoding="utf-8", newline="")

print("Revision287 legacy Completed restore now merges safely; application version advanced to 0.3.251.")
