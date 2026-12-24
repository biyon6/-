from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def fail(message: str) -> None:
    raise SystemExit(message)


if len(sys.argv) != 2:
    fail("usage: patch-revision279-bulk-replace-insertion-target.py <source-root>")

root = Path(sys.argv[1]).resolve()
if not root.is_dir():
    fail(f"Source directory does not exist: {root}")


def read_text(relative: str) -> str:
    path = root / relative
    if not path.is_file():
        fail(f"Required source file is missing: {relative}")
    return path.read_text(encoding="utf-8")


def write_text(relative: str, content: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def replace_once(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count != 1:
        fail(f"{label}: expected one exact source anchor, found {count}")
    return content.replace(old, new, 1)


# Library: explicit selected part IDs remain the target authority. A category ID is
# only an optional launch-dialog anchor when an explicit selection exists.
library = read_text("src/lib/Library.svelte")
library = replace_once(
    library,
    "    if(showIndividualPartsLibrary||mode!=='parts'||categories.length===0){notify('作品集カテゴリがありません');return;}",
    "    if(showIndividualPartsLibrary||mode!=='parts'){notify('作品集カテゴリがありません');return;}",
    "Permit the all-parts hierarchy without a real category",
)
library = replace_once(
    library,
    "    const selectedPartIds=collectPanePartSelectionIds(paneSelectedPartIds);",
    "    const selectedPartIds=collectPanePartSelectionIds(paneSelectedPartIds);\n    if(categories.length===0&&selectedPartIds.length===0){notify('作品集カテゴリまたは対象パーツがありません');return;}",
    "Require either a category or explicit selected IDs",
)
write_text("src/lib/Library.svelte", library)

# Keep the visible Editor and Library version tags aligned with the release version
# asserted by the inherited UI tests.
for ui_relative in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    ui_source = read_text(ui_relative)
    ui_source = replace_once(
        ui_source,
        '<span class="version-tag" data-tauri-drag-region>0.3.243</span>',
        '<span class="version-tag" data-tauri-drag-region>0.3.244</span>',
        f"Update visible release version in {ui_relative}",
    )
    write_text(ui_relative, ui_source)

# BulkReplace: keep the existing per-ID detail lookup and fail-closed validation.
# Only the category-required guard and empty category selector need to recognize
# a dialog launched with explicit IDs and no available category.
bulk = read_text("src/lib/BulkReplaceWindow.svelte")
bulk = replace_once(
    bulk,
    "    if (!sourceCategoryId) { errorMessage = '対象カテゴリを選択してください'; return; }",
    "    if (!sourceCategoryId && selectedPartIds.length === 0) { errorMessage = '対象カテゴリまたは対象パーツを選択してください'; return; }",
    "Allow explicit IDs without a category anchor",
)
bulk = replace_once(
    bulk,
    """    <label class="form-label">対象カテゴリ
      <select value={sourceCategoryId} onchange={(event) => requestSelectionForCategory(event.currentTarget.value)} aria-label="対象カテゴリ" disabled={running}>
        {#each categoryRows as row (row.category.id)}<option value={row.category.id}>{row.path}</option>{/each}
      </select>
    </label>""",
    """    {#if categoryRows.length}
      <label class="form-label">対象カテゴリ
        <select value={sourceCategoryId} onchange={(event) => requestSelectionForCategory(event.currentTarget.value)} aria-label="対象カテゴリ" disabled={running}>
          {#each categoryRows as row (row.category.id)}<option value={row.category.id}>{row.path}</option>{/each}
        </select>
      </label>
    {:else}
      <p class="dialog-note">カテゴリがないため、選択中のパーツIDのみを処理対象にします。</p>
    {/if}""",
    "Hide category selector when there are no categories",
)
bulk = replace_once(
    bulk,
    "disabled={running || selectionRefreshPending || selectedPartDetailsPending || !!selectedPartDetailsError || !sourceCategoryId || (hasExplicitTargetSelection && selectedPartIds.length === 0)}",
    "disabled={running || selectionRefreshPending || selectedPartDetailsPending || !!selectedPartDetailsError || (!sourceCategoryId && !hasExplicitTargetSelection) || (hasExplicitTargetSelection && selectedPartIds.length === 0)}",
    "Gate execution on either a category or a verified explicit selection",
)
write_text("src/lib/BulkReplaceWindow.svelte", bulk)

# Rust command: category_id is an optional UI anchor only in explicit-selection
# mode. Unknown IDs and stale category references abort before any write occurs.
rust = read_text("src-tauri/src/lib.rs")
old_category = """    let _source_category = read_category_for_undo(&tx, &category_id, false)?
        .ok_or_else(|| "コピー元カテゴリが見つかりません".to_string())?;

    let mut stmt = tx.prepare(
        "SELECT p.id,p.category_id,c.name,p.name,p.prompt,p.tags,p.updated_at,p.sort_order,p.rowid
         FROM parts p LEFT JOIN categories c ON c.id=p.category_id
         WHERE p.category_id=?1 ORDER BY p.sort_order,p.rowid"
    ).map_err(|e| e.to_string())?;
    let rows = stmt.query_map(params![category_id], |row| Ok(Part {
        id: row.get(0)?, category_id: row.get(1)?, category_name: row.get(2)?, name: row.get(3)?,
        prompt: row.get(4)?, tags: row.get(5)?, updated_at: row.get(6)?, sort_order: row.get(7)?, added_order: row.get(8)?,
    })).map_err(|e| e.to_string())?;
    let category_parts = rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())?;
    drop(stmt);"""
new_category = """    let source_category = if category_id.trim().is_empty() {
        None
    } else {
        Some(read_category_for_undo(&tx, &category_id, false)?
            .ok_or_else(|| "指定された対象カテゴリが見つかりません".to_string())?)
    };
    if selected_order.is_empty() && source_category.is_none() {
        return Err("カテゴリまたは対象パーツを指定してください".into());
    }

    let category_parts: Vec<Part> = if selected_order.is_empty() {
        let mut stmt = tx.prepare(
            "SELECT p.id,p.category_id,c.name,p.name,p.prompt,p.tags,p.updated_at,p.sort_order,p.rowid
             FROM parts p LEFT JOIN categories c ON c.id=p.category_id
             WHERE p.category_id=?1 ORDER BY p.sort_order,p.rowid"
        ).map_err(|e| e.to_string())?;
        let rows = stmt.query_map(params![category_id], |row| Ok(Part {
            id: row.get(0)?, category_id: row.get(1)?, category_name: row.get(2)?, name: row.get(3)?,
            prompt: row.get(4)?, tags: row.get(5)?, updated_at: row.get(6)?, sort_order: row.get(7)?, added_order: row.get(8)?,
        })).map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())?
    } else {
        Vec::new()
    };"""
rust = replace_once(rust, old_category, new_category, "Make category anchor optional only for explicit IDs")
rust = replace_once(
    rust,
    """            let part = read_part_for_undo(&tx, id, false)?
                .ok_or_else(|| "選択したパーツが保管庫に見つかりません。保管庫を更新してやり直してください".to_string())?;
            selected.push(part);""",
    """            let part = read_part_for_undo(&tx, id, false)?
                .ok_or_else(|| "選択したパーツが保管庫に見つかりません。保管庫を更新してやり直してください".to_string())?;
            if let Some(part_category_id) = part.category_id.as_deref() {
                if read_category_for_undo(&tx, part_category_id, false)?.is_none() {
                    return Err("選択したパーツのカテゴリが存在しないため中止しました。保管庫を更新してください".into());
                }
            }
            selected.push(part);""",
    "Reject stale category references for explicitly selected parts",
)
write_text("src-tauri/src/lib.rs", rust)

# Keep the previous all-parts regression test aligned with the new optional-anchor rule.
r267 = read_text("scripts/check-revision267-all-parts-bulk-replace.mjs")
r267 = replace_once(
    r267,
    r"assert.match(rust,/let _source_category = read_category_for_undo\(&tx, &category_id, false\)\?/);",
    r"assert.match(rust,/let source_category = if category_id\.trim\(\)\.is_empty\(\)/);" + "\n" +
    r"assert.match(rust,/if selected_order\.is_empty\(\) && source_category\.is_none\(\)/);",
    "Update existing all-parts regression contract",
)
write_text("scripts/check-revision267-all-parts-bulk-replace.mjs", r267)

# New dedicated source-contract test for all-parts and stale-reference behavior.
test = """import assert from 'node:assert/strict';
import fs from 'node:fs';

const read = (name) => fs.readFileSync(name, 'utf8');
const library = read('src/lib/Library.svelte');
const bulk = read('src/lib/BulkReplaceWindow.svelte');
const rust = read('src-tauri/src/lib.rs');

assert.match(library, /if\\(showIndividualPartsLibrary\\|\\|mode!=='parts'\\)\\{notify\\('作品集カテゴリがありません'\\);return;\\}[\\s\\S]*?const selectedPartIds=collectPanePartSelectionIds\\(paneSelectedPartIds\\);\\s*if\\(categories\\.length===0&&selectedPartIds\\.length===0\\)/);
assert.match(library, /const hasStaleCategory=selectedParts\\.some\\(part=>!!part\\?\\.categoryId&&!categories\\.some\\(category=>category\\.id===part\\.categoryId\\)\\)/);
assert.match(library, /選択したパーツを確認できません/);
assert.match(bulk, /if \\(!sourceCategoryId && selectedPartIds\\.length === 0\\)/);
assert.match(bulk, /categoryParts = await call<Part\\[]>\\('get_parts_by_ids', \\{ partIds: ids \\}\\)/);
assert.match(bulk, /\\(!sourceCategoryId && !hasExplicitTargetSelection\\)/);
assert.match(rust, /let source_category = if category_id\\.trim\\(\\)\\.is_empty\\(\\)/);
assert.match(rust, /if selected_order\\.is_empty\\(\\) && source_category\\.is_none\\(\\)/);
assert.match(rust, /let category_parts: Vec<Part> = if selected_order\\.is_empty\\(\\)/);
assert.match(rust, /read_part_for_undo\\(&tx, id, false\\)\\?/);
assert.match(rust, /if let Some\\(part_category_id\\) = part\\.category_id\\.as_deref\\(\\)/);
assert.match(rust, /read_category_for_undo\\(&tx, part_category_id, false\\)\\?\\.is_none\\(\\)/);

console.log('Revision279 selected IDs are authoritative; category-wide and stale-reference operations fail closed.');
"""
write_text("scripts/check-revision279-bulk-replace-insertion-target.mjs", test)

package_path = root / "package.json"
package = json.loads(package_path.read_text(encoding="utf-8"))
if package.get("version") != "0.3.243":
    fail(f"Unexpected package version: {package.get('version')}")
package["version"] = "0.3.244"
package.setdefault("scripts", {})["check:revision279-bulk-replace-insertion-target"] = "node scripts/check-revision279-bulk-replace-insertion-target.mjs"
write_text("package.json", json.dumps(package, ensure_ascii=False, indent=2) + "\n")

lock_path = root / "package-lock.json"
lock = json.loads(lock_path.read_text(encoding="utf-8"))
if lock.get("version") != "0.3.243" or lock.get("packages", {}).get("", {}).get("version") != "0.3.243":
    fail("package-lock.json version authority mismatch")
lock["version"] = "0.3.244"
lock["packages"][""]["version"] = "0.3.244"
write_text("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri_path = root / "src-tauri/tauri.conf.json"
tauri = json.loads(tauri_path.read_text(encoding="utf-8"))
if tauri.get("version") != "0.3.243":
    fail(f"Unexpected Tauri version: {tauri.get('version')}")
tauri["version"] = "0.3.244"
write_text("src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")

cargo = read_text("src-tauri/Cargo.toml")
cargo = replace_once(cargo, 'version = "0.3.243"', 'version = "0.3.244"', "Cargo.toml package version")
write_text("src-tauri/Cargo.toml", cargo)

cargo_lock = read_text("src-tauri/Cargo.lock")
cargo_lock = replace_once(
    cargo_lock,
    'name = "prompt-studio"\nversion = "0.3.243"',
    'name = "prompt-studio"\nversion = "0.3.244"',
    "Cargo.lock application package version",
)
write_text("src-tauri/Cargo.lock", cargo_lock)

write_text(
    "docs/REVISION279_BULK_REPLACE_INSERTION.md",
    """# Revision279 — BulkReplace targets from the all-parts hierarchy

## Purpose
Allow a selection spanning categories, including uncategorized parts, to be processed even when the synthetic all-parts hierarchy has no real category ID.

## Target authority
- A non-empty selectedPartIds list is the complete target set. categoryId is only an optional dialog anchor.
- With no explicit selected IDs, a real category remains mandatory and all parts in that category remain the target set.
- An empty category anchor is accepted only for an explicit selected-ID operation.
- A non-empty category anchor must resolve to a real category.
- Every selected part ID must resolve. If a part has a category ID, that category must also exist.
- Unknown parts and stale category references abort the transaction before any write.
- No prompt-body cache or parallel storage is introduced. Existing transaction, undo and copy behavior remains the mutation authority.

## UI behavior
- The Library opens BulkReplace with the complete explicit multi-selection from all panes.
- If no category exists, the category selector is hidden and the selected part IDs remain the only target.
- The execute action requires either a real category or a non-empty explicit selection, and selected IDs must be verified.

## Regression coverage
- Existing Revision267 all-parts coverage is retained and updated to assert the optional-category contract.
- Revision279 adds a dedicated test for Library launch gating, explicit-ID verification, category-wide behavior, stale references and unknown IDs.
"""
)
write_text(
    "docs/REVISION279_TEST_RESULTS.md",
    """# Revision279 test coverage

This file describes required coverage, not a pass result. The result is established only by the Windows CI step for check:revision279-bulk-replace-insertion-target.

Required checks:
- explicit cross-category IDs work without a category anchor;
- no-category explicit selection is allowed;
- category-wide processing still requires a valid category;
- stale non-empty category anchors fail closed;
- selected parts with stale category references fail closed;
- unknown selected part IDs fail closed;
- existing copy/replace and undo behavior remains under the inherited regression suite.
"""
)

print("Revision279 BulkReplace target-authority patch applied.")
