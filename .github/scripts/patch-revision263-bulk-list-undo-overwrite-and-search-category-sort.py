#!/usr/bin/env python3
"""Apply Revision263: stable bulk target-list expansion/history, overwrite Undo/Redo, and search-category sorting."""
from pathlib import Path
import json, re, sys, tomllib

root = Path(sys.argv[1]).resolve()
OLD, NEW = "0.3.229", "0.3.230"

def read(rel):
    p = root / rel
    if not p.is_file():
        raise RuntimeError(f"Required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8", newline="\n")

def once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one anchor, found {count}")
    return text.replace(old, new, 1)

def replace_in_function(source, start_marker, end_marker, old, new, label):
    start = source.index(start_marker)
    end = source.index(end_marker, start)
    body = source[start:end]
    body = once(body, old, new, label)
    return source[:start] + body + source[end:]

# A pure ordered-ID history helper makes the exact UI Undo/Redo behavior testable without a browser.
order_history = r'''export type PartOrderHistory = { undo: string[][]; redo: string[][] };
export type PartOrderHistoryChange = { order: string[]; history: PartOrderHistory };

const sameOrder = (left: readonly string[], right: readonly string[]) =>
  left.length === right.length && left.every((id, index) => id === right[index]);

function normalizeSnapshot(snapshot: readonly string[], current: readonly string[]): string[] {
  const present = new Set(current);
  const next = snapshot.filter(id => present.has(id));
  const alreadyIncluded = new Set(next);
  for (const id of current) {
    if (!alreadyIncluded.has(id)) {
      next.push(id);
      alreadyIncluded.add(id);
    }
  }
  return next;
}

export function recordPartOrderChange(
  history: PartOrderHistory,
  before: readonly string[],
  after: readonly string[],
  limit = 100,
): PartOrderHistory {
  if (sameOrder(before, after)) return { undo: history.undo.map(items => [...items]), redo: history.redo.map(items => [...items]) };
  const undo = [...history.undo.map(items => [...items]), [...before]];
  const cap = Math.max(1, Math.floor(limit));
  if (undo.length > cap) undo.splice(0, undo.length - cap);
  return { undo, redo: [] };
}

export function undoPartOrderChange(history: PartOrderHistory, current: readonly string[]): PartOrderHistoryChange | null {
  if (!history.undo.length) return null;
  const previous = history.undo[history.undo.length - 1];
  return {
    order: normalizeSnapshot(previous, current),
    history: {
      undo: history.undo.slice(0, -1).map(items => [...items]),
      redo: [...history.redo.map(items => [...items]), [...current]],
    },
  };
}

export function redoPartOrderChange(history: PartOrderHistory, current: readonly string[]): PartOrderHistoryChange | null {
  if (!history.redo.length) return null;
  const next = history.redo[history.redo.length - 1];
  return {
    order: normalizeSnapshot(next, current),
    history: {
      undo: [...history.undo.map(items => [...items]), [...current]],
      redo: history.redo.slice(0, -1).map(items => [...items]),
    },
  };
}
'''
write("src/lib/selectedPartOrderHistory.ts", order_history)

# 1) Keep the selected-target list expanded through Delete-driven removal and make order changes undoable.
p = "src/lib/BulkReplaceWindow.svelte"
s = read(p)
s = once(s,
    "  import { canElementScrollVertically, shouldSubmitBulkReplaceOnEnter } from './bulkReplaceWheelRouting.js';",
    "  import { canElementScrollVertically, shouldSubmitBulkReplaceOnEnter } from './bulkReplaceWheelRouting.js';\n  import { recordPartOrderChange, redoPartOrderChange, undoPartOrderChange, type PartOrderHistory } from './selectedPartOrderHistory.ts';",
    "selected target order history import")
old_focus = '''  let selectedTargetListPartIds: string[] = [];
let selectedTargetListHasFocus = false;
function handleSelectedTargetListFocusIn(event: FocusEvent) {
  if (event.target instanceof Element && event.target.closest('.bulk-replace-target-list')) {
    selectedTargetListHasFocus = true;
  }
}
function handleSelectedTargetListFocusOut(event: FocusEvent) {
  const nextTarget = event.relatedTarget;
  if (nextTarget instanceof Element && nextTarget.closest('.bulk-replace-target-list')) return;
  selectedTargetListHasFocus = false;
}
function handleBulkReplaceWindowPointerDown(event: PointerEvent) {
  const target = event.target;
  if (!(target instanceof Element) || !target.closest('.bulk-replace-target-list')) {
    selectedTargetListHasFocus = false;
  }
}
'''
new_focus = '''  let selectedTargetListPartIds: string[] = [];
  let selectedTargetListHasFocus = false;
  let selectedTargetListExpanded = false;
  let selectedPartOrderUndoStack: string[][] = [];
  let selectedPartOrderRedoStack: string[][] = [];

  function clearSelectedPartOrderHistory() {
    selectedPartOrderUndoStack = [];
    selectedPartOrderRedoStack = [];
  }

  function handleSelectedTargetListFocusIn(event: FocusEvent) {
    if (event.target instanceof Element && event.target.closest('.bulk-replace-target-list')) {
      selectedTargetListHasFocus = true;
      selectedTargetListExpanded = true;
    }
  }

  function handleSelectedTargetListFocusOut(event: FocusEvent) {
    const nextTarget = event.relatedTarget;
    if (nextTarget instanceof Element && nextTarget.closest('.bulk-replace-target-list')) return;
    selectedTargetListHasFocus = false;
    // Removing the focused row fires focusout with relatedTarget=null. Keep the list
    // expanded in that case; intentional focus movement elsewhere can collapse it.
    if (nextTarget instanceof Element) selectedTargetListExpanded = false;
  }

  function handleBulkReplaceWindowPointerDown(event: PointerEvent) {
    const target = event.target;
    if (!(target instanceof Element) || !target.closest('.bulk-replace-target-list')) {
      selectedTargetListHasFocus = false;
      selectedTargetListExpanded = false;
    }
  }

  function restoreSelectedPartOrder(order: string[]) {
    selectedPartDetailsSequence += 1;
    selectedPartDetailsPending = false;
    selectedPartDetailsError = '';
    selectedPartIds = [...order];
    const detailsById = new Map(selectedPartDetails.map((part) => [part.id, part]));
    selectedPartDetails = selectedPartIds.map((id) => detailsById.get(id)).filter((part): part is Part => !!part);
    selectedTargetListPartIds = selectedTargetListPartIds.filter((id) => selectedPartIds.includes(id));
    selectedTargetSelectionAnchorId = selectedPartIds.includes(selectedTargetSelectionAnchorId ?? '') ? selectedTargetSelectionAnchorId : null;
    selectedTargetListExpanded = true;
    result = null;
    errorMessage = '';
  }

  function undoSelectedPartOrder() {
    const change = undoPartOrderChange(
      { undo: selectedPartOrderUndoStack, redo: selectedPartOrderRedoStack },
      selectedPartIds,
    );
    if (!change) return false;
    selectedPartOrderUndoStack = change.history.undo;
    selectedPartOrderRedoStack = change.history.redo;
    restoreSelectedPartOrder(change.order);
    return true;
  }

  function redoSelectedPartOrder() {
    const change = redoPartOrderChange(
      { undo: selectedPartOrderUndoStack, redo: selectedPartOrderRedoStack },
      selectedPartIds,
    );
    if (!change) return false;
    selectedPartOrderUndoStack = change.history.undo;
    selectedPartOrderRedoStack = change.history.redo;
    restoreSelectedPartOrder(change.order);
    return true;
  }
'''
s = once(s, old_focus, new_focus, "selected target list expansion and local history")
s = once(s,
    "    selectedPartIds = [...new Set(session.selectedPartIds ?? [])];",
    "    clearSelectedPartOrderHistory();\n    selectedPartIds = [...new Set(session.selectedPartIds ?? [])];",
    "clear target reorder history on new session")
