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
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"R291 {rel} {label}: expected exactly one anchor, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="")

# The main Library currently statically loads two hidden modal trees and their dependencies
# even when those panels are never opened in a session.
replace_once(
    "src/lib/Library.svelte",
    "  import SettingsPanel from './SettingsPanel.svelte';\n",
    "",
    "remove eager library settings import",
)
replace_once(
    "src/lib/Library.svelte",
    "  import BulkImportPanel from './BulkImportPanel.svelte';\n",
    "",
    "remove eager library bulk-import import",
)
replace_once(
    "src/lib/Library.svelte",
    "  let settingsOpen = false;\n  let bulkImportOpen = false;\n",
    """  let settingsOpen = false;
  let bulkImportOpen = false;
  let SettingsPanelView: any = null;
  let BulkImportPanelView: any = null;
  let settingsPanelLoadPromise: Promise<any> | null = null;
  let bulkImportPanelLoadPromise: Promise<any> | null = null;
  async function openSettingsPanel() {
    try {
      if (!settingsPanelLoadPromise) settingsPanelLoadPromise = import('./SettingsPanel.svelte').then(module => module.default);
      SettingsPanelView = await settingsPanelLoadPromise;
      settingsOpen = true;
    } catch (error) {
      settingsPanelLoadPromise = null;
      notify('設定画面を読み込めませんでした: ' + String(error));
    }
  }
  async function openBulkImportPanel() {
    try {
      if (!bulkImportPanelLoadPromise) bulkImportPanelLoadPromise = import('./BulkImportPanel.svelte').then(module => module.default);
      BulkImportPanelView = await bulkImportPanelLoadPromise;
      bulkImportOpen = true;
    } catch (error) {
      bulkImportPanelLoadPromise = null;
      notify('一括追加画面を読み込めませんでした: ' + String(error));
    }
  }
""",
    "lazy modal state and loaders",
)

replace_once(
    "src/lib/Library.svelte",
    "  async function refreshIndividualPartCategories(){\n",
    """  function releaseIndividualPartsCache() {
    // Individual-part content is persisted in SQLite. A hidden view must not retain every
    // page the user scrolled through; reopen re-queries categories and the current page.
    individualRequestRevision += 1;
    if (individualSearchTimer) clearTimeout(individualSearchTimer);
    individualSearchTimer = undefined;
    individualParts = [];
    individualCategories = [];
    individualPartTotal = 0;
    individualLoading = false;
    individualLoadingMore = false;
    individualSelectedPartIds = [];
    draggedIndividualPartIds = [];
    individualDropTargetId = null;
    individualRootDropTarget = false;
  }
  async function refreshIndividualPartCategories(){
""",
    "release hidden individual-part results",
)

replace_once(
    "src/lib/Library.svelte",
    "  async function openCollectionLibrary(){\n    if(paneResizeStart)persistLibraryPaneLayout();if(categoryResizeStart)persistCategoryWidths();paneResizeStart=null;categoryResizeStart=null;cancelIndividualCategoryDrag();\n    if(individualSearchTimer){clearTimeout(individualSearchTimer);individualSearchTimer=undefined;}showIndividualPartsLibrary=false;\n    await tick();await refreshAllPaneParts();\n  }",
    "  async function openCollectionLibrary(){\n    if(paneResizeStart)persistLibraryPaneLayout();if(categoryResizeStart)persistCategoryWidths();paneResizeStart=null;categoryResizeStart=null;cancelIndividualCategoryDrag();\n    if(individualSearchTimer){clearTimeout(individualSearchTimer);individualSearchTimer=undefined;}showIndividualPartsLibrary=false;releaseIndividualPartsCache();\n    await tick();await refreshAllPaneParts();\n  }",
    "release individual results when returning to collection library",
)

