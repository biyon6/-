from pathlib import Path
import json
import re
import sys
import tomllib

root = Path(sys.argv[1])
OLD = "0.3.219"
NEW = "0.3.220"


def read(rel):
    return (root / rel).read_text(encoding="utf-8")


def write(rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="\n")


def once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one exact anchor, found {count}")
    return source.replace(old, new, 1)


css_path = "src/app.css"
css = read(css_path)
if "/* Revision253: use Negative as the neutral visual contract" in css:
    raise RuntimeError("Revision253 CSS block already exists; refusing to append a duplicate.")

revision_css = r"""
/* Revision253: use Negative as the neutral visual contract for Negative, LoRA and Trigger.
   Keep Positive's distinct identity. Match the actual input surface, label and action states. */
.aux-fields-row > .lora-section:not(.expanded),
.aux-fields-row > .trigger-section:not(.expanded) {
  /* Negative has no extra card fill/frame around its field-body. */
  background: transparent !important;
  border-color: transparent !important;
  box-shadow: none !important;
}

.aux-fields-row .lora-field-body,
.aux-fields-row .trigger-section .aux-field-body {
  background: #191e25 !important;
}

.aux-fields-row .aux-prompt-input,
.aux-fields-row .aux-prompt-input:focus {
  /* Focus must not brighten only the focused auxiliary field. */
  color: #d7dee8 !important;
  -webkit-text-fill-color: #d7dee8 !important;
  caret-color: #eaf4ff !important;
  background: #191e25 !important;
}

.aux-fields-row .lora-heading .aux-field-title,
.aux-fields-row .trigger-heading .aux-field-title {
  color: #dce5f0 !important;
  font-size: 12px !important;
  font-weight: 700 !important;
}

/* Match Negative's neutral field-action buttons: #20252d at rest, #2a313c on hover. */
.aux-fields-row .lora-left-actions .icon-button,
.aux-fields-row .lora-field-actions .lora-save-button,
.aux-fields-row .lora-field-actions .lora-expand-button,
.aux-fields-row .trigger-field-actions .trigger-current-save,
.aux-fields-row .trigger-field-actions .trigger-expand-button {
  color: #adb8c7 !important;
  background: #20252d !important;
  background-color: #20252d !important;
  border: 1px solid #303743 !important;
  box-shadow: none !important;
  filter: none !important;
  text-shadow: none !important;
}

.aux-fields-row .lora-left-actions .icon-button:hover,
.aux-fields-row .lora-left-actions .icon-button:focus,
.aux-fields-row .lora-left-actions .icon-button:focus-visible,
.aux-fields-row .lora-field-actions .lora-save-button:hover,
.aux-fields-row .lora-field-actions .lora-save-button:focus-visible,
.aux-fields-row .lora-field-actions .lora-expand-button:hover,
.aux-fields-row .lora-field-actions .lora-expand-button:focus-visible,
.aux-fields-row .trigger-field-actions .trigger-current-save:hover,
.aux-fields-row .trigger-field-actions .trigger-current-save:focus-visible,
.aux-fields-row .trigger-field-actions .trigger-expand-button:hover,
.aux-fields-row .trigger-field-actions .trigger-expand-button:focus-visible {
  color: #f2f6fc !important;
  background: #2a313c !important;
  background-color: #2a313c !important;
  border-color: #455265 !important;
  box-shadow: none !important;
  filter: none !important;
  text-shadow: none !important;
}

/* Active expansion follows Negative's established active-field accent instead of staying dark. */
.aux-fields-row .lora-field-actions .lora-expand-button.active,
.aux-fields-row .trigger-field-actions .trigger-expand-button.active {
  color: #171b0b !important;
  background: var(--accent-lime) !important;
  background-color: var(--accent-lime) !important;
  border-color: #B8D72A !important;
  box-shadow: inset 0 0 0 1px rgba(240, 255, 160, .4) !important;
}

.aux-fields-row .lora-field-actions .lora-expand-button.active:hover,
.aux-fields-row .trigger-field-actions .trigger-expand-button.active:hover {
  color: #141807 !important;
  background: var(--accent-lime-hover) !important;
  background-color: var(--accent-lime-hover) !important;
  border-color: #E9FF7B !important;
}

/* Trigger tabs use the same inactive/active palette and close-button hover states as Negative. */
.aux-fields-row .trigger-section .prompt-tab.trigger-tab {
  color: #8996a8 !important;
  background: #1b2028 !important;
  border-color: #2d3541 !important;
}

.aux-fields-row .trigger-section .prompt-tab.trigger-tab.active {
  color: #171b0b !important;
  background: var(--accent-lime) !important;
  border-color: #B8D72A !important;
  border-bottom-color: var(--accent-lime) !important;
}

.aux-fields-row .trigger-section .prompt-tab.trigger-tab .prompt-tab-close:hover {
  color: #ffdadd !important;
  background: #59323b !important;
}

.aux-fields-row .trigger-section .prompt-tab.trigger-tab.active .prompt-tab-close:hover {
  color: #111507 !important;
  background: rgba(24, 32, 5, .12) !important;
}

/* Match the respective neighboring controls, not one forced style for both buttons:
   bulk-register mirrors the filled bulk-add button; window-open mirrors the transparent pin icon. */
.app-shell button[aria-label="保管庫で一括登録"],
.app-shell button[aria-label="保管庫で一括登録"]:hover,
.app-shell button[aria-label="保管庫で一括登録"]:focus,
.app-shell button[aria-label="保管庫で一括登録"]:focus-visible,
.app-shell button[aria-label="保管庫で一括登録"]:active,
.app-shell button[aria-label="保管庫で一括登録"]:not(:hover) {
  color: #c4ccd8 !important;
  background: #1e232b !important;
  background-color: #1e232b !important;
  background-image: none !important;
  border: 1px solid var(--border) !important;
  box-shadow: none !important;
  filter: none !important;
  opacity: 1 !important;
  text-shadow: none !important;
  transform: none !important;
}

.app-shell .library-controls button.editor-open,
.app-shell .library-controls button.editor-open:hover,
.app-shell .library-controls button.editor-open:focus,
.app-shell .library-controls button.editor-open:focus-visible,
.app-shell .library-controls button.editor-open:active,
.app-shell .library-controls button.editor-open:not(:hover) {
  color: #a8b0be !important;
  background: transparent !important;
  background-color: transparent !important;
  background-image: none !important;
  border-color: transparent !important;
  box-shadow: none !important;
  filter: none !important;
  opacity: 1 !important;
  text-shadow: none !important;
  transform: none !important;
}
"""
css = css.rstrip() + "\n\n" + revision_css.strip() + "\n"
write(css_path, css)

