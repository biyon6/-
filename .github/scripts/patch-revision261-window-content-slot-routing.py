#!/usr/bin/env python3
"""Revision261: keep physical native windows separate from extended logical content slots."""
from pathlib import Path
import json, re, sys, tomllib

root = Path(sys.argv[1]).resolve()
OLD, NEW = "0.3.227", "0.3.228"

def read(rel):
    path = root / rel
    if not path.is_file():
        raise RuntimeError(f"Required file missing: {rel}")
    return path.read_text(encoding="utf-8")

def write(rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="\n")

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one exact anchor, found {count}")
    return text.replace(old, new, 1)

# 1) Preserve the native physical-window whitelist. Logical content slots have a
# separate validator so editor-20 can be saved without pretending it is a Tauri window.
rust_path = "src-tauri/src/lib.rs"
rust = read(rust_path)
helper_anchor = "\nfn is_additional_prompt_editor_window(label: &str) -> bool"
content_helper = """
// Physical Tauri windows are limited to the native labels above. A logical content
// slot can extend beyond them and must never be passed to get_webview_window().
fn is_prompt_content_slot_label(label: &str) -> bool {
    if is_prompt_editor_window_label(label) {
        return true;
    }
    let Some(suffix) = label.strip_prefix("editor-") else { return false; };
    if suffix.is_empty() || suffix.starts_with('0') || !suffix.bytes().all(|byte| byte.is_ascii_digit()) {
        return false;
    }
    suffix.parse::<u16>().map(|number| (10..=9999).contains(&number)).unwrap_or(false)
}
"""
rust = replace_once(rust, helper_anchor, content_helper + helper_anchor, "Rust content-slot validator insertion")
rust = replace_once(
    rust,
    '!is_prompt_editor_window_label(physical_label) || !is_prompt_editor_window_label(content_label)',
    '!is_prompt_editor_window_label(physical_label) || !is_prompt_content_slot_label(content_label)',
    "routed insertion target validation",
)
rust = replace_once(
    rust,
    'if !is_prompt_editor_window_label(&window_label) || !is_prompt_editor_window_label(&content_window_label) { return Err("表示する入力ウィンドウが不正です".into()); }',
    'if !is_prompt_editor_window_label(&window_label) || !is_prompt_content_slot_label(&content_window_label) { return Err("表示する入力ウィンドウが不正です".into()); }',
    "physical/content mapping validation",
)
private_guard = 'if !is_prompt_editor_window_label(&content_window_label) {'
if rust.count(private_guard) != 2:
    raise RuntimeError(f"Private-state content validators: expected 2, found {rust.count(private_guard)}")
rust = rust.replace(private_guard, 'if !is_prompt_content_slot_label(&content_window_label) {')
rust_tests = r'''

#[cfg(test)]
mod revision261_content_slot_routing_tests {
    use super::*;

    #[test]
    fn native_window_labels_stay_physical_only() {
        assert!(is_prompt_editor_window_label("editor"));
        assert!(is_prompt_editor_window_label("editor-right"));
        assert!(is_prompt_editor_window_label("editor-9"));
        assert!(!is_prompt_editor_window_label("editor-10"));
        assert!(!is_prompt_editor_window_label("editor-20"));
    }

    #[test]
    fn content_slot_labels_allow_extended_slots_but_reject_invalid_names() {
        for label in ["editor", "editor-right", "editor-3", "editor-4", "editor-5",
            "editor-6", "editor-7", "editor-8", "editor-9", "editor-10",
            "editor-20", "editor-9999"] {
            assert!(is_prompt_content_slot_label(label), "{label} should be accepted as content");
        }
        for label in ["", "main", "editor-1", "editor-2", "editor-0", "editor-010",
            "editor-10000", "editor-20x", "editor--20", "input-20"] {
            assert!(!is_prompt_content_slot_label(label), "{label} should be rejected as content");
        }
    }

    #[test]
    fn trigger_insertion_on_extended_slot_keeps_the_real_physical_window() {
        let normalized = normalize_routed_prompt_input_target("trigger", "editor-right", "editor-20").unwrap();
        assert_eq!(normalized.field, "trigger");
        assert_eq!(normalized.window_label, "editor-right");
        assert_eq!(
            resolve_prompt_insertion_target("trigger", "editor-right", "editor-20").unwrap(),
            ("editor-right".to_string(), "trigger".to_string(), true)
        );
    }

    #[test]
    fn positive_right_mapping_still_depends_on_the_displayed_content() {
        assert_eq!(
            normalize_routed_prompt_input_target("positive", "editor-right", "editor-20").unwrap(),
            LastFocusedPromptInput { field: "positive".into(), window_label: "editor-right".into() }
        );
        assert_eq!(
            normalize_routed_prompt_input_target("positive", "editor", "editor-right").unwrap(),
            LastFocusedPromptInput { field: "positive-right".into(), window_label: "editor".into() }
        );
    }
}
'''
if "mod revision261_content_slot_routing_tests" in rust:
    raise RuntimeError("Revision261 Rust tests already exist")
