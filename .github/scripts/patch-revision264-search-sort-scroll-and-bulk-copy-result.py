#!/usr/bin/env python3
"""Apply Revision264: preserve pane scroll offset on search sorting and keep failed interval targets visible."""
from pathlib import Path
import json, re, sys, tomllib

root = Path(sys.argv[1]).resolve()
OLD, NEW = "0.3.230", "0.3.231"

def read(rel):
    path = root / rel
    if not path.is_file(): raise RuntimeError(f"Required file missing: {rel}")
    return path.read_text(encoding="utf-8")

def write(rel, content):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")

def once(source, old, new, label):
    count = source.count(old)
    if count != 1: raise RuntimeError(f"{label}: expected one anchor, found {count}")
    return source.replace(old, new, 1)

# Preserve a pane's numeric scroll offset when only the sorted search-result order changes.
scroll_policy = '''export type PaneScrollAnchorAttribute = 'data-category-drop-id' | 'data-part-id';
export type PaneScrollAreaSnapshot = {
  scrollTop: number;
  scrollLeft: number;
  anchor: { attribute: PaneScrollAnchorAttribute; id: string; offset: number } | null;
};
export type PaneScrollSnapshot = {
  categoryGrid: PaneScrollAreaSnapshot | null;
  partList: PaneScrollAreaSnapshot | null;
};

/**
 * Search sorting reorders the content beneath a stable scroll viewport.
 * Preserve the numeric viewport offset instead of chasing the old first-visible row
 * into its new position (which can jump all the way to the other end of the list).
 * The separate category tree snapshot remains anchor-based because that tree did not sort.
 */
export function preservePaneScrollOffsetForSearchSort(snapshot: PaneScrollSnapshot): PaneScrollSnapshot {
  return {
    ...snapshot,
    partList: snapshot.partList ? { ...snapshot.partList, anchor: null } : null,
  };
}
'''
write("src/lib/paneSortScrollPolicy.ts", scroll_policy)

p = "src/lib/Library.svelte"; s = read(p)
s = once(s,
    "  import { preservedScrollTop } from './paneScrollPosition';",
    "  import { preservedScrollTop } from './paneScrollPosition';\n  import { preservePaneScrollOffsetForSearchSort } from './paneSortScrollPolicy.ts';",
    "search-sort scroll policy import")
s = once(s,
    "    void refreshPaneParts(paneId,false);\n  }\n  function togglePaneSearchSortDirection(paneId:number,event?:MouseEvent){",
    "    void refreshPaneParts(paneId,false,false);\n  }\n  function togglePaneSearchSortDirection(paneId:number,event?:MouseEvent){",
    "search sort mode preserve numeric offset")
s = once(s,
    "    void refreshPaneParts(paneId,false);\n  }\n  function flattenCategoryTree(source: Category[]",
    "    void refreshPaneParts(paneId,false,false);\n  }\n  function flattenCategoryTree(source: Category[]",
    "search sort direction preserve numeric offset")
s = once(s,
    "  async function refreshPaneParts(paneId:number,append=false) {",
    "  async function refreshPaneParts(paneId:number,append=false,preservePartScrollAnchor=true) {",
    "refresh pane optional anchor preservation")
s = once(s,
    "    const preservedScroll=append?null:capturePaneScrollPosition(paneId);\n    const previousLoadedCount=(panePartsById[paneId]??[]).length;",
    "    let preservedScroll=append?null:capturePaneScrollPosition(paneId);\n    if(preservedScroll&&!preservePartScrollAnchor)preservedScroll=preservePaneScrollOffsetForSearchSort(preservedScroll);\n    const previousLoadedCount=(panePartsById[paneId]??[]).length;",
    "use numeric scroll snapshot only for search sorting")
write(p, s)

# Add explicit IDs of parts that did not match an interval. A different string rule can still
# alter their prompt, so unchangedPartIds alone is not sufficient for reporting interval misses.
p = "src/lib/bulkPartReplace.ts"; s = read(p)
s = once(s,
    "  unchangedPartIds: string[];\n  copied: boolean;",
    "  unchangedPartIds: string[];\n  /** IDs whose configured interval markers were not found, even if another rule changed the prompt. */\n  intervalSkippedPartIds: string[];\n  copied: boolean;",
    "result interval skipped IDs type")
