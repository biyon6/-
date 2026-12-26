from pathlib import Path
import json
import re
import sys

root = Path(sys.argv[1]).resolve()

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def write(rel, value):
    (root / rel).write_text(value, encoding="utf-8", newline="")

def replace_once(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"R293 {rel} {label}: expected exactly one anchor, found {n}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="")

def remove_between(rel, start, end, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    i = s.find(start)
    if i < 0:
        raise SystemExit(f"R293 {rel} {label}: start anchor not found")
    j = s.find(end, i)
    if j < 0:
        raise SystemExit(f"R293 {rel} {label}: end anchor not found")
    p.write_text(s[:i] + s[j:], encoding="utf-8", newline="")

# Settings: remove permanent legacy comparison/delete state and UI.
p = root / "src/lib/SettingsPanel.svelte"
s = p.read_text(encoding="utf-8")
i = s.find("  type StorageCompareReport = {")
j = s.find("  let capturing: string | null = null;", i)
if i < 0 or j < 0:
    raise SystemExit("R293 SettingsPanel state anchors not found")
s = s[:i] + s[j:]

start = s.find('       <div class="storage-backup-grid">')
end = s.find('      <div class="recovery-backup-card">', start)
if start < 0 or end < 0:
    raise SystemExit("R293 SettingsPanel comparison card anchors not found")
s = s[:start] + '      <div class="recovery-backup-card">' + s[end + len('      <div class="recovery-backup-card">'):]

start = s.find("  {#if storageDeleteConfirmOpen}")
end = s.find("\n\n</div>", start)
if start < 0 or end < 0:
    raise SystemExit("R293 SettingsPanel delete-dialog anchors not found")
s = s[:start] + s[end + 2:]

css_start = s.find("  .storage-backup-grid{")
if css_start >= 0:
    css_block_end = s.find("\n  ", css_start + 2)
    # Strip every remaining storage-* CSS declaration through the end of the style block.
    lines = s[css_start:].splitlines(True)
    kept = []
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith(".storage-") or stripped.startswith("@media(max-width:700px){.storage-") or stripped.startswith("@media(max-width:620px){.storage-"):
            continue
        kept.append(line)
    s = s[:css_start] + "".join(kept)
p.write_text(s, encoding="utf-8", newline="")

# App root: remove the one-shot WebView2 comparison probe.
p = root / "src/App.svelte"
s = p.read_text(encoding="utf-8")
s = s.replace("  import { call, isNativeApp } from './lib/backend';\n", "")
probe_start = s.find("  const storageProbeKey = 'lotprompt-storage-migration-webview-probe-v1';")
probe_end = s.find("  const view = new URLSearchParams(window.location.search).get('view');", probe_start)
if probe_start < 0 or probe_end < 0:
    raise SystemExit("R293 App.svelte probe anchors not found")
s = s[:probe_start] + s[probe_end:]
p.write_text(s, encoding="utf-8", newline="")

# Native state: comparison-only per-process state.
replace_once("src-tauri/src/lib.rs",
    "    // Serialize manifest/probe mutations across multiple native WebView windows in one process.\n    storage_manifest_lock: Mutex<()>,\n",
    "", "manifest probe lock")
replace_once("src-tauri/src/lib.rs",
    "    data_dir: PathBuf,\n    // Process-local identity used to verify WebView2 localStorage survived a full app restart.\n    webview_session_id: String,\n",
    "    data_dir: PathBuf,\n", "webview probe session id")
replace_once("src-tauri/src/lib.rs",
    "    let webview_session_id = Uuid::new_v4().to_string();\n",
    "", "probe session creation")
replace_once("src-tauri/src/lib.rs",
    "storage_manifest_lock: Mutex::new(()), ",
    "", "probe lock initialization")
replace_once("src-tauri/src/lib.rs",
    ", webview_session_id: webview_session_id.clone()",
    "", "probe session initialization")

# Remove comparison-only report/probe types, but keep StorageTreeSummary because it is used
# by migration-time recursive scanning and exclusion accounting.
remove_between("src-tauri/src/lib.rs",
    "#[derive(Debug, Clone, Serialize)]\n#[serde(rename_all = \"camelCase\")]\nstruct StorageDifference",
    "fn storage_manifest_path(root: &Path) -> PathBuf {",
    "comparison report/probe structs")

# The generated source has the comparison-only helper directly before link/path metadata helpers.
remove_between("src-tauri/src/lib.rs",
    "fn storage_resolved_comparison_path(path: &Path) -> Result<String, String> {",
    "fn storage_metadata_is_link(metadata: &std::fs::Metadata) -> bool {",
    "comparison path helper")

# Remove legacy comparison, deletion, and WebView probe commands together, leaving startup
# MessageBox declarations untouched.
remove_between("src-tauri/src/lib.rs",
    "fn storage_compare_legacy(root: &Path) -> Result<StorageComparisonReport, String> {",
    "#[cfg(windows)]\n#[link(name = \"user32\")]",
    "legacy compare/delete/probe backend")
if '#[cfg(windows)]\n#[link(name = "user32")]' not in read("src-tauri/src/lib.rs"):
    raise SystemExit("R293 backend deletion crossed the startup error MessageBox boundary")

# Retire dedicated comparison/probe checks. Migration integrity remains covered separately.
for rel in ("scripts/check-revision276-storage-comparison.mjs",
            "scripts/check-revision276-webview-probe.mjs"):
    p = root / rel
    if p.exists():
        p.unlink()

replace_once("scripts/check-revision276-storage-migration-safety.mjs",
    "assert.ok(rust.includes('fn storage_resolved_comparison_path(path: &Path)'));\n",
    "",
    "retired comparison helper assertion")
old = """assert.ok(rust.includes('storage_delete_legacy(root: &Path, confirmation: &str)'));
assert.ok(rust.includes('confirmation != \"DELETE OLD DATA\"'));
assert.ok(rust.includes('if !report.can_delete_legacy'));
assert.ok(app.includes('lotprompt-storage-migration-webview-probe-v1'));
assert.ok(app.includes('record_storage_webview_probe'));
"""
new = """assert.ok(!rust.includes('compare_legacy_storage'));
assert.ok(!rust.includes('delete_legacy_storage'));
assert.ok(!rust.includes('get_storage_webview_probe'));
assert.ok(!rust.includes('record_storage_webview_probe'));
assert.ok(!app.includes('lotprompt-storage-migration-webview-probe-v1'));
"""
replace_once("scripts/check-revision276-storage-migration-safety.mjs", old, new, "replace retired feature assertions")

replace_once("scripts/check-revision290-route-lazy-loading-memory.mjs",
    "assert.match(app, /get_storage_webview_probe/,",
    "assert.doesNotMatch(app, /get_storage_webview_probe/,",
    "retired WebView probe assertion")

retire_test = """import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = p => readFileSync(new URL(p, import.meta.url), 'utf8');
const rust = read('../src-tauri/src/lib.rs');
const settings = read('../src/lib/SettingsPanel.svelte');
const app = read('../src/App.svelte');
const pkg = JSON.parse(read('../package.json'));

assert.equal(pkg.version, '0.3.257');
for (const token of [
  'compare_legacy_storage',
  'delete_legacy_storage',
  'get_storage_webview_probe',
  'record_storage_webview_probe',
  'StorageComparisonReport',
  'StorageDifference',
  'StorageWebviewProbe',
  'storage_resolved_comparison_path',
]) {
  assert.ok(!rust.includes(token), 'retired comparison symbol remains: ' + token);
}
for (const token of [
  '旧・新保存先の内容照合',
  'DELETE OLD DATA',
  'storageCompareBusy',
  'storageReport',
  'storageDeleteBusy',
  'storageDeleteConfirmOpen',
]) {
  assert.ok(!settings.includes(token), 'retired comparison UI remains: ' + token);
}
assert.ok(!app.includes('lotprompt-storage-migration-webview-probe-v1'));
assert.ok(!app.includes('get_storage_webview_probe'));
assert.ok(!app.includes('record_storage_webview_probe'));

assert.ok(rust.includes('LotPrompt_userdata'), 'active user-data root must remain');
assert.ok(rust.includes('storage_validate_existing_target(&target, &manifest)?'), 'active target validation must remain');
assert.ok(rust.includes('storage_migrate_from_roots(&local, &target, &legacy_app, &legacy_webview)'), 'one-time migration path must remain for incomplete installs/upgrades');

console.log('Revision293 legacy-storage comparison/delete/probe machinery is retired while migration safety remains.');
"""
write("scripts/check-revision293-retire-storage-comparison.mjs", retire_test)

# Version bump and script cleanup.
for rel in ("package.json", "package-lock.json", "src-tauri/tauri.conf.json"):
    p = root / rel
    data = json.loads(p.read_text(encoding="utf-8"))
    if data.get("version") != "0.3.256":
        raise SystemExit(f"R293 {rel}: expected app version 0.3.256, got {data.get('version')!r}")
    data["version"] = "0.3.257"
    if rel == "package-lock.json":
        if data.get("packages", {}).get("", {}).get("version") != "0.3.256":
            raise SystemExit("R293 package-lock root package version mismatch")
        data["packages"][""]["version"] = "0.3.257"
    if rel == "package.json":
        scripts = data["scripts"]
        scripts.pop("check:revision276-storage-comparison", None)
        scripts.pop("check:revision276-webview-probe", None)
        scripts["check:revision293-retire-storage-comparison"] = "node scripts/check-revision293-retire-storage-comparison.mjs"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")

replace_once("src-tauri/Cargo.toml", 'version = "0.3.256"', 'version = "0.3.257"', "Cargo app version")
cargo_lock = read("src-tauri/Cargo.lock")
cargo_lock, n = re.subn(r'(name = "prompt-studio"\nversion = ")0\.3\.256(")', r'\g<1>0.3.257\2', cargo_lock, count=1)
if n != 1:
    raise SystemExit("R293 Cargo.lock package version anchor not found")
write("src-tauri/Cargo.lock", cargo_lock)

for rel in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    replace_once(rel, "0.3.256", "0.3.257", "visible version")

migrated_files = 0
for p in (root / "scripts").glob("*.mjs"):
    text = p.read_text(encoding="utf-8")
    updated = text
    for old, new in (("0.3.256", "0.3.257"), (r"0\.3\.256", r"0\.3\.257"), (r"0\\.3\\.256", r"0\\.3\\.257")):
        updated = updated.replace(old, new)
    if updated != text:
        p.write_text(updated, encoding="utf-8", newline="")
        migrated_files += 1
if migrated_files < 20:
    raise SystemExit(f"R293 migrated unexpectedly few version contracts: {migrated_files}")

write("docs/REVISION293_RETIRE_STORAGE_COMPARISON.md", """# Revision293 — retire post-migration storage comparison machinery

Target: v0.3.257

The migration to %LOCALAPPDATA%\\LotPrompt_userdata is complete. The permanent old/new root comparison UI/backend, legacy-root deletion gate, and WebView2 restart probe existed only to prove that one-time migration was complete. They are no longer part of the normal product and were removed.

Removed:
- Settings > Data & Backup old/new storage comparison and legacy-root delete UI.
- compare_legacy_storage / delete_legacy_storage Tauri commands.
- StorageComparisonReport / StorageDifference / StorageWebviewProbe runtime types.
- WebView2 localStorage probe calls from App.svelte.
- comparison-only path canonicalization and report helpers.
- dedicated comparison/probe regression scripts.
- per-process manifest-probe mutex and WebView session identity.

Retained:
- one-time copy-first migration/staging path for incomplete installations.
- SHA-256 copy verification and source-retention guarantees.
- SQLite integrity/settings validation during migration and current-target startup validation.
- WebView2 copy/volatile-cache handling required by migration.
- recovery-backup migration and active LotPrompt_userdata path protection.

The 300 MB idle target is an external Windows acceptance target. CI verifies the retired feature stays absent and all remaining regression/build contracts pass; it does not substitute for a same-machine RSS/Private Working Set measurement.
""")

print("R293 applied: post-migration storage comparison/delete/probe machinery retired; app version 0.3.257.")
