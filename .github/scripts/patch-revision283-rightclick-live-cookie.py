#!/usr/bin/env python3
# Revision283: scope Editor right-click suppression to the true blank hit target and harden live-cookie path detection.
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

def fail(message: str) -> None:
    raise SystemExit(f"Revision283 patch rejected: {message}")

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
    fail("usage: patch-revision283-rightclick-live-cookie.py <source-root>")
root = Path(sys.argv[1]).resolve()
if not (root / "src-tauri/src/lib.rs").is_file():
    fail("invalid source root")

# Make current-live-cookie matching resilient to either the full userdata-relative path,
# an EBWebView-root-relative profile path, or an absolute Windows path. This function is
# invoked only by the current-tree scan when live WebView exclusions are enabled; the
# retained legacy tree continues through the full SHA-256 scan.
rust_path = "src-tauri/src/lib.rs"
rust = read(root, rust_path)
old_classifier = '''fn storage_is_current_webview_file_in_use(path: &str) -> bool {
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
}'''
new_classifier = '''fn storage_is_current_webview_file_in_use(path: &str) -> bool {
    let normalized = path.replace('\\\\', "/");
    let parts: Vec<&str> = normalized.split('/').filter(|part| !part.is_empty()).collect();
    if parts.len() < 3 {
        return false;
    }
    let leaf = parts[parts.len() - 1];
    let parent = parts[parts.len() - 2];
    let is_cookie_database = parent.eq_ignore_ascii_case("Network")
        && ["Cookies", "Cookies-wal", "Cookies-shm", "Cookies-journal"]
            .iter()
            .any(|known| leaf.eq_ignore_ascii_case(known));
    if !is_cookie_database {
        return false;
    }

    // Accept the full current-userdata path (including drive letters), the userdata-relative
    // EBWebView/... path, or a path relative to the EBWebView profile root. Do not match an
    // arbitrary unrelated Network/Cookies file elsewhere in the current userdata.
    if let Some(index) = parts.iter().position(|part| part.eq_ignore_ascii_case("EBWebView")) {
        return parts.len().saturating_sub(index) >= 4;
    }
    parts.len() == 3 && (
        parts[0].eq_ignore_ascii_case("Default")
            || parts[0].eq_ignore_ascii_case("System Profile")
            || parts[0].to_ascii_lowercase().starts_with("profile ")
    )
}'''
rust = replace_once(rust, old_classifier, new_classifier,
                    "Recognize current WebView cookies regardless of scan-root-relative path shape")

# Keep the pre-hash exclusion, and add a narrowly scoped fallback when opening a recognized
# current Cookies database returns Windows sharing/lock violations. Other locked files still fail closed.
old_hash = '''                records.push(StorageFileRecord { relative_path: relative, size: metadata.len(), sha256: storage_hash_file(&path)? });'''
new_hash = '''                let sha256 = match storage_hash_file(&path) {
                    Ok(hash) => hash,
                    Err(error) if exclude_webview_volatile
                        && storage_is_current_webview_file_in_use(&relative)
                        && (error.contains("(os error 32)") || error.contains("(os error 33)")) => {
                        excluded.push(StorageExcludedRecord { directory: relative, file_count: 1, total_size: metadata.len() });
                        continue;
                    }
                    Err(error) => return Err(error),
                };
                records.push(StorageFileRecord { relative_path: relative, size: metadata.len(), sha256 });'''
rust = replace_once(rust, old_hash, new_hash,
                    "Fail closed on unknown locks but classify Windows sharing violations for current Cookies")
# Expand the existing lock regression test with all supported path shapes and an unrelated-path negative case.
rust = replace_once(rust,
    '''        assert!(storage_is_current_webview_file_in_use("EBWebView/Default/Network/Cookies"));
        assert!(storage_is_current_webview_file_in_use("EBWebView/Default/Network/Cookies-wal"));''',
    '''        assert!(storage_is_current_webview_file_in_use("EBWebView/Default/Network/Cookies"));
        assert!(storage_is_current_webview_file_in_use("C:/Users/test/AppData/Local/LotPrompt_userdata/EBWebView/Default/Network/Cookies"));
        assert!(storage_is_current_webview_file_in_use("Default/Network/Cookies"));
        assert!(storage_is_current_webview_file_in_use("EBWebView/Default/Network/Cookies-wal"));
        assert!(!storage_is_current_webview_file_in_use("unrelated/Network/Cookies"));''',
    "Test full, profile-root-relative, and unrelated Cookie paths")
write(root, rust_path, rust)

