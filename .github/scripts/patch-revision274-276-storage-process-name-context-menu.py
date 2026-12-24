#!/usr/bin/env python3
"""Apply the reviewed Revision274-276 patch to the exact Revision273 source, with payload integrity checks."""
from pathlib import Path
import base64
import gzip
import hashlib
import json
import re
import subprocess
import sys

scripts_root = Path(__file__).resolve().parent
encoded_path = scripts_root / "revision274-276-patch.gz.b64"
encoded = encoded_path.read_text(encoding="ascii").strip()
expected_encoded_size = 53048
expected_encoded_sha256 = "5c4384e5e18ece9b138f5034ae9c7a66828f73033f5d08775b9b94f642d97e66"
if len(encoded) != expected_encoded_size:
    raise RuntimeError(f"Revision274-276 payload length mismatch: {len(encoded)}")
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision274-276 payload SHA-256 mismatch: {actual_encoded_sha256}")

patch_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_patch_sha256 = "64707fec1b500aec8f9d92af32196c0fec61ab3a4d30a11b17eab2b7317eaae4"
actual_patch_sha256 = hashlib.sha256(patch_bytes).hexdigest()
if actual_patch_sha256 != expected_patch_sha256:
    raise RuntimeError(f"Revision274-276 decoded patch SHA-256 mismatch: {actual_patch_sha256}")

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-revision274-276-storage-process-name-context-menu.py <source-root>")
root = Path(sys.argv[1]).resolve()
package_path = root / "package.json"
package = json.loads(package_path.read_text(encoding="utf-8"))
if package.get("version") != "0.3.240":
    raise RuntimeError(f"Expected exact Revision273 source version 0.3.240; got {package.get('version')!r}")

# Fail before applying if any base-file path or hunk is inconsistent.
subprocess.run(["git", "apply", "--check", "-"], cwd=root, input=patch_bytes, check=True)
subprocess.run(["git", "apply", "-"], cwd=root, input=patch_bytes, check=True)

# Older inherited tests encode the Cargo.lock version in regex source. Replace the numeric
# version while preserving zero, one, or multiple escaping backslashes around its dots.
# Never delete or skip an inherited assertion; fail if a stale version remains.
stale_version = re.compile(r'0(\\*)\.3(\\*)\.240')
for test_path in sorted((root / "scripts").glob("check-*.mjs")):
    original = test_path.read_text(encoding="utf-8")
    updated = stale_version.sub(lambda match: f"0{match.group(1)}.3{match.group(2)}.241", original)
    if stale_version.search(updated):
        raise RuntimeError(f"Stale 0.3.240 assertion remains in {test_path.relative_to(root)}")
    if updated != original:
        test_path.write_text(updated, encoding="utf-8", newline="\n")

