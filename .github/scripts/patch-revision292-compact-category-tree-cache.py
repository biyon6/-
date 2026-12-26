from pathlib import Path
import json
import re
import sys

root = Path(sys.argv[1]).resolve()

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def write(rel, value):
    (root / rel).write_text(value, encoding="utf-8", newline="")

def replace_once(rel, old, new, label):
    path = root / rel
    value = path.read_text(encoding="utf-8")
    count = value.count(old)
    if count != 1:
        raise SystemExit(f"R292 {rel} {label}: expected exactly one anchor, found {count}")
    path.write_text(value.replace(old, new, 1), encoding="utf-8", newline="")

replace_once(
    "src/lib/Library.svelte",
    "  $: categoryTreeRows = flattenCategoryTree(categories);",
    """  $: categoryTreeRows = modal === 'category' && returnToCategoryManager && !editingCategory
    ? flattenCategoryTree(categories)
    : [];""",
    "gate category parent-picker tree",
)
replace_once(
    "src/lib/Library.svelte",
    "  $: managedCategorySortedTreeRows = flattenCategoryTree(categories, managedCategorySortMode, managedCategorySortDirection);",
    """  $: managedCategorySortedTreeRows = modal === 'category-organizer'
    ? flattenCategoryTree(categories, managedCategorySortMode, managedCategorySortDirection)
    : [];""",
    "gate sorted manager tree",
)
replace_once(
    "src/lib/Library.svelte",
    "  $: managedCategoryTreeRows = filterVisibleCategoryRows(managedCategorySortedTreeRows, categories, managedExpandedCategoryIds);",
    """  $: managedCategoryTreeRows = modal === 'category-organizer'
    ? filterVisibleCategoryRows(managedCategorySortedTreeRows, categories, managedExpandedCategoryIds)
    : [];""",
    "gate expanded manager tree",
)
replace_once(
    "src/lib/Library.svelte",
    "  $: managedDisplayedCategoryTreeRows = filterCategoryManagerRows(managedCategorySearch, managedCategorySortedTreeRows, managedCategoryTreeRows, categories);",
    """  $: managedDisplayedCategoryTreeRows = modal === 'category-organizer'
    ? filterCategoryManagerRows(managedCategorySearch, managedCategorySortedTreeRows, managedCategoryTreeRows, categories)
    : [];""",
    "gate filtered manager tree",
)

for rel in ("package.json", "package-lock.json", "src-tauri/tauri.conf.json"):
    path = root / rel
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != "0.3.255":
        raise SystemExit(f"R292 {rel}: expected app version 0.3.255, got {data.get('version')!r}")
    data["version"] = "0.3.256"
    if rel == "package-lock.json":
        packages = data.get("packages")
        if not isinstance(packages, dict) or packages.get("", {}).get("version") != "0.3.255":
            raise SystemExit("R292 package-lock root package version mismatch")
        packages[""]["version"] = "0.3.256"
    if rel == "package.json":
        scripts = data.setdefault("scripts", {})
        if "check:revision292-compact-category-tree-cache" in scripts:
            raise SystemExit("R292 regression check script already exists")
        scripts["check:revision292-compact-category-tree-cache"] = "node scripts/check-revision292-compact-category-tree-cache.mjs"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")

replace_once("src-tauri/Cargo.toml", 'version = "0.3.255"', 'version = "0.3.256"', "Cargo app version")
cargo_lock = read("src-tauri/Cargo.lock")
cargo_lock, count = re.subn(
    r'(\[\[package\]\]\nname = "prompt-studio"\nversion = ")0\.3\.255("\n)',
    r'\g<1>0.3.256\2', cargo_lock, count=1)
if count != 1:
    raise SystemExit("R292 Cargo.lock app package stanza mismatch")
write("src-tauri/Cargo.lock", cargo_lock)

for rel in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    replace_once(rel, "0.3.255", "0.3.256", "visible version tag")

migrated_files = 0
migrated_assertions = 0
for path in (root / "scripts").glob("*.mjs"):
    source = path.read_text(encoding="utf-8")
    updated = source
    count = 0
    # App-version contracts appear as plain strings, regex literals with one escape,
    # and RegExp/string source with two escapes. Migrate all forms without deleting tests.
    for old_version, new_version in (
        ("0.3.255", "0.3.256"),
        (r"0\.3\.255", r"0\.3\.256"),
        (r"0\\.3\\.255", r"0\\.3\\.256"),
    ):
        found = updated.count(old_version)
        if found:
            updated = updated.replace(old_version, new_version)
            count += found
    if count:
        path.write_text(updated, encoding="utf-8", newline="")
        migrated_files += 1
        migrated_assertions += count
if migrated_files < 20:
    raise SystemExit(f"R292 migrated unexpectedly few version contracts: {migrated_files} files / {migrated_assertions} assertions")

