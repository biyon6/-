#!/usr/bin/env python3
from pathlib import Path
import json, re, sys, tomllib
root = Path(sys.argv[1]).resolve()
OLD, NEW = "0.3.228", "0.3.229"
def read(rel):
    p = root / rel
    if not p.is_file(): raise RuntimeError(f"Required file missing: {rel}")
    return p.read_text(encoding="utf-8")
def write(rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8", newline="\n")
def once(text, old, new, label):
    n = text.count(old)
    if n != 1: raise RuntimeError(f"{label}: expected one anchor, found {n}")
    return text.replace(old, new, 1)

# CSS cursor:move is the four-direction cursor. Preserve both drag regions.
p = "src/lib/BulkReplaceWindow.svelte"; s = read(p)
hits = list(re.finditer(r"(?m)^\s*\.bulk-replace-window-titlebar\{[^\n]*\}$", s))
if len(hits) != 1 or hits[0].group(0).count("cursor:move;") != 1:
    raise RuntimeError("Unexpected bulk titlebar cursor rule")
h = hits[0]; rule = h.group(0).replace("cursor:move;", "cursor:default;", 1)
s = s[:h.start()] + rule + s[h.end():]
force = "  .bulk-replace-window-titlebar, .bulk-replace-window-titlebar > .bulk-replace-window-title { cursor: default !important; }"
if force in s: raise RuntimeError("Revision262 cursor rule already exists")
s = once(s, ".bulk-replace-window-title{", force + "\n  .bulk-replace-window-title{", "title cursor")
for marker in ['<header class="bulk-replace-window-titlebar" data-tauri-drag-region>', '<span class="bulk-replace-window-title" data-tauri-drag-region>']:
    if marker not in s: raise RuntimeError("Tauri titlebar drag region was removed")
write(p, s)

# Editor already stages recovery state and clears startup flags in its unified close path.
# A second CloseRequested handler races that path, so remove only the redundant Editor call.
p = "src/lib/Editor.svelte"; s = read(p)
s = once(s, "import { captureRecoveryUiState, restoreRecoveryUiState, saveRecoveryUiStateForWindowClose, startAutomaticRecoveryBackup } from './recoveryBackup';", "import { captureRecoveryUiState, restoreRecoveryUiState, saveRecoveryUiStateForWindowClose } from './recoveryBackup';", "Editor recovery import")
s = once(s, "    const stopAutomaticRecoveryBackup = startAutomaticRecoveryBackup();\n", "", "Editor redundant close hook")
if s.count("stopAutomaticRecoveryBackup();") != 1: raise RuntimeError("Editor cleanup anchor changed")
s = s.replace("stopAutomaticRecoveryBackup();", "", 1)
if "startAutomaticRecoveryBackup" in s or "stopAutomaticRecoveryBackup" in s: raise RuntimeError("Editor still has duplicate close hook")
a, b = s.index("async function closeEditorWindow("), s.index("async function requestEditorClose(", s.index("async function closeEditorWindow("))
body = s[a:b]
if "if(!preserveStartupState)try{await call('set_editor_open_on_start',{isOpen:false,windowLabel:physicalWindowLabel});}" not in body: raise RuntimeError("Individual close must clear startup flag")
if "saveRecoveryUiStateForWindowClose(physicalWindowLabel)" not in body: raise RuntimeError("Main Editor close must stage UI state")
additional_start = editor.index("async function closeAdditionalEditorWindow(")
additional_end = editor.index("async function closeEditorWindow(", additional_start)
if "saveRecoveryUiStateForWindowClose(physicalWindowLabel)" not in editor[additional_start:additional_end]: raise RuntimeError("Additional Editor close must stage UI state")
write(p, s)

# Use actual native window existence, not stale startup flags, to choose the next editor.
p = "src-tauri/src/lib.rs"; s = read(p)
anchor = "#[tauri::command]\nasync fn open_next_prompt_editor(app: AppHandle, state: State<'_, AppState>) -> Result<(), String> {"
helper = """// Startup flags are launch preferences, not proof that a native window still exists.
fn first_missing_prompt_editor_window<F>(preferred: &str, mut window_exists: F) -> String
where F: FnMut(&str) -> bool {
    const LABELS: [&str; 9] = ["editor", "editor-right", "editor-3", "editor-4", "editor-5", "editor-6", "editor-7", "editor-8", "editor-9"];
    LABELS.iter().copied().find(|candidate| !window_exists(*candidate)).map(str::to_owned)
        .unwrap_or_else(|| if is_prompt_editor_window_label(preferred) { preferred.to_owned() } else { "editor".to_owned() })
}

"""
s = once(s, anchor, helper + anchor, "native next-window helper")
old = """        // Open the first disabled editor in order 1→2→3→4. When all are already open,
        // bring the previously active editor forward instead of opening duplicates.
        let label = ["editor", "editor-right", "editor-3", "editor-4", "editor-5", "editor-6", "editor-7", "editor-8", "editor-9"].iter().copied()
            .find(|candidate| !*flags.get(*candidate).unwrap_or(&false))
            .unwrap_or_else(|| if is_prompt_editor_window_label(&preferred) { preferred.as_str() } else { "editor" })
            .to_string();
"""
new = """        // Reopen the first missing physical window even if its persisted startup flag is stale.
        let label = first_missing_prompt_editor_window(&preferred, |candidate| app.get_webview_window(candidate).is_some());
"""
s = once(s, old, new, "native open-next selection")
tests = r'''

#[cfg(test)]
mod revision262_open_next_prompt_editor_tests {
    use super::*;
    #[test]
    fn stale_flag_does_not_skip_first_missing_physical_window() {
        let existing = ["editor", "editor-3", "editor-4"];
        assert_eq!(first_missing_prompt_editor_window("editor-3", |candidate| existing.contains(&candidate)), "editor-right");
    }
    #[test]
    fn missing_windows_are_reused_in_stable_numeric_order() {
        let existing = ["editor", "editor-right", "editor-3", "editor-4"];
        assert_eq!(first_missing_prompt_editor_window("editor", |candidate| existing.contains(&candidate)), "editor-5");
    }
    #[test]
    fn all_existing_windows_focus_preferred_label() {
        let existing = ["editor", "editor-right", "editor-3", "editor-4", "editor-5", "editor-6", "editor-7", "editor-8", "editor-9"];
        assert_eq!(first_missing_prompt_editor_window("editor-6", |candidate| existing.contains(&candidate)), "editor-6");
    }
    #[test]
    fn invalid_preferred_label_falls_back_to_editor() {
        let existing = ["editor", "editor-right", "editor-3", "editor-4", "editor-5", "editor-6", "editor-7", "editor-8", "editor-9"];
        assert_eq!(first_missing_prompt_editor_window("editor-20", |candidate| existing.contains(&candidate)), "editor");
    }
}
'''
if "mod revision262_open_next_prompt_editor_tests" in s: raise RuntimeError("Rust tests already exist")
write(p, s.rstrip() + tests + "\n")

test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = p => readFileSync(p, 'utf8').replace(/\r\n?/g, '\n');
const pkg = JSON.parse(read('package.json'));
const bulk = read('src/lib/BulkReplaceWindow.svelte');
const editor = read('src/lib/Editor.svelte');
const library = read('src/lib/Library.svelte');
const rust = read('src-tauri/src/lib.rs');
assert.equal(pkg.version, '0.3.229');
assert.ok(bulk.includes('<header class="bulk-replace-window-titlebar" data-tauri-drag-region>'));
assert.ok(bulk.includes('<span class="bulk-replace-window-title" data-tauri-drag-region>'));
const cursor = (bulk.match(/\.bulk-replace-window-titlebar\{([^}]*)\}/) || [])[1];
assert.ok(cursor);
assert.match(cursor, /cursor:default;/);
assert.doesNotMatch(cursor, /cursor:move;/);
assert.ok(bulk.includes('.bulk-replace-window-titlebar, .bulk-replace-window-titlebar > .bulk-replace-window-title { cursor: default !important; }'));
assert.doesNotMatch(editor, /startAutomaticRecoveryBackup|stopAutomaticRecoveryBackup/);
assert.match(editor, /getCurrentWindow\(\)\.onCloseRequested\(event=>[\s\S]{0,1100}?void requestEditorClose\(\);/);
const a = editor.indexOf('async function closeEditorWindow(');
const b = editor.indexOf('async function requestEditorClose(', a);
assert.ok(a >= 0 && b > a);
const closeBody = editor.slice(a, b);
assert.ok(closeBody.includes("if(!preserveStartupState)try{await call('set_editor_open_on_start',{isOpen:false,windowLabel:physicalWindowLabel});}"));
assert.ok(closeBody.includes('saveRecoveryUiStateForWindowClose(physicalWindowLabel)'));
const additionalStart = editor.indexOf('async function closeAdditionalEditorWindow(');
const additionalEnd = editor.indexOf('async function closeEditorWindow(', additionalStart);
assert.ok(additionalStart >= 0 && additionalEnd > additionalStart);
assert.ok(editor.slice(additionalStart, additionalEnd).includes('saveRecoveryUiStateForWindowClose(physicalWindowLabel)'));
assert.ok(library.includes('startAutomaticRecoveryBackup()'));
assert.match(rust, /fn first_missing_prompt_editor_window<F>\(preferred: &str, mut window_exists: F\)/);
const os = rust.indexOf('async fn open_next_prompt_editor(');
const oe = rust.indexOf('\n}', os);
assert.ok(os >= 0 && oe > os);
assert.match(rust.slice(os, oe), /first_missing_prompt_editor_window\(&preferred, \|candidate\| app\.get_webview_window\(candidate\)\.is_some\(\)\)/);
assert.ok(rust.slice(os, oe).includes('flags.insert(label.clone(), true);'));
assert.match(rust, /mod revision262_open_next_prompt_editor_tests/);
for (const name of ['stale_flag_does_not_skip_first_missing_physical_window','missing_windows_are_reused_in_stable_numeric_order','all_existing_windows_focus_preferred_label','invalid_preferred_label_falls_back_to_editor']) assert.ok(rust.includes(name));
console.log('Revision262 PASS: titlebar cursor remains a normal arrow while dragging; Alt+F4 follows the single Editor close transaction; Library reopens the first missing native editor.');
'''
write("scripts/check-revision262-titlebar-cursor-and-editor-reopen.mjs", test)

# Version bump plus expected-version migration for inherited tests.
p = "package.json"; d = json.loads(read(p))
if d.get("version") != OLD: raise RuntimeError(f"Expected package version {OLD}, got {d.get('version')!r}")
d["version"] = NEW
d.setdefault("scripts", {})["check:revision262-titlebar-cursor-and-editor-reopen"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision262-titlebar-cursor-and-editor-reopen.mjs"
write(p, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD: raise RuntimeError("package-lock version mismatch")
lock["version"] = NEW
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict): lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")
p = "src-tauri/tauri.conf.json"; d = json.loads(read(p))
if d.get("version") != OLD: raise RuntimeError("Tauri version mismatch")
d["version"] = NEW
write(p, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
p = "src-tauri/Cargo.toml"; s = read(p); data = tomllib.loads(s); name = data.get("package", {}).get("name")
if data.get("package", {}).get("version") != OLD: raise RuntimeError("Cargo.toml version mismatch")
s, n = re.subn(r'(?m)^(\s*version\s*=\s*")' + re.escape(OLD) + r'("\s*)$', r'\g<1>' + NEW + r'\2', s, count=1)
if n != 1: raise RuntimeError("Could not bump Cargo.toml")
write(p, s)
parts = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read("src-tauri/Cargo.lock")); changed = 0
for i, part in enumerate(parts):
    if re.search(r'(?m)^name\s*=\s*"' + re.escape(name or "") + r'"\s*$', part):
        parts[i], n = re.subn(r'(?m)^version\s*=\s*"' + re.escape(OLD) + r'"\s*$', 'version = "' + NEW + '"', part, count=1); changed += n
if changed != 1: raise RuntimeError(f"Expected one root Cargo.lock version update, got {changed}")
write("src-tauri/Cargo.lock", "".join(parts))
for path in root.rglob("*"):
    if not path.is_file() or path.suffix not in {".mjs", ".js", ".ts", ".svelte"}: continue
    if any(part in {"node_modules", ".git", "target", "dist"} for part in path.parts): continue
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW).replace(re.escape(OLD), re.escape(NEW))
    after = after.replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\."))
    if before != after: write(path.relative_to(root).as_posix(), after)

changelog = read("CHANGELOG.md")
if "Revision262: stable titlebar cursor and Alt+F4 window recovery" in changelog: raise RuntimeError("Revision262 changelog already exists")
entry = """## v0.3.229 — Revision262: stable titlebar cursor and Alt+F4 window recovery
- Root cause 1: BulkReplaceWindow set cursor:move on its titlebar, explicitly selecting the four-direction move cursor. Change only the titlebar and title text to cursor:default; keep both drag-region attributes and window movement.
- Root cause 2: Editor.svelte registered the normal Editor close transaction plus startAutomaticRecoveryBackup's second onCloseRequested handler. The two handlers could race over the same native close event. Remove the redundant Editor registration only; the remaining transaction still saves drafts, tabs, geometry, startup flag and recovery UI state. Library keeps its separate recovery handler.
- Resilience fix: open_next_prompt_editor chooses the first missing native editor in numeric order instead of trusting startup flags alone. A stale true flag no longer makes the Library button skip a destroyed Alt+F4 window.
- Add four native unit tests and check:revision262-titlebar-cursor-and-editor-reopen; preserve inherited checks, batch-close startup preservation and all existing editor operations.

"""
write("CHANGELOG.md", entry + changelog)
p = "docs/REVISION261-REGRESSION-LOG.md"; old = read(p)
write(p, old.rstrip() + """

## Revision262: single Alt+F4 close handler and actual-window reopen selection

Editor.svelte had two independent onCloseRequested handlers: the shared recovery handler and the Editor's own close-guard transaction. Removed the shared handler from Editor.svelte only; closeEditorWindow already stages recovery UI state for both normal and additional editors. Library.svelte retains startAutomaticRecoveryBackup because its close lifecycle is separate.

The Library open-next command now selects the first missing real Tauri editor based on app.get_webview_window, not only persisted window_open_on_start flags. See docs/REVISION262-REGRESSION-LOG.md.
""")
note = """# Revision262 regression record — titlebar cursor and Alt+F4 editor recovery

## Symptoms and causes
- Bulk-process titlebar CSS explicitly set cursor:move, which yields the four-direction pointer.
- Editor.svelte registered both its own close transaction and startAutomaticRecoveryBackup's second onCloseRequested handler. These handlers could race, and the duplicated handler was not responsible for clearing the per-window startup flag.
- open_next_prompt_editor trusted window_open_on_start to infer native-window existence. A stale true flag skipped a destroyed window.

## Fix and boundaries
- Set titlebar and title text cursor to default/arrow while keeping both data-tauri-drag-region attributes; actual dragging remains native.
- Remove the redundant shared recovery close hook from Editor.svelte only. Its single OS-close guard still calls requestEditorClose, which runs the same persistence, per-window startup-flag update, recovery staging and destroy path as the custom X. Library keeps its shared recovery close handler.
- Choose the first missing physical Tauri editor by actual app.get_webview_window presence. If all exist, focus the previously active editor. Logical content slots are not native window candidates.
- Batch close still calls requestEditorClose(true), preserving configured startup flags. Only individual close clears its window flag.

## Regression prevention
- Four Rust tests cover stale flags, numeric ordering, preferred-window focus and invalid preferred fallback.
- check:revision262-titlebar-cursor-and-editor-reopen asserts actual titlebar markup/CSS, retained drag regions, one Editor close handler, per-window flag clearing, recovery staging and native-window selection.
- Continue Revision203–262 checks, Svelte/Vite production build, Rust tests, NSIS package and public EXE size/SHA-256 comparison.
- Manual acceptance: move the bulk titlebar and confirm the pointer remains an arrow; Alt+F4 input window 2 then click Library's input-window button and confirm window 2 returns (not window 3); relaunch and confirm an individually closed window does not return; verify batch-close still restores the previous window set.
- Do not remove saveRecoveryUiStateForWindowClose, the Editor close guard, batch-close acknowledgement/preserveStartupState, or Library's startAutomaticRecoveryBackup. These are separate live responsibilities.
"""
write("docs/REVISION262-REGRESSION-LOG.md", note + "\n")
print("Revision262 applied.")
