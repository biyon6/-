#!/usr/bin/env python3
# Revision282: handle current WebView2 Cookie DB file locks and compact the Settings layout.
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

def fail(message: str) -> None:
    raise SystemExit(f"Revision282 patch rejected: {message}")

def read(root: Path, relative: str) -> str:
    path = root / relative
    if not path.is_file():
        fail(f"required file missing: {relative}")
    return path.read_text(encoding="utf-8")

def write(root: Path, relative: str, content: str) -> None:
    (root / relative).write_text(content, encoding="utf-8", newline="\n")

def replace_once(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count != 1:
        fail(f"{label}: expected one source anchor, found {count}")
    return content.replace(old, new, 1)

if len(sys.argv) != 2:
    fail("usage: patch-revision282-live-cookie-settings-layout.py <source-root>")
root = Path(sys.argv[1]).resolve()
if not (root / "src-tauri/src/lib.rs").is_file():
    fail("invalid source root")

# Current WebView2 owns some live cookie database files exclusively while the app runs.
# This classifier is deliberately separate from regenerable-cache paths: the legacy-side
# file is still hashed, and all unknown locked files still fail closed.
rust_path = "src-tauri/src/lib.rs"
rust = read(root, rust_path)
rust = replace_once(rust,
    '''fn storage_collect_summary(root: &Path) -> Result<StorageTreeSummary, String> {''',
    '''fn storage_is_current_webview_file_in_use(path: &str) -> bool {
    let normalized = path.replace('\\\\', "/");
    let parts: Vec<&str> = normalized.split('/').filter(|part| !part.is_empty()).collect();
    if parts.len() < 4 || !parts[0].eq_ignore_ascii_case("EBWebView") {
        return false;
    }
    let parent = parts[parts.len() - 2];
    let leaf = parts[parts.len() - 1];
    parent.eq_ignore_ascii_case("Network")
        && ["Cookies", "Cookies-wal", "Cookies-shm", "Cookies-journal"]
            .iter()
            .any(|known| leaf.eq_ignore_ascii_case(known))
}

fn storage_collect_summary(root: &Path) -> Result<StorageTreeSummary, String> {''',
    "Add precise current WebView2 Network/Cookies live-file classifier")

scan_anchor = '''                if exclude_webview_volatile && relative.split('/').next().is_some_and(|part| part.eq_ignore_ascii_case("EBWebView")) && storage_is_volatile_webview_path(&relative) {
                    excluded.push(StorageExcludedRecord { directory: relative, file_count: 1, total_size: metadata.len() });
                    continue;
                }
                records.push(StorageFileRecord { relative_path: relative, size: metadata.len(), sha256: storage_hash_file(&path)? });'''
scan_replacement = '''                if exclude_webview_volatile && relative.split('/').next().is_some_and(|part| part.eq_ignore_ascii_case("EBWebView")) && storage_is_volatile_webview_path(&relative) {
                    excluded.push(StorageExcludedRecord { directory: relative, file_count: 1, total_size: metadata.len() });
                    continue;
                }
                if exclude_webview_volatile && storage_is_current_webview_file_in_use(&relative) {
                    // WebView2 owns this profile database. Its initial copy was hash-verified
                    // at migration; the retained legacy source is still hashed against that baseline.
                    // We verify current-side presence via metadata but do not claim a live-byte hash.
                    excluded.push(StorageExcludedRecord { directory: relative, file_count: 1, total_size: metadata.len() });
                    continue;
                }
                records.push(StorageFileRecord { relative_path: relative, size: metadata.len(), sha256: storage_hash_file(&path)? });'''
rust = replace_once(rust, scan_anchor, scan_replacement,
                    "Skip hashing only exact currently-open WebView2 cookie database files in current-side comparison")
rust = replace_once(rust,
    '''    excluded_webview_volatile: Vec<StorageExcludedRecord>,
    sqlite_integrity: String,''',
    '''    excluded_webview_volatile: Vec<StorageExcludedRecord>,
    webview_files_in_use: Vec<StorageExcludedRecord>,
    sqlite_integrity: String,''',
    "Add a separate current WebView files-in-use report field")

rust = replace_once(rust,
    '''    let (current_files, current_webview_volatile) = storage_scan_tree(root, false, true)?;
    let (legacy_app_files, excluded_current) = storage_scan_tree(&legacy_app, true, false)?;''',
    '''    let (current_files, current_webview_excluded) = storage_scan_tree(root, false, true)?;
    let mut current_webview_volatile = Vec::new();
    let mut current_webview_files_in_use = Vec::new();
    for record in current_webview_excluded {
        if storage_is_current_webview_file_in_use(&record.directory) {
            current_webview_files_in_use.push(record);
        } else {
            current_webview_volatile.push(record);
        }
    }
    let current_webview_files_in_use_keys: HashSet<String> = current_webview_files_in_use.iter()
        .map(|record| storage_relative_key(&record.directory)).collect();
    let (legacy_app_files, excluded_current) = storage_scan_tree(&legacy_app, true, false)?;''',
    "Separate current live Cookie files from disposable cache exclusions")

rust = replace_once(rust,
    '''                None if kind == "app" && storage_expected_pruned_recovery_version(&manifest, &current_files, &old.relative_path) => {''',
    '''                None if kind == "webview" && current_webview_files_in_use_keys.contains(&key) => {
                    // Current target file is present but WebView2 has an exclusive handle.
                    // The retained source hash matched the verified migration baseline above.
                    // Report this live file separately instead of falsely calling it a missing copy.
                },
                None if kind == "app" && storage_expected_pruned_recovery_version(&manifest, &current_files, &old.relative_path) => {''',
    "Treat manifest-matched active target Cookie DB as present, not as a missing copy")

rust = replace_once(rust,
    '''            if !current_map.contains_key(&key) {
                if kind == "webview" && storage_is_volatile_webview_path(&original.relative_path) { continue; }''',
    '''            if !current_map.contains_key(&key) {
                if kind == "webview" && current_webview_files_in_use_keys.contains(&key) { continue; }
                if kind == "webview" && storage_is_volatile_webview_path(&original.relative_path) { continue; }''',
    "Do not report a present/current-locked cookie DB as removed from current")

rust = replace_once(rust,
    '''        excluded_translation_dirs: manifest.excluded_translation_dirs,
        excluded_webview_volatile,
        sqlite_integrity,''',
    '''        excluded_translation_dirs: manifest.excluded_translation_dirs,
        excluded_webview_volatile,
        webview_files_in_use: current_webview_files_in_use,
        sqlite_integrity,''',
    "Expose live current WebView files separately from volatile-cache exclusions")

unit_anchor = '''    #[test]
    fn webview_volatile_files_are_classified_without_content_caches() {'''
unit_test = r'''    #[test]
    fn active_webview_cookie_db_is_skipped_only_on_current_scan() {
        let root = std::env::temp_dir().join(format!("lotprompt-live-cookie-lock-{}", Uuid::new_v4()));
        let current_root = root.join("LotPrompt_userdata");
        let legacy_webview = root.join("jp.promptstudio");
        let current_cookie = current_root.join("EBWebView/Default/Network/Cookies");
        let legacy_cookie = legacy_webview.join("EBWebView/Default/Network/Cookies");
        let current_persistent = current_root.join("EBWebView/Default/Local Storage/leveldb/000003.log");
        let legacy_persistent = legacy_webview.join("EBWebView/Default/Local Storage/leveldb/000003.log");
        for path in [&current_cookie, &legacy_cookie, &current_persistent, &legacy_persistent] {
            fs::create_dir_all(path.parent().unwrap()).unwrap();
        }
        fs::write(&current_cookie, b"webview-current-cookie-database").unwrap();
        fs::write(&legacy_cookie, b"webview-migration-baseline-cookie-database").unwrap();
        fs::write(&current_persistent, b"current-persistent-storage").unwrap();
        fs::write(&legacy_persistent, b"legacy-persistent-storage").unwrap();
        #[cfg(windows)]
        let current_lock = {
            use std::os::windows::fs::OpenOptionsExt;
            fs::OpenOptions::new().read(true).share_mode(0).open(&current_cookie).unwrap()
        };
        #[cfg(not(windows))]
        let current_lock = File::open(&current_cookie).unwrap();

        assert!(storage_is_current_webview_file_in_use("EBWebView/Default/Network/Cookies"));
        assert!(storage_is_current_webview_file_in_use("EBWebView/Default/Network/Cookies-wal"));
        assert!(!storage_is_current_webview_file_in_use("EBWebView/Default/Local Storage/leveldb/000003.log"));
        assert!(!storage_is_current_webview_file_in_use("EBWebView/Default/Network/TransportSecurity"));

        let (current_records, current_excluded) = storage_scan_tree(&current_root, false, true).unwrap();
        let (legacy_records, _) = storage_scan_webview_tree(&legacy_webview).unwrap();
        assert!(!current_records.iter().any(|record| record.relative_path.ends_with("Network/Cookies")));
        assert!(current_excluded.iter().any(|record| record.directory.ends_with("Network/Cookies")));
        assert!(current_records.iter().any(|record| record.relative_path.ends_with("Local Storage/leveldb/000003.log")));
        assert!(legacy_records.iter().any(|record| record.relative_path == "EBWebView/Default/Network/Cookies"));
        assert!(legacy_records.iter().any(|record| record.relative_path.ends_with("Local Storage/leveldb/000003.log")));
        drop(current_lock);
        let _ = fs::remove_dir_all(root);
    }

'''
rust = replace_once(rust, unit_anchor, unit_test + unit_anchor,
                    "Add a Windows sharing-lock regression test for active Cookies")
write(root, rust_path, rust)

# Settings report shape
settings_path = "src/lib/SettingsPanel.svelte"
settings = read(root, settings_path)
settings = replace_once(settings,
    '''    excludedWebviewVolatile:Array<{directory:string;fileCount:number;totalSize:number}>;
    sqliteIntegrity:string;''',
    '''    excludedWebviewVolatile:Array<{directory:string;fileCount:number;totalSize:number}>;
    webviewFilesInUse:Array<{directory:string;fileCount:number;totalSize:number}>;
    sqliteIntegrity:string;''',
    "Expose live WebView file list to Svelte")

# Scroll the settings body while pinning the OK/actions row outside the scroll region.
settings = replace_once(settings,
    '''  {#if !settings}
      <div class="empty-state slim">設定を読み込み中...</div>
    {:else}
      <div class="settings-section-title"><Icon name="keyboard" size={14}/> キーボードショートカット''',
    '''  {#if !settings}
      <div class="empty-state slim">設定を読み込み中...</div>
    {:else}
      <div class="settings-dialog-content">
      <div class="settings-section-title"><Icon name="keyboard" size={14}/> キーボードショートカット''',
    "Wrap settings body in a scrollable area while keeping the OK footer visible")
settings = replace_once(settings,
    '''      <div class="dialog-actions settings-dialog-actions"><span class="settings-save-state">{saveLoop?'設定を保存中…':'変更は自動保存されます'}</span><button class="primary-button" onclick={()=>void closeSettings()} data-tooltip="設定を閉じる"><Icon name="check" size={14}/>OK</button></div>''',
    '''      </div>
      <div class="dialog-actions settings-dialog-actions"><span class="settings-save-state">{saveLoop?'設定を保存中…':'変更は自動保存されます'}</span><button class="primary-button" onclick={()=>void closeSettings()} data-tooltip="設定を閉じる"><Icon name="check" size={14}/>OK</button></div>''',
    "Close scrollable settings body before the persistent OK footer")

# Put content comparison and automatic recovery backup side by side; JSON backup buttons remain below.
settings = replace_once(settings,
    '''      <div class="storage-migration-card">
        <div class="recovery-backup-heading">旧・新保存先の内容照合 <span>削除は照合成功後のみ</span></div>''',
    '''      <div class="storage-backup-grid">
      <div class="storage-migration-card">
        <div class="recovery-backup-heading">旧・新保存先の内容照合 <span>削除は照合成功後のみ</span></div>''',
    "Start side-by-side comparison and backup cards")
settings = replace_once(settings,
    '''        <p>旧データを残したまま新しい保存先へコピーした記録を基準に、ファイルの相対パス・件数・合計サイズ・SHA-256、SQLite、設定JSON、WebView2の再起動後復元を確認します。翻訳データは意図的な除外項目として別に表示します。</p>''',
    '''        <p>移行時の記録と旧保存先を照合し、ファイルのSHA-256、SQLite、設定JSON、WebView2の復元状態を確認します。起動中のWebView2が排他使用しているCookiesは現保存先側を再オープンせず、旧側のハッシュと移行時記録で検証し、使用中として明示します。その他の永続ファイルや未知のロックは検査を省略せず、削除を保留します。</p>''',
    "Explain live-cookie comparison accurately without pretending current bytes were hashed")
in_use_block = '''          {#if storageReport.webviewFilesInUse.length>0}
            <div class="storage-difference-title">現保存先で使用中のWebView2ファイル</div>
            <p class="storage-live-files-note">これらはLotPromptのWebView2が使用中のため、現行ファイルの内容を再オープンしてハッシュ化していません。移行時に検証したハッシュと旧保存先の現在のハッシュを照合し、現保存先側のファイル存在を確認しています。現保存先のファイルは変更・削除しません。</p>
            <ul class="storage-difference-list">{#each storageReport.webviewFilesInUse as inUse (inUse.directory)}<li><strong>{inUse.directory}</strong><span>{inUse.fileCount.toLocaleString()} ファイル / {formatStorageBytes(inUse.totalSize)}・起動中使用のため現側SHA-256は未取得</span></li>{/each}</ul>
          {/if}
'''
settings = replace_once(settings,
    '''          {#if storageReport.excludedWebviewVolatile.length>0}
            <div class="storage-difference-title">移行対象外（WebView2一時データ）</div>''',
    in_use_block + '''          {#if storageReport.excludedWebviewVolatile.length>0}
            <div class="storage-difference-title">移行対象外（WebView2一時データ）</div>''',
    "Display current live WebView files separately from disposable cache")
settings = replace_once(settings,
    '''        {/if}
      </div>
      <div class="backup-buttons"><button class="secondary-button" onclick={onExport} data-tooltip="設定・ライブラリ・画面状態のバックアップJSONを書き出す">''',
    '''        {/if}
      </div>
      </div>
      <div class="backup-buttons"><button class="secondary-button" onclick={onExport} data-tooltip="設定・ライブラリ・画面状態のバックアップJSONを書き出す">''',
    "Close comparison/backup grid before JSON backup buttons")

style_anchor = '''<style>
  .storage-migration-card{margin:12px 0;padding:12px;border:1px solid #303741;border-radius:8px;background:#11151b;color:#d7dde6;display:grid;gap:10px;min-width:0}'''
style_new = '''<style>
  .settings-dialog-content{flex:1 1 auto;min-height:0;overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;display:flex;flex-direction:column;gap:6px;padding-right:2px}
  .settings-dialog .settings-dialog-actions{flex:0 0 auto}
  .storage-backup-grid{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(260px,1fr);align-items:start;gap:8px;min-width:0}
  .storage-backup-grid>*{min-width:0}
  .storage-backup-grid>.storage-migration-card{margin:0;padding:8px;gap:7px;min-width:0}
  .storage-backup-grid>.recovery-backup-card{margin:0;padding:8px;gap:6px;min-width:0;align-self:stretch}
  .storage-backup-grid .storage-migration-card p,.storage-backup-grid .recovery-backup-card p{font-size:10px;line-height:1.35}
  .storage-live-files-note{margin:0;color:#b8c6d7;font-size:10px;line-height:1.4}
  .storage-migration-card{margin:12px 0;padding:12px;border:1px solid #303741;border-radius:8px;background:#11151b;color:#d7dde6;display:grid;gap:10px;min-width:0}'''
settings = replace_once(settings, style_anchor, style_new,
                        "Add scroll-safe settings footer and side-by-side data/backup cards")
settings = replace_once(settings,
    '''  @media(max-width:620px){.storage-summary-grid{grid-template-columns:1fr}.storage-validation-list{grid-template-columns:1fr}}''',
    '''  @media(max-width:700px){.storage-backup-grid{grid-template-columns:minmax(0,1fr)}}
  @media(max-width:620px){.storage-summary-grid{grid-template-columns:1fr}.storage-validation-list{grid-template-columns:1fr}}''',
    "Collapse settings cards on narrow windows")
write(root, settings_path, settings)

# Focused regression check also proves prior tab-specific right-click operations remain usable.
new_test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(new URL(p, import.meta.url), 'utf8');
const pkg = JSON.parse(read('../package.json'));
assert.equal(pkg.version, '0.3.247');
const rust = read('../src-tauri/src/lib.rs');
const settings = read('../src/lib/SettingsPanel.svelte');
const editor = read('../src/lib/Editor.svelte');
assert.match(rust, /fn storage_is_current_webview_file_in_use\(path: &str\) -> bool/);
for (const file of ['Cookies', 'Cookies-wal', 'Cookies-shm', 'Cookies-journal']) assert.ok(rust.includes('"' + file + '"'), file + ' is classified only as a current live file');
assert.match(rust, /if exclude_webview_volatile && storage_is_current_webview_file_in_use\(&relative\)/);
assert.match(rust, /current_webview_files_in_use_keys\.contains\(&key\)/);
assert.match(rust, /webview_files_in_use: current_webview_files_in_use/);
assert.match(rust, /active_webview_cookie_db_is_skipped_only_on_current_scan/);
assert.match(settings, /webviewFilesInUse:Array<\{directory:string;fileCount:number;totalSize:number\}>/);
assert.match(settings, /<div class="settings-dialog-content">/);
const storageGridAt = settings.indexOf('<div class="storage-backup-grid">');
const comparisonCardAt = settings.indexOf('<div class="storage-migration-card">', storageGridAt);
const recoveryCardAt = settings.indexOf('<div class="recovery-backup-card">', comparisonCardAt);
const gridEndAt = settings.indexOf('</div>\n      <div class="backup-buttons">', recoveryCardAt);
assert.ok(storageGridAt >= 0 && comparisonCardAt > storageGridAt && recoveryCardAt > comparisonCardAt && gridEndAt > recoveryCardAt, 'comparison and recovery backup cards share one layout grid');
assert.ok(settings.includes('webviewFilesInUse'));
assert.match(settings, /storage-live-files-note/);
assert.match(settings, /現保存先のファイルは変更・削除しません/);
assert.match(settings, /settings-dialog-actions/);
assert.match(settings, /storage-backup-grid\{grid-template-columns:minmax\(0,1fr\)\}/);
// Native suppression must only consume blank-space events; custom tab/text context menus remain.
const handlerAt = editor.indexOf('function suppressNativeEditorTabBlankContextMenu(event:MouseEvent)');
assert.notEqual(handlerAt, -1);
const handler = editor.slice(handlerAt, editor.indexOf('\n  function openPromptTabContextMenu', handlerAt));
assert.match(handler, /target\?\.closest\('\.prompt-tab,button,input,textarea,select,\[role="button"\],\[contenteditable="true"\]'\)\)return/);
assert.match(editor, /oncontextmenu=\{\(event\)=>openPromptTabContextMenu\(/);
assert.match(editor, /class="prompt-input-context-menu"/);
console.log('Revision282: active Cookie DB is reported as in-use, persistent legacy bytes remain checked, settings cards are side-by-side, OK remains visible, and custom right-click menus are preserved.');
'''
write(root, "scripts/check-revision282-live-cookie-settings-layout.mjs", new_test)

# Version bump and regression-contract migration. No inherited test is removed or skipped.
package_path = root / "package.json"
package = json.loads(package_path.read_text(encoding="utf-8"))
if package.get("version") != "0.3.246":
    fail(f"package.json expected v0.3.246 but found {package.get('version')}")
package["version"] = "0.3.247"
package.setdefault("scripts", {})["check:revision282-live-cookie-settings-layout"] = "node scripts/check-revision282-live-cookie-settings-layout.mjs"
write(root, "package.json", json.dumps(package, ensure_ascii=False, indent=2) + "\n")

package_lock_path = root / "package-lock.json"
package_lock = json.loads(package_lock_path.read_text(encoding="utf-8"))
if package_lock.get("version") != "0.3.246" or package_lock.get("packages", {}).get("", {}).get("version") != "0.3.246":
    fail("package-lock.json version metadata mismatch before Revision282")
package_lock["version"] = "0.3.247"
package_lock["packages"][""]["version"] = "0.3.247"
write(root, "package-lock.json", json.dumps(package_lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = root / "src-tauri/tauri.conf.json"
tauri = json.loads(tauri_path.read_text(encoding="utf-8"))
if tauri.get("version") != "0.3.246":
    fail("tauri.conf.json version metadata mismatch before Revision282")
tauri["version"] = "0.3.247"
write(root, "src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo_path = "src-tauri/Cargo.toml"
write(root, cargo_path, replace_once(read(root, cargo_path), 'version = "0.3.246"', 'version = "0.3.247"', "Cargo.toml version"))
cargo_lock_path = "src-tauri/Cargo.lock"
write(root, cargo_lock_path, replace_once(read(root, cargo_lock_path), 'name = "prompt-studio"\nversion = "0.3.246"', 'name = "prompt-studio"\nversion = "0.3.247"', "Cargo.lock application package version"))

for relative in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    content = read(root, relative)
    content = replace_once(content, '<span class="version-tag" data-tauri-drag-region>0.3.246</span>', '<span class="version-tag" data-tauri-drag-region>0.3.247</span>', f"Visible version tag in {relative}")
    write(root, relative, content)

check_pattern = re.compile(r"^check:revision(20[3-9]|2[1-4][0-9]|2[5-6][0-9]|27[0-9]|28[0-2])(?:-|$)")
checks = {name: command for name, command in package["scripts"].items() if check_pattern.match(name)}
if len(checks) != 100:
    fail(f"Expected 100 active Revision203-282 checks after adding Revision282; found {len(checks)}")
if "check:revision282-live-cookie-settings-layout" not in checks:
    fail("Revision282 focused regression check was not registered")
test_paths = set()
for name, command in checks.items():
    match = re.search(r"(?P<path>scripts/check-revision[^\s]+\.(?:mjs|js|ts))", command)
    if not match:
        fail(f"Could not determine source path for check {name}: {command}")
    relative = match.group("path")
    if not (root / relative).is_file():
        fail(f"Regression test file missing for {name}: {relative}")
    test_paths.add(relative)
if len(test_paths) != 100:
    fail(f"Expected 100 unique regression tests, found {len(test_paths)}")
old_forms = ("0.3.246", r"0\.3\.246", r"0\\.3\\.246")
new_forms = ("0.3.247", r"0\.3\.247", r"0\\.3\\.247")
version_marker = re.compile(r"version|version-tag|Cargo\.(?:toml|lock)", re.IGNORECASE)
changed_files = changed_literals = 0
for relative in sorted(test_paths):
    path = root / relative
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    changed = False
    for index, line in enumerate(lines):
        if version_marker.search(line):
            for old, new in zip(old_forms, new_forms):
                count = line.count(old)
                if count:
                    line = line.replace(old, new)
                    changed_literals += count
                    changed = True
            lines[index] = line
    if changed:
        path.write_text("".join(lines), encoding="utf-8", newline="\n")
        changed_files += 1
for relative in sorted(test_paths):
    for line in (root / relative).read_text(encoding="utf-8").splitlines():
        if version_marker.search(line) and any(old in line for old in old_forms):
            fail(f"Stale v0.3.246 assertion remains in {relative}")

write(root, "docs/REVISION282_LIVE_WEBVIEW_COOKIE_AND_SETTINGS_LAYOUT.md", """# Revision282 — live WebView2 cookie comparison and compact Settings layout

## Root cause
The current WebView2 profile is actively used by LotPrompt. The Network/Cookies database and its WAL/SHM/journal sidecars may be opened with a Windows sharing lock, so reopening it for SHA-256 while the app runs fails with OS error 32.

## Safe comparison behavior
- Only exact EBWebView/.../Network/Cookies, Cookies-wal, Cookies-shm and Cookies-journal paths on the current target tree are treated as live/in-use, and only for comparison's current-side scan.
- The retained legacy WebView tree is still opened and hashed. Its bytes/size must match the migration-time record or the compare records a difference and blocks deletion.
- The new target Cookie file must be present in the current profile walk; absence still blocks safe deletion. The current file's live bytes are explicitly not claimed to have been SHA-256 checked while WebView2 owns the handle. The original migration copy was verified; the active target remains untouched.
- Persistent Local Storage, IndexedDB and all other WebView files remain hashed. Any unknown locked file continues to make comparison fail closed. GPU cache exclusions remain separately labeled as regenerable volatile data.
- The compare report lists current in-use files separately, avoiding the inaccurate claim that Cookies is disposable cache.

## Settings layout
- Put the comparison card and automatic recovery backup card side by side at normal widths, stacking on narrow windows.
- Make settings body scroll independently and keep OK visible at the bottom. JSON backup export/restore actions remain below the two cards.

## Unchanged safeguards
- No change to the LotPrompt process name or Tauri identifier.
- No change to off-screen pane geometry, Compact/Default pane state, or group resize snap.
- The old PromptStudio and WebView source folders are not deleted by this patch; explicit deletion remains gated by the fresh comparison report and WebView restart probe.
""")
write(root, "docs/REVISION282_TEST_RESULTS.md", """# Revision282 required Windows verification

The Windows CI job must verify:
- all 100 inherited/current Revision203-282 checks pass; prior tests remain registered.
- Svelte strict-check and production build pass, including the scrollable settings body and side-by-side layout.
- Rust unit test deliberately holds the current Cookies file with Windows share_mode(0) and confirms the current scan records it as in-use without opening it; legacy Cookies and persistent WebView files remain hashed.
- Comparison reports live files separately and does not interpret them as disposable cache.
- Unknown locks, altered legacy bytes, missing current files, SQLite/JSON errors and an unverified WebView restart probe still block legacy deletion.
- NSIS build, seeded migration, repeat startup, old-data retention and published-installer SHA-256 read-back all pass.

This is a required test plan, not a pass claim until the Windows job succeeds.
""")

if json.loads(read(root, "src-tauri/tauri.conf.json")).get("identifier") != "jp.promptstudio":
    fail("Tauri identity changed unexpectedly")
if json.loads(read(root, "src-tauri/tauri.conf.json")).get("mainBinaryName") != "LotPrompt":
    fail("LotPrompt main binary identity changed unexpectedly")

print(f"Revision282 applied: v0.3.247; {len(checks)} tests retained; {changed_literals} test version literals updated in {changed_files} files.")
