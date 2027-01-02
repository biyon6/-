from pathlib import Path
import json, re, sys, tomllib
root = Path(sys.argv[1])

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def write(rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="\n")

rust_path = "src-tauri/src/lib.rs"
rust = read(rust_path)
anchor = "#[tauri::command]\nfn update_recovery_backup("
if rust.count(anchor) != 1:
    raise RuntimeError("Revision311 could not uniquely locate update_recovery_backup.")
helper = r'''fn write_recovery_version_snapshot(directory: &Path, body: &str) -> Result<PathBuf, String> {
    fs::create_dir_all(directory).map_err(|error| format!("番号付き復旧バックアップの保存先を作成できません: {error}"))?;
    let mut latest_version = 0u64;
    for entry in fs::read_dir(directory).map_err(|error| format!("番号付き復旧バックアップを一覧できません: {error}"))? {
        let entry = entry.map_err(|error| error.to_string())?;
        if !entry.file_type().map_err(|error| error.to_string())?.is_file() { continue; }
        let name = entry.file_name().to_string_lossy().into_owned();
        if let Some(version) = recovery_version_number_from_name(&name) {
            latest_version = latest_version.max(version);
        }
    }
    let next_version = latest_version.checked_add(1).ok_or_else(|| "復旧データのバージョン番号が上限に達しました".to_string())?;
    let version_path = directory.join(format!("LotPrompt-Recovery.ver{next_version}.json"));
    if version_path.exists() {
        return Err(format!("番号付き復旧バックアップが既に存在するため上書きを中止しました: {}", version_path.display()));
    }
    write_file_atomically(&version_path, body)?;
    Ok(version_path)
}

'''
rust = rust.replace(anchor, helper + anchor, 1)
start = rust.find("fn update_recovery_backup(")
end = rust.find("\n#[cfg", start)
if start < 0 or end < 0:
    raise RuntimeError("Revision311 cannot bound update_recovery_backup.")
fn_body = rust[start:end]
if "write_recovery_version_snapshot(&directory," in fn_body:
    raise RuntimeError("Versioned snapshot is already wired; refusing duplicate patch.")
serial_re = re.compile(r'(?m)^(?P<indent>[ \t]*)let[ \t]+(?P<var>[A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*serde_json::to_string_pretty\([ \t]*&backup[ \t]*\)\.map_err\([^;\n]*\)\?;[ \t]*$')
serials = list(serial_re.finditer(fn_body))
if len(serials) != 1:
    raise RuntimeError(f"Expected one serialized full manual snapshot; got {len(serials)}.")
serial = serials[0]
body_var = serial.group("var")
latest_re = re.compile(r'write_file_atomically\([^;\n]*&' + re.escape(body_var) + r'[^;\n]*\)\?;')
latest_writes = list(latest_re.finditer(fn_body))
if '"LotPrompt-Recovery.json"' not in fn_body and "'LotPrompt-Recovery.json'" not in fn_body:
    raise RuntimeError("Revision311 could not verify the rolling recovery file target.")
if not latest_writes or all(match.start() <= serial.end() for match in latest_writes):
    raise RuntimeError("Could not verify an atomic write of the serialized recovery body after snapshot creation.")
insert = "\n" + serial.group("indent") + f"write_recovery_version_snapshot(&directory, &{body_var})?;"
fn_body = fn_body[:serial.end()] + insert + fn_body[serial.end():]
rust = rust[:start] + fn_body + rust[end:]