s = once(s,
    "    selectedPartIds = [];\n    hasExplicitTargetSelection = false;\n    selectedTargetListPartIds = [];",
    "    clearSelectedPartOrderHistory();\n    selectedTargetListExpanded = false;\n    selectedPartIds = [];\n    hasExplicitTargetSelection = false;\n    selectedTargetListPartIds = [];",
    "clear target reorder history on category change")
s = once(s,
    "    const removed = new Set(selectedTargetListPartIds);\n    hasExplicitTargetSelection = true;",
    "    const removed = new Set(selectedTargetListPartIds);\n    selectedTargetListExpanded = true;\n    clearSelectedPartOrderHistory();\n    hasExplicitTargetSelection = true;",
    "preserve expansion and invalidate stale history on Delete")
# Internal reorder records one snapshot only when order actually changes.
old_reorder = '''    next.splice(insertIndex, 0, ...movingIds);
    selectedPartDetailsSequence += 1;
    selectedPartDetailsPending = false;
    selectedPartDetailsError = '';
    selectedPartIds = next;
'''
new_reorder = '''    next.splice(insertIndex, 0, ...movingIds);
    const history: PartOrderHistory = recordPartOrderChange(
      { undo: selectedPartOrderUndoStack, redo: selectedPartOrderRedoStack },
      selectedPartIds,
      next,
    );
    selectedPartOrderUndoStack = history.undo;
    selectedPartOrderRedoStack = history.redo;
    selectedTargetListExpanded = true;
    selectedPartDetailsSequence += 1;
    selectedPartDetailsPending = false;
    selectedPartDetailsError = '';
    selectedPartIds = next;
'''
s = once(s, old_reorder, new_reorder, "record ordered list movement")
# New IDs change history membership; don't let an older snapshot remove or resurrect the new set.
s = once(s,
    "    selectedPartIds = [...new Set([...selectedPartIds, ...incomingIds])];",
    "    clearSelectedPartOrderHistory();\n    selectedTargetListExpanded = true;\n    selectedPartIds = [...new Set([...selectedPartIds, ...incomingIds])];",
    "invalidate reorder history on drag-add")
s = once(s,
    "        selectedPartIds = [...new Set([...(payload.selectedPartIds ?? []), ...pendingDroppedLibraryPartIds])];",
    "        clearSelectedPartOrderHistory();\n        selectedPartIds = [...new Set([...(payload.selectedPartIds ?? []), ...pendingDroppedLibraryPartIds])];",
    "invalidate reorder history when refreshed selection arrives")
s = once(s,
    "        selectedPartIds = [];\n        hasExplicitTargetSelection = false;\n        selectedTargetListPartIds = [];\n        selectedTargetSelectionAnchorId = null;",
    "        clearSelectedPartOrderHistory();\n        selectedTargetListExpanded = false;\n        selectedPartIds = [];\n        hasExplicitTargetSelection = false;\n        selectedTargetListPartIds = [];\n        selectedTargetSelectionAnchorId = null;",
    "clear order history on empty initial session")
s = once(s,
    "        selectedPartIds = [...new Set(result.createdPartIds ?? [])];",
    "        clearSelectedPartOrderHistory();\n        selectedPartIds = [...new Set(result.createdPartIds ?? [])];",
    "clear reorder history on result selection replacement")
# Local Ctrl+Z / Ctrl+Y handling is narrowly scoped to a focused target-list row, never text controls.
old_key = '''  function handleBulkReplaceWindowKeydown(event:KeyboardEvent) {
    const root = document.querySelector<HTMLElement>('.bulk-replace-window');
    const target = event.target instanceof HTMLElement ? event.target : null;
    if (
      root &&
      target &&
      root.contains(target) &&
      shouldSubmitBulkReplaceOnEnter(event, isCopyAndReplaceActive(root, target))
'''
new_key = '''  function handleBulkReplaceWindowKeydown(event:KeyboardEvent) {
    const root = document.querySelector<HTMLElement>('.bulk-replace-window');
    const target = event.target instanceof HTMLElement ? event.target : null;
    const editableTarget = target?.closest('input, textarea, select, [contenteditable="true"]');
    const targetListFocused = !!root && !!target && root.contains(target) && !!target.closest('.bulk-replace-target-list') && !editableTarget;
    if (targetListFocused && !event.isComposing && event.keyCode !== 229 && event.ctrlKey && !event.metaKey && !event.altKey && !running) {
      const key = event.key.toLowerCase();
      const wantsUndo = key === 'z' && !event.shiftKey;
      const wantsRedo = (key === 'y' && !event.shiftKey) || (key === 'z' && event.shiftKey);
      if ((wantsUndo && selectedPartOrderUndoStack.length > 0) || (wantsRedo && selectedPartOrderRedoStack.length > 0)) {
        event.preventDefault();
        event.stopPropagation();
        event.stopImmediatePropagation();
        if (wantsUndo) undoSelectedPartOrder();
        else redoSelectedPartOrder();
        return;
      }
    }
    if (
      root &&
      target &&
      root.contains(target) &&
      shouldSubmitBulkReplaceOnEnter(event, isCopyAndReplaceActive(root, target))
'''
s = once(s, old_key, new_key, "contextual reorder Undo/Redo shortcut")
s = once(s,
    "class:reorder-active={selectedTargetListPartIds.length > 0 && (selectedTargetListHasFocus || selectedPartReorderPointer?.active === true)}",
    "class:reorder-active={selectedTargetListExpanded || (selectedTargetListPartIds.length > 0 && (selectedTargetListHasFocus || selectedPartReorderPointer?.active === true))}",
    "stable expanded target list CSS class")