# Limit native-menu suppression to the actual blank surface. Any contextmenu event that
# originates from a descendant is left to that element's own handler/default behavior.
editor_path = "src/lib/Editor.svelte"
editor = read(root, editor_path)
old_handler = '''  function suppressNativeEditorTabBlankContextMenu(event:MouseEvent){
    const target=event.target instanceof Element?event.target:null;
    // This handler is attached directly to .prompt-tab-strip, the element that owns
    // the trailing blank area. Existing tab menus, buttons and text-edit menus survive.
    if(target?.closest('.prompt-tab,button,input,textarea,select,[role="button"],[contenteditable="true"]'))return;
    if(!(event.currentTarget instanceof HTMLElement)||!event.currentTarget.matches('.prompt-tab-strip,.field-heading.prompt-field-heading,.field-heading.trigger-heading'))return;
    event.preventDefault();
    event.stopPropagation();
  }'''
new_handler = '''  function suppressNativeEditorTabBlankContextMenu(event:MouseEvent){
    const target=event.target instanceof Element?event.target:null;
    const current=event.currentTarget instanceof HTMLElement?event.currentTarget:null;
    if(!current||!current.matches('.prompt-tab-strip,.field-heading.prompt-field-heading,.field-heading.trigger-heading'))return;
    // Preserve every descendant's context menu. Suppression is only for a genuine blank
    // hit on the strip/heading itself, not for labels, controls, tabs or editable content.
    if(target&&target!==current)return;
    if(target?.closest('.prompt-tab,button,input,textarea,select,[role="button"],[contenteditable="true"]'))return;
    event.preventDefault();
    event.stopPropagation();
  }'''
editor = replace_once(editor, old_handler, new_handler,
                      "Restrict native context-menu suppression to direct blank-surface hits")
write(root, editor_path, editor)

# Update the inherited source-contract checks to the new precise event scope. These tests
# previously required a direct event.currentTarget.matches(...) expression and did not assert
# that descendant events return before preventDefault(). Keep all checks and custom-menu
# wiring assertions; change only assertions that encoded the previous handler implementation.
path273 = "scripts/check-revision273-tab-blank-context-menu.mjs"
test273 = read(root, path273)
test273 = replace_once(test273,
    '''assert.ok(editor.includes("if(target?.closest('.prompt-tab,button,input,textarea,select,[role=\"button\"],[contenteditable=\"true\"]'))return;"));''',
    '''assert.ok(editor.includes("if(target&&target!==current)return;"));
assert.ok(editor.includes("if(target?.closest('.prompt-tab,button,input,textarea,select,[role=\"button\"],[contenteditable=\"true\"]'))return;"));''',
    "Revision273 test asserts descendant events return before suppression")
test273 = replace_once(test273,
    '''assert.ok(editor.includes("event.currentTarget.matches('.prompt-tab-strip,.field-heading.prompt-field-heading,.field-heading.trigger-heading')"));''',
    '''assert.ok(editor.includes("current.matches('.prompt-tab-strip,.field-heading.prompt-field-heading,.field-heading.trigger-heading')"));''',
    "Revision273 test follows the normalized currentTarget local")
write(root, path273, test273)

path274 = "scripts/check-revision274-input-tab-blank-context-menu.mjs"
test274 = read(root, path274)
test274 = replace_once(test274,
    String.raw`assert.match(editor, /if\(target\?\.closest\('\.prompt-tab,button,input,textarea,select,\[role="button"\],\[contenteditable="true"\]'\)\)return;/);`,
    String.raw`assert.match(editor, /if\(target&&target!==current\)return;/);
assert.match(editor, /if\(target\?\.closest\('\.prompt-tab,button,input,textarea,select,\[role="button"\],\[contenteditable="true"\]'\)\)return;/);`,
    "Revision274 test requires strict blank-hit guard and preserves child controls")
test274 = replace_once(test274,
    String.raw`assert.match(editor, /event\.currentTarget\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);`,
    String.raw`assert.match(editor, /current\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);`,
    "Revision274 test follows currentTarget local")
write(root, path274, test274)

path277 = "scripts/check-revision277-context-menu.mjs"
test277 = read(root, path277)
test277 = replace_once(test277,
    String.raw`assert.match(fn,/event\.currentTarget\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);`,
    String.raw`assert.match(fn,/current\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);
assert.match(fn,/if\(target&&target!==current\)return/);`,
    "Revision277 check follows precise direct-hit scope")
write(root, path277, test277)

path281 = "scripts/check-revision281-editor-tab-blank-context-menu.mjs"
test281 = read(root, path281)
test281 = replace_once(test281,
    String.raw`assert.match(editor, /event\.currentTarget\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);`,
    String.raw`assert.match(editor, /current\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);
assert.match(editor, /if\(target&&target!==current\)return/);`,
    "Revision281 Editor check follows precise direct-hit scope")