rust_tests = r'''
#[cfg(test)]
mod manual_update_versioned_recovery_tests {
    use super::write_recovery_version_snapshot;
    use std::{fs, time::{SystemTime, UNIX_EPOCH}};

    fn test_dir() -> std::path::PathBuf {
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        std::env::temp_dir().join(format!("lotprompt-manual-recovery-{nonce}"))
    }

    #[test]
    fn manual_updates_create_numbered_files_without_replacing_history() {
        let directory = test_dir();
        fs::create_dir_all(&directory).unwrap();
        let first_body = r#"{"marker":"first-manual-save"}"#;
        let second_body = r#"{"marker":"second-manual-save"}"#;
        let first = write_recovery_version_snapshot(&directory, first_body).unwrap();
        let second = write_recovery_version_snapshot(&directory, second_body).unwrap();
        assert_eq!(first.file_name().unwrap().to_string_lossy(), "LotPrompt-Recovery.ver1.json");
        assert_eq!(second.file_name().unwrap().to_string_lossy(), "LotPrompt-Recovery.ver2.json");
        assert_eq!(fs::read_to_string(&first).unwrap(), first_body);
        assert_eq!(fs::read_to_string(&second).unwrap(), second_body);
        fs::remove_dir_all(&directory).unwrap();
    }

    #[test]
    fn automatic_rolling_overwrite_does_not_change_manual_snapshot() {
        let directory = test_dir();
        fs::create_dir_all(&directory).unwrap();
        let manual_body = r#"{"marker":"manual-state-to-rescue"}"#;
        let snapshot = write_recovery_version_snapshot(&directory, manual_body).unwrap();
        fs::write(directory.join("LotPrompt-Recovery.json"), r#"{"marker":"later-auto-state"}"#).unwrap();
        assert_eq!(fs::read_to_string(&snapshot).unwrap(), manual_body);
        assert_eq!(fs::read_to_string(directory.join("LotPrompt-Recovery.json")).unwrap(), r#"{"marker":"later-auto-state"}"#);
        fs::remove_dir_all(&directory).unwrap();
    }
}
'''
if "mod manual_update_versioned_recovery_tests" in rust:
    raise RuntimeError("Revision311 filesystem tests already exist.")
rust += "\n" + rust_tests
write(rust_path, rust)

test = r'''import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const read = (path) => readFileSync(path, "utf8");
const rust = read("src-tauri/src/lib.rs");
const pkg = JSON.parse(read("package.json"));
const panel = read("src/lib/SettingsPanel.svelte");
const recovery = read("src/lib/recoveryBackup.ts");
assert.equal(pkg.version, "0.3.271");
assert.equal(pkg.scripts["check:revision311-manual-update-versioned-recovery"], "node scripts/check-revision311-manual-update-versioned-recovery.mjs");
const helperStart = rust.indexOf("fn write_recovery_version_snapshot(");
const updateStart = rust.indexOf("fn update_recovery_backup(");
const updateEnd = rust.indexOf("\n#[cfg", updateStart);
assert.ok(helperStart >= 0 && updateStart > helperStart && updateEnd > updateStart);
const helperText = rust.slice(helperStart, updateStart);
const update = rust.slice(updateStart, updateEnd);
assert.ok(helperText.includes("recovery_version_number_from_name(&name)"));
assert.ok(helperText.includes('format!("LotPrompt-Recovery.ver{next_version}.json")'));
assert.ok(helperText.includes("if version_path.exists()"));
assert.ok(helperText.includes("write_file_atomically(&version_path, body)?"));
const serialized = update.match(/let\s+([A-Za-z_]\w*)\s*=\s*serde_json::to_string_pretty\(/);
assert.ok(serialized, "the complete manual backup body is serialized");
const bodyName = serialized[1];
const versionWrite = update.indexOf("write_recovery_version_snapshot(&directory, &" + bodyName + ")");
const rollingPattern = new RegExp("write_file_atomically\\(\\s*&latest_path\\s*,\\s*&" + bodyName + "\\s*\\)\\s*\\?;");
const rollingMatch = update.match(rollingPattern);
assert.ok(versionWrite >= 0, "今すぐ更新 must create a numbered stable snapshot");
assert.ok(rollingMatch && rollingMatch.index > versionWrite, "stable snapshot must be written before the rolling recovery file");
assert.ok(update.includes("backup.ui_state=Some(complete_ui_state)"), "snapshot contains the complete merged state");
assert.ok(rust.includes("mod manual_update_versioned_recovery_tests"));
assert.ok(rust.includes("automatic_rolling_overwrite_does_not_change_manual_snapshot"));
assert.ok(panel.includes("今すぐ更新") && panel.includes("writeRecoveryBackupNow"));
assert.ok(recovery.includes("update_recovery_backup"));
console.log("Revision311 PASS: manual update writes a numbered recovery snapshot before the rolling file; numbering and overwrite survival are covered.");
'''
write("scripts/check-revision311-manual-update-versioned-recovery.mjs", test)

pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != "0.3.270":
    raise RuntimeError(f"Expected package 0.3.270, got {pkg.get('version')!r}")
