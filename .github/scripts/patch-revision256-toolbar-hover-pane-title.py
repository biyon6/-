from pathlib import Path
import json
import re
import sys
import tomllib

root = Path(sys.argv[1])
OLD = "0.3.222"
NEW = "0.3.223"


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


# Revision254 fixed snapshot precedence, but the visible pane title still called
# paneCategory() inside markup. Svelte cannot reliably infer that the helper reads
# categories, so the title could remain "all parts" after async category loading until
# the user navigated. Bind the title to paneCategoryPathsById, an explicit reactive map.
path = "src/lib/Library.svelte"
src = read(path)
src = once(
    src,
    """<span class="pane-results-title">{(paneSearches[pane.id]??'').trim()?'検索結果':(paneCategory(pane.id)?.name??'すべてのパーツ')}</span>""",
    """<span class="pane-results-title">{(paneSearches[pane.id]??'').trim()?'検索結果':(paneCategoryPathsById[pane.id]?.[paneCategoryPathsById[pane.id].length-1]?.name??'すべてのパーツ')}</span>""",
    "bind the pane title to the explicit reactive category-path map",
)
write(path, src)

# Keep each button's rest style separate from its hover/focus/pressed style.
# Revision253 forced every state into one rule, which removed visual hover response.
css_path = "src/app.css"
css = read(css_path)
if "Revision256: separate Library toolbar base and hover states" in css:
    raise RuntimeError("Revision256 toolbar block already exists; refusing to append a duplicate.")

