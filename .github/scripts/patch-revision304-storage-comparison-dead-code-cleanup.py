#!/usr/bin/env python3
from __future__ import annotations
import json, sys
from pathlib import Path

OLD, NEW = "0.3.265", "0.3.266"
root = Path(sys.argv[1]).resolve()

def read(rel):
    p = root / rel
    if not p.is_file():
        raise SystemExit(f"Revision304 required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8", newline="\n")

def once(value, before, after, label):
    count = value.count(before)
    if count != 1:
        raise SystemExit(f"Revision304 {label}: expected exactly one anchor, found {count}")
    return value.replace(before, after, 1)

source_path = "src-tauri/src/lib.rs"
rust = read(source_path)

# Remove this unreferenced helper left behind after the old/new storage
# comparison UI and per-file path-key reconciliation were retired.
obsolete = r"""fn storage_relative_key(path: &str) -> String {
    #[cfg(windows)]
    { path.replace('\\', "/").to_lowercase() }
    #[cfg(not(windows))]
    { path.replace('\\', "/") }
}

"""
rust = once(rust, obsolete, "", "retired storage-relative-key helper")

# This fallback remains required by the non-Windows storage migration
# implementation. Explicitly scope it to that platform.
rust = once(rust, "fn data_dir() -> Result<PathBuf, String> {",
            "#[cfg(not(windows))]\nfn data_dir() -> Result<PathBuf, String> {",
            "non-Windows data_dir cfg")

# Keep the Tauri argument name for old callers; its payload is intentionally
# not trusted or persisted. Bind it to an underscore name to document that.
rust = once(rust, "    let _ignored_active_completed_name = active_completed_name;",
            "    let _ignored_active_completed_id = active_completed_id;\n    let _ignored_active_completed_name = active_completed_name;",
            "legacy save_draft argument")
rust = once(rust, "        let mut conn = Connection::open_in_memory().unwrap();",
            "        let conn = Connection::open_in_memory().unwrap();",
            "test-only connection mutability")
write(source_path, rust)

pkg = json.loads(read("package.json"))
if pkg.get("version") != OLD:
    raise SystemExit(f"Revision304 package version must be {OLD}")
pkg["version"] = NEW
scripts = pkg.get("scripts", {})
name = "check:revision304-storage-comparison-dead-code-cleanup"
if name in scripts:
    raise SystemExit("Revision304 test command already exists")
