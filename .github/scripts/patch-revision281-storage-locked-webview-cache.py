#!/usr/bin/env python3
# Revision281: cover the actual Editor blank hit area, classify live WebView2 GPU caches as volatile, and fix the Revision280 helper import.
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def fail(message: str) -> None:
    raise SystemExit(message)


def read_text(root: Path, relative: str) -> str:
    path = root / relative
    if not path.is_file():
        fail(f"Required source file is missing: {relative}")
    return path.read_text(encoding="utf-8")


def write_text(root: Path, relative: str, content: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def replace_once(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count != 1:
        fail(f"{label}: expected one exact source anchor, found {count}")
    return content.replace(old, new, 1)


if len(sys.argv) != 2:
    fail("usage: patch-revision281-storage-locked-webview-cache.py <source-root>")
root = Path(sys.argv[1]).resolve()
if not root.is_dir():
    fail(f"Source directory does not exist: {root}")

# Revision280 references this helper to derive a deterministic scroll extent but omitted
# it from Library.svelte's import. Keep the shared implementation in libraryLayout.ts.
library = read_text(root, "src/lib/Library.svelte")
library = replace_once(
    library,
    "import { paneColumnCountFor, paneRowCountFor",
    "import { freePaneWorkspaceExtent, paneColumnCountFor, paneRowCountFor",
    "Import the existing free-pane workspace extent helper",
)
write_text(root, "src/lib/Library.svelte", library)

# The tab-strip itself is width-to-content while the free space lives in the field heading.
# Handle the blank part on the row owner, preserving tab-specific and text-edit context menus.
editor = read_text(root, "src/lib/Editor.svelte")
editor = replace_once(
    editor,
    "if(!(event.currentTarget instanceof HTMLElement)||!event.currentTarget.matches('.prompt-tab-strip'))return;",
    "if(!(event.currentTarget instanceof HTMLElement)||!event.currentTarget.matches('.prompt-tab-strip,.field-heading.prompt-field-heading,.field-heading.trigger-heading'))return;",
    "Allow the guard to receive the actual outer heading blank-space event",
)
heading_old = '<div class="field-heading prompt-field-heading" role="group">'
heading_new = '<div class="field-heading prompt-field-heading" role="group" oncontextmenu={suppressNativeEditorTabBlankContextMenu}>'
heading_count = editor.count(heading_old)
if heading_count != 2:
    fail(f"Expected 2 Positive/Negative heading rows, found {heading_count}")
editor = editor.replace(heading_old, heading_new)
trigger_old = '<div class="field-heading trigger-heading" role="group">'
trigger_new = '<div class="field-heading trigger-heading" role="group" oncontextmenu={suppressNativeEditorTabBlankContextMenu}>'
editor = replace_once(editor, trigger_old, trigger_new, "Attach guard to Trigger heading blank space")
write_text(root, "src/lib/Editor.svelte", editor)

# Strengthen the inherited tests: the inner tab strip alone does not cover the trailing
# blank region because CSS keeps the strip content-width. Assert the outer heading handler.
context274 = read_text(root, "scripts/check-revision274-input-tab-blank-context-menu.mjs")
context274 = replace_once(
    context274,
    r"assert.match(editor, /event\.currentTarget\.matches\('\.prompt-tab-strip'\)/);",
    r"assert.match(editor, /event\.currentTarget\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);",
    "Update Revision274 accepted event regions",
)
context274 = replace_once(
    context274,
    "  assert.ok(!headingTag.includes('oncontextmenu='), 'heading outside the tab-strip blank area remains untouched');",
    "  assert.match(headingTag,/oncontextmenu=\\{suppressNativeEditorTabBlankContextMenu\\}/, selector + ' heading handles the trailing blank gap');",
    "Assert parent heading blank-gap handler",
)
write_text(root, "scripts/check-revision274-input-tab-blank-context-menu.mjs", context274)

context277 = read_text(root, "scripts/check-revision277-context-menu.mjs")
context277 = replace_once(
    context277,
    r"assert.match(fn,/event\.currentTarget\.matches\('\.prompt-tab-strip'\)/);",
    r"assert.match(fn,/event\.currentTarget\.matches\('\.prompt-tab-strip,\.field-heading\.prompt-field-heading,\.field-heading\.trigger-heading'\)/);",
    "Update Revision277 accepted context-menu hit areas",
)
write_text(root, "scripts/check-revision277-context-menu.mjs", context277)

# Update inherited tests that previously required the whole heading to stay handler-free.
# That was too broad: the blank area is part of the heading; interactive descendants remain excluded.
context273_pin = read_text(root, "scripts/check-revision273-pin-types-a11y.mjs")
context273_pin = replace_once(
    context273_pin,
    "  assert.ok(!headingTag.includes('oncontextmenu='), label + ' leaves the rest of the header context menu unchanged');",
    "  assert.match(headingTag,/oncontextmenu=\\{suppressNativeEditorTabBlankContextMenu\\}/, label + ' outer heading suppresses only the blank gap');",
    "Update Revision273 pin/a11y contract for outer blank-gap guard",
)
write_text(root, "scripts/check-revision273-pin-types-a11y.mjs", context273_pin)

context273_blank = read_text(root, "scripts/check-revision273-tab-blank-context-menu.mjs")
context273_blank = replace_once(
    context273_blank,
    "assert.ok(editor.includes(\"event.currentTarget.matches('.prompt-tab-strip')\"));",
    "assert.ok(editor.includes(\"event.currentTarget.matches('.prompt-tab-strip,.field-heading.prompt-field-heading,.field-heading.trigger-heading')\"));",
    "Update Revision273 guard selector contract",
)
context273_blank = replace_once(
    context273_blank,
    "  assert.ok(!headingTag.includes('oncontextmenu='), headingClass + ' does not suppress context menus outside the tab strip');",
    "  assert.ok(headingTag.includes('oncontextmenu={suppressNativeEditorTabBlankContextMenu}'), headingClass + ' outer heading catches the blank gap while interactive descendants remain excluded');",
    "Update Revision273 tab-gap contract for expanded hit area",
)
write_text(root, "scripts/check-revision273-tab-blank-context-menu.mjs", context273_blank)

rust = read_text(root, "src-tauri/src/lib.rs")
rust = replace_once(
    rust,
    '''        "/cache/", "/code cache/", "/gpucache/", "/grshadercache/", "/dawncache/",
        "/crashpad/", "/browsermetrics/", "/optimization_guide_prediction_model/",
        "/safe browsing/", "/shadercache/", "/webview2/crashpad/",''',
    '''        "/cache/", "/code cache/", "/gpucache/", "/gpupersistentcache/",
        "/dawngraphitecache/", "/dawnwebgpucache/", "/grshadercache/", "/dawncache/",
        "/crashpad/", "/browsermetrics/", "/optimization_guide_prediction_model/",
        "/safe browsing/", "/shadercache/", "/webview2/crashpad/",''',
    "Classify WebView2 GPUPersistentCache/DawnGraphiteCache as regenerable volatile data",
)

# Older v0.3.244 migration manifests may contain hashes for these folders, because the
# earlier build did not classify them as volatile. Do not report those records as missing
# from the source after the new scanner deliberately excludes them.
rust = replace_once(
    rust,
    '''        for original in manifest_files {
            if !seen.contains(&storage_relative_key(&original.relative_path)) {
                record_diff("removed-from-legacy", &format!("{kind}:{}", original.relative_path), "旧保存先からは見つかりません。移行後の旧側変更として記録しました。".into());
            }
        }''',
    '''        for original in manifest_files {
            if !seen.contains(&storage_relative_key(&original.relative_path)) {
                if kind == "webview" && storage_is_volatile_webview_path(&original.relative_path) {
                    continue;
                }
                record_diff("removed-from-legacy", &format!("{kind}:{}", original.relative_path), "旧保存先からは見つかりません。移行後の旧側変更として記録しました。".into());
            }
        }''',
    "Ignore prior-manifest records for cache paths newly classified as volatile",
)

# Capture both source and current cache exclusions so the comparison UI explains what was
# skipped. This only changes the exclusion report; permanent WebView data is still hashed.
rust = replace_once(
    rust,
    "    let (current_files, _) = storage_scan_tree(root, false, true)?;",
    "    let (current_files, current_webview_volatile) = storage_scan_tree(root, false, true)?;",
    "Retain current WebView volatile-cache exclusions for the report",
)
rust = replace_once(
    rust,
    "    let (legacy_webview_files, _current_webview_volatile) = storage_scan_webview_tree(&legacy_webview)?;",
    "    let (legacy_webview_files, legacy_webview_volatile) = storage_scan_webview_tree(&legacy_webview)?;",
    "Retain legacy WebView volatile-cache exclusions for the report",
)
rust = replace_once(
    rust,
    "    drop(compare_source);\n    if manifest.recovery_source_external {",
    '''    drop(compare_source);
    let mut excluded_webview_volatile_by_key: HashMap<String, StorageExcludedRecord> = HashMap::new();
    for record in &manifest.excluded_webview_volatile {
        excluded_webview_volatile_by_key.insert(storage_relative_key(&record.directory), record.clone());
    }
    for record in &legacy_webview_volatile {
        excluded_webview_volatile_by_key.insert(storage_relative_key(&record.directory), record.clone());
    }
    // Prefer the current target's size/count when the same cache path exists in both roots.
    for record in &current_webview_volatile {
        excluded_webview_volatile_by_key.insert(storage_relative_key(&record.directory), record.clone());
    }
    let mut excluded_webview_volatile: Vec<StorageExcludedRecord> =
        excluded_webview_volatile_by_key.into_values().collect();
    excluded_webview_volatile.sort_by(|a, b| a.directory.cmp(&b.directory));
    if manifest.recovery_source_external {''',
    "Merge old-manifest, legacy and current volatile-cache exclusions without duplicate paths",
)
rust = replace_once(
    rust,
    "        excluded_webview_volatile: manifest.excluded_webview_volatile,",
    "        excluded_webview_volatile,",
    "Return current volatile-cache exclusions in the comparison report",
)

# Preserve existing volatile-path and persistent-state assertions; add a Windows test that
# opens the GPU cache with share_mode(0), reproducing the access-denied sharing lock.
old_test = '''    #[test]
    fn webview_volatile_files_are_classified_without_content_caches() {
        assert!(storage_is_volatile_webview_path("EBWebView/Default/Cache/data_0"));
        assert!(storage_is_volatile_webview_path("EBWebView/SingletonLock"));
        assert!(!storage_is_volatile_webview_path("EBWebView/Default/Local Storage/leveldb/000003.log"));
        assert!(!storage_is_volatile_webview_path("EBWebView/Default/IndexedDB/app/indexeddb.leveldb/000003.log"));
    }'''
new_test = '''    #[test]
    fn webview_volatile_files_are_classified_without_content_caches() {
        assert!(storage_is_volatile_webview_path("EBWebView/Default/Cache/data_0"));
        assert!(storage_is_volatile_webview_path("EBWebView/SingletonLock"));
        assert!(storage_is_volatile_webview_path("EBWebView/GPUPersistentCache/DawnGraphiteCache/012345/cache.db"));
        assert!(storage_is_volatile_webview_path("EBWebView/DawnGraphiteCache/012345/cache.db"));
        assert!(!storage_is_volatile_webview_path("EBWebView/Default/Local Storage/leveldb/000003.log"));
        assert!(!storage_is_volatile_webview_path("EBWebView/Default/IndexedDB/app/indexeddb.leveldb/000003.log"));
    }

    #[test]
    fn locked_webview_gpu_cache_is_excluded_before_hashing() {
        let root = std::env::temp_dir().join(format!("lotprompt-webview-cache-lock-{}", Uuid::new_v4()));
        let legacy_webview = root.join("jp.promptstudio");
        let current_root = root.join("LotPrompt_userdata");
        let cache_relative = Path::new("EBWebView")
            .join("GPUPersistentCache")
            .join("DawnGraphiteCache")
            .join("012345")
            .join("cache.db");
        let persistent_relative = Path::new("EBWebView")
            .join("Default")
            .join("Local Storage")
            .join("leveldb")
            .join("000003.log");
        let legacy_cache = legacy_webview.join(&cache_relative);
        let current_cache = current_root.join(&cache_relative);
        let legacy_persistent = legacy_webview.join(&persistent_relative);
        let current_persistent = current_root.join(&persistent_relative);
        for path in [&legacy_cache, &current_cache, &legacy_persistent, &current_persistent] {
            fs::create_dir_all(path.parent().unwrap()).unwrap();
        }
        fs::write(&legacy_cache, b"legacy-gpu-cache").unwrap();
        fs::write(&current_cache, b"current-gpu-cache").unwrap();
        fs::write(&legacy_persistent, b"legacy-persistent-webview-state").unwrap();
        fs::write(&current_persistent, b"current-persistent-webview-state").unwrap();

        #[cfg(windows)]
        let _legacy_lock = {
            use std::os::windows::fs::OpenOptionsExt;
            std::fs::OpenOptions::new().read(true).share_mode(0).open(&legacy_cache).unwrap()
        };
        #[cfg(not(windows))]
        let _legacy_lock = File::open(&legacy_cache).unwrap();

        #[cfg(windows)]
        let _current_lock = {
            use std::os::windows::fs::OpenOptionsExt;
            std::fs::OpenOptions::new().read(true).share_mode(0).open(&current_cache).unwrap()
        };
        #[cfg(not(windows))]
        let _current_lock = File::open(&current_cache).unwrap();

        let (legacy_records, legacy_excluded) = storage_scan_webview_tree(&legacy_webview).unwrap();
        let (current_records, current_excluded) = storage_scan_tree(&current_root, false, true).unwrap();
        assert!(!legacy_records.iter().any(|record| record.relative_path.ends_with("cache.db")));
        assert!(!current_records.iter().any(|record| record.relative_path.ends_with("cache.db")));
        assert!(legacy_records.iter().any(|record| record.relative_path.ends_with("000003.log") && record.sha256.len() == 64));
        assert!(current_records.iter().any(|record| record.relative_path.ends_with("000003.log") && record.sha256.len() == 64));
        assert!(legacy_excluded.iter().any(|record| record.directory.to_ascii_lowercase().contains("gpupersistentcache")));
        assert!(current_excluded.iter().any(|record| record.directory.to_ascii_lowercase().contains("gpupersistentcache")));
        drop(_legacy_lock);
        drop(_current_lock);
        let _ = fs::remove_dir_all(root);
    }'''
rust = replace_once(rust, old_test, new_test, "Add exclusive-lock regression for WebView2 GPU cache scanning")
write_text(root, "src-tauri/src/lib.rs", rust)

comparison_test = read_text(root, "scripts/check-revision276-storage-comparison.mjs")
comparison_anchor = "console.log('Revision276: old/new file comparison, integrity checks and fail-closed delete UI are wired.');"
comparison_addition = '''assert.ok(rust.includes('"/gpupersistentcache/"') && rust.includes('"/dawngraphitecache/"'), 'WebView2 GPU cache paths are explicitly classified as regenerable volatile data');
assert.ok(rust.includes('kind == "webview" && storage_is_volatile_webview_path(&original.relative_path)'), 'old manifests with former GPU-cache hashes do not create false removed-from-legacy differences');
assert.ok(rust.includes('current_webview_volatile') && rust.includes('legacy_webview_volatile'), 'current and legacy volatile-cache exclusions are scanned');
assert.ok(rust.includes('excluded_webview_volatile_by_key') && rust.includes('excluded_webview_volatile,'), 'comparison report includes deduplicated volatile-cache exclusions');
assert.ok(rust.includes('locked_webview_gpu_cache_is_excluded_before_hashing'), 'Windows sharing-lock regression is covered by a native unit test');
'''
comparison_test = replace_once(comparison_test, comparison_anchor, comparison_addition + comparison_anchor, "Extend existing storage-comparison regression test")
write_text(root, "scripts/check-revision276-storage-comparison.mjs", comparison_test)

new_check = '''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = p => readFileSync(new URL(p, import.meta.url), 'utf8');
const rust = read('../src-tauri/src/lib.rs');
const library = read('../src/lib/Library.svelte');
const layout = read('../src/lib/libraryLayout.ts');
const editor = read('../src/lib/Editor.svelte');
const pkg = JSON.parse(read('../package.json'));

assert.equal(pkg.version, '0.3.246');
assert.match(library, /import \\{ freePaneWorkspaceExtent, paneColumnCountFor/);
assert.match(layout, /export function freePaneWorkspaceExtent\\(/);
assert.ok(rust.includes('"/gpupersistentcache/"'));
assert.ok(rust.includes('"/dawngraphitecache/"'));
assert.ok(rust.includes('storage_hash_file(&path)?'));
assert.ok(rust.includes('kind == "webview" && storage_is_volatile_webview_path(&original.relative_path)'));
assert.ok(rust.includes('locked_webview_gpu_cache_is_excluded_before_hashing'));
assert.ok(rust.includes('share_mode(0)'));
assert.ok(rust.includes('storage_scan_webview_tree(&legacy_webview).unwrap()'));
assert.ok(rust.includes('storage_scan_tree(&current_root, false, true).unwrap()'));
assert.ok(rust.includes('excluded_webview_volatile_by_key'));
assert.ok(library.includes('freePaneScrollExtent = paneCountMode===\\'free\\' ? freePaneWorkspaceExtent(libraryPanes)'));
assert.match(editor, /event\\.currentTarget\\.matches\\('\\.prompt-tab-strip,\\.field-heading\\.prompt-field-heading,\\.field-heading\\.trigger-heading'\\)/);
assert.equal((editor.match(/class="field-heading prompt-field-heading" role="group" oncontextmenu=\\{suppressNativeEditorTabBlankContextMenu\\}/g) || []).length, 2);
assert.ok(editor.includes('class="field-heading trigger-heading" role="group" oncontextmenu={suppressNativeEditorTabBlankContextMenu}'));
assert.match(editor, /oncontextmenu=\\{\\(event\\)=>openPromptTabContextMenu\\('positive',tab\\.id,event\\)\\}/);
assert.match(editor, /oncontextmenu=\\{\\(event\\)=>openPromptTabContextMenu\\('negative',tab\\.id,event\\)\\}/);
assert.match(editor, /oncontextmenu=\\{\\(event\\)=>openPromptTabContextMenu\\('trigger',tab\\.id,event\\)\\}/);
assert.match(editor, /function openPromptInputContextMenu\\(field:'positive'\\|'negative'\\|'trigger'\\|'lora',event:MouseEvent\\)/);

console.log('Revision281: locked WebView2 GPU caches are excluded from hashing; persistent state remains checked; actual Editor heading gaps and the Revision280 helper import are fixed.');
'''
write_text(root, "scripts/check-revision281-storage-locked-webview-cache.mjs", new_check)

context_check = '''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = p => readFileSync(new URL(p, import.meta.url), 'utf8');
const editor = read('../src/lib/Editor.svelte');
const pkg = JSON.parse(read('../package.json'));

assert.equal(pkg.version, '0.3.246');
assert.match(editor, /function suppressNativeEditorTabBlankContextMenu\\(event:MouseEvent\\)/);
assert.match(editor, /event\\.currentTarget\\.matches\\('\\.prompt-tab-strip,\\.field-heading\\.prompt-field-heading,\\.field-heading\\.trigger-heading'\\)/);
assert.equal((editor.match(/class="field-heading prompt-field-heading" role="group" oncontextmenu=\\{suppressNativeEditorTabBlankContextMenu\\}/g) || []).length, 2);
assert.ok(editor.includes('class="field-heading trigger-heading" role="group" oncontextmenu={suppressNativeEditorTabBlankContextMenu}'));
for (const selector of ['positive-tab-controls','negative-tab-controls','trigger-tab-controls']) {
  const controlAt = editor.indexOf('class="tab-control-group ' + selector + '"');
  assert.ok(controlAt >= 0, selector + ' remains available');
  const headingAt = editor.lastIndexOf('<div class="field-heading', controlAt);
  const headingTag = editor.slice(headingAt, editor.indexOf('>', headingAt) + 1);
  assert.match(headingTag,/oncontextmenu=\\{suppressNativeEditorTabBlankContextMenu\\}/, selector + ' actual heading catches its blank gap');
  const stripAt = editor.indexOf('class="prompt-tab-strip', controlAt);
  const stripTag = editor.slice(editor.lastIndexOf('<div', stripAt), editor.indexOf('>', stripAt) + 1);
  assert.match(stripTag,/oncontextmenu=\\{suppressNativeEditorTabBlankContextMenu\\}/, selector + ' retains its inner strip guard');
}
assert.match(editor,/oncontextmenu=\\{\\(event\\)=>openPromptTabContextMenu\\('positive',tab\\.id,event\\)\\}/);
assert.match(editor,/oncontextmenu=\\{\\(event\\)=>openPromptTabContextMenu\\('negative',tab\\.id,event\\)\\}/);
assert.match(editor,/oncontextmenu=\\{\\(event\\)=>openPromptTabContextMenu\\('trigger',tab\\.id,event\\)\\}/);
assert.match(editor,/function openPromptInputContextMenu\\(field:'positive'\\|'negative'\\|'trigger'\\|'lora',event:MouseEvent\\)/);
assert.ok(read('../src/lib/PromptField.svelte').includes('onContextMenu'), 'editable prompt text menus remain wired');

console.log('Revision281: Editor heading blank gaps suppress native menus while custom tab and text-edit menus remain.');
'''
write_text(root, "scripts/check-revision281-editor-tab-blank-context-menu.mjs", context_check)

# Version is advanced in every build authority together. The Tauri identifier and EXE name
# are intentionally not modified: the user confirmed Task Manager already shows LotPrompt.
package_path = root / "package.json"
package = json.loads(package_path.read_text(encoding="utf-8"))
if package.get("version") != "0.3.245":
    fail(f"Unexpected package version: {package.get('version')}")
package["version"] = "0.3.246"
package.setdefault("scripts", {})["check:revision281-storage-locked-webview-cache"] = "node scripts/check-revision281-storage-locked-webview-cache.mjs"
package["scripts"]["check:revision281-editor-tab-blank-context-menu"] = "node scripts/check-revision281-editor-tab-blank-context-menu.mjs"
write_text(root, "package.json", json.dumps(package, ensure_ascii=False, indent=2) + "\n")

lock_path = root / "package-lock.json"
lock = json.loads(lock_path.read_text(encoding="utf-8"))
if lock.get("version") != "0.3.245" or lock.get("packages", {}).get("", {}).get("version") != "0.3.245":
    fail("package-lock.json version authority mismatch")
lock["version"] = "0.3.246"
lock["packages"][""]["version"] = "0.3.246"
write_text(root, "package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = root / "src-tauri/tauri.conf.json"
tauri = json.loads(tauri_path.read_text(encoding="utf-8"))
if tauri.get("version") != "0.3.245":
    fail(f"Unexpected Tauri version: {tauri.get('version')}")
tauri["version"] = "0.3.246"
write_text(root, "src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo = read_text(root, "src-tauri/Cargo.toml")
cargo = replace_once(cargo, 'version = "0.3.245"', 'version = "0.3.246"', "Cargo.toml package version")
write_text(root, "src-tauri/Cargo.toml", cargo)
cargo_lock = read_text(root, "src-tauri/Cargo.lock")
cargo_lock = replace_once(cargo_lock, 'name = "prompt-studio"\nversion = "0.3.245"', 'name = "prompt-studio"\nversion = "0.3.246"', "Cargo.lock application package version")
write_text(root, "src-tauri/Cargo.lock", cargo_lock)

for relative in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    ui = read_text(root, relative)
    ui = replace_once(
        ui,
        '<span class="version-tag" data-tauri-drag-region>0.3.245</span>',
        '<span class="version-tag" data-tauri-drag-region>0.3.246</span>',
        f"Update visible version tag in {relative}",
    )
    write_text(root, relative, ui)

# Migrate only version-contract lines in the active Revision203-281 suite, not test logic.
check_pattern = re.compile(r"^check:revision(20[3-9]|2[1-4][0-9]|2[5-6][0-9]|27[0-9]|280|281)(?:-|$)")
checks = {name: value for name, value in package["scripts"].items() if check_pattern.match(name)}
if len(checks) != 99:
    fail(f"Expected 99 active Revision203-281 checks; found {len(checks)}")
test_paths = set()
for name, command in checks.items():
    match = re.search(r"(?P<path>scripts/check-revision[^\s]+\.(?:mjs|js|ts))", command)
    if not match:
        fail(f"Could not resolve regression test path for {name}: {command}")
    relative = match.group("path")
    if not (root / relative).is_file():
        fail(f"Regression test file is missing: {relative}")
    test_paths.add(relative)
if len(test_paths) != 99:
    fail(f"Expected 99 unique regression test files; found {len(test_paths)}")

old_forms = ("0.3.245", r"0\.3\.245", r"0\\.3\\.245")
new_forms = ("0.3.246", r"0\.3\.246", r"0\\.3\\.246")
changed_refs = 0
changed_files = 0
for relative in sorted(test_paths):
    path = root / relative
    original_text = path.read_text(encoding="utf-8")
    updated_text = original_text
    for old, new in zip(old_forms, new_forms):
        count = updated_text.count(old)
        if count:
            updated_text = updated_text.replace(old, new)
            changed_refs += count
    if updated_text != original_text:
        path.write_text(updated_text, encoding="utf-8")
        changed_files += 1

if changed_files == 0 or changed_refs == 0:
    fail(f"No inherited version assertions were migrated (files={changed_files}, references={changed_refs})")
for relative in sorted(test_paths):
    remaining = (root / relative).read_text(encoding="utf-8")
    if any(old in remaining for old in old_forms):
        fail(f"Stale v0.3.245 assertion remains in {relative}")

write_text(
    root,
    "docs/REVISION281_STORAGE_COMPARISON_LOCKED_CACHE.md",
    """# Revision281 — safe comparison when WebView2 holds GPU cache files open

## Problem
The comparison screen could not finish SHA-256 scanning while WebView2 owned a generated GPU cache database such as EBWebView/GPUPersistentCache/DawnGraphiteCache/<id>/cache.db. Windows sharing mode errors must not make a whole-tree comparison impossible.

## Editor tab blank-space context menu
CSS keeps .prompt-tab-strip at content width, so the unused space between the last tab and adjacent header actions is owned by the outer .field-heading row, not the inner strip. The handler remains on the inner strip and is also attached to the two Positive/Negative heading rows and Trigger heading. It returns for tabs, buttons, inputs, textareas, selects and editable controls, preserving custom tab menus and text editing menus. The dedicated checks cover the actual outer hit area and all three tab controls.

## Scope
- Only explicit, regenerable WebView2 cache path segments are excluded: GPUPersistentCache, DawnGraphiteCache and DawnWebGPUCache, in addition to the existing cache/crash/lock patterns.
- Local Storage, IndexedDB, cookies, settings, the prompt database and unknown WebView files remain required scan targets. If an unknown persistent file is locked, comparison still returns an error and deletion remains blocked.
- Old v0.3.244 manifests may contain GPU cache file hashes; those entries are treated as now-known volatile cache paths rather than false missing-from-legacy differences.
- The comparison report merges and deduplicates recorded, legacy-live and current-live volatile exclusions. It reports the current target count/size when the same cache path exists in both roots.
- File-lock errors are not caught and relabelled as success. Known GPU caches are skipped by path classification before File::open; any other sharing violation still fails closed.
- Revision280 uses freePaneWorkspaceExtent in Library.svelte; the missing import is added from the existing libraryLayout.ts module without creating duplicate geometry logic.

## Data safety
The old PromptStudio and jp.promptstudio roots are not deleted or modified by comparison. The existing current/legacy manifest, SQLite integrity, settings JSON, WebView restart probe and explicit deletion gate remain intact.

## Tests
- Rust unit test opens the GPU cache using Windows share_mode(0) and verifies both current/legacy scanners bypass only that cache while persistent Local Storage is still hashed.
- Existing Revision276 comparison test asserts legacy manifests, dynamic volatile exclusions and persistent-state checks.
- New Revision281 source contract check pins the cache patterns and the Revision280 import.
""",
)
write_text(
    root,
    "docs/REVISION281_TEST_RESULTS.md",
    """# Revision281 regression coverage

The required evidence comes from the Windows CI job:
- 99 active Revision203-281 checks pass without removing or skipping earlier tests.
- Revision276 comparison test understands old manifests that recorded GPU cache files before they were excluded.
- Rust unit tests reproduce an exclusive Windows file-sharing lock on cache.db and ensure path classification skips the cache before hashing.
- The same scan still hashes persistent Local Storage and IndexedDB files.
- The actual Svelte/Vite production build confirms Revision280's workspace extent helper is imported.
- Storage compare, SQLite integrity, settings JSON, WebView restart verification and legacy-delete safety remain mandatory.
This document records required coverage; it must not be treated as a pass result until CI completes.
""",
)
print(f"Revision281 patch applied: {len(checks)} checks, {len(test_paths)} unique test files, {changed_refs} version assertions updated across {changed_files} files.")