write(p, s)

# 2) Search-category results need the same per-pane search sort setting as matching parts.
p = "src/lib/libraryPaneSearchResults.ts"
s = read(p)
s = once(s, "import { matchesAllSearchTerms } from './librarySearchTerms';", "import { matchesAllSearchTerms } from './librarySearchTerms.ts';", "make category search projection importable in Node tests")
s = once(s,
    "import type { CategorySortDirection, CategorySortMode } from './libraryCategorySort';",
    "import { sortCategories, type CategorySortDirection, type CategorySortMode } from './libraryCategorySort.ts';",
    "use shared category sort function")
s = once(s,
    """  const matchingCategories = categoryRows.filter(row => matchesAllSearchTerms(row.category.name, normalizedQuery));
  const matchingParts = filterAndSortPartSearchResults(sourceParts, normalizedQuery, sortMode, sortDirection);""",
    """  const matchingCategoryRows = categoryRows.filter(row => matchesAllSearchTerms(row.category.name, normalizedQuery));
  const categoryRowById = new Map(matchingCategoryRows.map(row => [row.category.id, row]));
  const matchingCategories = sortCategories(matchingCategoryRows.map(row => row.category), sortMode, sortDirection);
  const matchingParts = filterAndSortPartSearchResults(sourceParts, normalizedQuery, sortMode, sortDirection);""",
    "sort filtered categories by search sort setting")
s = once(s,
    """    for (const row of matchingCategories) {
      result.push({ kind: 'category', key: `category:${row.category.id}`, category: row.category, path: row.path });
    }""",
    """    for (const category of matchingCategories) {
      const row = categoryRowById.get(category.id);
      if (row) result.push({ kind: 'category', key: `category:${category.id}`, category, path: row.path });
    }""",
    "emit category hits in search-sort order")
write(p, s)
p = "src/lib/libraryPartSearchSort.ts"; s = read(p)
s = once(s, "from './librarySearchTerms';", "from './librarySearchTerms.ts';", "make part search projection importable in Node tests")
write(p, s)

# 3) Native SQLite undo history for the Editor's 'overwrite inserted part' save.
p = "src-tauri/src/lib.rs"
s = read(p)
helper_anchor = '''#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "kind", content = "data", rename_all = "kebab-case")]
enum DeleteUndoPayload {
'''
undo_helpers = '''fn undo_part_overwrite(
    tx: &Transaction<'_>,
    before: &Part,
    after: &Part,
    category_activity_before: &[CategoryActivitySnapshot],
    category_activity_after: &[CategoryActivitySnapshot],
) -> Result<(), String> {
    let live = read_part_for_undo(tx, &before.id, false)?
        .ok_or_else(|| format!("Undo対象のパーツ「{}」が見つかりません", before.name))?;
    if live.category_id != before.category_id || live.prompt != after.prompt || live.updated_at != after.updated_at {
        return Err(format!("パーツ「{}」は上書き保存後に変更されているため、安全のためUndoを中止しました", before.name));
    }
    let category_activity_is_unchanged = category_activity_matches(tx, category_activity_after)?;
    let changed = tx.execute(
        "UPDATE parts SET prompt=?2,updated_at=?3 WHERE id=?1 AND category_id IS ?4 AND prompt=?5 AND updated_at=?6",
        params![before.id,before.prompt,before.updated_at,after.category_id,after.prompt,after.updated_at],
    ).map_err(|e| e.to_string())?;
    if changed != 1 { return Err(format!("パーツ「{}」の上書き内容をUndoできません", before.name)); }
    if category_activity_is_unchanged { restore_category_activity_snapshots(tx, category_activity_before)?; }
    Ok(())
}

fn redo_part_overwrite(
    tx: &Transaction<'_>,
    before: &Part,
    after: &Part,
    category_activity_before: &[CategoryActivitySnapshot],
    category_activity_after: &[CategoryActivitySnapshot],
) -> Result<(), String> {
    let live = read_part_for_undo(tx, &before.id, false)?
        .ok_or_else(|| format!("Redo対象のパーツ「{}」が見つかりません", before.name))?;
    if live.category_id != before.category_id || live.prompt != before.prompt || live.updated_at != before.updated_at {
        return Err(format!("パーツ「{}」はUndo後に変更されているため、安全のためRedoを中止しました", before.name));
    }
    let category_activity_is_unchanged = category_activity_matches(tx, category_activity_before)?;
    let changed = tx.execute(
        "UPDATE parts SET prompt=?2,updated_at=?3 WHERE id=?1 AND category_id IS ?4 AND prompt=?5 AND updated_at=?6",
        params![after.id,after.prompt,after.updated_at,before.category_id,before.prompt,before.updated_at],
    ).map_err(|e| e.to_string())?;
    if changed != 1 { return Err(format!("パーツ「{}」の上書き内容をRedoできません", after.name)); }
    if category_activity_is_unchanged { restore_category_activity_snapshots(tx, category_activity_after)?; }
    Ok(())
}

'''
s = once(s, helper_anchor, undo_helpers + helper_anchor, "part overwrite undo redo helpers")
s = once(s,
    "    // One logical bulk text-replacement operation; before/after snapshots make Undo/Redo atomic.\n    PartsBulkReplace {",
    "    // The Editor overwrite-save operation changes one part's prompt; before/after snapshots make it reversible.\n    PartOverwrite {\n        before: Part,\n        after: Part,\n        category_activity_before: Vec<CategoryActivitySnapshot>,\n        category_activity_after: Vec<CategoryActivitySnapshot>,\n    },\n    // One logical bulk text-replacement operation; before/after snapshots make Undo/Redo atomic.\n    PartsBulkReplace {",
    "part overwrite payload variant")
s = once(s,
    '            Self::PartsMove { .. } => "parts-move",\n            Self::PartsBulkReplace { .. } => "parts-bulk-replace",',
    '            Self::PartsMove { .. } => "parts-move",\n            Self::PartOverwrite { .. } => "part-overwrite",\n            Self::PartsBulkReplace { .. } => "parts-bulk-replace",',
    "part overwrite history kind")
