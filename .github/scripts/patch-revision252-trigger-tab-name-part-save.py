from pathlib import Path
import json
import re
import sys
import tomllib

root = Path(sys.argv[1])
OLD = "0.3.218"
NEW = "0.3.219"


def read(rel):
    return (root / rel).read_text(encoding="utf-8")


def write(rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="\n")


def once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected 1 anchor, found {count}")
    return source.replace(old, new, 1)


# Treat old namePinned as a readable legacy title hint, not a lock on future overwrite captions.
path = "src/lib/promptTabCaption.ts"
src = read(path)
src = once(src, "  manualNameOverride?: boolean;\n};",
    "  manualNameOverride?: boolean;\n};",
    "keep frontend PromptTab type free of removed pin UI field")

src = once(src,
    "export function applyOverwriteTabCaption<T extends { name: string; manualNameOverride?: boolean }>(tab: T, caption: unknown): T {\n  const normalized = typeof caption === 'string' ? caption.trim() : '';\n  return normalized && tab.manualNameOverride !== true ? { ...tab, name: normalized } : tab;\n}",
    "export function applyOverwriteTabCaption<T extends { name: string; manualNameOverride?: boolean; sourcePartName?: string | null }>(tab: T, caption: unknown): T {\n  const normalized = typeof caption === 'string' ? caption.trim() : '';\n  if (!normalized) return tab;\n  return { ...tab, name: normalized, manualNameOverride: false, sourcePartName: null } as T;\n}",
    "make Negative/Trigger overwrites update names and remove stale title locks")
src = once(src,
    "export function applyPositiveOverwriteCaption<T extends { name: string; manualNameOverride?: boolean; sourcePartCaption?: string | null }>(tab: T, caption: unknown): T {\n  const normalized = typeof caption === 'string' ? caption.trim() : '';\n  return {\n    ...tab,\n    ...(normalized && tab.manualNameOverride !== true ? { name: normalized } : {}),\n    // Keep the source/save caption independent from the visible tab caption.\n    sourcePartCaption: normalized || null,\n  };\n}",
    "export function applyPositiveOverwriteCaption<T extends { name: string; manualNameOverride?: boolean; sourcePartCaption?: string | null }>(tab: T, caption: unknown): T {\n  const normalized = typeof caption === 'string' ? caption.trim() : '';\n  return {\n    ...tab,\n    ...(normalized ? { name: normalized, manualNameOverride: false } : {}),\n    // Keep the source/save caption independent from the visible tab caption.\n    sourcePartCaption: normalized || null,\n  } as T;\n}",
    "make Positive overwrites update the current tab title and clear stale locks")
src = src.replace("/** Default part-save name for the currently active Negative/Trigger tab. */",
                  "/** Default part-save name is the visible tab title, including a legacy locked title. */")
write(path, src)

# Keep native settings fields type-safe while reading older persisted snapshots.
path = "src/lib/types.ts"
src = read(path)
src = once(src, "  manualNameOverride?: boolean;\n}",
    "  manualNameOverride?: boolean;\n}",
    "type legacy title lock")
write(path, src)

# Selection saves already use the selected substring; whole-field part saves must use the active tab title.
path = "src/lib/Editor.svelte"
src = read(path)
src = once(src,
    """  function positivePartNameForCurrentDestination():string{
    // The last explicit overwrite caption remains the default even after ordinary
    // insertions unlink source autosave. Only whole-Positive saves use this hint.
    const sourceCaption=saveDialog==='positive-default'?positiveTabSaveCaption(positiveTab):null;
    return defaultPositivePartName(saveCategoryId,categories,sourceCaption);
  }""",
    """  function positivePartNameForCurrentDestination():string{
    // Whole-field/new-part saves prefer the visible active tab title. Selection-range
    // saves use their separate selected-substring path and never enter this branch.
    const wantsTabTitle=saveDialog==='positive-default'||(saveDialog==='part-default'&&partSaveSourceField==='positive-right');
    const activeTabTitle=wantsTabTitle?(positiveTab?promptTabVisibleTitle(positiveTab).trim():''):'';
    const fallbackCaption=wantsTabTitle?positiveTabSaveCaption(positiveTab):null;
    return defaultPositivePartName(saveCategoryId,categories,activeTabTitle||fallbackCaption);
  }""",
    "whole Positive/R save defaults to current tab title")