rust = rust.rstrip() + rust_tests + "\n"
write(rust_path, rust)

# 2) Bring the browser/mock backend's boundary validation into parity with native code.
backend_path = "src/lib/backend.ts"
backend = read(backend_path)
app_label_anchor = """function isAppWindowLabel(value: string): value is AppWindowLabel {
  return (appWindowLabels as readonly string[]).includes(value);
}
"""
app_content_helper = """function isAppContentSlotLabel(value: string): boolean {
  if (isAppWindowLabel(value)) return value !== 'main';
  if (!/^editor-(?:[1-9][0-9]*)$/.test(value)) return false;
  const number = Number(value.slice('editor-'.length));
  return Number.isSafeInteger(number) && number >= 10 && number <= 9999;
}
"""
backend = replace_once(backend, app_label_anchor, app_label_anchor + app_content_helper, "mock content-slot validator insertion")
backend = replace_once(
    backend,
    "if(!appWindowLabels.includes(physical as any)||!appWindowLabels.includes(content as any)||physical==='main'||content==='main')throw new Error('入力ウィンドウが不正です');",
    "if(!isAppWindowLabel(physical)||physical==='main'||!isAppContentSlotLabel(content))throw new Error('入力ウィンドウが不正です');",
    "mock physical/content mapping validation",
)
backend = replace_once(
    backend,
    "if(!['editor','editor-right','editor-3','editor-4','editor-5','editor-6','editor-7','editor-8','editor-9'].includes(windowLabel))throw new Error('挿入位置のウィンドウが不正です');",
    "if(!isAppWindowLabel(windowLabel)||windowLabel==='main'||!isAppContentSlotLabel(contentWindowLabel))throw new Error('挿入位置のウィンドウが不正です');",
    "mock insertion-selection validation",
)
backend = replace_once(
    backend,
    "if(!['editor','editor-right','editor-3','editor-4','editor-5','editor-6','editor-7','editor-8','editor-9'].includes(requestedWindow))throw new Error('挿入先の入力ウィンドウが不正です');",
    "if(!isAppWindowLabel(requestedWindow)||requestedWindow==='main'||!isAppContentSlotLabel(contentWindow))throw new Error('挿入先の入力ウィンドウが不正です');",
    "mock active-field validation",
)
write(backend_path, backend)

# 3) When an overwrite event contains a tab ID from the previous displayed slot,
# use the current slot's active Trigger tab instead of manufacturing a new tab.
editor_path = "src/lib/Editor.svelte"
editor = read(editor_path)
old_trigger = """    if(payload.field==='trigger'){
      const tabId=payload.targetTabId??activeTriggerTabId;
      const target=triggerTabs.find(tab=>tab.id===tabId);
"""
new_trigger = """    if(payload.field==='trigger'){
      let tabId=payload.targetTabId??activeTriggerTabId;
      let target=triggerTabs.find(tab=>tab.id===tabId);
      if(payload.replace&&!target){
        // A physical-window selection snapshot may belong to the slot shown before
        // a display switch. Overwrite must target a tab in the currently displayed slot,
        // never create a tab from a stale ID supplied by the previous slot.
        const fallbackTab=triggerTabs.find(tab=>tab.id===activeTriggerTabId)??triggerTabs[0];
        if(fallbackTab){
          tabId=fallbackTab.id;
          target=fallbackTab;
          payload={...payload,targetTabId:tabId,targetTabName:target.name,beforeText:target.text,storedText:payload.prompt,insertCursor:payload.prompt.length,insertedStart:0,insertedText:payload.prompt};
        }
      }
"""
editor = replace_once(editor, old_trigger, new_trigger, "Trigger overwrite stale-slot fallback")
write(editor_path, editor)

# 4) Add a source-level regression contract tied to the actual routing boundaries.
test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = path => readFileSync(path, 'utf8').replace(/\r\n?/g, '\n');
const pkg = JSON.parse(read('package.json'));
const rust = read('src-tauri/src/lib.rs');
const backend = read('src/lib/backend.ts');
const editor = read('src/lib/Editor.svelte');
const library = read('src/lib/Library.svelte');