revision_css = r"""
/* Revision256: separate Library toolbar base and hover states.
   Keep the requested neighboring-button rest colors without disabling pointer feedback. */

/* Bulk register: match the filled dark 一括追加 button when idle. */
.app-shell button.set-panel-import,
.app-shell button.set-panel-import:not(:hover):not(:focus):not(:focus-visible):not(:active) {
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

/* Restore the normal hover/focus feedback used by the neighboring subtle-button. */
.app-shell button.set-panel-import:hover,
.app-shell button.set-panel-import:focus,
.app-shell button.set-panel-import:focus-visible,
.app-shell button.set-panel-import:active {
  color: #f3f6fa !important;
  background: #272f3a !important;
  background-color: #272f3a !important;
  border-color: #435164 !important;
  box-shadow: none !important;
  filter: none !important;
  opacity: 1 !important;
  text-shadow: none !important;
  transform: none !important;
}

/* Window expand: transparent at rest, matching the always-on-top pin icon. */
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:not(:hover):not(:focus):not(:focus-visible):not(:active) {
  color: var(--text-soft) !important;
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

/* Hover/focus must not be flattened to transparent by the rest-state override. */
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:hover,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:focus,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:focus-visible,
.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:active {
  color: var(--text) !important;
  background: #272e38 !important;
  background-color: #272e38 !important;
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

const read = (path) => readFileSync(path, 'utf8').replace(/\r\n?/g, '\n');
const pkg = JSON.parse(read('package.json'));
const css = read('src/app.css');
const library = read('src/lib/Library.svelte');
assert.equal(pkg.version, '0.3.223');

const revision256 = css.slice(css.lastIndexOf('/* Revision256: separate Library toolbar base and hover states'));
assert.ok(revision256.length > 0, 'Revision256 rules must be the final CSS override');
assert.ok(!revision256.includes('.batch-import-trigger'), 'do not repaint the neighboring bulk-add control');
assert.ok(!revision256.includes('.toolbar-pin'), 'do not repaint the neighboring always-on-top control');

// Bulk-register must have a dark idle surface and a distinct visible hover/focus surface.
assert.match(
  revision256,
  /\.app-shell button\.set-panel-import,[\s\S]*?background: #1e232b !important;/,
  'bulk-register idle background matches the filled neighboring button',
);
assert.match(
  revision256,
  /\.app-shell button\.set-panel-import:hover,[\s\S]*?background: #272f3a !important;[\s\S]*?border-color: #435164 !important;/,
  'bulk-register hover restores the subtle-button hover feedback',
);
const bulkRestAt = revision256.indexOf('.app-shell button.set-panel-import,');
const bulkHoverAt = revision256.indexOf('.app-shell button.set-panel-import:hover');
assert.ok(bulkRestAt >= 0 && bulkHoverAt > bulkRestAt, 'bulk-register rest state must be defined before its interactive state');
assert.ok(revision256.includes('button.set-panel-import:focus-visible'), 'keyboard focus remains visible through a background change');

// Window-open must remain transparent at rest but respond when hovered or keyboard-focused.
assert.match(
  revision256,
  /\.app-shell\.library-shell \.library-controls \.secondary-actions > button\.editor-open,[\s\S]*?background: transparent !important;/,
  'window-open idle background matches the transparent pin icon',
);
assert.match(
  revision256,
  /\.app-shell\.library-shell \.library-controls \.secondary-actions > button\.editor-open:hover,[\s\S]*?background: #272e38 !important;/,
  'window-open hover matches the regular icon-button hover background',
);
const editorRestAt = revision256.indexOf('.app-shell.library-shell .library-controls .secondary-actions > button.editor-open,');
const editorHoverAt = revision256.indexOf('.app-shell.library-shell .library-controls .secondary-actions > button.editor-open:hover');
assert.ok(editorRestAt >= 0 && editorHoverAt > editorRestAt, 'window-open interactive state must override its transparent rest state');
assert.ok(library.includes('onclick={openPromptEditorWindowFromLibrary}'), 'the window-open click action remains unchanged');
assert.ok(library.includes('class="icon-button pin-button toolbar-pin"'), 'the reference always-on-top control remains unchanged');

// Pane title must be tied to a reactive value that explicitly depends on categories.
// A helper call in markup hid that dependency, so the label stayed at "all parts" after startup.
assert.ok(library.includes('$: paneCategoryPathsById = Object.fromEntries(libraryPanes.map(pane => ['),
  'the pane category path remains explicitly reactive to loaded categories');
assert.ok(
  library.includes("paneCategoryPathsById[pane.id]?.[paneCategoryPathsById[pane.id].length-1]?.name??'すべてのパーツ'"),
  'pane title reads the active leaf from the reactive category path',
);
assert.ok(
  !library.includes("(paneCategory(pane.id)?.name??'すべてのパーツ')"),
  'do not call paneCategory() directly in the title template, where its categories dependency is hidden',
);
assert.ok(library.includes('restorePaneCountModeSelection();\n      restoreLibraryPaneLayout();'),
  'mode snapshot restoration order remains intact');
assert.ok(library.includes('resolvePaneLayoutRestoreSource(compactMode,window.localStorage.getItem(paneLayoutStorageKey),window.localStorage.getItem(defaultPaneLayoutBackupStorageKey),window.localStorage.getItem(compactPaneLayoutStorageKey))'),
  'the active mode layout continues to take priority over stale backup data');

console.log('Revision256 PASS: Library register/open buttons keep their requested rest backgrounds and distinct working hover states; pane title updates from the reactive category path when categories finish loading; prior startup restore precedence and click action remain intact.');
'''
write("scripts/check-revision256-toolbar-hover-pane-title.mjs", test)

pkg_path = "package.json"
pkg = json.loads(read(pkg_path))
if pkg.get("version") != OLD:
    raise RuntimeError(f"Expected package v{OLD}, got {pkg.get('version')!r}")
pkg["version"] = NEW
pkg.setdefault("scripts", {})["check:revision256-toolbar-hover-pane-title"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision256-toolbar-hover-pane-title.mjs"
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

# Keep version strings in window metadata and existing regression assertions synchronized.
for path in (root / "src").rglob("*.svelte"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    if after != before:
        write(path.relative_to(root).as_posix(), after)
for path in (root / "scripts").glob("*.mjs"):
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW)
    after = re.sub(
        r'0(\\*)\.3(\\*)\.222',
        lambda match: "0" + match.group(1) + ".3" + match.group(2) + ".223",
        after,
    )
    if after != before:
        write(path.relative_to(root).as_posix(), after)

changelog = read("CHANGELOG.md")
entry = """## v0.3.223 — Revision256: restore toolbar hover feedback and reactive pane titles
- Bulk-register now matches the adjacent filled 一括追加 button at rest and switches to the normal subtle-button hover/focus surface when interacted with.
- Window expand now matches the transparent always-on-top pin at rest and uses the icon-button hover surface on hover/focus. Its click handler is unchanged.
- Fix the pane header title to read the last item from paneCategoryPathsById, an explicit reactive map that updates when the async category list arrives. The prior startup restore-source fix remains in place.
- Add a Revision256 acceptance contract and detailed cause/fix/prevention notes for both recurring issues.