# Add the Undo branch only within restore_delete_undo.
restore_start = s.index("fn restore_delete_undo(")
restore_end = s.index("#[tauri::command]\nfn undo_last_delete", restore_start)
restore_body = s[restore_start:restore_end]
restore_anchor = "        DeleteUndoPayload::PartsBulkReplace { before, after, category_activity_before, category_activity_after } => {"
restore_new = '''        DeleteUndoPayload::PartOverwrite { before, after, category_activity_before, category_activity_after } => {
            undo_part_overwrite(tx, &before, &after, &category_activity_before, &category_activity_after)?;
            (format!("パーツ「{}」の上書き保存", before.name), 1, None, None)
        }
''' + restore_anchor
restore_body = once(restore_body, restore_anchor, restore_new, "Undo part overwrite case")
s = s[:restore_start] + restore_body + s[restore_end:]
# Add a guard in the generic deletion redo path; actual overwrite redo needs compare-and-update semantics.
apply_redo_start = s.index("fn apply_redo_delete(")
redo_command_start = s.index("#[tauri::command]\nfn redo_last_library_action", apply_redo_start)
apply_body = s[apply_redo_start:redo_command_start]
apply_anchor = '        DeleteUndoPayload::PartsMove { .. } => Err("パーツ移動のRedoは専用処理で実行してください".into()),'
apply_body = once(apply_body, apply_anchor,
    '        DeleteUndoPayload::PartOverwrite { .. } => Err("上書き保存のRedoは専用処理で実行してください".into()),\n' + apply_anchor,
    "prevent generic delete-redo for part overwrite")
s = s[:apply_redo_start] + apply_body + s[redo_command_start:]
# Add dedicated Redo branch within the native Redo command.
redo_command_start = s.index("fn redo_last_library_action(")
redo_command_end = s.index("#[tauri::command]", redo_command_start + 10)
redo_body = s[redo_command_start:redo_command_end]
redo_anchor = "        DeleteUndoPayload::PartsBulkCopyToExisting { category, parts, category_activity_before, category_activity_after } => {"
redo_branch = '''        DeleteUndoPayload::PartOverwrite { before, after, category_activity_before, category_activity_after } => {
            redo_part_overwrite(&tx, before, after, category_activity_before, category_activity_after)?;
            (target.clone(), 1, None)
        }
''' + redo_anchor
redo_body = once(redo_body, redo_anchor, redo_branch, "Redo part overwrite case")
old_result = '''    Ok(Some(DeleteUndoResult {
        kind: target.kind_name().to_string(),
        restored_count: affected_count,
        description: target.kind_name().replace('-', " "),
        restored_completed_id: None,
        restored_completed_name: None,
    }))
'''
new_result = '''    let description = match &target {
        DeleteUndoPayload::PartOverwrite { after, .. } => format!("パーツ「{}」の上書き保存", after.name),
        _ => target.kind_name().replace('-', " "),
    };
    Ok(Some(DeleteUndoResult {
        kind: target.kind_name().to_string(),
        restored_count: affected_count,
        description,
        restored_completed_id: None,
        restored_completed_name: None,
    }))
'''
redo_body = once(redo_body, old_result, new_result, "descriptive Redo result")
s = s[:redo_command_start] + redo_body + s[redo_command_end:]
# Make the overwrite command a single SQLite transaction and record exact before/after snapshots.
overwrite_start = s.index("#[tauri::command]\nfn overwrite_part_prompt(")
overwrite_end = s.index("fn apply_bulk_prompt_transform(", overwrite_start)
old_overwrite = s[overwrite_start:overwrite_end]
new_overwrite = '''#[tauri::command]
fn overwrite_part_prompt(app: AppHandle, state: State<'_, AppState>, part_id: String, prompt: String) -> Result<Part, String> {
    let ts = now();
    let conn = state.db.lock().map_err(|e| e.to_string())?;
    let tx = conn.unchecked_transaction().map_err(|e| e.to_string())?;
    let before = read_part_for_undo(&tx, &part_id, false)?
        .ok_or_else(|| "上書き対象のパーツは既に削除されています。保管庫を更新してください。".to_string())?;
    let category_activity_before = match before.category_id.as_deref() {
        Some(category_id) => capture_category_activity_snapshots(&tx, category_id)?,
        None => Vec::new(),
    };
    let changed = tx.execute(
        "UPDATE parts SET prompt=?2,updated_at=?3 WHERE id=?1 AND category_id IS ?4",
        params![part_id,prompt,ts,before.category_id],
    ).map_err(|e| e.to_string())?;
    if changed != 1 {
        return Err("上書き対象のパーツは既に削除または移動されています。保管庫を更新してください。".into());
    }
    touch_category_activity(&tx, before.category_id.as_deref(), &ts)?;
    let after = read_part_for_undo(&tx, &part_id, false)?
        .ok_or_else(|| "上書き保存したパーツを確認できません".to_string())?;
    let category_activity_after = match after.category_id.as_deref() {
        Some(category_id) => capture_category_activity_snapshots(&tx, category_id)?,
        None => Vec::new(),
    };
    record_delete_undo(&tx, &DeleteUndoPayload::PartOverwrite {
        before,
        after: after.clone(),
        category_activity_before,
        category_activity_after,
    })?;
    tx.commit().map_err(|e| e.to_string())?;
    drop(conn);
    emit_library(&app);
    Ok(after)
}
'''
if "fn overwrite_part_prompt" not in old_overwrite or "record_delete_undo" in old_overwrite:
    raise RuntimeError("Unexpected old overwrite command body")
s = s[:overwrite_start] + new_overwrite + s[overwrite_end:]
write(p, s)

# 4) Keep browser-preview/mock undo semantics in step with SQLite history.
p = "src/lib/backend.ts"
s = read(p)
old_mock_overwrite = '''    case 'overwrite_part_prompt': {
      const partId=String(args.partId??'');
      const existing=d.parts.find(part=>part.id===partId);
      if(!existing)throw new Error('上書き対象のパーツは既に削除されています。保管庫を更新してください。');
      existing.prompt=String(args.prompt??'');
      existing.updatedAt=new Date().toISOString();
      touchCategoryActivity(d,existing.categoryId,existing.updatedAt);
      result={...existing};persist(d,'library-updated');break;
    }'''