pkg["version"] = "0.3.271"
pkg.setdefault("scripts", {})["check:revision311-manual-update-versioned-recovery"] = "node scripts/check-revision311-manual-update-versioned-recovery.mjs"
write(pkg_path, json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != "0.3.270":
    raise RuntimeError(f"Expected package-lock 0.3.270, got {lock.get('version')!r}")
lock["version"] = "0.3.271"
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict):
    lock["packages"][""]["version"] = "0.3.271"
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = "src-tauri/tauri.conf.json"
tauri = json.loads(read(tauri_path))
if tauri.get("version") != "0.3.270":
    raise RuntimeError(f"Expected Tauri 0.3.270, got {tauri.get('version')!r}")
tauri["version"] = "0.3.271"
write(tauri_path, json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo_path = "src-tauri/Cargo.toml"
cargo = read(cargo_path)
cargo_name = tomllib.loads(cargo).get("package", {}).get("name")
if tomllib.loads(cargo).get("package", {}).get("version") != "0.3.270":
    raise RuntimeError("Cargo.toml is not at the Revision310 baseline.")
cargo, changed = re.subn(r'(?m)^(\s*version\s*=\s*")0\.3\.270("\s*)$', r'\g<1>0.3.271\2', cargo, count=1)
if changed != 1:
    raise RuntimeError("Could not bump Cargo.toml version.")
write(cargo_path, cargo)

cargo_lock_path = "src-tauri/Cargo.lock"
segments = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read(cargo_lock_path))
updated = 0
for index, segment in enumerate(segments):
    if not re.search(r'(?m)^name\s*=\s*"' + re.escape(cargo_name or "") + r'"\s*$', segment):
        continue
    segments[index], count = re.subn(r'(?m)^version\s*=\s*"0\.3\.270"\s*$', 'version = "0.3.271"', segment, count=1)
    updated += count
if updated != 1:
    raise RuntimeError(f"Expected one root Cargo.lock version entry; changed {updated}.")
write(cargo_lock_path, "".join(segments))

for source_path in (root / "src").rglob("*.svelte"):
    old = source_path.read_text(encoding="utf-8")
    new = old.replace("0.3.270", "0.3.271")
    if new != old:
        write(source_path.relative_to(root).as_posix(), new)
for source_path in (root / "scripts").glob("*.mjs"):
    old = source_path.read_text(encoding="utf-8")
    new = old.replace("0.3.270", "0.3.271")
    new = re.sub(r'0(\\*)\.3(\\*)\.270', lambda match: "0" + match.group(1) + ".3" + match.group(2) + ".271", new)
    if new != old:
        write(source_path.relative_to(root).as_posix(), new)

changelog = read("CHANGELOG.md")
entry = """## v0.3.271 — Revision311: preserve manual recovery snapshots
- Settings > 「今すぐ更新」 now writes the complete state to the next unused, atomically written LotPrompt-Recovery.verN.json before updating the mutable LotPrompt-Recovery.json.
- The numbered snapshot is separate and is never overwritten by the manual-update operation. A later automatic overwrite of the rolling file leaves that saved version available for restore.
- Add Rust filesystem tests for increasing filenames and preservation after a simulated automatic overwrite, plus a focused source-contract check.
"""
if "v0.3.271 — Revision311" in changelog:
    raise RuntimeError("Revision311 changelog entry already exists.")
write("CHANGELOG.md", entry + "\n" + changelog)

doc = """# Revision311 — Manual update creates a stable numbered recovery snapshot

## Cause
Settings > 「今すぐ更新」 refreshed only the mutable LotPrompt-Recovery.json. If restore then failed and the application exited, automatic recovery could rewrite that file with the failed/current state, destroying the only copy of the state explicitly saved before the restore attempt.

## Fix
The native command behind 「今すぐ更新」 first writes the complete merged backup to the next unused LotPrompt-Recovery.verN.json with an atomic write and the existing version counter. Only after that numbered snapshot succeeds does it write the mutable LotPrompt-Recovery.json. Manual versioned snapshots are not overwritten by this path; automatic updates continue to update the rolling file independently.

## Verification
Rust filesystem tests cover number sequencing and preservation after a simulated automatic overwrite. The focused Revision311 source-contract test verifies the Settings wiring and write order. Full CI also runs inherited regression checks, frontend build/type validation, Rust tests, Windows installer packaging, startup/migration smoke tests and installer SHA-256 read-back. Manual restore on the user's PC remains unverified until the new installer is tested there.
"""
write("docs/REVISION311_MANUAL_UPDATE_VERSIONED_RECOVERY.md", doc)
print("Revision311 applied: manual update creates a durable numbered recovery snapshot before updating the rolling file.")