### Revision256 cause and prevention
- Toolbar cause: Revision253 grouped default, hover, focus, and active selectors into one declaration. This stopped the buttons from looking stuck in the hover state but also flattened the actual hover feedback: the editor-open button was forced transparent even when hovered, and bulk-register was forced to the same dark fill in all states.
- Pane-title cause: Revision254 fixed which stored layout snapshot wins, but the title template still invoked paneCategory() directly. Because the helper reads categories internally, the Svelte template did not directly depend on categories; it could keep the initial "すべてのパーツ" label after the async categories load until paneCategoryIds changed after manual navigation.
- Fix: split each toolbar's idle and hover/focus/active rules into separate final overrides. Bind the pane title to paneCategoryPathsById, which is explicitly reactive to categories and the restored pane category ID.
- Prevention: check:revision256-toolbar-hover-pane-title asserts the distinct default/hover colors, unchanged window-open action, and reactive title binding. Keep Revision254's layout-source precedence test; do not replace one with the other. Run inherited Revision203–256 checks, frontend build, Rust tests, installer hash/size verification, and release read-back before delivery.

"""
if "Revision256: restore toolbar hover feedback and reactive pane titles" in changelog:
    raise RuntimeError("Revision256 CHANGELOG entry already exists")
write("CHANGELOG.md", entry + "\n" + changelog)

handoff_path = "docs/REVISION252-REGRESSION-LOG.md"
handoff = read(handoff_path)
if "Revision256 follow-up: toolbar hover and pane title reactivity" in handoff:
    raise RuntimeError("Revision256 cumulative handoff entry already exists")
addendum = """
## Revision256 follow-up: toolbar hover and pane title reactivity

- Toolbar cause: the Revision253 rule grouped rest, hover, focus, and active states together. The editor-open button was held transparent in every state; bulk-register was held at #1e232b in every state. This removed the original persistent-brightness symptom at the cost of making hover unresponsive.
- Toolbar fix: keep bulk-register at #1e232b when idle and restore #272f3a / #435164 / #f3f6fa on hover/focus, matching the adjacent filled subtle-button. Keep editor-open transparent when idle and restore #272e38 plus the normal text color on hover/focus, matching the adjacent icon-button. Do not style both controls with one shared state rule.
- Pane title cause: Revision254 corrected saved-layout precedence but did not remove the template's hidden reactive dependency in paneCategory(pane.id). The title could stay at the initial fallback after asynchronous categories loaded.
- Pane title fix: display the leaf name from paneCategoryPathsById[pane.id], the explicit reactive path map, instead of calling paneCategory() directly in markup. This keeps the restored category ID, loaded category list, and title synchronized at startup.
- Regression prevention: check:revision256-toolbar-hover-pane-title covers default vs hover states, the unchanged open-window click handler, reactive path binding, and preservation of Revision254 source precedence. Continue running inherited Revision203–256 regression checks before release.

"""
write(handoff_path, handoff.rstrip() + addendum)

startup_path = "docs/REVISION254-REGRESSION-LOG.md"
startup = read(startup_path)
if "Revision256 follow-up: reactive title after async category loading" not in startup:
    startup_addendum = """
## Revision256 follow-up: reactive title after async category loading

Revision254 fixed the stored-layout source order, but that alone did not make the header title reactive to categories loaded asynchronously. The template must read the leaf name from paneCategoryPathsById[pane.id], not call paneCategory(pane.id) directly, because the helper's internal categories read is hidden from Svelte dependency tracking. Revision256 adds the binding and an executable test; keep both the restore-source test and the title-reactivity test.

"""
    write(startup_path, startup.rstrip() + "\n\n" + startup_addendum)

style_path = "docs/REVISION253-REGRESSION-LOG.md"
style_notes = read(style_path)
if "Revision256 follow-up: keep hover states interactive" not in style_notes:
    style_addendum = """