new_mock_overwrite = '''    case 'overwrite_part_prompt': {
      const partId=String(args.partId??'');
      const existing=d.parts.find(part=>part.id===partId);
      if(!existing)throw new Error('上書き対象のパーツは既に削除されています。保管庫を更新してください。');
      const before=cloneForUndo(existing);
      const categoryActivityBefore=existing.categoryId?captureMockCategoryActivity(d,existing.categoryId):[];
      existing.prompt=String(args.prompt??'');
      existing.updatedAt=new Date().toISOString();
      touchCategoryActivity(d,existing.categoryId,existing.updatedAt);
      const after=cloneForUndo(existing);
      const categoryActivityAfter=existing.categoryId?captureMockCategoryActivity(d,existing.categoryId):[];
      pushDeleteUndo(d,'part-overwrite',{before,after,categoryActivityBefore,categoryActivityAfter});
      result={...existing};persist(d,'library-updated');break;
    }'''
s = once(s, old_mock_overwrite, new_mock_overwrite, "mock overwrite records undo")
undo_anchor = "  if (entry.kind === 'parts-bulk-replace') {"
undo_branch = '''  if (entry.kind === 'part-overwrite') {
    const before=p.before as Part;const after=p.after as Part;
    const live=d.parts.find(part=>part.id===before.id);
    if(!live){d.deleteUndo.push(entry);throw new Error(`Undo対象のパーツ「${before.name}」が見つかりません`);}
    if((live.categoryId??null)!==(before.categoryId??null)||live.prompt!==after.prompt||live.updatedAt!==after.updatedAt){d.deleteUndo.push(entry);throw new Error(`パーツ「${before.name}」は上書き保存後に変更されているため、安全のためUndoを中止しました`);}
    const categoryActivityUnchanged=mockCategoryActivityMatches(d,p.categoryActivityAfter??[]);
    live.prompt=before.prompt;live.updatedAt=before.updatedAt;
    if(categoryActivityUnchanged)restoreMockCategoryActivity(d,p.categoryActivityBefore??[]);
    description=`パーツ「${before.name}」の上書き保存`;redoEntry=cloneForUndo(entry);
  } else if (entry.kind === 'parts-bulk-replace') {'''
s = once(s, undo_anchor, undo_branch, "mock overwrite Undo branch")
redo_anchor = "  if(kind==='parts-bulk-replace'){"
redo_branch = '''  if(kind==='part-overwrite'){
    const before=p.before as Part;const after=p.after as Part;
    const live=d.parts.find(part=>part.id===before.id);
    if(!live)throw new Error(`Redo対象のパーツ「${before.name}」が見つかりません`);
    if((live.categoryId??null)!==(before.categoryId??null)||live.prompt!==before.prompt||live.updatedAt!==before.updatedAt)throw new Error(`パーツ「${before.name}」はUndo後に変更されているため、安全のためRedoを中止しました`);
    const categoryActivityUnchanged=mockCategoryActivityMatches(d,p.categoryActivityBefore??[]);
    live.prompt=after.prompt;live.updatedAt=after.updatedAt;
    if(categoryActivityUnchanged)restoreMockCategoryActivity(d,p.categoryActivityAfter??[]);
    undoPayload=cloneForUndo(p);affected=1;description=`パーツ「${after.name}」の上書き保存`;
  }else if(kind==='parts-bulk-replace'){'''
s = once(s, redo_anchor, redo_branch, "mock overwrite Redo branch")
write(p, s)

# User-visible history messages.
p = "src/lib/undoDeletion.ts"
s = read(p)
s = once(s,
    "    if (result.kind === 'parts-move') notify(`${result.restoredCount}件のパーツ移動・並べ替えを元に戻しました`);\n    else if (result.kind === 'category-move') notify(`${result.restoredCount}件のカテゴリ移動を元に戻しました`);\n    else notify(`${result.description}を復元しました`);",
    "    if (result.kind === 'parts-move') notify(`${result.restoredCount}件のパーツ移動・並べ替えを元に戻しました`);\n    else if (result.kind === 'category-move') notify(`${result.restoredCount}件のカテゴリ移動を元に戻しました`);\n    else if (result.kind === 'part-overwrite') notify(`${result.description}を元に戻しました`);\n    else notify(`${result.description}を復元しました`);",
    "Undo overwrite notification")
write(p, s)
p = "src/lib/Library.svelte"
s = read(p)
s = once(s,
    "      if(result.kind==='parts-move')notify(`${result.restoredCount}件のパーツ移動・並べ替えをやり直しました`);\n      else if(result.kind==='category-move')notify(`${result.restoredCount}件のカテゴリ移動をやり直しました`);",
    "      if(result.kind==='parts-move')notify(`${result.restoredCount}件のパーツ移動・並べ替えをやり直しました`);\n      else if(result.kind==='category-move')notify(`${result.restoredCount}件のカテゴリ移動をやり直しました`);\n      else if(result.kind==='part-overwrite')notify(`${result.description}をやり直しました`);",
    "Redo overwrite notification")
write(p, s)

# Add a regression contract that exercises the actual pure order-history and search projection helpers.
contract = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildPaneSearchDisplayItems } from '../src/lib/libraryPaneSearchResults.ts';
import { recordPartOrderChange, redoPartOrderChange, undoPartOrderChange } from '../src/lib/selectedPartOrderHistory.ts';

const read = p => readFileSync(p, 'utf8').replace(/\r\n?/g, '\n');
const pkg = JSON.parse(read('package.json'));
const bulk = read('src/lib/BulkReplaceWindow.svelte');
const paneSearch = read('src/lib/libraryPaneSearchResults.ts');
const mock = read('src/lib/backend.ts');
const undoUi = read('src/lib/undoDeletion.ts');
const library = read('src/lib/Library.svelte');
const rust = read('src-tauri/src/lib.rs');
assert.equal(pkg.version, '0.3.230');

// Actual order-history module: reorder → Undo → Redo, a new reorder clears Redo,
// and stale IDs cannot resurrect parts removed from a target set.
let history = { undo: [], redo: [] };
history = recordPartOrderChange(history, ['a','b','c','d'], ['a','c','b','d']);
assert.deepEqual(history.undo, [['a','b','c','d']]);
let changed = undoPartOrderChange(history, ['a','c','b','d']);
assert.deepEqual(changed?.order, ['a','b','c','d']);
history = changed.history;
changed = redoPartOrderChange(history, ['a','b','c','d']);
assert.deepEqual(changed?.order, ['a','c','b','d']);
history = changed.history;
assert.deepEqual(history.redo, []);
history = recordPartOrderChange(history, ['a','c','b','d'], ['c','a','b','d']);
assert.deepEqual(history.redo, []);
changed = undoPartOrderChange(history, ['c','a','b','d']);
assert.deepEqual(changed?.order, ['a','c','b','d']);
assert.deepEqual(undoPartOrderChange({undo:[['deleted','a']],redo:[]}, ['a','new']), {order:['a','new'],history:{undo:[],redo:[['a','new']]}});

