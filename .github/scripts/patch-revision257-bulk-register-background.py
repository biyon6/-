from pathlib import Path
import json
import re
import sys
import tomllib

root = Path(sys.argv[1])
OLD = "0.3.223"
NEW = "0.3.224"


def read(rel):
    path = root / rel
    if not path.is_file():
        raise RuntimeError(f"Required file is missing: {rel}")
    return path.read_text(encoding="utf-8")


def write(rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="\n")


def append_note(rel, marker, addition):
    content = read(rel)
    if marker in content:
        raise RuntimeError(f"{rel}: follow-up note already exists; refusing duplicate.")
    write(rel, content.rstrip() + "\n\n" + addition.strip() + "\n")


# Revision256 introduced a brighter hover/focus/active fill. The user still sees
# only 一括登録 looking hovered; lock its background to the neighboring bulk-add
# button while preserving existing foreground/border interaction feedback.
css_path = "src/app.css"
css = read(css_path)
if "/* Revision256: separate Library toolbar base and hover states" not in css:
    raise RuntimeError("Expected Revision256 toolbar CSS is missing.")
if "/* Revision257: keep bulk-register background identical to its neighbor in every state */" in css:
    raise RuntimeError("Revision257 CSS block already exists; refusing to append a duplicate.")

revision_css = r"""
/* Revision257: keep bulk-register background identical to its neighbor in every state.
   Revision256's #272f3a hover fill was still brighter than adjacent 一括追加. */
.app-shell button.set-panel-import,
.app-shell button.set-panel-import:hover,
.app-shell button.set-panel-import:focus,
.app-shell button.set-panel-import:focus-visible,
.app-shell button.set-panel-import:active,
.app-shell button.set-panel-import:not(:hover),
.app-shell button[aria-label="保管庫で一括登録"],
.app-shell button[aria-label="保管庫で一括登録"]:hover,
.app-shell button[aria-label="保管庫で一括登録"]:focus,
.app-shell button[aria-label="保管庫で一括登録"]:focus-visible,
.app-shell button[aria-label="保管庫で一括登録"]:active,
.app-shell button[aria-label="保管庫で一括登録"]:not(:hover) {
  /* Preserve the filled neighboring 一括追加 baseline in every interaction state. */
  background: #1e232b !important;
  background-color: #1e232b !important;
  background-image: none !important;
}
"""
css = css.rstrip() + "\n\n" + revision_css.strip() + "\n"
write(css_path, css)

test = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (path) => readFileSync(path, 'utf8').replace(/\r\n?/g, '\n');
const pkg = JSON.parse(read('package.json'));
const css = read('src/app.css');
assert.equal(pkg.version, '0.3.224');

const marker = '/* Revision257: keep bulk-register background identical to its neighbor in every state.';
const blockStart = css.lastIndexOf(marker);
assert.ok(blockStart >= 0, 'Revision257 must be present as the final override');
const finalBlock = css.slice(blockStart);
assert.ok(finalBlock.trimEnd().length > 0);
assert.ok(css.lastIndexOf('/* Revision256: separate Library toolbar base and hover states') < blockStart,
  'Revision257 must override Revision256 rather than editing only the earlier rule');

const rules = [...finalBlock.matchAll(/([^{}]+)\{([^{}]*)\}/g)];
const rule = rules.find(([, selectors]) =>
  selectors.includes('button.set-panel-import') &&
  selectors.includes('button.set-panel-import:hover') &&
  selectors.includes('button[aria-label="保管庫で一括登録"]'));
assert.ok(rule, 'the final rule must target the bulk-register button by class and aria-label');
const selectors = rule[1];
const declarations = rule[2];
for (const state of ['', ':hover', ':focus', ':focus-visible', ':active', ':not(:hover)']) {
  assert.ok(selectors.includes('button.set-panel-import' + state),
    'bulk-register selector must cover ' + (state || 'rest') + ' state');
  assert.ok(selectors.includes('button[aria-label="保管庫で一括登録"]' + state),
    'aria-label selector must cover ' + (state || 'rest') + ' state');
}
assert.match(declarations, /background:\s*#1e232b\s*!important;/,
  'bulk-register background must match the neighboring filled button');
assert.match(declarations, /background-color:\s*#1e232b\s*!important;/,
  'background-color must also remain fixed to prevent state-specific overrides');