s = once(s,
    "  createdPartIds?: string[];",
    "  createdPartIds?: string[];\n  /** Source IDs corresponding one-to-one with createdPartIds, in the same order. */\n  createdPartSourceIds?: string[];",
    "result source-copy IDs type")
write(p, s)

p = "src-tauri/src/lib.rs"; s = read(p)
s = once(s,
    "    unchanged_part_ids: Vec<String>,\n    copied: bool,",
    "    unchanged_part_ids: Vec<String>,\n    interval_skipped_part_ids: Vec<String>,\n    copied: bool,",
    "native result interval skipped IDs")
s = once(s,
    "    created_part_ids: Vec<String>,\n}",
    "    created_part_ids: Vec<String>,\n    created_part_source_ids: Vec<String>,\n}",
    "native result source-copy IDs")
s = once(s,
    "    let mut interval_skipped_count = 0usize;\n    let mut unchanged_part_ids = Vec::new();",
    "    let mut interval_skipped_count = 0usize;\n    let mut unchanged_part_ids = Vec::new();\n    let mut interval_skipped_part_ids = Vec::new();",
    "native interval skipped ID list")
s = once(s,
    '        if operation_mode == "replace" && !active_interval_rules.is_empty() && interval_count == 0 { interval_skipped_count += 1; }',
    '        if operation_mode == "replace" && !active_interval_rules.is_empty() && interval_count == 0 { interval_skipped_count += 1; interval_skipped_part_ids.push(source.id.clone()); }',
    "native collect interval skipped IDs")
s = once(s,
    "    let mut created_part_ids = Vec::new();\n    if copy_and_replace {",
    "    let mut created_part_ids = Vec::new();\n    let mut created_part_source_ids = Vec::new();\n    if copy_and_replace {",
    "native source IDs for copied parts")
s = once(s,
    "            copies.push(stored);\n            created_part_ids.push(copy.id.clone());",
    "            copies.push(stored);\n            created_part_ids.push(copy.id.clone());\n            created_part_source_ids.push(source.id.clone());",
    "native source/copy ID mapping")
s = once(s,
    "        unchanged_part_ids,\n        copied: copy_and_replace,",
    "        unchanged_part_ids,\n        interval_skipped_part_ids,\n        copied: copy_and_replace,",
    "native result interval IDs constructor")
s = once(s,
    "        copied: copy_and_replace, created_category_id, created_category_name, created_part_ids,\n    })",
    "        copied: copy_and_replace, created_category_id, created_category_name, created_part_ids, created_part_source_ids,\n    })",
    "native result source IDs constructor")
write(p, s)

# Keep the browser mock's operation result byte-for-byte equivalent in shape and intent.
p = "src/lib/backend.ts"; s = read(p)
s = once(s,
    "      const timestamp=new Date().toISOString();let changedCount=0,intervalSkippedCount=0;const unchangedPartIds:string[]=[];",
    "      const timestamp=new Date().toISOString();let changedCount=0,intervalSkippedCount=0;const unchangedPartIds:string[]=[],intervalSkippedPartIds:string[]=[];",
    "mock result interval skipped IDs")
s = once(s,
    "if(operationMode==='replace'&&configuredIntervals.length&&applied.intervalSkipped)intervalSkippedCount++;transformed.set(item.id,applied.prompt);",
    "if(operationMode==='replace'&&configuredIntervals.length&&applied.intervalSkipped){intervalSkippedCount++;intervalSkippedPartIds.push(item.id);}transformed.set(item.id,applied.prompt);",
    "mock collect interval skipped IDs")
s = once(s,
    "      let createdCategoryId:string|null=null;let createdCategoryName:string|null=null;\n      if(copyAndReplace){",
    "      let createdCategoryId:string|null=null;let createdCategoryName:string|null=null;let createdPartIds:string[]=[];let createdPartSourceIds:string[]=[];\n      if(copyAndReplace){",
    "mock copy IDs response variables")
s = once(s,
    "        d.parts.push(...copies);\n        if(appendedToExisting)touchCategoryActivity(d,destination.id,timestamp);",
    "        d.parts.push(...copies);\n        createdPartIds=copies.map(copy=>copy.id);createdPartSourceIds=targets.map(source=>source.id);\n        if(appendedToExisting)touchCategoryActivity(d,destination.id,timestamp);",
    "mock source/copy ID mapping")