check_script = r"""import assert from 'node:assert/strict';
import fs from 'node:fs';

const library = fs.readFileSync('src/lib/Library.svelte', 'utf8');
const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8'));
const lock = JSON.parse(fs.readFileSync('package-lock.json', 'utf8'));
const tauri = JSON.parse(fs.readFileSync('src-tauri/tauri.conf.json', 'utf8'));

assert.equal(pkg.version, '0.3.256');
assert.equal(lock.version, '0.3.256');
assert.equal(lock.packages[''].version, '0.3.256');
assert.equal(tauri.version, '0.3.256');

assert.match(library, /\$: categoryTreeRows = modal === 'category' && returnToCategoryManager && !editingCategory\s*\?\s*flattenCategoryTree\(categories\)\s*:\s*\[\];/,
  'parent-category rows should exist only while the nested category-create dialog needs them');
assert.match(library, /\$: managedCategorySortedTreeRows = modal === 'category-organizer'\s*\?\s*flattenCategoryTree\(categories, managedCategorySortMode, managedCategorySortDirection\)\s*:\s*\[\];/,
  'the full sorted manager tree must be released while its modal is closed');
assert.match(library, /\$: managedCategoryTreeRows = modal === 'category-organizer'\s*\?\s*filterVisibleCategoryRows\(managedCategorySortedTreeRows, categories, managedExpandedCategoryIds\)\s*:\s*\[\];/,
  'expanded tree rows must be released outside the category manager');
assert.match(library, /\$: managedDisplayedCategoryTreeRows = modal === 'category-organizer'\s*\?\s*filterCategoryManagerRows\(managedCategorySearch, managedCategorySortedTreeRows, managedCategoryTreeRows, categories\)\s*:\s*\[\];/,
  'filtered tree rows must be released outside the category manager');
assert.match(library, /function openCategoryManager\(\)[\s\S]{0,500}modal='category-organizer'/,
  'the category manager must still open through its existing entry point');
assert.match(library, /#if modal==='category-organizer'[\s\S]{0,10000}#each managedDisplayedCategoryTreeRows as row/,
  'the existing category-manager tree rendering must remain in place');
assert.match(library, /#if returnToCategoryManager&&!editingCategory[\s\S]{0,800}#each categoryTreeRows as row/,
  'the nested new-category parent picker must retain all categories when it is displayed');
assert.match(library, /function closeCategorySubdialog\(\)\s*\{\s*modal=returnToCategoryManager\?'category-organizer':null;/,
  'closing the nested dialog must restore the category-manager view');
assert.match(library, /call<Category>\('create_category'/,
  'the persistent category-creation command must remain unchanged');
assert.match(library, /call\('update_category'/,
  'the persistent category-update command must remain unchanged');

console.log('Revision292 compact-mode category-tree cache lifecycle contracts passed.');
"""
write("scripts/check-revision292-compact-category-tree-cache.mjs", check_script)

write("docs/REVISION292_CATEGORY_TREE_CACHE.md", """# Revision292 — release inactive category-tree projections

Date: 2026-12-26 JST
Target: v0.3.256 / Revision292
Issue: after prior structural optimizations, the user still reported around 670 MB in Compact mode (previously around 700 MB).

## Root cause
Library.svelte eagerly materialized four category-tree projections on every reactive category update even when the category-manager modal was closed: the parent-picker tree, sorted manager tree, expanded manager tree, and filtered/displayed manager tree. Large category collections can therefore retain multiple overlapping derived arrays while the user is only using the compact Library view.

## Change
- Materialize the parent-picker category rows only while the nested create-category dialog opened from the manager needs them.
- Materialize sorted, expanded, and filtered manager rows only while the category-manager dialog is visible.
- On modal close, each reactive assignment switches to an empty array and releases its old projection references.
- Preserve the existing category manager tree, sort modes/direction, expansion/search behavior, parent selection, create/update commands, and modal return path.

## Data protection
No SQLite rows, categories, prompt parts, prompt text, tab state, pane layout, search settings, sort settings, or scroll snapshots are deleted. Only transient derived JavaScript arrays are released and rebuilt on demand.

## Verification requirements
Run the full inherited Revision203–292 regression suite, source redundancy/dead-code audit, Svelte/Vite production build, dynamic-chunk verification, Rust tests, Windows installer packaging and integrity read-back. CI cannot measure the user's actual memory footprint; compare the same PC, same number of windows, same data and same Compact-mode state before/after. Do not claim a numerical reduction until measured.
""")

write("docs/REVISION292_TEST_RESULTS.md", """# Revision292 test results

- Added scripts/check-revision292-compact-category-tree-cache.mjs to assert all four cache gates, the existing category-manager display, nested parent picker, modal return behavior, and persistent create/update commands.
- Preserved all inherited checks and updated only app-version assertions to v0.3.256.
- Actual Windows GUI memory, large-category manager open/close behavior, and user's post-install memory delta require manual acceptance; CI does not establish an exact RAM reduction.
""")

print(f"R292 patch applied; migrated {migrated_assertions} version assertions across {migrated_files} existing checks.")
