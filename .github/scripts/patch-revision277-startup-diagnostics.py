#!/usr/bin/env python3
# Build trigger: collect exact Windows startup stage before accepting the legacy migration path.
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-revision277-startup-diagnostics.py <source-root>")
root = Path(sys.argv[1]).resolve()
rust_path = root / "src-tauri/src/lib.rs"
s = rust_path.read_text(encoding="utf-8")

def once(old: str, new: str, label: str) -> None:
    global s
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    s = s.replace(old, new, 1)

helper = """fn storage_startup_diagnostic(stage: &str) {
    if std::env::var_os("LOTPROMPT_STARTUP_DIAGNOSTICS").is_some() {
        eprintln!("LotPromptStartup: {stage}");
    }
}

"""
once("#[cfg(windows)]\nstruct StorageStartupLock", helper + "#[cfg(windows)]\nstruct StorageStartupLock", "diagnostic helper")

once(
    "fn storage_migrate_from_roots(local: &Path, target: &Path, legacy_app: &Path, legacy_webview: &Path) -> Result<PathBuf, String> {\n",
    "fn storage_migrate_from_roots(local: &Path, target: &Path, legacy_app: &Path, legacy_webview: &Path) -> Result<PathBuf, String> {\n    storage_startup_diagnostic(\"migration.begin\");\n",
    "migration start",
)
once(
    "    let operation = (|| -> Result<(), String> {\n        let (app_files, excluded) = storage_scan_tree(legacy_app, true, false)?;\n",
    "    let operation = (|| -> Result<(), String> {\n        storage_startup_diagnostic(\"migration.app_scan.begin\");\n        let (app_files, excluded) = storage_scan_tree(legacy_app, true, false)?;\n        storage_startup_diagnostic(\"migration.app_scan.done\");\n",
    "app scan",
)
once(
    "        let (webview_files, excluded_webview_volatile) = storage_scan_webview_tree(legacy_webview)?;\n",
    "        storage_startup_diagnostic(\"migration.webview_scan.begin\");\n        let (webview_files, excluded_webview_volatile) = storage_scan_webview_tree(legacy_webview)?;\n        storage_startup_diagnostic(\"migration.webview_scan.done\");\n",
    "webview scan",
)
once(
    "        storage_copy_records(legacy_app, &stage, &app_files)?;\n        storage_copy_records(legacy_webview, &stage, &webview_files)?;\n",
    "        storage_startup_diagnostic(\"migration.app_copy.begin\");\n        storage_copy_records(legacy_app, &stage, &app_files)?;\n        storage_startup_diagnostic(\"migration.app_copy.done\");\n        storage_copy_records(legacy_webview, &stage, &webview_files)?;\n        storage_startup_diagnostic(\"migration.webview_copy.done\");\n",
    "copy records",
)
once(
    "        storage_write_manifest(&stage, &manifest)?;\n        Ok(())\n",
    "        storage_startup_diagnostic(\"migration.manifest.begin\");\n        storage_write_manifest(&stage, &manifest)?;\n        storage_startup_diagnostic(\"migration.manifest.done\");\n        Ok(())\n",
    "manifest diagnostics",
)
once(
    "    if let Err(error) = operation {\n",
    "    if let Err(error) = operation {\n        storage_startup_diagnostic(\"migration.operation.error\");\n",
    "migration operation error",
)
once(
    "    if target.exists() {\n        if let Err(error) = fs::remove_dir(target) {\n",
    "    storage_startup_diagnostic(\"migration.commit.begin\");\n    if target.exists() {\n        if let Err(error) = fs::remove_dir(target) {\n",
    "migration commit begin",
)
once(
    "    storage_read_manifest(target)?;\n    Ok(target.to_path_buf())\n",
    "    storage_read_manifest(target)?;\n    storage_startup_diagnostic(\"migration.commit.done\");\n    Ok(target.to_path_buf())\n",
    "migration commit done",
)

once(
    "fn storage_ensure_migrated() -> Result<PathBuf, String> {\n",
    "fn storage_ensure_migrated() -> Result<PathBuf, String> {\n    storage_startup_diagnostic(\"storage.ensure.begin\");\n",
    "storage ensure begin",
)
once(
    "    storage_ensure_no_legacy_process()?;\n    storage_cleanup_staging(&local, &target, &legacy_app, &legacy_webview)?;\n",
    "    storage_ensure_no_legacy_process()?;\n    storage_startup_diagnostic(\"storage.legacy_process_check.done\");\n    storage_cleanup_staging(&local, &target, &legacy_app, &legacy_webview)?;\n    storage_startup_diagnostic(\"storage.stage_cleanup.done\");\n",
    "storage pre-migration checks",
)
once(
    "    storage_migrate_from_roots(&local, &target, &legacy_app, &legacy_webview)\n",
    "    storage_startup_diagnostic(\"storage.migrate.call\");\n    let result = storage_migrate_from_roots(&local, &target, &legacy_app, &legacy_webview);\n    if result.is_ok() { storage_startup_diagnostic(\"storage.migrate.returned\"); }\n    result\n",
    "storage migrate call",
)