s = once(s,
    "      result={targetCount:targets.length,changedCount,intervalSkippedCount,unchangedCount:targets.length-changedCount,unchangedPartIds,copied:copyAndReplace,createdCategoryId,createdCategoryName};",
    "      result={targetCount:targets.length,changedCount,intervalSkippedCount,unchangedCount:targets.length-changedCount,unchangedPartIds,intervalSkippedPartIds,copied:copyAndReplace,createdCategoryId,createdCategoryName,createdPartIds,createdPartSourceIds};",
    "mock result includes new mapping")
write(p, s)

# Keep existing successful interval autoclose, but explicitly reject any result with missing intervals.
p = "src/lib/BulkReplaceWindow.svelte"; s = read(p)
s = once(s,
    "      if (result.createdCategoryId) {\n        sourceCategoryId = result.createdCategoryId;",
    "      if (result.createdCategoryId) {\n        sourceCategoryId = result.createdCategoryId;",
    "assert expected copy-selection branch (no semantic change)")
# Turn off copying only after the command confirmed that at least one copied part was actually registered.
s = once(s,
    "        selectedPartIds = [...new Set(result.createdPartIds ?? [])];\n        hasExplicitTargetSelection = selectedPartIds.length > 0;",
    "        selectedPartIds = [...new Set(result.createdPartIds ?? [])];\n        if (selectedPartIds.length > 0) copyAndReplace = false;\n        hasExplicitTargetSelection = selectedPartIds.length > 0;",
    "uncheck copy option after successful part creation")
s = once(s,
    "        categories = await call<Category[]>('list_categories');\n        void refreshSelectedPartDetails();",
    "        categories = await call<Category[]>('list_categories');\n        // Load copied rows before scrolling to any interval-skipped rows.\n        await refreshSelectedPartDetails();",
    "load copied rows before highlighting interval misses")
# Use source->copy IDs to highlight copied instances corresponding to skipped/unchanged source targets.
s = once(s,
    "      unchangedTargetPartIds = operationMode === 'replace' ? (result.unchangedPartIds ?? []) : [];\n      if(unchangedTargetPartIds.length)await scrollToFirstUnchangedTargetPart();\n      closeAfterIntervalReplacement = operationMode === 'replace' && activeIntervalRules.length > 0 && result.unchangedCount === 0;",
    """      if(operationMode === 'replace') {
        const skippedOrUnchangedSourceIds = new Set([...(result.unchangedPartIds ?? []), ...(result.intervalSkippedPartIds ?? [])]);
        const createdIds = result.createdPartIds ?? [];
        const createdSourceIds = result.createdPartSourceIds ?? [];
        if(result.copied && createdIds.length > 0 && createdSourceIds.length === createdIds.length) {
          unchangedTargetPartIds = createdIds.filter((_, index) => skippedOrUnchangedSourceIds.has(createdSourceIds[index]));
        } else {
          unchangedTargetPartIds = [...skippedOrUnchangedSourceIds];
        }
      } else {
        unchangedTargetPartIds = [];
      }
      if(unchangedTargetPartIds.length)await scrollToFirstUnchangedTargetPart();
      // A copied category is not proof every interval rule ran: the source interval
      // skip count is authoritative, even if another text rule changed that prompt.
      closeAfterIntervalReplacement = operationMode === 'replace' && activeIntervalRules.length > 0 && result.unchangedCount === 0 && result.intervalSkippedCount === 0;""",
    "highlight skipped intervals and guard autoclose")
write(p, s)

