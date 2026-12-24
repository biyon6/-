#!/usr/bin/env python3
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-revision277-build-lifetime-guard.py <source-root>")

root = Path(sys.argv[1]).resolve()
rust_path = root / "src-tauri/src/lib.rs"
source = rust_path.read_text(encoding="utf-8")

old_focus = """                    if let Ok(mut current) = state.last_focused_native_window.lock() {
                        *current = label;
                    }
"""
new_focus = """                    if let Ok(mut current) = state.last_focused_native_window.lock() {
                        *current = label;
                    };
"""
if source.count(old_focus) != 1:
    raise SystemExit(f"Expected one native focus update block, found {source.count(old_focus)}")
source = source.replace(old_focus, new_focus, 1)

old_lock = """fn storage_acquire_startup_lock(local: &Path) -> Result<StorageStartupLock, String> {
    use std::os::windows::process::CommandExt;
    const CREATE_NO_WINDOW: u32 = 0x08000000;
"""
new_lock = """fn storage_acquire_startup_lock(local: &Path) -> Result<StorageStartupLock, String> {
"""
if source.count(old_lock) != 1:
    raise SystemExit(f"Expected one unused startup-lock import/constant block, found {source.count(old_lock)}")
source = source.replace(old_lock, new_lock, 1)

rust_path.write_text(source, encoding="utf-8", newline="\n")

test_path = root / "scripts/check-revision277-startup-lock.mjs"
test = test_path.read_text(encoding="utf-8")
anchor = "assert.match(rust,/tauri::WindowEvent::Focused\\(true\\)/);"
assert test.count(anchor) == 1, "startup-lock regression-test anchor is not unique"
test = test.replace(
    anchor,
    anchor + "\n" +
    "assert.match(rust,/if let Ok\\(mut current\\) = state\\.last_focused_native_window\\.lock\\(\\) \\{[\\s\\S]*?\\*current = label;\\s*\\};/,'the focus lock temporary is dropped before AppState');\n"
    "assert.doesNotMatch(rust,/fn storage_acquire_startup_lock[\\s\\S]{0,160}CommandExt/,'startup-lock helper has no unused Windows process extension import');",
    1,
)
test_path.write_text(test, encoding="utf-8", newline="\n")

audit_path = root / "docs/REVISION277_DATA_PROTECTION_AUDIT.md"
audit = audit_path.read_text(encoding="utf-8")
marker = "## Regression and verification"
addition = """## Windows Rust compile follow-up

The first Windows Rust build found an E0597 lifetime error in the new native-focus bookkeeping: the tail-expression `if let` retained its mutex-lock result temporary until after the local AppState handle was dropped. Terminate that `if let` expression with a semicolon so the temporary is released in the statement scope. Also remove the unused `CommandExt` import and `CREATE_NO_WINDOW` constant from `storage_acquire_startup_lock`; the task-list helper owns its own import and this lock helper starts no child process. The Revision277 startup-lock test now guards both details.

"""
if marker not in audit:
    raise SystemExit("Audit insertion marker is missing")
if "Windows Rust compile follow-up" not in audit:
    audit = audit.replace(marker, addition + marker, 1)
audit_path.write_text(audit, encoding="utf-8", newline="\n")

results_path = root / "docs/REVISION277_TEST_RESULTS.md"
results = results_path.read_text(encoding="utf-8")
results += "\n## Windows compile correction\n\nThe first Windows Rust build exposed and identified one new native-focus mutex temporary lifetime error (E0597) plus an unused import in the startup-lock helper. Revision277's follow-up patch adds an explicit statement terminator to release the lock temporary and removes the unused import/constant. Windows Rust tests must be rerun after this correction.\n"
results_path.write_text(results, encoding="utf-8", newline="\n")

print("Revision277 Windows Rust lifetime/unused-import correction applied.")