// Category and part hits both follow the same sort setting/direction chosen for search.
const categories = [
  {id:'z',parentId:null,name:'match Zulu',icon:'package',autoSaveEnabled:true,sortOrder:3,createdAt:'2024-01-03',updatedAt:'2024-01-03'},
  {id:'a',parentId:null,name:'match Alpha',icon:'package',autoSaveEnabled:true,sortOrder:1,createdAt:'2024-01-01',updatedAt:'2024-01-01'},
  {id:'m',parentId:null,name:'match Mike',icon:'package',autoSaveEnabled:true,sortOrder:2,createdAt:'2024-01-02',updatedAt:'2024-01-02'},
];
const categoryRows = categories.map(category=>({category,path:category.name}));
const categoryIds = (mode,direction) => buildPaneSearchDisplayItems(categoryRows, [], 'match', mode, direction, 0)
  .filter(item=>item.kind==='category').map(item=>item.category.id);
assert.deepEqual(categoryIds('name','asc'), ['a','m','z']);
assert.deepEqual(categoryIds('name','desc'), ['z','m','a']);
assert.deepEqual(categoryIds('added','asc'), ['a','m','z']);
assert.deepEqual(categoryIds('added','desc'), ['z','m','a']);
assert.deepEqual(categoryIds('updated','asc'), ['a','m','z']);
assert.deepEqual(categoryIds('updated','desc'), ['z','m','a']);
const parts = [
  {id:'p2',categoryId:'a',categoryName:'match Alpha',name:'match Z',prompt:'',tags:'',updatedAt:'2024-01-02',sortOrder:2,addedOrder:2},
  {id:'p1',categoryId:'a',categoryName:'match Alpha',name:'match A',prompt:'',tags:'',updatedAt:'2024-01-01',sortOrder:1,addedOrder:1},
];
assert.deepEqual(buildPaneSearchDisplayItems(categoryRows,parts,'match','name','asc').filter(item=>item.kind==='part').map(item=>item.part.id), ['p1','p2']);
assert.deepEqual(buildPaneSearchDisplayItems(categoryRows,parts,'match','updated','desc').filter(item=>item.kind==='part').map(item=>item.part.id), ['p2','p1']);