# Revision273's two context-menu assertions were authored before Revision274 moved the guard
# from each button group to the encompassing field-heading hit area. Update both tests to
# verify the new correct boundary, the existing ARIA grouping, and preserved interactive paths.
pin_test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(p, 'utf8');
const backend = read('src/lib/backend.ts');
const editor = read('src/lib/Editor.svelte');
const library = read('src/lib/Library.svelte');
assert.match(backend, /miniAlwaysOnTop=\{editor:false,'editor-right':false,'editor-3':false,'editor-4':false,'editor-5':false,'editor-6':false,'editor-7':false,'editor-8':false,'editor-9':false,\.\.\.\(d\.settings\.miniAlwaysOnTop\?\?\{\}\),\[windowLabel\]:Boolean\(args\.alwaysOnTop\)\}/, 'mock Mini pin writes keep every physical-window key');
assert.match(editor, /miniAlwaysOnTop:\{editor:false,'editor-right':false,'editor-3':false,'editor-4':false,'editor-5':false,'editor-6':false,'editor-7':false,'editor-8':false,'editor-9':false,\.\.\.\(settings\.miniAlwaysOnTop\?\?\{\}\),\[physicalWindowLabel\]:next\}/, 'UI Mini pin writes keep every physical-window key');
for (const [selector, headingClass, label] of [
  ['positive-tab-controls', 'prompt-field-heading', 'Positive heading'],
  ['negative-tab-controls', 'prompt-field-heading', 'Negative heading'],
  ['trigger-tab-controls', 'trigger-heading', 'Trigger heading'],
]) {
  const groupNeedle = 'class="tab-control-group ' + selector + '"';
  const groupAt = editor.indexOf(groupNeedle);
  assert.notEqual(groupAt, -1, selector + ' exists');
  const groupTag = editor.slice(groupAt, editor.indexOf('>', groupAt) + 1);
  assert.match(groupTag, /role="group"/, selector + ' retains its accessible group role');
  assert.ok(!groupTag.includes('oncontextmenu='), selector + ' does not intercept the tab/button menu');
  const headingNeedle = 'class="field-heading ' + headingClass + '"';
  const headingAt = editor.lastIndexOf(headingNeedle, groupAt);
  assert.notEqual(headingAt, -1, label + ' exists before its group');
  assert.ok(headingAt < groupAt, label + ' contains its group');
  const headingTag = editor.slice(headingAt, editor.indexOf('>', headingAt) + 1);
  assert.match(headingTag, /oncontextmenu=\{suppressNativeEditorTabBlankContextMenu\}/, label + ' owns the narrowly scoped blank-space guard');
  assert.match(headingTag, /role="group"/, label + ' has an explicit ARIA role for contextmenu handling');
}
assert.match(library, /<div class="library-controls"[^>]*role="group"[^>]*oncontextmenu=\{suppressNativeLibraryBlankContextMenu\}/, 'Library controls retain their blank-space guard');
console.log('Revision273 Mini-pin typing and accessible context-menu boundaries verified.');
'''
pin_path = root / "scripts/check-revision273-pin-types-a11y.mjs"
pin_path.write_text(pin_test, encoding="utf-8", newline="\n")

context_test = r'''import assert from 'node:assert/strict';
import fs from 'node:fs';
const read = path => fs.readFileSync(new URL(path, import.meta.url), 'utf8');
const pkg = JSON.parse(read('../package.json'));
const editor = read('../src/lib/Editor.svelte');
const library = read('../src/lib/Library.svelte');
assert.equal(pkg.version, '0.3.241');
assert.ok(editor.includes('function suppressNativeEditorTabBlankContextMenu(event:MouseEvent)'));
assert.ok(editor.includes("if(target?.closest('.prompt-tab,button,input,textarea,select,[role=\"button\"],[contenteditable=\"true\"]'))return;"));
assert.ok(editor.includes('const inTabRow=event.clientY>=groupRect.top&&event.clientY<=groupRect.bottom'));
assert.ok(editor.includes('if(inTabRow){event.preventDefault();event.stopPropagation();}'));
for (const [group, headingClass] of [
  ['positive-tab-controls', 'prompt-field-heading'],
  ['negative-tab-controls', 'prompt-field-heading'],
  ['trigger-tab-controls', 'trigger-heading'],
]) {
  const groupNeedle = 'class="tab-control-group ' + group + '"';
  const groupAt = editor.indexOf(groupNeedle);
  assert.notEqual(groupAt, -1, group + ' remains available');
  const groupTag = editor.slice(editor.lastIndexOf('<div', groupAt), editor.indexOf('>', groupAt) + 1);
  assert.ok(!groupTag.includes('oncontextmenu='), group + ' does not gain a duplicate blank-space handler');
  assert.ok(groupTag.includes('role="group"'), group + ' retains its accessible role');
  const headingNeedle = 'class="field-heading ' + headingClass + '"';
  const headingAt = editor.lastIndexOf(headingNeedle, groupAt);
  assert.notEqual(headingAt, -1, headingClass + ' exists before ' + group);
  const headingTag = editor.slice(editor.lastIndexOf('<div', headingAt), editor.indexOf('>', headingAt) + 1);
  assert.ok(headingTag.includes('oncontextmenu={suppressNativeEditorTabBlankContextMenu}'), headingClass + ' handles the actual blank tab-row hit area');
  assert.ok(headingTag.includes('role="group"'), headingClass + ' supplies an ARIA role for contextmenu handling');
  assert.ok(headingAt < groupAt);
}
assert.ok(library.includes('function suppressNativeLibraryBlankContextMenu(event:MouseEvent)'));
assert.ok(library.includes('if(target?.closest(\'button,input,textarea,select,[role="button"],[contenteditable="true"],.search-box\'))return;'));
assert.ok(/<div class="library-controls"[^>]*role="group"[^>]*oncontextmenu=\{suppressNativeLibraryBlankContextMenu\}/.test(library));
console.log('Revision274 blank input-tab gap is suppressed without changing tab, button, or editable-input menus.');
'''
context_path = root / "scripts/check-revision273-tab-blank-context-menu.mjs"
context_path.write_text(context_test, encoding="utf-8", newline="\n")

# Svelte's strict accessibility gate requires a role on static elements with contextmenu
# handlers. The heading is the actual hit area for blank tab-row gaps, so give each heading
# a group role without moving the handler back onto tab buttons or editable controls.
editor_path = root / "src/lib/Editor.svelte"
editor_source = editor_path.read_text(encoding="utf-8")
role_changes = [
    ('<div class="field-heading prompt-field-heading" oncontextmenu={suppressNativeEditorTabBlankContextMenu}>',
     '<div class="field-heading prompt-field-heading" role="group" oncontextmenu={suppressNativeEditorTabBlankContextMenu}>', 2),
    ('<div class="field-heading trigger-heading" oncontextmenu={suppressNativeEditorTabBlankContextMenu}>',
     '<div class="field-heading trigger-heading" role="group" oncontextmenu={suppressNativeEditorTabBlankContextMenu}>', 1),
]
for old_tag, new_tag, expected_count in role_changes:
    count = editor_source.count(old_tag)
    if count != expected_count:
        raise RuntimeError(f"Expected {expected_count} exact field-heading contextmenu tags, found {count}: {old_tag}")
    editor_source = editor_source.replace(old_tag, new_tag)
editor_path.write_text(editor_source, encoding="utf-8", newline="\n")

# Make the dedicated Revision274 contract check assert the accessible role as well as
# the correct outer hit area. This prevents a future visual/menu fix from breaking CI.
revision274_test_path = root / "scripts/check-revision274-input-tab-blank-context-menu.mjs"
revision274_test = revision274_test_path.read_text(encoding="utf-8")
revision274_anchor = "  const headingAt=editor.lastIndexOf('oncontextmenu={suppressNativeEditorTabBlankContextMenu}',at);"
revision274_addition = revision274_anchor + "\n  const headingStart=editor.lastIndexOf('<div class=\"field-heading',at);\n  const headingTag=editor.slice(headingStart,editor.indexOf('>',headingStart)+1);\n  assert.match(headingTag,/role=\"group\"/, selector + ' heading has an ARIA role');"
if revision274_test.count(revision274_anchor) != 1:
    raise RuntimeError("Revision274 accessibility regression-test anchor was not unique")
revision274_test = revision274_test.replace(revision274_anchor, revision274_addition)
revision274_test_path.write_text(revision274_test, encoding="utf-8", newline="\n")

# Close the startup race between database initialization and Tauri single-instance setup.
# Keep the same process-wide lock alive until the plugin is registered and startup windows
# have been established; never release it in the pre-builder initialization path.
rust_path = root / "src-tauri/src/lib.rs"
rust_source = rust_path.read_text(encoding="utf-8")
early_release = "    // Migration/database initialization is protected, but later launches must reach Tauri's single-instance plugin.\\n    drop(storage_startup_lock);\\n"
if rust_source.count(early_release) != 1:
    raise RuntimeError(f"Expected one pre-builder storage lock release, found {rust_source.count(early_release)}")
rust_source = rust_source.replace(
    early_release,
    "    // Retain the startup lock until the single-instance plugin and initial windows are configured.\\n",
    1,
)
setup_end = "            Ok(())\\n        })\\n        .on_window_event(|window, event| {"
if rust_source.count(setup_end) != 1:
    raise RuntimeError(f"Expected one Editor startup setup end anchor, found {rust_source.count(setup_end)}")
rust_source = rust_source.replace(
    setup_end,
    "            // The single-instance plugin is active; startup windows are configured before releasing the data lock.\\n"
    "            drop(storage_startup_lock);\\n"
    "            Ok(())\\n"
    "        })\\n"
    "        .on_window_event(|window, event| {",
    1,
)
rust_path.write_text(rust_source, encoding="utf-8", newline="\\n")

# Pin startup-lock lifetime/order into the migration safety test.
migration_test_path = root / "scripts/check-revision276-storage-migration-safety.mjs"
migration_test = migration_test_path.read_text(encoding="utf-8")
migration_anchor = "assert.ok(rust.includes('storage_ensure_no_legacy_process()?'));"
migration_addition = migration_anchor + "\\nconst runStart=rust.indexOf('pub fn run()');\\nconst setupAt=rust.indexOf('.setup(move |app| {',runStart);\\nconst lockRelease=rust.indexOf('drop(storage_startup_lock);',setupAt);\\nconst setupEnd=rust.indexOf('.on_window_event',setupAt);\\nassert.ok(setupAt>runStart&&lockRelease>setupAt&&setupEnd>lockRelease,'startup lock is held until after single-instance registration and startup-window setup');\\nassert.ok(!rust.slice(runStart,setupAt).includes('drop(storage_startup_lock);'),'startup lock is not released before Tauri single-instance setup');"
if migration_test.count(migration_anchor) != 1:
    raise RuntimeError("Migration safety test startup-lock assertion anchor was not unique")
migration_test = migration_test.replace(migration_anchor, migration_addition, 1)
migration_test_path.write_text(migration_test, encoding="utf-8", newline="\\n")

# Record why this ordering is a data-integrity condition.
handoff_path = root / "docs/REVISION274-276-DATA-PROTECTION-LOG.md"
handoff = handoff_path.read_text(encoding="utf-8")
race_marker = "### Startup single-instance lock lifetime hardening"
if race_marker not in handoff:
    handoff += "\\n\\n" + race_marker + "\\n\\n" + """- Final safety review found a startup race: the process lock had been released after SQLite/settings initialization but before Tauri registered its single-instance plugin. A second simultaneous launch could therefore enter initialization during that interval.
- Keep the same RAII lock through plugin registration and initial main/editor window setup, releasing it at the end of the setup closure. Early initialization errors still release by scope drop; a failed or stuck setup keeps the lock for the lifetime of that process.
- check:revision276-storage-migration-safety asserts that release appears only inside the setup closure, after plugin setup begins. Do not move it back above tauri::Builder::default() or suppress this assertion.
"""
    handoff_path.write_text(handoff, encoding="utf-8", newline="\\n")

package = json.loads(package_path.read_text(encoding="utf-8"))
tauri = json.loads((root / "src-tauri/tauri.conf.json").read_text(encoding="utf-8"))
cargo = (root / "src-tauri/Cargo.toml").read_text(encoding="utf-8")
if package.get("version") != "0.3.241" or tauri.get("version") != "0.3.241":
    raise RuntimeError("Version mismatch after Revision274-276 patch.")
if 'version = "0.3.241"' not in cargo:
    raise RuntimeError("Rust crate version mismatch after Revision274-276 patch.")
if tauri.get("identifier") != "jp.promptstudio" or tauri.get("mainBinaryName") != "LotPrompt":
    raise RuntimeError("Process-name patch changed or failed to preserve the expected identity boundary.")
if not (root / "docs/REVISION274-276-DATA-PROTECTION-LOG.md").is_file():
    raise RuntimeError("Required Revision274-276 handoff log is missing.")
print("Applied Revision274-276 patch, corrected inherited assertions without disabling them, and verified payload integrity.")