assert.match(declarations, /background-image:\s*none\s*!important;/,
  'background gradients must not reintroduce the bright hover appearance');
assert.ok(!declarations.includes('#272f3a'),
  'the bulk-register final rule must not reintroduce the old brighter hover fill');
assert.ok(!finalBlock.includes('.batch-import-trigger'),
  'the neighboring 一括追加 button must not be repainted');
assert.ok(!finalBlock.includes('.toolbar-pin'),
  'the neighboring always-on-top button must not be repainted');

const script = pkg.scripts['check:revision257-bulk-register-background'];
assert.ok(script, 'the Revision257 regression check must be registered in package scripts');
console.log('Revision257 PASS: bulk-register background and background image remain identical to the neighboring filled button in rest, hover, focus, and active states; other toolbar buttons remain untouched.');
'''
write("scripts/check-revision257-bulk-register-background.mjs", test)

pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != OLD:
    raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"] = NEW
pkg.setdefault("scripts", {})["check:revision257-bulk-register-background"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision257-bulk-register-background.mjs"
write(pkg_path, json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

package_lock_path = "package-lock.json"
package_lock = json.loads(read(package_lock_path))
if package_lock.get("version") != OLD:
    raise RuntimeError(f"Expected package-lock v{OLD}, got {package_lock.get('version')!r}")
package_lock["version"] = NEW
if isinstance(package_lock.get("packages"), dict) and isinstance(package_lock["packages"].get(""), dict):
    package_lock["packages"][""]["version"] = NEW
write(package_lock_path, json.dumps(package_lock, ensure_ascii=False, indent=2) + "\n")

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

cargo_lock_path = "src-tauri/Cargo.lock"
segments = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read(cargo_lock_path))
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
write(cargo_lock_path, "".join(segments))

# Keep existing app metadata and the inherited regression suite aligned.
for path in (root / "src").rglob("*.svelte"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    if after != before:
        write(path.relative_to(root).as_posix(), after)
for path in (root / "scripts").glob("*.mjs"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    after = re.sub(
        r'0(\\*)\.3(\\*)\.223',
        lambda match: "0" + match.group(1) + ".3" + match.group(2) + ".224",
        after,
    )
    if after != before:
        write(path.relative_to(root).as_posix(), after)

changelog_path = "CHANGELOG.md"
changelog = read(changelog_path)
entry = """## v0.3.224 — Revision257: keep the Library bulk-register background consistent
- Keep 保管庫の一括登録 background at #1e232b in rest, hover, focus, focus-visible and active states, matching the adjacent filled 一括追加 button.
- Remove only the brighter #272f3a hover/focus fill that made 一括登録 look permanently hovered. Existing text and border interaction feedback remains; the neighboring 一括追加 and 前面固定 controls are not restyled.
- Add a Revision257 test that checks the final CSS override across all interaction states, so a later hover rule cannot silently bring back the brighter background.

### Revision257 cause, correction and prevention
- Cause: Revision256 intentionally set the button fill to #272f3a on hover/focus/active and #1e232b at rest. This created exactly the brighter background that the user continued to report. The previous Revision256 test treated a distinct brighter hover fill as expected, so it did not detect that the user's requirement was for a consistent background matching 一括追加.
- Correction: add a final, higher-order CSS override that sets both background and background-color to #1e232b and disables background-image for both the button class and its aria-label across rest, hover, focus, focus-visible and active states. Text and border feedback remain governed by the existing rules.
- Prevention: check:revision257-bulk-register-background inspects the final CSS block, checks every state selector and color, prohibits #272f3a in the final override, and verifies adjacent controls are not targeted. Keep the test and notes updated together; run the inherited Revision203–257 checks, frontend build, Rust tests, and release asset read-back before delivery.

"""
if "Revision257: keep the Library bulk-register background consistent" in changelog:
    raise RuntimeError("Revision257 CHANGELOG entry already exists")
write(changelog_path, entry + "\n" + changelog)

def addendum_256():
    return """## Revision257 follow-up: keep bulk-register background constant across states

- Cause: Revision256 set the resting background to #1e232b and the hover/focus/active background to #272f3a. That difference made only 保管庫の一括登録 appear brighter than the neighboring filled 一括追加 button. Revision256's test required a different hover fill, so the reported appearance did not fail the prior contract.
- Correction: Revision257 pins background, background-color and background-image to #1e232b for rest, hover, focus, focus-visible and active, targeting both .set-panel-import and the button's aria-label. Existing text/border feedback is retained; 一括追加 and 前面固定 are not restyled.
- Prevention: check:revision257-bulk-register-background verifies the final override is last, all interaction states share #1e232b, the brighter #272f3a does not appear in that override, and neighboring buttons are not targeted. Do not restore a different hover background for this one button unless the user changes the requirement.

"""
append_note("docs/REVISION256-REGRESSION-LOG.md",
            "Revision257 follow-up: keep bulk-register background constant across states",
            addendum_256())

addendum_253 = """## Revision257 follow-up: bulk-register background must not brighten on hover

The Revision256 hover rule used #272f3a against a #1e232b rest background, so the one control could appear in a persistent hover state relative to the neighboring filled button. Revision257 makes only the background invariant across rest/hover/focus/active and keeps existing foreground/border feedback. Do not assume a hover-color difference is desirable for this control; the executable Revision257 contract enforces matching backgrounds and leaves adjacent controls untouched.

"""
append_note("docs/REVISION253-REGRESSION-LOG.md",
            "Revision257 follow-up: bulk-register background must not brighten on hover",
            addendum_253)

addendum_252 = """## Revision257 follow-up: Library toolbar background regression and prevention

The remaining bright control was caused by the Revision256 state-specific hover fill (#272f3a), not by a need to recolor neighboring controls. That hover requirement was overly broad for 一括登録 because its required background is the same as 一括追加. Revision257 locks only this button's background and background image to #1e232b in every interaction state, leaves text/border feedback intact, and adds an executable final-rule regression test. Preserve Revision256's separate editor-open/always-on-top styling and all unrelated window behavior.

"""
append_note("docs/REVISION252-REGRESSION-LOG.md",
            "Revision257 follow-up: Library toolbar background regression and prevention",
            addendum_252)

topic_log = """# LotPrompt Revision257 regression log — 保管庫「一括登録」 background

## User-visible failure
The top-right 保管庫の一括登録 button alone still looked brighter, as though it remained hovered. Its background must match the neighboring filled 一括追加 button and must not change to a brighter background merely because the pointer/focus state changes.

## Root cause
Revision256 defined #1e232b at rest but #272f3a for hover/focus/focus-visible/active. That was implemented as a visible hover response but contradicted the requested consistent neighboring background. The Revision256 regression test explicitly expected the brighter hover fill, so the test contract encoded the wrong outcome and allowed the symptom to return.

## Correction
- Append a final Revision257 CSS override for both .set-panel-import and aria-label="保管庫で一括登録".
- Keep background and background-color at #1e232b and background-image disabled in rest, hover, focus, focus-visible, active and not-hover selectors.
- Preserve existing text and border interaction feedback; do not restyle the adjacent 一括追加 or 前面固定 buttons.
- Do not change the separate window-open/editor-open control or any click action.

## Regression prevention
- Initial CI run caught a test-contract issue, not an application issue: the CSS comment continues onto the next line, but the first test assertion incorrectly required the comment to close on that same line. The marker assertion now matches the actual comment prefix, and the remaining assertions then verify the full CSS states.
- Added scripts/check-revision257-bulk-register-background.mjs and the npm command check:revision257-bulk-register-background.
- The test asserts that the final override is last, both class and aria-label selectors cover each state, all backgrounds remain #1e232b, #272f3a is absent from the final override, and adjacent controls are not targeted.
- Updated CHANGELOG.md and the cumulative Revision252, Revision253 and Revision256 regression logs.
- Release workflow must run all inherited Revision203–257 checks, Svelte/Vite production build, Rust unit tests and Windows NSIS packaging, then download the published EXE and compare exact byte size plus SHA-256 against the staged EXE before accepting release read-back.
- Automated CSS/source checks are not a manual interactive Windows GUI acceptance test.

## Non-regression boundary
Only the bulk-register button's background behavior changes. Keep its action, label, dimensions, position, text/border hover feedback, the neighboring bulk-add and always-on-top controls, window-open behavior, startup hierarchy title, cross-pane selection semantics, backup/restore safeguards, tab editing and all prior regression fixes unchanged.
"""
write("docs/REVISION257-REGRESSION-LOG.md", topic_log + "\n")

print("Revision257 applied: bulk-register background is fixed to #1e232b across interaction states; prior features preserved; regression contract and cumulative handoff logs updated.")