assert.equal(pkg.version, '0.3.228');

assert.match(rust, /fn is_prompt_editor_window_label\(label: &str\)/);
assert.match(rust, /fn is_prompt_content_slot_label\(label: &str\) -> bool/);
assert.match(rust, /map\(\|number\| \(10\.\.=9999\)\.contains\(&number\)\)/);
const routeStart = rust.indexOf('fn normalize_routed_prompt_input_target(');
const routeEnd = rust.indexOf('\n}', routeStart) + 2;
assert.ok(routeStart >= 0 && routeEnd > routeStart, 'native routed target helper must exist');
const route = rust.slice(routeStart, routeEnd);
assert.ok(route.includes('is_prompt_editor_window_label(physical_label)'), 'native window remains physically validated');
assert.ok(route.includes('is_prompt_content_slot_label(content_label)'), 'content slot uses the extended validator');
assert.match(rust, /if !is_prompt_editor_window_label\(&window_label\) \|\| !is_prompt_content_slot_label\(&content_window_label\)/,
  'set_prompt_window_content must separate physical and content validation');
assert.equal([...rust.matchAll(/if !is_prompt_content_slot_label\(&content_window_label\)/g)].length, 2,
  'both private-state load and save must accept extended content slots');
assert.match(rust, /mod revision261_content_slot_routing_tests/);
assert.match(rust, /trigger_insertion_on_extended_slot_keeps_the_real_physical_window/);

assert.match(backend, /function isAppContentSlotLabel\(value: string\): boolean/);
const mockMappingStart = backend.indexOf("case 'set_prompt_window_content':");
const mockMappingEnd = backend.indexOf("case 'set_prompt_insertion_selection':", mockMappingStart);
assert.ok(mockMappingStart >= 0 && mockMappingEnd > mockMappingStart);
assert.ok(backend.slice(mockMappingStart, mockMappingEnd).includes('isAppContentSlotLabel(content)'),
  'browser backend must permit extended content slot IDs');
const mockSelectionStart = mockMappingEnd;
const mockSelectionEnd = backend.indexOf("case 'publish_library_updated':", mockSelectionStart);
assert.ok(backend.slice(mockSelectionStart, mockSelectionEnd).includes('isAppContentSlotLabel(contentWindowLabel)'),
  'selection snapshots must not fail after switching to an extended slot');
const mockActiveStart = backend.indexOf("case 'set_active_prompt_input_field':");
const mockActiveEnd = backend.indexOf("case 'get_bulk_replace_prompt_input_target':", mockActiveStart);
assert.ok(backend.slice(mockActiveStart, mockActiveEnd).includes('isAppContentSlotLabel(contentWindow)'));