write(path, src)

# Browser mock parity: clear both legacy lock fields and update all overwrite-target names.
path = "src/lib/backend.ts"
src = read(path)
old = "if(overwriteCaption&&target.manualNameOverride!==true)target.name=overwriteCaption;"
if src.count(old) != 2:
    raise RuntimeError(f"Expected 2 browser overwrite guards, found {src.count(old)}")
src = src.replace(old, "if(overwriteCaption){target.name=overwriteCaption;target.manualNameOverride=false;}")
src = once(src,
    "if(replace){if(target.manualNameOverride!==true)target.name=overwriteCaption||target.name;target.sourcePartId=null;",
    "if(replace){if(overwriteCaption){target.name=overwriteCaption;target.manualNameOverride=false;}target.sourcePartId=null;",
    "Positive-R browser overwrite lock")
write(path, src)

# Native has four distinct targets: Positive R, Trigger, Positive L and Negative.
path = "src-tauri/src/lib.rs"
src = read(path)
src = once(src,
    "if let Some(caption) = overwrite_caption.as_ref() { if !target.name_pinned { target.name = caption.clone(); } }",
    "if let Some(caption) = overwrite_caption.as_ref() { target.name = caption.clone(); target.name_pinned = false; }",
    "Positive-R native overwrite lock")
block = "if let Some(caption) = overwrite_caption.as_ref() {\n            if !target.name_pinned { target.name = caption.clone(); }\n        }"
if src.count(block) != 2:
    raise RuntimeError(f"Expected 2 native Trigger/Negative locks, found {src.count(block)}")
src = src.replace(block, "if let Some(caption) = overwrite_caption.as_ref() {\n            target.name = caption.clone();\n            target.name_pinned = false;\n        }")
src = once(src,
    "if let Some(caption) = overwrite_caption.as_ref() {\n                if !target.name_pinned { target.name = caption.clone(); }\n            }",
    "if let Some(caption) = overwrite_caption.as_ref() {\n                target.name = caption.clone();\n                target.name_pinned = false;\n            }",
    "Positive-L native overwrite lock")
write(path, src)

# Trigger was the only prompt header with a left divider immediately before the character count.
path = "src/app.css"
css = read(path) + r"""

/* Revision252: remove the Trigger-only divider before its character count. */
.trigger-field-actions {
  padding-left: 0 !important;
  border-left: 0 !important;
}

/* Revision252: keep the two reported controls on the same neutral charcoal surface in every state. */
button.set-panel-import,
button.set-panel-import:hover,
button.set-panel-import:focus,
button.set-panel-import:focus-visible,
button.set-panel-import:active,
button.set-panel-import:not(:hover),
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:hover,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:focus,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:focus-visible,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:active,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:not(:hover) {
  color: #c4ccd8 !important;
  background: #1e232b !important;
  background-color: #1e232b !important;
  background-image: none !important;
  border-color: var(--border) !important;
  box-shadow: none !important;
  filter: none !important;
  opacity: 1 !important;
  text-shadow: none !important;
  transform: none !important;
}
"""
write(path, css)

# Executable acceptance test covers the reported second Trigger tab and equivalent paths.
test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { applyOverwriteTabCaption, applyPositiveOverwriteCaption, defaultAuxPartSaveName, promptTabVisibleTitle } from '../src/lib/promptTabCaption.ts';

const read = (path) => readFileSync(path, 'utf8');
const editor = read('src/lib/Editor.svelte');
const rust = read('src-tauri/src/lib.rs');
const backend = read('src/lib/backend.ts');
const css = read('src/app.css');
const types = read('src/lib/types.ts');
const pkg = JSON.parse(read('package.json'));
assert.equal(pkg.version, '0.3.219');

const legacyTrigger = { id: 'trigger-2', name: '表情差分', manualNameOverride: true, sourcePartName: '古い元パーツ名' };
assert.equal(promptTabVisibleTitle(legacyTrigger), '表情差分');
assert.equal(defaultAuxPartSaveName('trigger', [legacyTrigger], 'trigger-2'), '表情差分');
const overwrittenTrigger = applyOverwriteTabCaption(legacyTrigger, '新しいパーツ名');
assert.equal(overwrittenTrigger.name, '新しいパーツ名');
assert.equal(overwrittenTrigger.manualNameOverride, false);
assert.equal(defaultAuxPartSaveName('trigger', [overwrittenTrigger], 'trigger-2'), '新しいパーツ名');