replace_once(
    "src/lib/Library.svelte",
    "  function clearPaneRuntimeState(paneId:number){\n",
    """  function releaseInactivePanePartCaches(keepPaneId:number, previousPaneIds:number[]) {
    // The default pane layout and its navigation/sort/scroll metadata have already been
    // persisted before Compact mode changes the visible pane list. Keep only the selected
    // pane's current page; all other prompt rows remain in SQLite and reload on return.
    const cachedIds = new Set<number>([
      ...previousPaneIds,
      ...Object.keys(panePartsById).map(Number),
      ...Object.keys(paneRequestRevisions).map(Number),
      ...Object.keys(paneLoadingById).map(Number),
      ...Object.keys(paneLoadingMoreById).map(Number),
      ...Object.keys(paneSearchPendingById).map(Number),
      ...Object.keys(paneSearchTimers).map(Number),
    ]);
    const retainedParts = panePartsById[keepPaneId] ?? [];
    const retainedTotal = panePartTotalsById[keepPaneId] ?? 0;
    panePartsById = { [keepPaneId]: retainedParts };
    panePartTotalsById = { [keepPaneId]: retainedTotal };
    paneLoadingById = { [keepPaneId]: false };
    paneLoadingMoreById = { [keepPaneId]: false };
    paneSearchPendingById = { [keepPaneId]: false };
    const revisions = { ...paneRequestRevisions };
    const searchTimers = { ...paneSearchTimers };
    for (const paneId of cachedIds) {
      if (paneId !== keepPaneId) {
        revisions[paneId] = (revisions[paneId] ?? 0) + 1;
        if (searchTimers[paneId]) clearTimeout(searchTimers[paneId]);
        delete searchTimers[paneId];
      }
    }
    paneRequestRevisions = revisions;
    paneSearchTimers = searchTimers;
    // The compatibility alias can otherwise keep an inactive pane's array alive.
    parts = retainedParts;
  }
  function clearPaneRuntimeState(paneId:number){
""",
    "release inactive pane result caches",
)


replace_once(
    "src/lib/Library.svelte",
    "    const sourcePaneId=libraryPanes.some(pane=>pane.id===activePaneId)?activePaneId:(libraryPanes[0]?.id??1);\n    const sourcePaneScrollSnapshot=capturePaneModeScrollSnapshot(sourcePaneId);",
    "    const previousPaneIds=libraryPanes.map(pane=>pane.id);\n    const sourcePaneId=libraryPanes.some(pane=>pane.id===activePaneId)?activePaneId:(libraryPanes[0]?.id??1);\n    const sourcePaneScrollSnapshot=capturePaneModeScrollSnapshot(sourcePaneId);",
    "snapshot previous pane ids before compact transition",
)
replace_once(
    "src/lib/Library.svelte",
    "    paneResizeStart=null;categoryResizeStart=null;cancelCategoryDrag();cancelIndividualCategoryDrag();\n    showIndividualPartsLibrary=false;mode='parts';paneSplitMenuOpen=false;\n",
    "    paneResizeStart=null;categoryResizeStart=null;cancelCategoryDrag();cancelIndividualCategoryDrag();\n    showIndividualPartsLibrary=false;releaseIndividualPartsCache();mode='parts';paneSplitMenuOpen=false;\n",
    "release individual-part cache on compact transition",
)
replace_once(
    "src/lib/Library.svelte",
    "    activePaneId=compactPaneId;activatePane(compactPaneId);selectedId=null;selectedKind=null;\n",
    "    releaseInactivePanePartCaches(compactPaneId,previousPaneIds);\n    activePaneId=compactPaneId;activatePane(compactPaneId);selectedId=null;selectedKind=null;\n",
    "prune hidden pane prompt payloads after compact pane has been copied",
)

replace_once(
    "src/lib/Library.svelte",
    "      if(new URLSearchParams(window.location.search).get('openBulkImport')==='1')bulkImportOpen=true;",
    "      if(new URLSearchParams(window.location.search).get('openBulkImport')==='1')void openBulkImportPanel();",
    "lazy load requested initial bulk import",
)
replace_once(
    "src/lib/Library.svelte",
    "        subscribe('open-bulk-import',()=>{bulkImportOpen=true;void call<boolean>('consume_pending_bulk_import').catch(()=>false);}),",
    "        subscribe('open-bulk-import',()=>{void openBulkImportPanel();void call<boolean>('consume_pending_bulk_import').catch(()=>false);}),",
    "lazy load bulk import IPC route",
)
replace_once(
    "src/lib/Library.svelte",
    "      if(pending)bulkImportOpen=true;",
    "      if(pending)await openBulkImportPanel();",
    "lazy load pending bulk import",
)
replace_once(
    "src/lib/Library.svelte",
    'onclick={()=>bulkImportOpen=true} aria-label="一括追加"',
    'onclick={()=>void openBulkImportPanel()} aria-label="一括追加"',
    "lazy load bulk import button",
)
replace_once(
    "src/lib/Library.svelte",
    'onclick={()=>settingsOpen=true} aria-label="設定"',
    'onclick={()=>void openSettingsPanel()} aria-label="設定"',
    "lazy load library settings button",
)
replace_once(
    "src/lib/Library.svelte",
    '{#if bulkImportOpen}<BulkImportPanel {categories} onClose={()=>bulkImportOpen=false} onImported={(result: BulkImportResult)=>handleBulkImported(result)} />{/if}\n{#if settingsOpen}<SettingsPanel onClose={()=>settingsOpen=false} onExport={exportBackup} onImport={importBackup} onUndoRestore={undoLastBackupRestore} />{/if}',
    '{#if bulkImportOpen && BulkImportPanelView}<svelte:component this={BulkImportPanelView} {categories} onClose={()=>bulkImportOpen=false} onImported={(result: BulkImportResult)=>handleBulkImported(result)} />{/if}\n{#if settingsOpen && SettingsPanelView}<svelte:component this={SettingsPanelView} onClose={()=>settingsOpen=false} onExport={exportBackup} onImport={importBackup} onUndoRestore={undoLastBackupRestore} />{/if}',
    "render only loaded library modal chunks",
)