assert.match(editor, /isPromptContentSlotLabel/);
assert.match(editor, /set_prompt_window_content',\{windowLabel:physicalWindowLabel,contentWindowLabel:activeWindowLabel\}/);
const triggerStart = editor.indexOf("if(payload.field==='trigger'){");
const triggerEnd = editor.indexOf("const field=payload.field==='negative'?'negative':'positive';", triggerStart);
assert.ok(triggerStart >= 0 && triggerEnd > triggerStart);
const trigger = editor.slice(triggerStart, triggerEnd);
assert.match(trigger, /if\(payload\.replace&&!target\)/, 'stale Trigger IDs must be handled only for replace operations');
assert.match(trigger, /const fallbackTab=triggerTabs\.find\(tab=>tab\.id===activeTriggerTabId\)\?\?triggerTabs\[0\]/);
assert.match(trigger, /storedText:payload\.prompt/, 'stale ID fallback must replace content with the incoming prompt');
assert.match(trigger, /triggerTabs=\[\.\.\.triggerTabs,\{id:tabId/,
  'the standard new-tab fallback remains for non-replace insertions or an empty tab set');

const addStart = library.indexOf("async function addPart(part:Part,replace=false,field:PaneField='positive')");
const addEnd = library.indexOf('\n  async function ', addStart + 8);
assert.ok(addStart >= 0 && addEnd > addStart, 'Library part insertion entry point must remain');
const addPart = library.slice(addStart, addEnd);
assert.match(addPart, /replace\?part\.id:null/, 'overwrite target part identity must continue with replacement events');
assert.match(addPart, /windowLabel:activeWindow/);
console.log('Revision261 PASS: extended content slot IDs are accepted only as logical content; physical window validation remains strict; switched-slot Trigger overwrites use the current slot tab; Library overwrite metadata is preserved.');
'''
write("scripts/check-revision261-window-content-slot-routing.mjs", test)

# 5) Register tests and bump all package/native app version fields.
package_path = "package.json"
package = json.loads(read(package_path))
if package.get("version") != OLD:
    raise RuntimeError(f"Expected package version {OLD}, got {package.get('version')!r}")
package["version"] = NEW
package.setdefault("scripts", {})["check:revision261-window-content-slot-routing"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision261-window-content-slot-routing.mjs"
write(package_path, json.dumps(package, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD:
    raise RuntimeError("package-lock version mismatch")
lock["version"] = NEW
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict):
    lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = "src-tauri/tauri.conf.json"
tauri = json.loads(read(tauri_path))
if tauri.get("version") != OLD:
    raise RuntimeError("Tauri version mismatch")
tauri["version"] = NEW
write(tauri_path, json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo_path = "src-tauri/Cargo.toml"
cargo = read(cargo_path)
cargo_data = tomllib.loads(cargo)
cargo_name = cargo_data.get("package", {}).get("name")
if cargo_data.get("package", {}).get("version") != OLD:
    raise RuntimeError("Cargo.toml version mismatch")
cargo, n = re.subn(r'(?m)^(\s*version\s*=\s*")' + re.escape(OLD) + r'("\s*)$', r'\g<1>' + NEW + r'\2', cargo, count=1)
if n != 1:
    raise RuntimeError("Could not bump Cargo.toml")
write(cargo_path, cargo)

parts = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read("src-tauri/Cargo.lock"))
changed = 0
for i, part in enumerate(parts):
    if re.search(r'(?m)^name\s*=\s*"' + re.escape(cargo_name or "") + r'"\s*$', part):
        parts[i], n = re.subn(r'(?m)^version\s*=\s*"' + re.escape(OLD) + r'"\s*$', 'version = "' + NEW + '"', part, count=1)
        changed += n
if changed != 1:
    raise RuntimeError(f"Expected one root Cargo.lock version update, got {changed}")
write("src-tauri/Cargo.lock", "".join(parts))

# Migrate inherited source-test package-version assertions. Other behavior contracts stay intact.
for path in root.rglob("*"):
    if not path.is_file() or path.suffix not in {".mjs", ".js", ".ts", ".svelte"}:
        continue
    if any(part in {"node_modules", ".git", "target", "dist"} for part in path.parts):
        continue
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    after = after.replace(re.escape(OLD), re.escape(NEW))
    after = after.replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\."))
    if before != after:
        write(path.relative_to(root).as_posix(), after)

# 6) Write a detailed failure/fix/prevention entry into the source archive.
changelog_path = "CHANGELOG.md"
changelog = read(changelog_path)
if "Revision261: separate native windows from logical content slots" in changelog:
    raise RuntimeError("Revision261 changelog already exists")
entry = """## v0.3.228 — Revision261: separate native windows from logical content slots
- Root cause: logical slots such as editor-20 were checked by the whitelist for real Tauri windows (editor, editor-right, editor-3 through editor-9). Private-state load/save and the physical-to-content route therefore rejected the selected slot, blocking operations that flush/persist state. Trigger selection publishing also failed, leaving an ID from the previously displayed slot.
- Fix: add a distinct content-slot validator accepting native labels and canonical editor-10 through editor-9999 labels. Keep all native window creation, focus, minimize, maximize and close APIs restricted to actual physical windows. Apply the content validator only to content mapping, routed selection and content-keyed private-state load/save.
- Trigger overwrite protection: when an overwrite event refers to a Trigger tab ID absent from the displayed slot, replace the displayed slot's active Trigger tab (using that tab's current text as Undo history); do not append a tab from the stale ID. Normal append/new-tab behavior stays intact.
- Add four Rust routing/label tests and check:revision261-window-content-slot-routing. Keep inherited Revision203–260 checks, production build, Rust tests and installer read-back gate.
- Preserve physical-window IDs, per-slot private state, Trigger tab captions, overwrite-save target metadata, part insertion, window minimization and bulk close behavior.
 
"""
write(changelog_path, entry + changelog)

rev260_path = "docs/REVISION260-REGRESSION-LOG.md"
rev260 = read(rev260_path)
if "Revision261: extended logical content slots" not in rev260:
    write(rev260_path, rev260.rstrip() + """

## Revision261: extended logical content slots and Trigger overwrite fallback
This note is carried forward from the source-level patch; details are in docs/REVISION261-REGRESSION-LOG.md. Keep the real-window whitelist separate from the logical content-slot validator. The former still protects native Tauri window APIs; the latter accepts the existing physical labels and the supported editor-10 through editor-9999 content-slot IDs. Do not expand physical-window commands to fake logical windows.
""")

revision_note = """# LotPrompt Revision261 regression record — window 2 / content slot 20 and Trigger overwrite

## User-visible symptoms
After showing logical content slot 20 inside physical Input Window 2, the physical window no longer passed guards for display switching, part insertion, mini mode or close-all. The UI reported that the operation was only allowed on an input window. After switching displayed content, Library's Trigger overwrite insertion could create a new Trigger tab instead of replacing the displayed slot's existing active Trigger tab.

## Root cause shared by both failures
Physical native windows and logical content slots use different namespaces. The native whitelist correctly limits actual OS/Tauri windows to editor, editor-right and editor-3 through editor-9. Logical content slots additionally permit canonical IDs editor-10 through editor-9999. A single physical-window validator was incorrectly reused at content-only boundaries:
- physical-to-content mapping set by set_prompt_window_content;
- normalize_routed_prompt_input_target and set_prompt_insertion_selection;
- get_editor_private_state and save_editor_private_state, which use content IDs for per-slot state files.
The rejected save/hydration path caused pending-persist operations to fail, cascading into display switch, mini and close-all failure. Rejected Trigger selection publication left prompt_insertions keyed to the real physical window with a tab ID from the old displayed content. A subsequent replace event carried that stale ID; Editor.handlePromptAdded's normal missing-tab fallback appended a new Trigger tab.

## Fix and change boundary
1. Added is_prompt_content_slot_label without loosening is_prompt_editor_window_label. Native window open/focus/mini/maximize/close operations continue to accept only actual physical labels. Content labels accept current physical-compatible IDs and canonical editor-10 through editor-9999 IDs.
2. Changed only content-label checks in set_prompt_window_content, normalize_routed_prompt_input_target, get_editor_private_state and save_editor_private_state. Physical labels at those same boundaries remain strictly validated.
3. Updated backend.ts browser mock validation to use the same physical-vs-content distinction so preview/test behavior does not diverge.
4. Added Trigger overwrite safety: if replace=true and the event's target tab ID does not exist in the currently displayed slot, retarget to that slot's active Trigger tab and recompute before/after state from the current tab. Normal append/new-tab insertion behavior remains unchanged.
5. Did not remove the existing prompt-added missing-tab fallback for regular insertion. Kept the Library replace payload including overwriteSavePartId so the existing "overwrite inserted part" save-back function remains usable.

## Investigation attempts and what was not shipped
- First diagnostic attempt failed because its regex had excessive escaping; no application source or released binary was changed by that attempt.
- A broad source dump matched too many common window/field names and truncated the useful function boundaries. It was narrowed to callsites and then to exact source ranges. These diagnostic-only workflow runs intentionally failed before source manifest generation or installer build and were never released.
- The earlier diagnostic workflow step and temporary diagnostic script are removed in the Revision261 final commit. Only the actual patch and regression contracts remain.

## Regression prevention
- Rust unit tests enforce that editor-20 is not a physical Tauri window but is a valid content slot, and editor-1/editor-2/editor-010/editor-10000/malformed IDs remain invalid.
- Rust tests verify Trigger insertion into editor-20 preserves physical label editor-right and field trigger; Positive R mapping remains content-dependent.
- check:revision261-window-content-slot-routing verifies the separate validators at each command boundary, the browser mock's matching contract, Editor's stale-Trigger-ID replacement fallback, and Library's overwrite metadata payload.
- Continue all inherited Revision203–260 checks, Svelte/Vite production build and Rust unit tests. Verify that display switching, part insertion, mini toggle and close-all still use the physical-window label while state saves use the content-slot key. Confirm Trigger overwrite replaces the active tab after switching to editor-20, does not create a new tab, and Ctrl+Z restores the previous current-slot content.
- Do not change README. Do not treat logical editor-20 as a physical native window. Any follow-up routing change must cover physical labels, content labels, selection snapshots, per-slot state persistence, and Trigger overwrite together.
"""
write("docs/REVISION261-REGRESSION-LOG.md", revision_note)

print("Revision261 applied: physical/content label boundary, per-slot state validation, stale Trigger overwrite fallback, tests, version bump and regression documentation.")