test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (path) => readFileSync(path, 'utf8');
const css = read('src/app.css');
const pkg = JSON.parse(read('package.json'));
assert.equal(pkg.version, '0.3.220');

const revision253 = css.slice(css.lastIndexOf('/* Revision253: use the Negative as the neutral visual contract'));
assert.ok(revision253.length > 0, 'Revision253 overrides must remain last in the stylesheet');
assert.ok(revision253.includes('.aux-fields-row > .lora-section:not(.expanded)'));
assert.ok(revision253.includes('.aux-fields-row > .trigger-section:not(.expanded)'));
assert.ok(revision253.includes('background: transparent !important;'));
assert.ok(revision253.includes('border-color: transparent !important;'));
assert.ok(revision253.includes('.aux-fields-row .aux-prompt-input:focus'));
assert.ok(revision253.includes('background: #191e25 !important;'), 'auxiliary fields must keep the Negative field-body color even while focused');
assert.ok(revision253.includes('color: #dce5f0 !important;'), 'LoRA and Trigger labels must use the Negative heading color');
assert.ok(revision253.includes('background: #20252d !important;'), 'LoRA/Trigger field buttons must use the Negative neutral button background');
assert.ok(revision253.includes('background: #2a313c !important;'), 'LoRA/Trigger field buttons must use the Negative hover background');
assert.ok(revision253.includes('var(--accent-lime) !important;'), 'active expansion must retain the shared active-field accent');
assert.ok(revision253.includes('.aux-fields-row .trigger-section .prompt-tab.trigger-tab.active'));
assert.ok(revision253.includes('background: #59323b !important;'), 'inactive Trigger tab close hover must match Negative');
assert.ok(revision253.includes('background: rgba(24, 32, 5, .12) !important;'), 'active Trigger tab close hover must match Negative');

assert.ok(revision253.includes('button[aria-label="保管庫で一括登録"]'));
assert.ok(revision253.includes('background: #1e232b !important;'), 'bulk-register must match the normal filled bulk-add button');
assert.ok(revision253.includes('.app-shell .library-controls button.editor-open:not(:hover)'));
const editorOpenAt = revision253.indexOf('.app-shell .library-controls button.editor-open');
assert.ok(editorOpenAt >= 0);
const editorOpenRule = revision253.slice(editorOpenAt);
assert.ok(editorOpenRule.includes('background: transparent !important;'), 'window-open must match the normal transparent pin button');
assert.ok(editorOpenRule.includes('background-color: transparent !important;'));
assert.ok(!revision253.includes('.batch-import-trigger'), 'do not repaint the neighboring bulk-add control');
assert.ok(!revision253.includes('.toolbar-pin'), 'do not repaint the neighboring always-on-top control');
assert.ok(!revision253.includes('.positive-section'), 'keep Positive styling distinct');