# A pure policy helper lets the exact scroll behavior be tested without a live DOM.
scroll_test = r'''import assert from 'node:assert/strict';
import { preservePaneScrollOffsetForSearchSort } from '../src/lib/paneSortScrollPolicy.ts';

const snapshot = {
  categoryGrid: { scrollTop: 280, scrollLeft: 4, anchor: { attribute: 'data-category-drop-id', id: 'tree-cat', offset: -9 } },
  partList: { scrollTop: 1240, scrollLeft: 12, anchor: { attribute: 'data-category-drop-id', id: 'match-a', offset: -21 } },
};
const after = preservePaneScrollOffsetForSearchSort(snapshot);
assert.equal(after.partList.scrollTop, snapshot.partList.scrollTop);
assert.equal(after.partList.scrollLeft, snapshot.partList.scrollLeft);
assert.equal(after.partList.anchor, null, 'search-order reversal must not chase the old first-visible category to its new bottom position');
assert.deepEqual(after.categoryGrid, snapshot.categoryGrid, 'the separate category tree retains its anchor-based restoration');
assert.notEqual(after, snapshot, 'policy must not mutate the persisted in-memory snapshot in place');
assert.deepEqual(snapshot.partList.anchor, { attribute: 'data-category-drop-id', id: 'match-a', offset: -21 });
assert.equal(preservePaneScrollOffsetForSearchSort({categoryGrid:null,partList:null}).partList, null);
console.log('Revision264 scroll policy PASS: search-sort refresh preserves the numeric part-list scroll offset, does not follow a reordered anchor, and leaves the separate category tree snapshot unchanged.');
'''
write("scripts/check-revision264-search-sort-scroll-policy.mjs", scroll_test)

contract = r'''import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = path => readFileSync(path, 'utf8').replace(/\r\n?/g, '\n');
const pkg = JSON.parse(read('package.json'));
const library = read('src/lib/Library.svelte');
const bulk = read('src/lib/BulkReplaceWindow.svelte');
const rust = read('src-tauri/src/lib.rs');
const mock = read('src/lib/backend.ts');
const types = read('src/lib/bulkPartReplace.ts');
const revision208 = read('scripts/check-revision208-display-focus-interval-autoclose.mjs');
const revision209 = read('scripts/check-revision209-unchanged-part-highlights.mjs');
assert.equal(pkg.version, '0.3.231');

const modeStart = library.indexOf('function setPaneSearchSortMode(');
const directionStart = library.indexOf('function togglePaneSearchSortDirection(', modeStart);
const modeEnd = directionStart;
const directionEnd = library.indexOf('function flattenCategoryTree(', directionStart);
assert.ok(modeStart >= 0 && modeEnd > modeStart && directionEnd > directionStart);
assert.match(library.slice(modeStart, modeEnd), /void refreshPaneParts\(paneId,false,false\)/, 'changing search sort mode must disable identity-anchor chasing');
assert.match(library.slice(directionStart, directionEnd), /void refreshPaneParts\(paneId,false,false\)/, 'changing search sort direction must disable identity-anchor chasing');
assert.match(library, /async function refreshPaneParts\(paneId:number,append=false,preservePartScrollAnchor=true\)/);
assert.match(library, /let preservedScroll=append\?null:capturePaneScrollPosition\(paneId\);\s*if\(preservedScroll&&!preservePartScrollAnchor\)preservedScroll=preservePaneScrollOffsetForSearchSort\(preservedScroll\)/);
assert.match(library, /import \{ preservePaneScrollOffsetForSearchSort \} from '\.\/paneSortScrollPolicy\.ts';/);
assert.match(library, /while\(nextOffset<refreshedTotal&&\([\s\S]*?refreshedItems\.length<minimumRestoredItemCount/);
assert.match(library, /restorePaneScrollPosition\(paneId,preservedScroll\)/, 'ordinary refreshes must retain the existing anchor restore path');

assert.match(types, /intervalSkippedPartIds: string\[\]/);
assert.match(types, /createdPartSourceIds\?: string\[\]/);
assert.match(rust, /interval_skipped_part_ids: Vec<String>/);
assert.match(rust, /created_part_source_ids: Vec<String>/);
const nativeStart = rust.indexOf('fn bulk_replace_category_parts(');
const nativeEnd = rust.indexOf('\n}\n\n#[tauri::command]', nativeStart);
const native = rust.slice(nativeStart, nativeEnd);
assert.match(native, /interval_skipped_part_ids\.push\(source\.id\.clone\(\)\)/);
assert.match(native, /created_part_source_ids\.push\(source\.id\.clone\(\)\)/);
assert.match(native, /interval_skipped_part_ids,/);
assert.match(native, /created_part_ids,\s*created_part_source_ids,/);
assert.match(mock, /const unchangedPartIds:string\[\]=\[\],intervalSkippedPartIds:string\[\]=\[\]/);
assert.match(mock, /intervalSkippedPartIds\.push\(item\.id\)/);
assert.match(mock, /createdPartSourceIds=targets\.map\(source=>source\.id\)/);
assert.match(mock, /intervalSkippedPartIds,copied:copyAndReplace,createdCategoryId,createdCategoryName,createdPartIds,createdPartSourceIds/);

const submitStart = bulk.indexOf('async function submit()');
const submitEnd = bulk.indexOf('function isCopyAndReplaceActive(', submitStart);
assert.ok(submitStart >= 0 && submitEnd > submitStart);
const submit = bulk.slice(submitStart, submitEnd);
assert.match(submit, /if \(selectedPartIds\.length > 0\) copyAndReplace = false/, 'only a successfully returned list of copied parts clears the checkbox');
assert.match(submit, /new Set\(\[\.\.\.\(result\.unchangedPartIds \?\? \[\]\), \.\.\.\(result\.intervalSkippedPartIds \?\? \[\]\)\]\)/);
assert.match(submit, /createdIds\.filter\(\(_, index\) => skippedOrUnchangedSourceIds\.has\(createdSourceIds\[index\]\)\)/);
assert.match(submit, /result\.unchangedCount === 0 && result\.intervalSkippedCount === 0/);
assert.ok(submit.indexOf('result = await call<BulkPartReplaceResult>(\'bulk_replace_category_parts\'') < submit.indexOf('closeAfterIntervalReplacement = operationMode'), 'autoclose must be decided only after a successful result returns');
assert.match(submit, /await refreshSelectedPartDetails\(\)/, 'copied rows must load before failed interval rows are scrolled into view');
assert.match(submit, /if\(unchangedTargetPartIds\.length\)await scrollToFirstUnchangedTargetPart\(\)/);
assert.match(bulk, /class:unchanged-part=\{operationMode === 'replace' && unchangedTargetPartIds\.includes\(part\.id\)\}/);
assert.match(revision208, /success-only interval auto-close/);
assert.match(revision209, /pink row frames/);
console.log('Revision264 contract PASS: sorting uses the numeric viewport offset only for search-sort refreshes; skipped interval IDs survive copy mapping; missed interval operations block autoclose; successful copies reset the copy checkbox.');
'''
write("scripts/check-revision264-search-sort-scroll-and-bulk-copy-result.mjs", contract)