replace_once(
    "src/lib/Editor.svelte",
    "  import SettingsPanel from './SettingsPanel.svelte';\n",
    "",
    "remove eager editor settings import",
)
replace_once(
    "src/lib/Editor.svelte",
    "  let settingsOpen = false;\n",
    """  let settingsOpen = false;
  let SettingsPanelView: any = null;
  let settingsPanelLoadPromise: Promise<any> | null = null;
  async function openSettingsPanel() {
    try {
      if (!settingsPanelLoadPromise) settingsPanelLoadPromise = import('./SettingsPanel.svelte').then(module => module.default);
      SettingsPanelView = await settingsPanelLoadPromise;
      settingsOpen = true;
    } catch (error) {
      settingsPanelLoadPromise = null;
      notify('設定画面を読み込めませんでした: ' + String(error));
    }
  }
""",
    "lazy editor settings loader",
)
replace_once(
    "src/lib/Editor.svelte",
    'onclick={()=>settingsOpen=true} data-tooltip="設定を開く：ショートカット・入力欄の文字サイズ・バックアップ"',
    'onclick={()=>void openSettingsPanel()} data-tooltip="設定を開く：ショートカット・入力欄の文字サイズ・バックアップ"',
    "lazy load editor settings button",
)
replace_once(
    "src/lib/Editor.svelte",
    "{#if settingsOpen}<SettingsPanel editorWindowLabel={physicalWindowLabel} onClose={()=>settingsOpen=false} onExport={async()=>{try{if(!isNativeApp()){await call('export_backup',{});return;}const path=await save({defaultPath:'PromptStudio-backup.json',filters:[{name:'JSON Backup',extensions:['json']}]});if(path)await call('export_backup',{destination:path,uiState:captureRecoveryUiState()});notify('バックアップを書き出しました');}catch(e){notify(String(e));}}} onImport={async(sourcePath:string)=>{",
    "{#if settingsOpen && SettingsPanelView}<svelte:component this={SettingsPanelView} editorWindowLabel={physicalWindowLabel} onClose={()=>settingsOpen=false} onExport={async()=>{try{if(!isNativeApp()){await call('export_backup',{});return;}const path=await save({defaultPath:'PromptStudio-backup.json',filters:[{name:'JSON Backup',extensions:['json']}]});if(path)await call('export_backup',{destination:path,uiState:captureRecoveryUiState()});notify('バックアップを書き出しました');}catch(e){notify(String(e));}}} onImport={async(sourcePath:string)=>{",
    "render editor settings only after lazy load",
)

for rel in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    replace_once(rel, "0.3.254", "0.3.255", "visible version label")
for rel in ("package.json", "package-lock.json", "src-tauri/tauri.conf.json"):
    path = root / rel
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != "0.3.254":
        raise SystemExit(f"R291 {rel}: expected version 0.3.254, found {data.get('version')}")
    data["version"] = "0.3.255"
    if rel == "package-lock.json":
        packages = data.get("packages", {})
        if packages.get("", {}).get("version") != "0.3.254":
            raise SystemExit("R291 package-lock root package version mismatch")
        packages[""]["version"] = "0.3.255"
    if rel == "package.json":
        data.setdefault("scripts", {})["check:revision291-memory-cache-release-lazy-panels"] = "node scripts/check-revision291-memory-cache-release-lazy-panels.mjs"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")
replace_once("src-tauri/Cargo.toml", 'version = "0.3.254"', 'version = "0.3.255"', "Cargo package version")
cargo_lock = read("src-tauri/Cargo.lock")
cargo_lock, changed = re.subn(
    r'(\[\[package\]\]\nname = "prompt-studio"\nversion = ")0\.3\.254("\n)',
    r'\g<1>0.3.255\2', cargo_lock, count=1)
if changed != 1:
    raise SystemExit("R291 Cargo.lock app package version anchor mismatch")
write("src-tauri/Cargo.lock", cargo_lock)