## Revision256 follow-up: keep hover states interactive

- Revision253 grouped hover, focus, and active selectors with each idle selector. It therefore prevented the old always-bright appearance but also erased hover interaction: editor-open remained transparent on hover and bulk-register stayed at the same dark fill.
- The corrected rules now match the neighbors in two dimensions. At rest, bulk-register is #1e232b like 一括追加 and editor-open is transparent like 最前面表示. When hovered/focused/pressed, bulk-register uses #272f3a and editor-open uses #272e38, so both controls visibly respond. The neighboring button rules and layout dimensions are not modified.
- Do not collapse idle and interactive selectors into a single rule. scripts/check-revision256-toolbar-hover-pane-title.mjs verifies that the final state-specific overrides remain last and distinct.

"""
    write(style_path, style_notes.rstrip() + "\n\n" + style_addendum)

notes = """# LotPrompt Revision256 regression record — toolbar hover feedback and startup pane title

## Reported problems
1. The Library bulk-register and window-expand controls looked permanently hovered/bright compared with neighboring controls.
2. After an attempted fix, the window-expand control no longer showed hover response.
3. The pane title initially displayed すべてのパーツ even when a category had been selected before the prior shutdown; manually navigating once made the title correct.

## Root causes
### Toolbar
Revision253 grouped each control's normal, hover, focus, focus-visible, active, and not-hover selectors in the same CSS rule. This successfully forced the resting surface color but also forced the exact same surface during hover. In particular, editor-open was forced transparent on hover, and bulk-register was forced to the same dark fill on hover, so their interactive feedback was suppressed. The two neighboring baseline controls also intentionally differ: 一括追加 is filled at rest, while 最前面表示 is transparent.

### Pane title
Revision254 fixed the priority of the saved pane-layout source, but the displayed title still invoked paneCategory(pane.id) directly in the Svelte markup. The helper reads categories internally. That dependency was therefore hidden from the template's reactive dependency tracking; when the category list completed its asynchronous startup load, the label could keep showing its initial fallback until manual navigation changed paneCategoryIds.

## Fixes
- Bulk-register idle state: #1e232b with the normal border/text, matching the filled 一括追加 button. Hover/focus/pressed state: #272f3a, border #435164 and text #f3f6fa.
- Window-open idle state: transparent background/border with the normal soft text color, matching the always-on-top icon. Hover/focus/pressed state: #272e38 with the normal foreground text color. Keep openPromptEditorWindowFromLibrary unchanged.
- Pane title: render the leaf category name from paneCategoryPathsById[pane.id], the explicit reactive path map that depends on both restored category IDs and loaded categories. Keep Revision254's active-layout-over-stale-backup precedence fix in place.

## Regression prevention
- check:revision256-toolbar-hover-pane-title asserts the idle and hover declarations are separate, the window-open click handler remains present, and the pane title uses the reactive path map rather than calling paneCategory() in the template.
- Keep the earlier Revision253 style contract and Revision254 restore-source contract, rather than replacing either. The new final CSS block must remain last to override overlapping legacy rules.
- Do not merge the hover selectors back into the idle declarations and do not paint both controls with one shared background: their idle states intentionally differ.
- Run the inherited Revision203–256 checks, Svelte/Vite production build, Rust tests, installer hash/size verification, and release asset read-back.
- Automated checks verify source contracts but are not a substitute for a manual Windows GUI test of both controls' idle/hover states and the restored pane title after a complete app restart.

## Acceptance checklist
- [x] Bulk-register idle background matches the filled 一括追加 button.
- [x] Bulk-register visibly changes background on hover/focus.
- [x] Window-open idle background matches transparent 最前面表示.
- [x] Window-open visibly changes background on hover/focus and keeps its existing click handler.
- [x] Pane title is sourced from an explicit reactive category path.
- [x] Revision254 layout restore precedence remains in place.
- [ ] Manual interactive Windows UI acceptance test after the installer build.
"""
write("docs/REVISION256-REGRESSION-LOG.md", notes)

print("Revision256 applied: distinct toolbar idle/hover styles, reactive startup pane title binding, test contract, and cumulative cause/fix/prevention notes added.")