// Real component/DB routing contracts prevent shortcut focus leakage and keep the
// existing text-input Undo, bulk submit/close, category autosort and mock execution intact.
assert.ok(bulk.includes('let selectedTargetListExpanded = false;'));
assert.ok(bulk.includes('selectedTargetListExpanded = true;'));
assert.match(bulk, /class:reorder-active=\{selectedTargetListExpanded \|\|/);
assert.ok(bulk.includes('event.preventDefault();\n    event.stopPropagation();\n    removeSelectedTargetParts();'));
assert.ok(bulk.includes("target?.closest('input, textarea, select, [contenteditable=\"true\"]')"));
assert.ok(bulk.includes('undoSelectedPartOrder();'));
assert.ok(bulk.includes('redoSelectedPartOrder();'));
assert.ok(bulk.includes('recordPartOrderChange('));
assert.match(paneSearch, /sortCategories\(matchingCategoryRows\.map\(row => row\.category\), sortMode, sortDirection\)/);
assert.ok(mock.includes("pushDeleteUndo(d,'part-overwrite',{before,after,categoryActivityBefore,categoryActivityAfter})"));
assert.ok(mock.includes("if (entry.kind === 'part-overwrite')"));
assert.ok(mock.includes("if(kind==='part-overwrite')"));
assert.ok(undoUi.includes("result.kind === 'part-overwrite'"));
assert.ok(library.includes("result.kind==='part-overwrite'"));
assert.match(rust, /PartOverwrite\s*\{\s*before: Part,/);
assert.ok(rust.includes('fn undo_part_overwrite('));
assert.ok(rust.includes('fn redo_part_overwrite('));
assert.ok(rust.includes('record_delete_undo(&tx, &DeleteUndoPayload::PartOverwrite'));
assert.ok(rust.includes('undo_part_overwrite(tx, &before, &after, &category_activity_before, &category_activity_after)?;'));
assert.ok(rust.includes('redo_part_overwrite(&tx, before, after, category_activity_before, category_activity_after)?;'));
assert.match(rust, /mod revision263_part_overwrite_tests/);
for (const name of ['overwrite_undo_redo_round_trip_restores_prompt_and_category_activity','overwrite_undo_refuses_to_replace_a_later_edit']) assert.ok(rust.includes(name));
console.log('Revision263 PASS: Delete preserves target-list expansion; selected target ordering Undo/Redo round-trips safely; overwrite-save enters native/mock Undo/Redo; search categories and parts obey the same sort mode/direction.');
'''
write("scripts/check-revision263-bulk-list-undo-overwrite-and-search-category-sort.mjs", contract)

# Add Rust transaction tests against the same helper functions used by live Undo and Redo commands.
rust_tests = r'''

#[cfg(test)]
mod revision263_part_overwrite_tests {
    use super::*;
    use rusqlite::Connection;

    fn test_connection() -> Connection {
        let conn = Connection::open_in_memory().unwrap();
        initialize_db(&conn, false).unwrap();
        conn.execute("INSERT INTO categories(id,name,updated_at) VALUES('cat','Category','category-before')", []).unwrap();
        conn.execute(
            "INSERT INTO parts(id,category_id,name,prompt,tags,updated_at,sort_order) VALUES('part','cat','Saved part','old prompt','tag','part-before',0)",
            [],
        ).unwrap();
        conn
    }

    #[test]
    fn overwrite_undo_redo_round_trip_restores_prompt_and_category_activity() {
        let mut conn = test_connection();
        let payload = {
            let tx = conn.transaction().unwrap();
            let before = read_part_for_undo(&tx, "part", false).unwrap().unwrap();
            let category_activity_before = capture_category_activity_snapshots(&tx, "cat").unwrap();
            tx.execute("UPDATE parts SET prompt='new prompt',updated_at='part-after' WHERE id='part'", []).unwrap();
            touch_category_activity(&tx, Some("cat"), "category-after").unwrap();
            let after = read_part_for_undo(&tx, "part", false).unwrap().unwrap();
            let category_activity_after = capture_category_activity_snapshots(&tx, "cat").unwrap();
            let payload = DeleteUndoPayload::PartOverwrite { before, after, category_activity_before, category_activity_after };
            record_delete_undo(&tx, &payload).unwrap();
            tx.commit().unwrap();
            payload
        };
        let undo_result = {
            let tx = conn.transaction().unwrap();
            let (history_id, encoded): (i64, String) = tx.query_row(
                "SELECT id,payload FROM delete_undo_history ORDER BY id DESC LIMIT 1", [],
                |row| Ok((row.get(0)?, row.get(1)?)),
            ).unwrap();
            let decoded: DeleteUndoPayload = serde_json::from_str(&encoded).unwrap();
            let result = restore_delete_undo(&tx, decoded).unwrap();
            tx.execute("DELETE FROM delete_undo_history WHERE id=?1", params![history_id]).unwrap();
            record_delete_redo(&tx, &payload).unwrap();
            tx.commit().unwrap();
            result
        };
        assert_eq!(undo_result.kind, "part-overwrite");
        let (prompt, part_updated_at, category_updated_at): (String, String, String) = conn.query_row(
            "SELECT p.prompt,p.updated_at,c.updated_at FROM parts p JOIN categories c ON c.id=p.category_id WHERE p.id='part'", [],
            |row| Ok((row.get(0)?,row.get(1)?,row.get(2)?)),
        ).unwrap();
        assert_eq!(prompt, "old prompt");
        assert_eq!(part_updated_at, "part-before");
        assert_eq!(category_updated_at, "category-before");

        {
            let tx = conn.transaction().unwrap();
            let (history_id, encoded): (i64, String) = tx.query_row(
                "SELECT id,payload FROM delete_redo_history ORDER BY id DESC LIMIT 1", [],
                |row| Ok((row.get(0)?, row.get(1)?)),
            ).unwrap();
            let decoded: DeleteUndoPayload = serde_json::from_str(&encoded).unwrap();
            let DeleteUndoPayload::PartOverwrite { before, after, category_activity_before, category_activity_after } = decoded else { panic!("unexpected Redo payload") };
            redo_part_overwrite(&tx, &before, &after, &category_activity_before, &category_activity_after).unwrap();
            push_delete_undo(&tx, &payload, false).unwrap();
            tx.execute("DELETE FROM delete_redo_history WHERE id=?1", params![history_id]).unwrap();
            tx.commit().unwrap();
        }
        let (prompt, part_updated_at, category_updated_at): (String, String, String) = conn.query_row(
            "SELECT p.prompt,p.updated_at,c.updated_at FROM parts p JOIN categories c ON c.id=p.category_id WHERE p.id='part'", [],
            |row| Ok((row.get(0)?,row.get(1)?,row.get(2)?)),
        ).unwrap();
        assert_eq!(prompt, "new prompt");
        assert_eq!(part_updated_at, "part-after");
        assert_eq!(category_updated_at, "category-after");
    }

    #[test]
    fn overwrite_undo_refuses_to_replace_a_later_edit() {
        let mut conn = test_connection();
        let payload = {
            let tx = conn.transaction().unwrap();
            let before = read_part_for_undo(&tx, "part", false).unwrap().unwrap();
            let category_activity_before = capture_category_activity_snapshots(&tx, "cat").unwrap();
            tx.execute("UPDATE parts SET prompt='saved overwrite',updated_at='overwrite-time' WHERE id='part'", []).unwrap();
            touch_category_activity(&tx, Some("cat"), "overwrite-category-time").unwrap();
            let after = read_part_for_undo(&tx, "part", false).unwrap().unwrap();
            let category_activity_after = capture_category_activity_snapshots(&tx, "cat").unwrap();
            tx.commit().unwrap();
            (before, after, category_activity_before, category_activity_after)
        };
        conn.execute("UPDATE parts SET prompt='later edit',updated_at='later-time' WHERE id='part'", []).unwrap();
        let tx = conn.unchecked_transaction().unwrap();
        let error = undo_part_overwrite(&tx, &payload.0, &payload.1, &payload.2, &payload.3).unwrap_err();
        assert!(error.contains("上書き保存後に変更"));
        let prompt: String = tx.query_row("SELECT prompt FROM parts WHERE id='part'", [], |row| row.get(0)).unwrap();
        assert_eq!(prompt, "later edit");
        drop(tx);
    }
}
'''
s = read("src-tauri/src/lib.rs")
if "mod revision263_part_overwrite_tests" in s:
    raise RuntimeError("Revision263 Rust test module already exists")
write("src-tauri/src/lib.rs", s.rstrip() + rust_tests + "\n")

# Bump application versions and register the executable regression contract.
p = "package.json"; d = json.loads(read(p))
if d.get("version") != OLD:
    raise RuntimeError(f"Expected package version {OLD}, got {d.get('version')!r}")
d["version"] = NEW
d.setdefault("scripts", {})["check:revision263-bulk-list-undo-overwrite-and-search-category-sort"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision263-bulk-list-undo-overwrite-and-search-category-sort.mjs"
write(p, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD:
    raise RuntimeError("package-lock version mismatch")
lock["version"] = NEW
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict):
    lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")
p = "src-tauri/tauri.conf.json"; d = json.loads(read(p))
if d.get("version") != OLD:
    raise RuntimeError("Tauri version mismatch")
d["version"] = NEW
write(p, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
p = "src-tauri/Cargo.toml"; s = read(p); data = tomllib.loads(s); crate_name = data.get("package", {}).get("name")
if data.get("package", {}).get("version") != OLD:
    raise RuntimeError("Cargo.toml version mismatch")
s, count = re.subn(r'(?m)^(\s*version\s*=\s*")' + re.escape(OLD) + r'("\s*)$', r'\g<1>' + NEW + r'\2', s, count=1)
if count != 1:
    raise RuntimeError("Could not bump Cargo.toml")
write(p, s)
parts = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read("src-tauri/Cargo.lock")); changed = 0
for i, part in enumerate(parts):
    if re.search(r'(?m)^name\s*=\s*"' + re.escape(crate_name or "") + r'"\s*$', part):
        parts[i], count = re.subn(r'(?m)^version\s*=\s*"' + re.escape(OLD) + r'"\s*$', 'version = "' + NEW + '"', part, count=1)
        changed += count
if changed != 1:
    raise RuntimeError(f"Expected one root Cargo.lock version update, got {changed}")
write("src-tauri/Cargo.lock", "".join(parts))
# Inherited contracts pin version numbers in source assertions; migrate only code/test files, not release history.
for path in root.rglob("*"):
    if not path.is_file() or path.suffix not in {".mjs", ".js", ".ts", ".svelte"}:
        continue
    if any(part in {"node_modules", ".git", "target", "dist"} for part in path.parts):
        continue
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW).replace(re.escape(OLD), re.escape(NEW))
    after = after.replace(OLD.replace(".", r"\."), NEW.replace(".", r"\."))
    after = after.replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\."))
    if before != after:
        write(path.relative_to(root).as_posix(), after)
# Restore the new contract's canonical version and registration after migration.
p = "package.json"; d = json.loads(read(p)); d["version"] = NEW
write(p, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
# Revision223's old structural assertion must accept the extra expansion-state arm,
# while still requiring the pre-existing focus/pointer rule to remain in the expression.
p = "scripts/check-revision223-tab-drag-autoscroll-and-bulk-list-stability.mjs"; s = read(p)
s = once(s,
    r"assert.match(bulk,/class:reorder-active=\{selectedTargetListPartIds\.length > 0 && \(selectedTargetListHasFocus \|\| selectedPartReorderPointer\?\.active === true\)\}/);",
    r"assert.match(bulk,/class:reorder-active=\{selectedTargetListExpanded \|\| \(selectedTargetListPartIds\.length > 0 && \(selectedTargetListHasFocus \|\| selectedPartReorderPointer\?\.active === true\)\)\}/);",
    "migrate Revision223 expansion class contract")
write(p, s)
# Revision207 shares the exact structural invariant of Revision223 and must follow the expanded-list state.
p = "scripts/check-revision207-scroll-and-bulk-list-focus.mjs"; s = read(p)
s = once(s,
    r"assert.match(bulk, /class:reorder-active=\{selectedTargetListPartIds\.length > 0 && \(selectedTargetListHasFocus \|\| selectedPartReorderPointer\?\.active === true\)\}/);",
    r"assert.match(bulk, /class:reorder-active=\{selectedTargetListExpanded \|\| \(selectedTargetListPartIds\.length > 0 && \(selectedTargetListHasFocus \|\| selectedPartReorderPointer\?\.active === true\)\)\}/);",
    "migrate Revision207 expansion class contract")
write(p, s)
# The package-lock/Tauri/Cargo version fields were explicitly changed before the code/test migration.

changelog = read("CHANGELOG.md")
if "Revision263: persistent target list and reversible overwrite save" in changelog:
    raise RuntimeError("Revision263 changelog already exists")
entry = '''## v0.3.230 — Revision263: persistent target list and reversible overwrite save
- Keep the expanded selected-target list open when Delete removes its focused row. The list still collapses when the user deliberately moves focus/clicks outside it.
- Add target-list-local Ctrl+Z / Ctrl+Y and Ctrl+Shift+Z history for order changes. Editing text controls continues to use ordinary text Undo; changing the selected target set invalidates stale order snapshots.
- Make the Editor's overwrite-inserted-part save a transaction-backed Library action with part and category-activity snapshots. Undo/Redo validates the current prompt/timestamp before touching data, refuses to overwrite later edits, and preserves newer category activity. Keep the browser mock's history semantics aligned.
- Sort matching category results by the same pane-search mode/direction used for matching parts; ordinary unsearched category-tree ordering remains untouched.
- Add executable order-history/search-projection tests and native SQLite round-trip/safety tests; retain all inherited Revision203–262 checks and packaging gates.

'''
write("CHANGELOG.md", entry + changelog)

# Revision history is intentionally separate from current source behavior; provide a dedicated entry.
revision_doc = '''# Revision263 regression record — target list expansion/history, overwrite Undo/Redo, and category search sort

## Reported symptoms and direct causes

1. Delete removed a focused selected-target row. The row lost focus, which cleared `selectedTargetListHasFocus`; the expanded CSS class also required a nonempty row selection, so its max-height immediately fell back to the collapsed value.
2. Reordering changed `selectedPartIds` and `selectedPartDetails` in local UI state without an order-history stack. The list had no Undo/Redo snapshot to restore.
3. `overwrite_part_prompt` updated the SQLite part directly and touched its category, but wrote no `delete_undo_history` payload; the Library's normal Undo/Redo stack therefore did not know this operation happened.
4. `buildPaneSearchDisplayItems` filtered matching categories but retained the incoming category-tree sort. Only matching parts used the pane's dedicated search sort mode and direction.

## Changes and protected boundaries

- Track the expanded target-list intent independently of selected row IDs. Delete preserves the expanded intent when focusout has no related target because the row itself was removed. An intentional pointer/focus transition outside the list still collapses it.
- Add an isolated ordered-ID Undo/Redo history (bounded to 100 changes) to the bulk target list. Ctrl+Z/Ctrl+Y/Ctrl+Shift+Z are intercepted only when a target-list row is focused, never while a text input/textarea/select/contenteditable is focused. New target membership, category/session refresh, Delete, or result selection changes invalidate history so stale IDs cannot return. Drag behavior, the row selection and bulk-operation submission paths remain the same.
- Add `PartOverwrite` to SQLite's existing history payload. The overwrite and history insertion share one transaction. Undo/Redo update only `prompt` and `updated_at`; both directions verify the expected category, prompt, and timestamp before applying. They restore category activity snapshots only when no intervening category activity has occurred, so later changes are not rewound. Generic deletion Redo is explicitly prevented from mishandling overwrite payloads.
- Keep browser-preview `backend.ts` semantics aligned with the native stack. Provide explicit user messages for overwrite Undo/Redo.
- Sort only the filtered category results using the pane search mode/direction, using the shared `sortCategories` comparator. Unsearched hierarchical category navigation and its per-pane category sort settings are left unchanged; part search filtering/sorting remains on the existing shared helper.

## Regression prevention and verification

- `check:revision263-bulk-list-undo-overwrite-and-search-category-sort` exercises the actual order-history module through reorder → Undo → Redo, redo invalidation, stale membership normalization, category sorting in all three modes and both directions, and part sorting. It also verifies scoped keyboard routing, persistent expansion, both native/mock overwrite history paths and existing Delete behavior.
- Rust SQLite tests exercise persisted overwrite snapshots through Undo/Redo, category timestamp restoration, and rejection of a later prompt edit without clobbering it.
- Keep inherited Revision203–262 regression checks; run Svelte/Vite production build, all Rust tests, Windows NSIS packaging, and verify the published installer by download, byte size and SHA-256.
- Manual Windows interactive acceptance required after CI: delete one and the final selected target and confirm the list doesn't collapse until leaving the list; reorder via drag and use Ctrl+Z then Ctrl+Y; overwrite an inserted part, Undo/Redo in Library and confirm exact prompt restored; search categories/parts and toggle sort mode/direction in a pane.
- Do not remove the target-list focus handlers, ordinary text Undo, the transaction boundary/history payload, category activity checks, part search helper, or non-search category-tree sorting. README remains unchanged.
'''
write("docs/REVISION263-REGRESSION-LOG.md", revision_doc)

print("Revision263 source patches applied.")