migrated = 0
for path in (root / "scripts").glob("check-revision*.mjs"):
    old = path.read_text(encoding="utf-8")
    new = old.replace(r"0\\.3\\.254", r"0\\.3\\.255")
    new = new.replace(r"0\.3\.254", r"0\.3\.255")
    new = new.replace("0.3.254", "0.3.255")
    if new != old:
        path.write_text(new, encoding="utf-8", newline="")
        migrated += 1
if migrated < 80:
    raise SystemExit(f"R291 migrated unexpectedly few version contracts: {migrated}")

# The Library bulk-import button now lazily loads its existing panel. Migrate
# inherited source-contract checks from the old inline boolean toggle to the
# equivalent on-demand loader call; keep all original tests active.
bulk_handler_migrations = 0
old_bulk_handler = "onclick={()=>bulkImportOpen=true}"
new_bulk_handler = "onclick={()=>void openBulkImportPanel()}"
for path in (root / "scripts").glob("check-revision*.mjs"):
    old = path.read_text(encoding="utf-8")
    count = old.count(old_bulk_handler)
    if count:
        path.write_text(old.replace(old_bulk_handler, new_bulk_handler), encoding="utf-8", newline="")
        bulk_handler_migrations += count
if bulk_handler_migrations < 9:
    raise SystemExit(f"R291 migrated unexpectedly few lazy bulk-import contracts: {bulk_handler_migrations}")

check_script = r'''import assert from 'node:assert/strict';
import fs from 'node:fs';

const editor = fs.readFileSync('src/lib/Editor.svelte', 'utf8');
const library = fs.readFileSync('src/lib/Library.svelte', 'utf8');
const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8'));
const lock = JSON.parse(fs.readFileSync('package-lock.json', 'utf8'));
const tauri = JSON.parse(fs.readFileSync('src-tauri/tauri.conf.json', 'utf8'));

assert.equal(pkg.version, '0.3.255');
assert.equal(lock.version, '0.3.255');
assert.equal(lock.packages[''].version, '0.3.255');
assert.equal(tauri.version, '0.3.255');

assert.doesNotMatch(editor, /import\s+SettingsPanel\s+from\s+['"]\.\/SettingsPanel\.svelte['"]/);
assert.doesNotMatch(library, /import\s+SettingsPanel\s+from\s+['"]\.\/SettingsPanel\.svelte['"]/);
assert.doesNotMatch(library, /import\s+BulkImportPanel\s+from\s+['"]\.\/BulkImportPanel\.svelte['"]/);
assert.match(editor, /import\('\.\/SettingsPanel\.svelte'\)/);
assert.match(library, /import\('\.\/SettingsPanel\.svelte'\)/);
assert.match(library, /import\('\.\/BulkImportPanel\.svelte'\)/);
assert.match(editor, /svelte:component this=\{SettingsPanelView\}/);
assert.match(library, /svelte:component this=\{SettingsPanelView\}/);
assert.match(library, /svelte:component this=\{BulkImportPanelView\}/);

assert.match(library, /function releaseIndividualPartsCache\(\)[\s\S]*individualRequestRevision \+= 1;[\s\S]*individualParts = \[\];[\s\S]*individualCategories = \[\];/);
assert.match(library, /function openCollectionLibrary\(\)[\s\S]*showIndividualPartsLibrary=false;releaseIndividualPartsCache\(\)/);
assert.match(library, /async function enterCompactMode\(fromStartup=false\)[\s\S]*showIndividualPartsLibrary=false;releaseIndividualPartsCache\(\)/);
assert.match(library, /function releaseInactivePanePartCaches\(keepPaneId:number, previousPaneIds:number\[\]\)[\s\S]*panePartsById = \{ \[keepPaneId\]: retainedParts \};[\s\S]*panePartTotalsById = \{ \[keepPaneId\]: retainedTotal \};[\s\S]*revisions\[paneId\] = \(revisions\[paneId\] \?\? 0\) \+ 1;[\s\S]*parts = retainedParts;/);
assert.match(library, /persistLibraryPaneLayout\(\);[\s\S]{0,1800}releaseInactivePanePartCaches\(compactPaneId,previousPaneIds\)/,
  'the default layout must be persisted before hidden pane caches are discarded');
assert.match(library, /if\(pending\)await openBulkImportPanel\(\)/,
  'a pending import request must still open the lazily loaded panel');
assert.match(library, /list_individual_parts_page[\s\S]*limit:individualPageSize/,
  'the persistent individual-parts pagination route must remain unchanged');
assert.match(library, /list_parts_page[\s\S]*limit:panePartPageSize/,
  'the persistent collection pagination route must remain unchanged');
assert.match(library, /call<number>\('delete_parts_batch'/, 'existing collection-part deletion path must remain available');
assert.match(library, /call<number>\('delete_individual_parts_batch'/, 'existing individual-part deletion path must remain available');

console.log('Revision291 hidden-cache release and lazy modal loading contracts passed; inherited version contracts migrated:', MIGRATED_COUNT);
'''.replace("MIGRATED_COUNT", str(migrated))
write("scripts/check-revision291-memory-cache-release-lazy-panels.mjs", check_script)