scripts[name] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision304-storage-comparison-dead-code-cleanup.mjs"
pkg["scripts"] = dict(sorted(scripts.items()))
write("package.json", json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD or lock.get("packages", {}).get("", {}).get("version") != OLD:
    raise SystemExit("Revision304 package-lock version mismatch")
lock["version"] = NEW
lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri = json.loads(read("src-tauri/tauri.conf.json"))
if tauri.get("version") != OLD:
    raise SystemExit("Revision304 Tauri version mismatch")
tauri["version"] = NEW
write("src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo = once(read("src-tauri/Cargo.toml"), f'version = "{OLD}"', f'version = "{NEW}"', "Cargo.toml version")
write("src-tauri/Cargo.toml", cargo)
cargo_lock = once(read("src-tauri/Cargo.lock"), f'name = "prompt-studio"\nversion = "{OLD}"',
                  f'name = "prompt-studio"\nversion = "{NEW}"', "Cargo.lock version")
write("src-tauri/Cargo.lock", cargo_lock)

for rel in ("src/lib/Library.svelte", "src/lib/Editor.svelte"):
    write(rel, once(read(rel), f'>{OLD}</span>', f'>{NEW}</span>', rel + " version badge"))

# Migrate all existing revision-check version literals. No tests are removed
# and the workflow's regression enumeration remains intact.
for path in sorted((root / "scripts").glob("check-revision*.mjs")):
    content = path.read_text(encoding="utf-8")
    migrated = (content.replace(OLD, NEW)
                .replace(OLD.replace(".", r"\."), NEW.replace(".", r"\."))
                .replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\.")))
    if migrated != content:
        path.write_text(migrated, encoding="utf-8", newline="\n")

check = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(p, 'utf8').replace(/\r\n?/g, '\n');
const rust = read('src-tauri/src/lib.rs');
const pkg = JSON.parse(read('package.json'));
const lock = JSON.parse(read('package-lock.json'));
const tauri = JSON.parse(read('src-tauri/tauri.conf.json'));
const cargo = read('src-tauri/Cargo.toml');
const cargoLock = read('src-tauri/Cargo.lock');
assert.ok(!rust.includes('fn storage_relative_key(path: &str) -> String'),
  'retired storage path comparison helper must be removed');
assert.match(rust, /#\[cfg\(not\(windows\)\)\]\s*fn data_dir\(\) -> Result<PathBuf, String>/,
  'data_dir remains available only on non-Windows targets');
assert.match(rust, /fn save_draft\([\s\S]*?active_completed_id: Option<String>[\s\S]*?let _ignored_active_completed_id = active_completed_id;/,
  'legacy Tauri argument name remains compatible while its payload is intentionally discarded');
assert.match(rust, /fn duplicate_parts_preserves_content_and_category_for_multiple_selection\(\) \{\s*let conn = Connection::open_in_memory\(\)\.unwrap\(\);/,
  'test-only in-memory connection does not request unnecessary mutability');
assert.equal(pkg.version, '0.3.266');
assert.equal(lock.version, pkg.version);
assert.equal(lock.packages[''].version, pkg.version);
assert.equal(tauri.version, pkg.version);
assert.ok(cargo.includes('version = "' + pkg.version + '"'));
assert.ok(cargoLock.includes('name = "prompt-studio"\nversion = "' + pkg.version + '"'));
assert.equal(pkg.scripts['check:revision304-storage-comparison-dead-code-cleanup'],
  'node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision304-storage-comparison-dead-code-cleanup.mjs');
console.log('Revision304 PASS: retired helper removed; platform fallback and legacy IPC compatibility preserved.');
'''
write("scripts/check-revision304-storage-comparison-dead-code-cleanup.mjs", check)

doc = """# Revision304 — retired storage comparison dead-code cleanup

Updated: 2026-12-30 JST

## Findings
The v0.3.265 Windows build exposed existing Rust warnings:
- storage_relative_key was a path-normalization helper left behind after the old/new storage-comparison UI was retired. Repository-wide search confirmed no call sites.
- data_dir is still required by the non-Windows storage_ensure_migrated implementation. It was reported unused in Windows builds because it had no explicit platform cfg.
- save_draft still accepts the legacy active_completed_id Tauri argument for caller compatibility, but intentionally does not trust or persist it.
- One Rust test-only in-memory SQLite connection requested mutable access without using it.

## Changes
- Removed only the unreferenced storage_relative_key helper.
- Scoped data_dir to non-Windows, where it is used. Windows migration code is unchanged.
- Explicitly consumed the legacy active_completed_id value without changing the Tauri argument name or command contract.
- Removed unnecessary mut from the isolated test connection.
- Added a dedicated regression check and bumped release metadata consistently.

## Preserved
- SQLite schema and contents, legacy Completed backup compatibility, migration validation and copy verification, data directories, Tauri command name/argument name, and Windows storage migration flow.
- Revision303 Library palette and all UI state colors/layout.

## Verification
- Prior release CI: https://github.com/biyon6/-/actions/runs/52584735298
- Revision304 adds one regression check; next Windows CI will run all 120 inherited/new checks, source audit, frontend build, Rust tests, migration smoke tests and NSIS packaging.
- The previous v0.3.265 installer was 54,140,389 bytes with SHA-256 e2f32eac994ff210fe32cabf08a07a16759cccf04ca0faf298f7023f1e02dcca.
- The lucide-svelte@0.468.0 deprecation and Node tooling/dependency deprecations are outside this narrowly scoped Rust cleanup and are not claimed fixed.
"""
write("docs/REVISION304_STORAGE_COMPARISON_DEAD_CODE_CLEANUP.md", doc)
print("Revision304 patch applied.")