const legacyNegative = { id: 'negative-2', name: 'Negative custom', manualNameOverride: true };
const overwrittenNegative = applyOverwriteTabCaption(legacyNegative, 'Negative overwrite');
assert.equal(overwrittenNegative.name, 'Negative overwrite');
assert.equal(overwrittenNegative.manualNameOverride, false);

const legacyPositive = { id: 'positive-2', name: 'My Positive Tab', manualNameOverride: true, sourcePartCaption: 'old caption' };
const overwrittenPositive = applyPositiveOverwriteCaption(legacyPositive, 'Positive overwrite');
assert.equal(overwrittenPositive.name, 'Positive overwrite');
assert.equal(overwrittenPositive.manualNameOverride, false);
assert.equal(overwrittenPositive.sourcePartCaption, 'Positive overwrite');

assert.ok(editor.includes("if(selectedText!==null){saveName=compactPromptName(selectedText"));
assert.ok(editor.includes("const wantsTabTitle=saveDialog==='positive-default'||(saveDialog==='part-default'&&partSaveSourceField==='positive-right')"));
assert.ok(editor.includes('promptTabVisibleTitle(positiveTab).trim()'));
assert.ok(editor.includes("defaultAuxPartSaveName('negative',negativeTabs,activeNegativeTabId)"));
assert.ok(editor.includes("defaultAuxPartSaveName('trigger',triggerTabs,activeTriggerTabId)"));
assert.equal((rust.match(/target\\.name_pinned = false;/g) || []).length, 4);
assert.ok(!rust.includes('if !target.name_pinned { target.name = caption.clone(); }'));
assert.ok(!backend.includes('target.manualNameOverride!==true)target.name'));
assert.ok(!backend.includes('namePinned'));
assert.ok(!types.includes('namePinned'));
assert.ok(css.includes('.trigger-field-actions {\\n  padding-left: 0 !important;\\n  border-left: 0 !important;'));
assert.ok(css.includes('button.set-panel-import:hover'));
assert.ok(css.includes('.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:hover'));
assert.ok(css.includes('background-color: #1e232b !important;'));
console.log('Revision252 PASS: legacy name locks are cleared on all overwrite targets; part-save defaults use tab titles without selection and keep selected-text naming; Trigger divider removed; reported buttons stay neutral in all states.');
'''
write("scripts/check-revision252-trigger-tab-name-part-save.mjs", test)

changelog = read("CHANGELOG.md")
entry = """## v0.3.219 — Revision252: legacy tab-name lock cleanup and tab-title part-save defaults
- Restore the current visible tab title as the default name for whole-field/new-part saves in Positive L/R, Negative and Trigger. A non-empty selected substring still supplies the name and remains the only text saved. LoRA retains its category fallback because it has no tab strip.
- Read the old namePinned/name_pinned field for compatibility, but never let it block the next overwrite caption. Positive L, Positive R, Negative, Trigger and browser-preview overwrites update the name and clear stale pin/override flags.
- Remove the Trigger-only vertical divider before the character count.
- Force the Library bulk-register and editor-open buttons to their normal dark background for default, hover, focus, focus-visible and active states.
- Add the Revision252 executable regression contract and detailed fix/prevention notes.

### Revision252 cause and prevention
- A removed title-fixed feature left native name_pinned and frontend manualNameOverride guards in separate paths. One old tab could therefore fail to rename while its neighbors changed. The same guard existed in all four native insertion destinations and the browser mock; all now use one overwrite rule.
- The no-selection part-save route used a category fallback (New Part when no category was selected) rather than the current tab title. Positive/R now prefer the visible tab title, and Negative/Trigger use the shared title-aware helper. Selection saves remain separate and unchanged.
- Trigger alone defined border-left on its action group; its count inherited that line. The two reported toolbar controls also had earlier lime/hover rules, so explicit state-by-state neutral styling was added at the end of the stylesheet.
- Prevention: CI checks the legacy-locked second Trigger tab, equivalent Positive/Negative paths, all four native destinations, browser mock parity, selected/no-selection save naming, divider removal and the full toolbar state selectors. Change native, frontend, mock, tests and fix notes together; never repair only the visible component.
"""
if "v0.3.219 — Revision252" in changelog:
    raise RuntimeError("Revision252 changelog entry already exists")
write("CHANGELOG.md", entry + "\n" + changelog)

docs = """# LotPrompt Revision252 regression / handoff record

## Current status
Target is Lot Prompt v0.3.219. Source pipeline: validated v0.3.217 / Revision249 baseline, then Revision250 backup/restore, inherited contract migration, Revision251 manual backup merge, and Revision252 tab-name/save-default and toolbar fixes. CI must run inherited Revision203–251 checks, the Revision252 test, frontend production build, Rust tests, installer hash/size verification, and release asset read-back. CI is not a manual Windows GUI acceptance test.

## Revision252 change list

1. Legacy fixed tab names
- Cause: native PromptTabSetting.name_pinned and frontend/mock manualNameOverride checks remained after the old pin UI was removed. Four native paths (Positive L, Positive R, Negative, Trigger) could retain a stale title lock.
- Fix: keep old flags readable until a valid overwrite occurs. Every non-empty overwrite caption updates the title and clears name_pinned/namePinned/manualNameOverride. Ordinary insertion and empty captions do not change titles.
- Expected: manually named/legacy-pinned tabs keep their current title until a real overwrite; the next overwrite changes the title exactly like neighboring tabs.

2. Part-save name defaults
- Cause: no-selection Positive saves chose the destination category or New Part placeholder, and the title helper did not honor the current visible tab title.
- Fix: whole-field saves in Positive L/R, Negative and Trigger default to the current visible tab title. Selection-range save continues to use the selected non-empty substring as both default name and saved text. LoRA still uses category fallback because it has no tab.

3. Trigger character count divider
- Cause: .trigger-field-actions alone had border-left and extra left padding before the character count.
- Fix: remove the divider and its extra padding; do not change Positive/Negative header layout.

4. Library toolbar colors
- Cause: previous primary/hover style and neutral overrides overlapped for bulk-register and editor-open controls.
- Fix: force the normal charcoal surface for default, hover, focus, focus-visible and active states. Neighboring bulk-add and always-on-top controls are not changed.

## Regression prevention checklist
- [ ] Native name_pinned=true on Trigger tab 2 does not block overwrite; the namePinned flag is cleared on success.
- [ ] Positive L/R, Negative, Trigger, and browser mock follow the same overwrite rule.
- [ ] No-selection part saving defaults to the displayed current tab title.
- [ ] Selected text continues to determine the default name and saved text.
- [ ] Normal append insertion and empty overwrite captions do not rename tabs.
- [ ] Trigger count has no left divider.
- [ ] Bulk-register and Library input-window buttons remain charcoal across pointer/focus states.
- [ ] Revision252 test runs before packaging with inherited Revision203–251 checks.
- [ ] Changes to native Rust, shared frontend helper, browser mock, tests and this log are submitted together.
"""
write("docs/REVISION252-REGRESSION-LOG.md", docs)


# Update historical contracts that encoded the pre-fix overwrite lock.
def replace_line_contains(source, needles, replacement, label):
    lines = source.splitlines()
    hits = [i for i, line in enumerate(lines) if all(needle in line for needle in needles)]
    if len(hits) != 1:
        raise RuntimeError(f"{label}: expected one matching assertion line, found {len(hits)}")
    lines[hits[0]] = replacement
    return "\n".join(lines) + "\n"

path = "scripts/check-revision228-remove-tab-pin-title-width.mjs"
contract = read(path)
contract = replace_line_contains(contract, ["assert.match(caption, /return normalized"],
    r"assert.match(caption, /return \{ \.\.\.tab, name: normalized, manualNameOverride: false, sourcePartName: null \} as T;/);",
    "Revision228 overwrite contract updated")
contract = replace_line_contains(contract, ["assert.match(caption, ", "normalized && tab", ".tab, name: normalized"],
    r"assert.match(caption, /\.\.\.(normalized \? \{ name: normalized, manualNameOverride: false \} : \{\}\)/);",
    "Revision228 Positive overwrite contract updated")
contract = replace_line_contains(contract, [r"assert.match(backend, /if\(overwriteCaption"],
    r"assert.match(backend, /if\(overwriteCaption\)\{target\.name=overwriteCaption;target\.manualNameOverride=false;\}/);",
    "Revision228 browser mock overwrite contract updated")
write(path, contract)

path = "scripts/check-revision230-tab-rename-source-caption.mjs"
contract = read(path)
contract = replace_line_contains(contract, ["assert.match(caption, ", "normalized && tab", ".tab, name: normalized"],
    r"assert.match(caption, /name: normalized, manualNameOverride: false, sourcePartName: null/);",
    "Revision230 auxiliary overwrite contract updated")
contract = replace_line_contains(contract, ["assert.match(caption, ", "normalized && tab", "{ name: normalized }"],
    r"assert.match(caption, /normalized \? \{ name: normalized, manualNameOverride: false \} : \{\}/);",
    "Revision230 Positive overwrite contract updated")
contract = replace_line_contains(contract, [r"assert.match(backend, /if\(overwriteCaption"],
    r"assert.match(backend, /if\(overwriteCaption\)\{target\.name=overwriteCaption;target\.manualNameOverride=false;\}/);",
    "Revision230 generic browser mock contract updated")
contract = replace_line_contains(contract, [r"assert.match(backend, /if\(target\.manualNameOverride"],
    r"assert.match(backend, /if\(replace\)\{if\(overwriteCaption\)\{target\.name=overwriteCaption;target\.manualNameOverride=false;\}target\.sourcePartId=null;/);",
    "Revision230 Positive-R mock contract updated")
write(path, contract)

# Version bump from the Revision251 source produced by the previous patch stage.
pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != OLD:
    raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"] = NEW
pkg.setdefault("scripts", {})["check:revision252-trigger-tab-name-part-save"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision252-trigger-tab-name-part-save.mjs"
write(pkg_path, json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD:
    raise RuntimeError("package-lock is not at the Revision251 version")
lock["version"] = NEW
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict):
    lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = "src-tauri/tauri.conf.json"
tauri = json.loads(read(tauri_path))
if tauri.get("version") != OLD:
    raise RuntimeError("Tauri configuration is not at the Revision251 version")
tauri["version"] = NEW
write(tauri_path, json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo_path = "src-tauri/Cargo.toml"
cargo = read(cargo_path)
cargo_data = tomllib.loads(cargo)
cargo_name = cargo_data.get("package", {}).get("name")
if cargo_data.get("package", {}).get("version") != OLD:
    raise RuntimeError("Cargo.toml is not at the Revision251 version")
cargo, count = re.subn(r'(?m)^(\s*version\s*=\s*")' + re.escape(OLD) + r'("\s*)$', r'\g<1>' + NEW + r'\2', cargo, count=1)
if count != 1:
    raise RuntimeError("Could not bump Cargo.toml")
write(cargo_path, cargo)

lock_path = "src-tauri/Cargo.lock"
segments = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read(lock_path))
updated = 0
for index, segment in enumerate(segments):
    if not re.search(r'(?m)^name\s*=\s*"' + re.escape(cargo_name or "") + r'"\s*$', segment):
        continue
    segments[index], count = re.subn(r'(?m)^version\s*=\s*"' + re.escape(OLD) + r'"\s*$', 'version = "' + NEW + '"', segment, count=1)
    updated += count
if updated != 1:
    raise RuntimeError(f"Expected one Cargo.lock root package, changed {updated}")
write(lock_path, "".join(segments))

for path in (root / "src").rglob("*.svelte"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    if after != before:
        write(path.relative_to(root).as_posix(), after)
for path in (root / "scripts").glob("*.mjs"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    # Historical test contracts embed escaped version regexes such as 0\.3\.218.
    after = re.sub(r'0(\\*)\.3(\\*)\.218', lambda match: "0" + match.group(1) + ".3" + match.group(2) + ".219", after)
    if after != before:
        write(path.relative_to(root).as_posix(), after)


print("Revision252 applied: legacy tab-name locks, tab-title part-save defaults, Trigger count divider and neutral Library button states fixed.")