# Migrate the Revision209 contract to the expanded failure state while retaining the old unchanged check.
p = "scripts/check-revision209-unchanged-part-highlights.mjs"; s = read(p)
line = "assert.match(submit, /unchangedTargetPartIds = operationMode === 'replace' \\? \\(result\\.unchangedPartIds \\?\\? \\[\\]\\) : \\[\\]/);"
if s.count(line) != 1:
    lines = s.splitlines(True)
    targets = [i for i, value in enumerate(lines) if "unchangedTargetPartIds = operationMode === 'replace'" in value]
    if len(targets) != 1: raise RuntimeError(f"Revision209 highlight assertion: expected one line, found {len(targets)}")
    lines[targets[0]] = "assert.match(submit, /new Set\\(\\[\\.\\.\\.\\(result\\.unchangedPartIds \\?\\? \\[\\]\\), \\.\\.\\.\\(result\\.intervalSkippedPartIds \\?\\? \\[\\]\\)\\]\\)/);\n"
    s = ''.join(lines)
else:
    s = s.replace(line, "assert.match(submit, /new Set\\(\\[\\.\\.\\.\\(result\\.unchangedPartIds \\?\\? \\[\\]\\), \\.\\.\\.\\(result\\.intervalSkippedPartIds \\?\\? \\[\\]\\)\\]\\)/);", 1)
close_line = "assert.match(submit, /closeAfterIntervalReplacement = operationMode === 'replace' && activeIntervalRules\\.length > 0 && result\\.unchangedCount === 0/);"
close_new = "assert.match(submit, /closeAfterIntervalReplacement = operationMode === 'replace' && activeIntervalRules\\.length > 0 && result\\.unchangedCount === 0 && result\\.intervalSkippedCount === 0/);"
if s.count(close_line) != 1: raise RuntimeError(f"Revision209 autoclose assertion: expected one line, found {s.count(close_line)}")
s = s.replace(close_line, close_new, 1)
if "copyAndReplace = false" not in s:
    s = once(s, close_new, close_new + "\nassert.match(submit, /if \\(selectedPartIds\\.length > 0\\) copyAndReplace = false/);", "Revision209 successful-copy checkbox assertion")
write(p, s)