write("scripts/verify-revision291-lazy-modal-chunks.mjs", r'''import assert from 'node:assert/strict';
import fs from 'node:fs';

const files = fs.readdirSync('dist/assets').filter(file => file.endsWith('.js'));
for (const view of ['SettingsPanel', 'BulkImportPanel']) {
  assert.ok(files.some(file => file.includes(view)), 'expected a separate lazy JS chunk for ' + view);
}
const joined = files.map(file => fs.readFileSync('dist/assets/' + file, 'utf8')).join('\n');
assert.match(joined, /import\(['"][^'"]*SettingsPanel[^'"]*\.js['"]\)/,
  'settings panel must be dynamically imported from a parent chunk');
assert.match(joined, /import\(['"][^'"]*BulkImportPanel[^'"]*\.js['"]\)/,
  'bulk import panel must be dynamically imported from a parent chunk');
console.log('Revision291 modal chunks verified: SettingsPanel and BulkImportPanel remain lazy-loaded.');
''')

write("docs/REVISION291_MEMORY_CACHE_RELEASE.md", """# Revision291 — release hidden content caches and defer unused modal modules

Date: 2026-12-26 JST

## Observed symptom
The user measured about 670 MB in Compact Library mode after R290 (down from about 700 MB). This is not considered resolved.

## Root causes addressed
1. When entering Compact mode after using Default mode, compactPaneFromSource copied the selected pane's current page into the compact pane, but arrays for all prior pane IDs could remain in panePartsById; the top-level compatibility parts array could also continue referencing an inactive pane's page. Compact startup previously avoided preloading all default panes, but this did not cover a runtime switch from a populated Default layout.
2. individualParts and individualCategories remain component state when the Individual Parts library is hidden. Scrolling could grow individualParts beyond its initial 100-row page; returning to collection/Compact view did not release it.
3. Library and Editor statically imported the 637-line SettingsPanel, and Library also statically imported BulkImportPanel/parser even when those dialogs were closed and never used.

## Changes
- Persist the normal pane layout before mode transition, copy the selected page into the compact pane, then release other pane result arrays/totals/loading flags and invalidate outstanding request revisions. Retain category/sort/search/layout metadata and the compact page; Default mode refreshes its visible panes from SQLite when restored.
- Release individual-part result/category arrays when switching away from that workspace or entering Compact mode. Increment request revision and cancel pending search timer so a late request cannot repopulate hidden caches. The next open re-queries the existing database and the saved search/category selections remain in memory.
- Convert SettingsPanel to a dynamic import in both Library and Editor; convert BulkImportPanel (and its parser dependency) to a dynamic import in Library. Preserve each existing open event, startup bulk-import intent, props and callbacks.
- Add source contracts to ensure the cache release is non-destructive and that settings/import dialogs remain dynamically loaded.

## Data safety and behavior
No SQLite rows, prompt text, tab-set names, categories, individual parts, sort choices, pane layout or scroll snapshot is deleted. The change releases only transient JS arrays that can be rehydrated from persistent data. In-flight requests are invalidated before they can repopulate a hidden view. Existing page size and continuation behavior remain unchanged.

## Verification
CI must run all inherited checks, the Revision291 cache/lazy-panel check, production build, route and modal chunk checks, Rust tests, Windows installer packaging, migration/restart smoke tests and release asset hash/size read-back. User-PC RAM must be measured with the same window count and Library data state. Do not claim a fixed RAM amount before the real comparison.
""")

write("docs/REVISION291_TEST_RESULTS.md", """# Revision291 test results

- Added scripts/check-revision291-memory-cache-release-lazy-panels.mjs.
- Added scripts/verify-revision291-lazy-modal-chunks.mjs.
- All inherited Revision203–290 checks remain required. No prior test is removed or skipped.
- CI confirms the transient cache release, lazy modal chunks, frontend/Rust build, migration/restart smoke tests and published installer integrity.
- The CI environment does not measure actual user-PC RAM.
""")

print(f"R291 patch applied; {migrated} inherited version-contract files migrated.")