write(root, path281, test281)

path281Storage = "scripts/check-revision281-storage-locked-webview-cache.mjs"
test281Storage = read(root, path281Storage)
test281Storage = replace_once(test281Storage,
    String.raw`assert.match(editor, /event\.currentTarget\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);`,
    String.raw`assert.match(editor, /current\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);
assert.match(editor, /if\(target&&target!==current\)return/);`,
    "Revision281 storage check follows Editor direct-hit scope")
write(root, path281Storage, test281Storage)

# Add a regression check for the precise bug and the retained data-safety rules.
new_test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(new URL(p, import.meta.url), 'utf8');
const pkg = JSON.parse(read('../package.json'));
assert.equal(pkg.version, '0.3.248');
const rust = read('../src-tauri/src/lib.rs');
const editor = read('../src/lib/Editor.svelte');
const handlerAt = editor.indexOf('function suppressNativeEditorTabBlankContextMenu(event:MouseEvent)');
assert.notEqual(handlerAt, -1);
const handler = editor.slice(handlerAt, editor.indexOf('\n  function openPromptTabContextMenu', handlerAt));
assert.match(handler, /const current=event\.currentTarget instanceof HTMLElement\?event\.currentTarget:null/);
assert.match(handler, /if\(target&&target!==current\)return/);
assert.ok(handler.indexOf('if(target&&target!==current)return') < handler.indexOf('event.preventDefault()'));
assert.match(editor, /oncontextmenu=\{\(event\)=>openPromptTabContextMenu\('positive',tab\.id,event\)\}/);
assert.match(editor, /oncontextmenu=\{\(event\)=>openPromptTabContextMenu\('negative',tab\.id,event\)\}/);
assert.match(editor, /oncontextmenu=\{\(event\)=>openPromptTabContextMenu\('trigger',tab\.id,event\)\}/);
assert.match(editor, /oncontextmenu=\{\(event\)=>openPromptInputContextMenu\('lora',event\)\}/);
assert.ok(read('../src/lib/PromptField.svelte').includes('onContextMenu'));
assert.match(rust, /parts\.iter\(\)\.position\(\|part\| part\.eq_ignore_ascii_case\("EBWebView"\)\)/);
assert.match(rust, /parts\[0\]\.eq_ignore_ascii_case\("Default"\)/);
assert.match(rust, /error\.contains\("\(os error 32\)"\).*error\.contains\("\(os error 33\)"\)/s);
assert.match(rust, /active_webview_cookie_db_is_skipped_only_on_current_scan/);
assert.match(rust, /let \(legacy_records, _\) = storage_scan_webview_tree\(&legacy_webview\)\.unwrap\(\)/);
console.log('Revision283: child right-click handlers are not intercepted, and current live Cookies locks are excluded only on the current scan; legacy hashes and unknown-lock failures remain.');
'''
write(root, "scripts/check-revision283-rightclick-live-cookie.mjs", new_test)

package_path = root / "package.json"
package = json.loads(package_path.read_text(encoding="utf-8"))
if package.get("version") != "0.3.247":
    fail(f"package.json expected v0.3.247 but found {package.get('version')}")
package["version"] = "0.3.248"
package.setdefault("scripts", {})["check:revision283-rightclick-live-cookie"] = "node scripts/check-revision283-rightclick-live-cookie.mjs"
write(root, "package.json", json.dumps(package, ensure_ascii=False, indent=2) + "\n")

package_lock_path = root / "package-lock.json"
package_lock = json.loads(package_lock_path.read_text(encoding="utf-8"))
if package_lock.get("version") != "0.3.247" or package_lock.get("packages", {}).get("", {}).get("version") != "0.3.247":
    fail("package-lock.json version metadata mismatch before Revision283")
package_lock["version"] = "0.3.248"
package_lock["packages"][""]["version"] = "0.3.248"
write(root, "package-lock.json", json.dumps(package_lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = root / "src-tauri/tauri.conf.json"
tauri = json.loads(tauri_path.read_text(encoding="utf-8"))
if tauri.get("version") != "0.3.247":
    fail("tauri.conf.json version metadata mismatch before Revision283")
tauri["version"] = "0.3.248"
write(root, "src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo_path = "src-tauri/Cargo.toml"
write(root, cargo_path, replace_once(read(root, cargo_path), 'version = "0.3.247"', 'version = "0.3.248"', "Cargo.toml version"))
cargo_lock_path = "src-tauri/Cargo.lock"
write(root, cargo_lock_path, replace_once(read(root, cargo_lock_path), 'name = "prompt-studio"\nversion = "0.3.247"', 'name = "prompt-studio"\nversion = "0.3.248"', "Cargo.lock application package version"))

for relative in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    content = read(root, relative)
    content = replace_once(content, '<span class="version-tag" data-tauri-drag-region>0.3.247</span>', '<span class="version-tag" data-tauri-drag-region>0.3.248</span>', f"Visible version tag in {relative}")
    write(root, relative, content)

# Migrate version assertions without removing or skipping any inherited regression checks.
check_pattern = re.compile(r"^check:revision(20[3-9]|2[1-4][0-9]|2[5-6][0-9]|27[0-9]|28[0-3])(?:-|$)")
checks = {name: command for name, command in package["scripts"].items() if check_pattern.match(name)}
if len(checks) != 101:
    fail(f"Expected 101 active Revision203-283 checks after adding Revision283; found {len(checks)}")
if "check:revision283-rightclick-live-cookie" not in checks:
    fail("Revision283 focused regression check was not registered")
test_paths = set()
for name, command in checks.items():
    match = re.search(r"(?P<path>scripts/check-revision[^\s]+\.(?:mjs|js|ts))", command)
    if not match:
        fail(f"Could not determine source path for check {name}: {command}")
    relative = match.group("path")
    if not (root / relative).is_file():
        fail(f"Regression test file missing for {name}: {relative}")
    test_paths.add(relative)
if len(test_paths) != 101:
    fail(f"Expected 101 unique regression tests, found {len(test_paths)}")
old_forms = ("0.3.247", r"0\.3\.247", r"0\\.3\\.247")
new_forms = ("0.3.248", r"0\.3\.248", r"0\\.3\\.248")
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
            fail(f"Stale v0.3.247 assertion remains in {relative}")

write(root, "docs/REVISION283_CONTEXT_MENU_AND_LIVE_COOKIE_FIX.md", """# Revision283 — right-click regression and live WebView2 Cookies lock

## Right-click regression
Revision281 attached the native-menu suppressor to the full input-field heading. The previous handler returned only for known selectors but could still cancel context-menu events targeted at non-interactive descendants. Revision283 allows suppression only when hit testing lands directly on the blank heading/strip surface. Descendant tab context menus, tab-set title menus, text edit menus and prompt-field custom menus remain untouched.

## Live Cookies comparison
The current LotPrompt userdata contains its active WebView2 profile at EBWebView/Default/Network/Cookies. Revision283 recognizes full absolute paths, userdata-relative paths and profile-root-relative paths. It skips hashing only those exact current WebView Cookies database files when sharing locks are reported. Unknown locks still fail closed. The retained legacy WebView source continues through SHA-256 comparison with the migration manifest; current live Cookies is reported as in-use, not declared byte-verified.

## Deletion safety
A failed comparison continues to block deletion of old PromptStudio/jp.promptstudio data. No deletion bypass or generic locked-file exclusion is added. The current LotPrompt_userdata directory is not part of the legacy deletion target.

## Required verification
All 101 inherited/current Revision203–283 checks; Svelte/Vite production build; Rust tests including full-path/profile-root Cookies classification; Windows installer creation; seeded migration; repeat startup; and downloaded installer size/SHA-256 read-back.
""")
write(root, "docs/REVISION283_TEST_RESULTS.md", """# Revision283 verification gates

Required in the Windows release workflow:
- 101 regression checks pass; no inherited check is removed or skipped.
- Right-click on tab body opens the tab menu, textareas retain their custom context menus, and only a direct blank heading/strip hit suppresses the native menu.
- Current Cookies paths in full, userdata-relative and profile-root-relative forms are classified; current-side exclusive Cookies locks do not fail the scan.
- Persistent Local Storage and IndexedDB remain hash-checked.
- Legacy WebView Cookies are still hash-checked; any changed/missing old file or unknown locked file blocks deletion.
- Svelte strict checking, Vite build, Rust unit tests, NSIS packaging, migration/repeat-startup smoke and published installer SHA-256 read-back pass.

This is a required verification plan, not a pass claim until the Windows workflow completes successfully.
""")

if json.loads(read(root, "src-tauri/tauri.conf.json")).get("identifier") != "jp.promptstudio":
    fail("Tauri identity changed unexpectedly")
if json.loads(read(root, "src-tauri/tauri.conf.json")).get("mainBinaryName") != "LotPrompt":
    fail("LotPrompt main binary identity changed unexpectedly")

print(f"Revision283 applied: v0.3.248; {len(checks)} checks retained; {changed_literals} version literals updated in {changed_files} inherited test files.")