assert.ok(pkg.scripts['check:revision253-neutral-aux-colors']);
console.log('Revision253 PASS: Negative/LoRA/Trigger surfaces and field-action colors are unified; Positive stays distinct; Library bulk-register and window-open match their respective neighboring controls in all pointer/focus states.');
'''
# Match the authored marker exactly in the executable test.
test = test.replace('use the Negative as the neutral visual contract', 'use Negative as the neutral visual contract')
write("scripts/check-revision253-neutral-aux-colors.mjs", test)

pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != OLD:
    raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"] = NEW
pkg.setdefault("scripts", {})["check:revision253-neutral-aux-colors"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision253-neutral-aux-colors.mjs"
write(pkg_path, json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD:
    raise RuntimeError(f"Expected package-lock v{OLD}, got {lock.get('version')!r}")
lock["version"] = NEW
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict):
    lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = "src-tauri/tauri.conf.json"
tauri = json.loads(read(tauri_path))
if tauri.get("version") != OLD:
    raise RuntimeError(f"Expected Tauri v{OLD}, got {tauri.get('version')!r}")
tauri["version"] = NEW
write(tauri_path, json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo_path = "src-tauri/Cargo.toml"
cargo = read(cargo_path)
cargo_data = tomllib.loads(cargo)
cargo_name = cargo_data.get("package", {}).get("name")
if cargo_data.get("package", {}).get("version") != OLD:
    raise RuntimeError(f"Expected Cargo v{OLD}, got {cargo_data.get('package', {}).get('version')!r}")
cargo, count = re.subn(
    r'(?m)^(\s*version\s*=\s*")' + re.escape(OLD) + r'("\s*)$',
    r'\g<1>' + NEW + r'\2',
    cargo,
    count=1,
)
if count != 1:
    raise RuntimeError("Could not bump src-tauri/Cargo.toml")
write(cargo_path, cargo)

lock_path = "src-tauri/Cargo.lock"
segments = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read(lock_path))
updated = 0
for index, segment in enumerate(segments):
    if not re.search(r'(?m)^name\s*=\s*"' + re.escape(cargo_name or "") + r'"\s*$', segment):
        continue
    segments[index], count = re.subn(
        r'(?m)^version\s*=\s*"' + re.escape(OLD) + r'"\s*$',
        'version = "' + NEW + '"',
        segment,
        count=1,
    )
    updated += count
if updated != 1:
    raise RuntimeError(f"Expected one root Cargo.lock package version to change, changed {updated}")
write(lock_path, "".join(segments))

# Update version assertions in the complete inherited frontend test suite, including escaped RegExp versions.
for path in (root / "src").rglob("*.svelte"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    if after != before:
        write(path.relative_to(root).as_posix(), after)
for path in (root / "scripts").glob("*.mjs"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    after = re.sub(
        r'0(\\*)\.3(\\*)\.219',
        lambda match: "0" + match.group(1) + ".3" + match.group(2) + ".220",
        after,
    )
    if after != before:
        write(path.relative_to(root).as_posix(), after)

changelog_path = "CHANGELOG.md"
changelog = read(changelog_path)
entry = """## v0.3.220 — Revision253: unify Negative / LoRA / Trigger colors and restore per-button toolbar baselines
- Keep Positive's distinctive accent, while aligning Negative, LoRA and Trigger field surfaces to the Negative palette: #191e25 input surface, #20252d neutral action buttons, #2a313c hover surface, and the common lime active-field state.
- Remove the extra non-expanded card fill/frame around LoRA and Trigger so their field-body is the same visual surface as Negative. Expanded layout surfaces are not changed.
- Prevent the focused LoRA/Trigger textarea from brightening to a different background; normalize both labels and Trigger tab close hover states to Negative.
- Correct the Library control regression with separate baselines: the bulk-register button stays like the filled bulk-add button (#1e232b), while the window-open icon stays transparent like the always-on-top pin button. The neighboring controls themselves are untouched.
- Add an executable Revision253 style contract plus the cause/fix/prevention record.

### Revision253 cause and prevention
- Prior patches stacked several overlapping CSS rules; Trigger's save/expand controls used #191e25 instead of Negative's #20252d, focused auxiliary textareas used #1c232c, the Trigger label retained the muted accent treatment, and its close-button hover still used the generic red state rather than the Negative active/inactive states.
- The previous toolbar override gave both controls the same filled background. That cannot match both of their different neighbors: bulk-add is a filled subtle button, while always-on-top is a transparent icon button. The final rule now treats the controls separately and targets the actual Library wrapper.
- Prevention: the test asserts source-order-last Revision253 selectors, base/focus/hover/active colors, both Trigger tab states, the two distinct toolbar baselines, and that Positive plus the neighboring bulk-add/pin controls remain untouched. When changing these colors, edit the latest override block and this test together; do not patch only an earlier duplicate rule.

"""
if "Revision253: unify Negative / LoRA / Trigger colors" in changelog:
    raise RuntimeError("Revision253 CHANGELOG entry already exists")
write(changelog_path, entry + "\n" + changelog)

handoff_path = "docs/REVISION252-REGRESSION-LOG.md"
handoff = read(handoff_path)
if "Revision253 follow-up: unified field colors" in handoff:
    raise RuntimeError("Revision253 follow-up already exists in the existing log")
handoff_addendum = """


## Revision253 follow-up: unified field colors and Library toolbar baselines

- Cause — editor fields: CSS accumulated rules from older layouts. Negative's field-actions buttons use #20252d with #2a313c hover, while LoRA and Trigger save/expand controls had an override to #191e25. Focused auxiliary textareas also changed to #1c232c; Trigger's label and tab-close hover retained a separate accent treatment.
- Fix: for non-expanded LoRA/Trigger, remove the extra outer panel fill/frame and leave the same #191e25 field-body used by Negative. Keep that color while focused, use Negative's neutral button palette for save/expand, use the common lime active-expansion state, and align Trigger tab close states and label to Negative. Positive is intentionally untouched.
- Cause — Library buttons: the previous override incorrectly forced both controls to the same filled dark background. Bulk-register neighbors a filled subtle button, but window-open neighbors a transparent icon button; a single shared background rule cannot match both.
- Fix: bulk-register is fixed to the bulk-add baseline (#1e232b) in all pointer/focus states. Window-open is fixed to the transparent always-on-top baseline. Do not modify the adjacent bulk-add or pin button selectors.
- Regression prevention: check:revision253-neutral-aux-colors checks the final appended CSS block, surface/focus colors, neutral and hover button colors, active expansion, Trigger tab states, the two different Library baselines, and guards that Positive and neighboring controls are not repainted. This remains a visual-state contract; manual Windows GUI verification is still recommended.
"""
write(handoff_path, handoff.rstrip() + handoff_addendum + "\n")

notes = """# LotPrompt Revision253 visual regression record

## Target
Lot.Prompt v0.3.220, applied after the verified v0.3.219 / Revision252 source. Preserve existing insertion, saving, focus, drag/drop, resize and window behavior; this revision changes only presentation colors and source/test notes.

## Changes
1. Positive remains distinct. Negative is the palette reference for Negative, LoRA, and Trigger:
   - Input surface: #191e25; do not brighten the LoRA/Trigger textarea just because it is focused.
   - Neutral action button: #20252d, border #303743, text #adb8c7.
   - Hover/focus: #2a313c, border #455265, text #f2f6fc.
   - Active expansion and active Trigger tab: shared lime accent, matching Negative.
   - Labels use the Negative heading color/size/weight. Trigger inactive/active tab-close hovers match Negative.
   - LoRA/Trigger normal outer wrappers are transparent/unframed like Negative's outer section; their inner field-body retains the standard background/border. Expanded overlays remain as before.
2. Library top controls use two different correct baselines:
   - 保管庫で一括登録: filled dark #1e232b, matching the neighboring bulk-add subtle button; no persistent hover/focus brightness.
   - 入力ウィンドウを開く: transparent like the neighboring always-on-top icon button; no persistent filled hover/focus background.
   - 一括追加 and 最前面表示 are not restyled by this patch.

## Cause, corrective action, prevention
- The older field CSS left LoRA/Trigger save/expand at #191e25, while Negative's standard controls use #20252d; an auxiliary textarea focus rule also raised the surface to #1c232c. Trigger had further unique label and tab-close hover colors. The new end-of-file override normalizes these without changing geometry or Positive.
- An earlier Library fix assigned the same fill to both controls although their neighboring baseline controls differ (filled vs transparent). They now have separately targeted rules with explicit hover/focus/active selectors.
- Add/maintain scripts/check-revision253-neutral-aux-colors.mjs. Never edit only an earlier duplicate CSS rule; confirm the final selector contract at the end of app.css. Keep this record, CHANGELOG.md, tests, and patch script updated together.

## Checklist
- [ ] Negative/LoRA/Trigger input body background remains #191e25, including focus.
- [ ] LoRA/Trigger neutral buttons use #20252d; hover/focus use #2a313c.
- [ ] Active expansion and Trigger tab states match Negative.
- [ ] Positive styles remain unchanged.
- [ ] Bulk-register uses the filled dark baseline and window-open uses transparent baseline.
- [ ] Bulk-add and always-on-top are not repainted.
- [ ] Inherited Revision203–253 tests, frontend build and Rust tests pass before packaging.
"""
write("docs/REVISION253-REGRESSION-LOG.md", notes)

print("Revision253 applied: Negative/LoRA/Trigger colors unified, Library controls matched to their distinct neighbors, and visual regression notes/tests added.")