# Revision210 pinned the old unchanged-only result expression. Keep its UI contracts, and include interval-skipped rows too.
p = "scripts/check-revision210-display-presets-library-ui.mjs"; s = read(p)
old_line = r"assert.match(bulk,/unchangedTargetPartIds = operationMode === 'replace' \? \(result\.unchangedPartIds \?\? \[\]\) : \[\]/);"
new_line = r"assert.match(bulk,/new Set\(\[\.\.\.\(result\.unchangedPartIds \?\? \[\]\), \.\.\.\(result\.intervalSkippedPartIds \?\? \[\]\)\]\)/);"
if s.count(old_line) != 1:
    lines = s.splitlines(True)
    matches = [i for i, line in enumerate(lines) if 'unchangedTargetPartIds = operationMode' in line]
    if len(matches) != 1: raise RuntimeError(f"Revision210 highlight assertion: expected one line, found {len(matches)}")
    lines[matches[0]] = r"assert.match(bulk,/new Set\(\[\.\.\.\(result\.unchangedPartIds \?\? \[\]\), \.\.\.\(result\.intervalSkippedPartIds \?\? \[\]\)\]\)/);" + "\n"
    s = ''.join(lines)
else:
    s = s.replace(old_line, new_line, 1)
write(p, s)

# Register tests and sync app version contracts.
p = "package.json"; data = json.loads(read(p))
if data.get("version") != OLD: raise RuntimeError(f"Expected package version {OLD}, got {data.get('version')!r}")
data["version"] = NEW
data.setdefault("scripts", {})["check:revision264-search-sort-scroll-policy"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision264-search-sort-scroll-policy.mjs"
data["scripts"]["check:revision264-search-sort-scroll-and-bulk-copy-result"] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision264-search-sort-scroll-and-bulk-copy-result.mjs"
write(p, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD: raise RuntimeError("package-lock version mismatch")
lock["version"] = NEW
if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict): lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")
p = "src-tauri/tauri.conf.json"; data = json.loads(read(p))
if data.get("version") != OLD: raise RuntimeError("Tauri version mismatch")
data["version"] = NEW
write(p, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
p = "src-tauri/Cargo.toml"; s = read(p); package = tomllib.loads(s).get("package", {}); crate_name = package.get("name")
if package.get("version") != OLD: raise RuntimeError("Cargo.toml version mismatch")
s, count = re.subn(r'(?m)^(\s*version\s*=\s*")' + re.escape(OLD) + r'("\s*)$', r'\g<1>' + NEW + r'\2', s, count=1)
if count != 1: raise RuntimeError("Cargo.toml version update failed")
write(p, s)
parts = re.split(r'(?m)(?=^\[\[package\]\]\s*$)', read("src-tauri/Cargo.lock")); changed = 0
for i, chunk in enumerate(parts):
    if re.search(r'(?m)^name\s*=\s*"' + re.escape(crate_name or "") + r'"\s*$', chunk):
        parts[i], count = re.subn(r'(?m)^version\s*=\s*"' + re.escape(OLD) + r'"\s*$', 'version = "' + NEW + '"', chunk, count=1)
        changed += count
if changed != 1: raise RuntimeError(f"Expected one root Cargo.lock version update, got {changed}")
write("src-tauri/Cargo.lock", "".join(parts))
# Update inherited source contracts pinned to the previous app version; keep historical docs unchanged.
for path in root.rglob("*"):
    if not path.is_file() or path.suffix not in {".mjs", ".js", ".ts", ".svelte"}: continue
    if any(part in {"node_modules", ".git", "target", "dist"} for part in path.parts): continue
    before = path.read_text(encoding="utf-8")
    after = before.replace(OLD, NEW).replace(re.escape(OLD), re.escape(NEW))
    after = after.replace(OLD.replace(".", r"\."), NEW.replace(".", r"\."))
    after = after.replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\."))
    if before != after: write(path.relative_to(root).as_posix(), after)
data = json.loads(read("package.json")); data["version"] = NEW
write("package.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")

changelog = read("CHANGELOG.md")
if "Revision264: stable search-sort scroll and failed interval result handling" in changelog: raise RuntimeError("Revision264 changelog entry already exists")
entry = '''## v0.3.231 — Revision264: stable search-sort scroll and failed interval result handling
- Search sort-mode/direction refreshes now preserve the current numeric pane-list scroll offset instead of following the old first-visible category to its new index. Other pane refreshes, pagination, ordinary category-tree anchor restoration and startup/compact scroll persistence remain anchor-based.
- Bulk interval processing now returns per-source IDs where no interval matched, even if a separate free-text rule changed that part. Those results are highlighted; the automatic close path requires zero unchanged parts and zero skipped intervals.
- Copy mode returns a stable source-to-copy ID mapping so failed/unchanged inputs highlight the corresponding copied row. The Copy & Replace checkbox is disabled only after returned copied IDs prove the part-creation operation succeeded, preventing another run from duplicating the set unintentionally.
- Add executable scroll-policy and source-contract regression checks; update Revision209 to cover skipped intervals alongside unchanged parts. Keep inherited Revision203–263 checks and all build/package/release verification gates.

'''
write("CHANGELOG.md", entry + changelog)

note = '''# Revision264 regression record — search sort scroll and bulk copy interval failures

## Symptoms / root causes

- Search sort changes reused the general refreshPaneParts anchor-restoration path. That path is correct for content refreshes because it keeps a visible row in place. When search categories are reordered, however, following the old category ID into its new index can jump the viewport to the opposite end of the sorted results. The numerical scroll offset itself was captured already; anchor identity restoration caused the perceived jump.
- The bulk window's autoclose check required unchangedCount === 0, but that does not prove every configured interval replacement matched: another free-text rule can change a part even when no interval marker was found. Copy success is also a separate fact from replacement success; a new part category can be created despite an interval miss.
- Result payloads only exposed unchangedPartIds. A target with a missing interval could be changed by another rule and therefore not appear in that set. In copy mode, the UI switches the selected list to new copy IDs, so source IDs also could not highlight the corresponding copy row.

## Fix / boundaries

- Add the pure preservePaneScrollOffsetForSearchSort policy: it keeps partList.scrollTop and scrollLeft, clears only that list's identity anchor, and leaves the separate category-grid anchor unchanged. Search sort-mode and sort-direction refreshes opt into this policy. Ordinary search text changes, pane navigation, pagination, part-sort refreshes, persistence, and compact-mode anchor behavior retain their existing paths.
- Add intervalSkippedPartIds to native and browser/mock result payloads. Each target with no interval match is reported even if another replacement rule changed its prompt. The UI combines skipped and unchanged IDs for the existing pink highlight/scroll-to-first behavior. Automatic close now requires a configured interval rule, zero unchanged parts, and zero skipped intervals; arbitrary string replacement, deletion, correction and explicit copy-only flows still do not use this autoclose path.
- In copy mode, return createdPartSourceIds aligned one-to-one with createdPartIds to map the skipped/unchanged source rows onto the corresponding copies after the selected list switches to the destination category. Only after the backend returns a nonempty created-part ID list is the Copy & Replace checkbox cleared; failed creation retains the user's checked choice for retry. Undo data, created IDs, category selection and existing copy destination behavior are preserved.
- Await the copied-list detail refresh before scrolling to the first failed copied row so a row lookup is not racing asynchronous loading.

## Regression checks / build

- check:revision264-search-sort-scroll-policy tests that search-sort keeps numeric top/left offsets, does not chase reordered category identity, does not mutate the source snapshot, and leaves the independent category grid anchor alone.
- check:revision264-search-sort-scroll-and-bulk-copy-result verifies both search sort controls opt into numeric-offset restore while ordinary refreshes retain anchor restoration, native/mock skip IDs and copy source mapping agree, successful copy clears the checkbox, skipped interval results prevent autoclose, and the existing pink highlight path remains enabled.
- Revision209's inherited test is updated to accept the expanded state while continuing to require unchangedPartIds highlighting and the existing successful-operation autoclose guard.
- Full CI must run Revision203–264 checks, Svelte/Vite production build, Rust tests, Windows NSIS packaging, and verify the released EXE by re-download, byte size and SHA-256.
- Manual GUI acceptance still required: scroll down in pane search and toggle sort ascending/descending; verify the viewport offset stays put. In bulk copy mode include one target without interval markers and another with markers; confirm missing target stays pink and window stays open, copied IDs stay selected, checkbox becomes unchecked after success, and Ctrl+Z still undoes the copy as before. README unchanged.
'''
write("docs/REVISION264-REGRESSION-LOG.md", note)
print("Revision264 patch applied")