once(
    "pub fn run() {\n    set_lot_prompt_taskbar_app_user_model_id();\n",
    "pub fn run() {\n    storage_startup_diagnostic(\"run.begin\");\n    set_lot_prompt_taskbar_app_user_model_id();\n",
    "run begin",
)
once(
    "        Ok(lock) => lock,\n",
    "        Ok(lock) => { storage_startup_diagnostic(\"startup_lock.acquired\"); lock },\n",
    "startup lock acquired",
)
once(
    "        let dir = storage_ensure_migrated()?;\n",
    "        storage_startup_diagnostic(\"database.storage.ensure.begin\");\n        let dir = storage_ensure_migrated()?;\n        storage_startup_diagnostic(\"database.storage.ensure.done\");\n",
    "run storage",
)
once(
    "        let conn = Connection::open(&db_path).map_err(|e|e.to_string())?;\n",
    "        storage_startup_diagnostic(\"database.open.begin\");\n        let conn = Connection::open(&db_path).map_err(|e|e.to_string())?;\n        storage_startup_diagnostic(\"database.open.done\");\n",
    "database open",
)
once(
    "        initialize_db(&conn, !existed_with_data && previous_version == 0)?;\n",
    "        storage_startup_diagnostic(\"database.initialize.begin\");\n        initialize_db(&conn, !existed_with_data && previous_version == 0)?;\n        storage_startup_diagnostic(\"database.initialize.done\");\n",
    "database initialize",
)
once(
    "    let settings=read_settings(&dir);\n",
    "    storage_startup_diagnostic(\"settings.read.begin\");\n    let settings=read_settings(&dir);\n    storage_startup_diagnostic(\"settings.read.done\");\n",
    "settings read",
)
once(
    "    let app = tauri::Builder::default()\n",
    "    storage_startup_diagnostic(\"tauri.builder.begin\");\n    let app = tauri::Builder::default()\n",
    "Tauri builder",
)
once(
    "        .setup(move |app| {\n",
    "        .setup(move |app| {\n            storage_startup_diagnostic(\"tauri.setup.begin\");\n",
    "Tauri setup",
)
once(
    "            for label in [\"editor\", \"editor-right\", \"editor-3\", \"editor-4\", \"editor-5\", \"editor-6\", \"editor-7\", \"editor-8\", \"editor-9\"] {\n",
    "            storage_startup_diagnostic(\"tauri.setup.main.done\");\n            for label in [\"editor\", \"editor-right\", \"editor-3\", \"editor-4\", \"editor-5\", \"editor-6\", \"editor-7\", \"editor-8\", \"editor-9\"] {\n",
    "Tauri editor setup loop",
)
once(
    "                    let _ = ensure_editor_window(app.handle(), label, &settings);\n",
    "                    storage_startup_diagnostic(label);\n                    let _ = ensure_editor_window(app.handle(), label, &settings);\n                    storage_startup_diagnostic(\"tauri.editor_window.done\");\n",
    "editor window setup",
)
once(
    "            drop(storage_startup_lock);\n            Ok(())\n",
    "            drop(storage_startup_lock);\n            storage_startup_diagnostic(\"tauri.setup.done\");\n            Ok(())\n",
    "Tauri setup done",
)

rust_path.write_text(s, encoding="utf-8", newline="\n")

# Preserve the exact failure point and diagnostic log path in the CI smoke contract.
workflow_contract = root / "docs/REVISION277_TEST_RESULTS.md"
results = workflow_contract.read_text(encoding="utf-8")
results += "\n## Legacy-data smoke diagnostic follow-up\n\nThe seeded Windows legacy migration test exposed process exit code 0xC00000FD (Windows stack overflow) before the new database appeared. A gated startup trace was added at storage migration, manifest commit, SQLite initialization, settings parsing, and Tauri window creation. It is inactive unless LOTPROMPT_STARTUP_DIAGNOSTICS is set. The Windows smoke process now captures stdout/stderr and emits the last reached stage if startup fails. This trace is diagnostic only and must remain inert on ordinary launches.\n"
workflow_contract.write_text(results, encoding="utf-8", newline="\n")

print("Revision277 gated startup diagnostics added.")
