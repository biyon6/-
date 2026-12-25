from pathlib import Path
import sys
import re

root = Path(sys.argv[1]).resolve()

def read(rel: str) -> str:
    return (root / rel).read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    (root / rel).write_text(content, encoding="utf-8", newline="")

# The completed-mode cut shared an anchor with an adjacent, still-supported Negative-set
# deletion handler. Restore that unrelated handler rather than sacrificing existing CRUD.
path = "src/lib/Library.svelte"
s = read(path)
handler = """  async function deleteNegativeImmediately(item:PromptSet){
    try{await call('delete_negative_set',{setId:item.id});notify(`Negativeセット「${item.name}」を削除しました（Ctrl+Zで復元できます）`);}
    catch(error){notify(`Negativeセットを削除できませんでした: ${error}`);}
  }

"""
if "async function deleteNegativeImmediately(item:PromptSet)" not in s:
    anchor = "  async function deletePartImmediately(part:Part){"
    if s.count(anchor) != 1:
        raise SystemExit("Revision286 follow-up: expected one deletePartImmediately anchor")
    s = s.replace(anchor, handler + anchor, 1)
write(path, s)

# Removing the Completed save destination left an empty disjunction in the category
# refresh error guard. Preserve the remaining supported part-save dialog conditions.
path = "src/lib/Editor.svelte"
s = read(path)
old_candidates = ["saveDialog==='part-selection'||)) {", "saveDialog==='part-selection'||)){"]
new = "saveDialog==='part-selection')){"
malformed = next((candidate for candidate in old_candidates if candidate in s), None)
if malformed is not None:
    if s.count(malformed) != 1:
        raise SystemExit(f"Revision286 follow-up: malformed category guard count is {s.count(malformed)}")
    s = s.replace(malformed, new, 1)
elif new not in s:
    raise SystemExit("Revision286 follow-up: no recognized category-refresh guard found")
write(path, s)

# Make the Revision286 contract explicitly protect the independent Negative-set delete path.
path = "scripts/check-revision286-completed-removal.mjs"
s = read(path)
needle = "console.log('Revision286 completed-runtime removal, event-driven sync, legacy-data retention, and draft-exit-flush contract passed.');"
assertion = "assert.match(library, /async function deleteNegativeImmediately\\(item:PromptSet\\)/);\n"
if assertion not in s:
    if s.count(needle) != 1:
        raise SystemExit("Revision286 follow-up: regression-test insertion anchor missing")
    s = s.replace(needle, assertion + needle, 1)
write(path, s)

# Append a permanent root-cause/prevention note to the application handoff artifacts.
path = "docs/REVISION286_COMPLETED_REMOVAL.md"
s = read(path)
extra = """

## Follow-up correction found by production Svelte validation

- Root cause: the first feature-removal patch cut the Completed delete handler through the adjacent Negative-set delete handler because both shared the same function-range boundary. It also removed the Completed clause from a compact save-category condition but left an empty `||` operand.
- Correction: restore `deleteNegativeImmediately` unchanged for the supported Negative-set manager and close the category-refresh guard around only the remaining part-save dialog states.
- Prevention: a Revision286 regression assertion now explicitly requires the Negative-set delete handler; the Windows `svelte-check` remains a required release gate. Do not broaden function cuts across adjacent handlers or treat source-regex tests as a substitute for the compiler.
"""
if "## Follow-up correction found by production Svelte validation" not in s:
    s += extra
write(path, s)
print("Revision286 follow-up: restored Negative-set deletion, fixed category guard, and strengthened regression contract.")


# Reduce the long-lived JavaScript cache to the currently selected Positive and Negative
# tab sets. All nine sets remain in the persisted private-state JSON; only runtime snapshots
# for the active set are retained. This also avoids a second cloned object graph per window.
def edit(rel: str, replacements) -> None:
    target = root / rel
    text = target.read_text(encoding="utf-8")
    for before, after, expected_count in replacements:
        found = text.count(before)
        if found != expected_count:
            raise SystemExit(f"Revision286 active-tab cache: {rel}: expected {expected_count} match(es), found {found}: {before[:100]!r}")
        text = text.replace(before, after, expected_count)
    target.write_text(text, encoding="utf-8", newline="")

edit("src/lib/Editor.svelte", [
(
    "const durablePrivateEditorStateOverrides=new Map<string,PrivateEditorState>();",
    "const durablePrivateEditorStateOverrides=new Map<string,string>();",
    1
),
(
"""    durablePrivateEditorStateOverrides.set(label,clonePrivateEditorState(value));
    try{localStorage.setItem(privateEditorStorageKeyFor(label as PromptContentSlotLabel),normalizedRaw);}
    catch{/* The native app-data copy remains durable when WebView localStorage is full. */}""",
"""    try{localStorage.setItem(privateEditorStorageKeyFor(label as PromptContentSlotLabel),normalizedRaw);durablePrivateEditorStateOverrides.delete(label);}
    catch{/* Preserve only serialized fallback bytes when WebView localStorage is full. */durablePrivateEditorStateOverrides.set(label,normalizedRaw);}""",
1
),
(
"""    const overridden=durablePrivateEditorStateOverrides.get(label);
    if(overridden)return clonePrivateEditorState(overridden);
    try {
      const value=JSON.parse(localStorage.getItem(privateEditorStorageKeyFor(label))??'null');
      if(value&&typeof value==='object'&&!Array.isArray(value))return value as PrivateEditorState;
    }catch{/* The native durable copy is loaded asynchronously before startup restoration. */}
    return {};""",
"""    const overridden=durablePrivateEditorStateOverrides.get(label);
    if(overridden){
      try{const value=JSON.parse(overridden);if(value&&typeof value==='object'&&!Array.isArray(value))return value as PrivateEditorState;}
      catch{/* Fall back to the localStorage mirror if the serialized emergency copy is invalid. */}
      durablePrivateEditorStateOverrides.delete(label);
    }
    try {
      const value=JSON.parse(localStorage.getItem(privateEditorStorageKeyFor(label))??'null');
      if(value&&typeof value==='object'&&!Array.isArray(value))return value as PrivateEditorState;
    }catch{/* The native durable copy is loaded asynchronously before startup restoration. */}
    return {};""",
1
),
(
"""  function writePrivateEditorState(value: PrivateEditorState) {
    if(isDeletedContentSlotLabel(activeWindowLabel))return;
    durablePrivateEditorStateOverrides.set(activeWindowLabel,clonePrivateEditorState(value));
    try { localStorage.setItem(privateEditorStorageKey(), JSON.stringify(value)); }
    catch { /* The native app-data copy is written by the per-slot persistence command. */ }
  }""",
"""  function writePrivateEditorState(value: PrivateEditorState) {
    if(isDeletedContentSlotLabel(activeWindowLabel))return;
    const serialized=JSON.stringify(value);
    try { localStorage.setItem(privateEditorStorageKey(),serialized);durablePrivateEditorStateOverrides.delete(activeWindowLabel); }
    catch { /* Keep only serialized bytes if the WebView mirror is full; native persistence remains authoritative. */durablePrivateEditorStateOverrides.set(activeWindowLabel,serialized); }
  }""",
1
),
(
"""  function persistPromptTabSetState(snapshot:EditorTabsSetting){
    positivePromptTabSets[activePositivePromptTabSet-1]=cloneEditorTabsSetting(snapshot);
    negativePromptTabSets[activeNegativePromptTabSet-1]=cloneEditorTabsSetting(snapshot);
    const privateState=readPrivateEditorState();
    privateState.tabs=cloneEditorTabsSetting(snapshot);
    privateState.positivePromptTabSets=positivePromptTabSets.map(set=>set?cloneEditorTabsSetting(set):null);
    privateState.activePositivePromptTabSet=activePositivePromptTabSet;
    privateState.negativePromptTabSets=negativePromptTabSets.map(set=>set?cloneEditorTabsSetting(set):null);
    privateState.activeNegativePromptTabSet=activeNegativePromptTabSet;
    // One-time migration: stop writing the legacy shared tab-set keys.
    delete privateState.promptTabSets;
    delete privateState.activePromptTabSet;
    writePrivateEditorState(privateState);
  }""",
"""  function persistPromptTabSetState(snapshot:EditorTabsSetting){
    const privateState=readPrivateEditorState();
    const legacySets=Array.isArray(privateState.promptTabSets)?privateState.promptTabSets:[];
    const savedPositiveSets=normalizeStoredPromptTabSets(Array.isArray(privateState.positivePromptTabSets)?privateState.positivePromptTabSets:legacySets);
    const savedNegativeSets=normalizeStoredPromptTabSets(Array.isArray(privateState.negativePromptTabSets)?privateState.negativePromptTabSets:legacySets);
    // Durable state retains every tab set. Runtime arrays below retain only the active set.
    savedPositiveSets[activePositivePromptTabSet-1]=cloneEditorTabsSetting(snapshot);
    savedNegativeSets[activeNegativePromptTabSet-1]=cloneEditorTabsSetting(snapshot);
    privateState.tabs=cloneEditorTabsSetting(snapshot);
    privateState.positivePromptTabSets=savedPositiveSets;
    privateState.activePositivePromptTabSet=activePositivePromptTabSet;
    privateState.negativePromptTabSets=savedNegativeSets;
    privateState.activeNegativePromptTabSet=activeNegativePromptTabSet;
    delete privateState.promptTabSets;
    delete privateState.activePromptTabSet;
    writePrivateEditorState(privateState);
    positivePromptTabSets=cacheOnlySelectedTabSet(savedPositiveSets,activePositivePromptTabSet);
    negativePromptTabSets=cacheOnlySelectedTabSet(savedNegativeSets,activeNegativePromptTabSet);
  }""",
1
),
(
"""    await flushEditorTabsPersistNow();
    const savedSets=field==='positive'?positivePromptTabSets:negativePromptTabSets;
    const nextSnapshot=savedSets[nextSet-1]?cloneEditorTabsSetting(savedSets[nextSet-1] as EditorTabsSetting):createEmptyPromptTabSet(nextSet);
    savedSets[nextSet-1]=cloneEditorTabsSetting(nextSnapshot);
    if(field==='positive'){
      activePositivePromptTabSet=nextSet;""",
"""    await flushEditorTabsPersistNow();
    const privateState=readPrivateEditorState();
    const legacySets=Array.isArray(privateState.promptTabSets)?privateState.promptTabSets:[];
    const allSavedSets=normalizeStoredPromptTabSets(field==='positive'
      ?(Array.isArray(privateState.positivePromptTabSets)?privateState.positivePromptTabSets:legacySets)
      :(Array.isArray(privateState.negativePromptTabSets)?privateState.negativePromptTabSets:legacySets));
    const nextSnapshot=allSavedSets[nextSet-1]?cloneEditorTabsSetting(allSavedSets[nextSet-1] as EditorTabsSetting):createEmptyPromptTabSet(nextSet);
    allSavedSets[nextSet-1]=cloneEditorTabsSetting(nextSnapshot);
    if(field==='positive'){
      activePositivePromptTabSet=nextSet;
      positivePromptTabSets=cacheOnlySelectedTabSet(allSavedSets,nextSet);""",
1
),
(
"""    }else{
      activeNegativePromptTabSet=nextSet;
      selectedNegativePromptTabIds=[];""",
"""    }else{
      activeNegativePromptTabSet=nextSet;
      negativePromptTabSets=cacheOnlySelectedTabSet(allSavedSets,nextSet);
      selectedNegativePromptTabIds=[];""",
1
),
(
"""      positivePromptTabSets=Array.from({length:9},(_,index)=>isStoredEditorTabsSetting(storedPositiveSets[index])?cloneEditorTabsSetting(storedPositiveSets[index] as EditorTabsSetting):null);
      negativePromptTabSets=Array.from({length:9},(_,index)=>isStoredEditorTabsSetting(storedNegativeSets[index])?cloneEditorTabsSetting(storedNegativeSets[index] as EditorTabsSetting):null);
      const legacyActive=normalizePromptTabSetNumber(privateState.activePromptTabSet);
      activePositivePromptTabSet=normalizePromptTabSetNumber(privateState.activePositivePromptTabSet??legacyActive);
      activeNegativePromptTabSet=normalizePromptTabSetNumber(privateState.activeNegativePromptTabSet??legacyActive);
      const selectedPositiveSet=positivePromptTabSets[activePositivePromptTabSet-1];
      const selectedNegativeSet=negativePromptTabSets[activeNegativePromptTabSet-1];""",
"""      const loadedPositiveSets=normalizeStoredPromptTabSets(storedPositiveSets);
      const loadedNegativeSets=normalizeStoredPromptTabSets(storedNegativeSets);
      const legacyActive=normalizePromptTabSetNumber(privateState.activePromptTabSet);
      activePositivePromptTabSet=normalizePromptTabSetNumber(privateState.activePositivePromptTabSet??legacyActive);
      activeNegativePromptTabSet=normalizePromptTabSetNumber(privateState.activeNegativePromptTabSet??legacyActive);
      const selectedPositiveSet=loadedPositiveSets[activePositivePromptTabSet-1];
      const selectedNegativeSet=loadedNegativeSets[activeNegativePromptTabSet-1];
      positivePromptTabSets=cacheOnlySelectedTabSet(loadedPositiveSets,activePositivePromptTabSet);
      negativePromptTabSets=cacheOnlySelectedTabSet(loadedNegativeSets,activeNegativePromptTabSet);""",
1
),
(
"""          positivePromptTabSets=Array.from({length:9},(_,index)=>isStoredEditorTabsSetting(storedPositiveSets[index])?cloneEditorTabsSetting(storedPositiveSets[index] as EditorTabsSetting):null);
          negativePromptTabSets=Array.from({length:9},(_,index)=>isStoredEditorTabsSetting(storedNegativeSets[index])?cloneEditorTabsSetting(storedNegativeSets[index] as EditorTabsSetting):null);
          const legacyActive=normalizePromptTabSetNumber(restoredPrivateState.activePromptTabSet);
          activePositivePromptTabSet=normalizePromptTabSetNumber(restoredPrivateState.activePositivePromptTabSet??legacyActive);
          activeNegativePromptTabSet=normalizePromptTabSetNumber(restoredPrivateState.activeNegativePromptTabSet??legacyActive);""",
"""          const loadedPositiveSets=normalizeStoredPromptTabSets(storedPositiveSets);
          const loadedNegativeSets=normalizeStoredPromptTabSets(storedNegativeSets);
          const legacyActive=normalizePromptTabSetNumber(restoredPrivateState.activePromptTabSet);
          activePositivePromptTabSet=normalizePromptTabSetNumber(restoredPrivateState.activePositivePromptTabSet??legacyActive);
          activeNegativePromptTabSet=normalizePromptTabSetNumber(restoredPrivateState.activeNegativePromptTabSet??legacyActive);
          positivePromptTabSets=cacheOnlySelectedTabSet(loadedPositiveSets,activePositivePromptTabSet);
          negativePromptTabSets=cacheOnlySelectedTabSet(loadedNegativeSets,activeNegativePromptTabSet);""",
1
),
(
"""      writePrivateEditorState(next);
      positivePromptTabSets=normalizeStoredPromptTabSets(next.positivePromptTabSets);
      negativePromptTabSets=normalizeStoredPromptTabSets(next.negativePromptTabSets);
      activePositivePromptTabSet=next.activePositivePromptTabSet;
      activeNegativePromptTabSet=next.activeNegativePromptTabSet;""",
"""      writePrivateEditorState(next);
      activePositivePromptTabSet=next.activePositivePromptTabSet;
      activeNegativePromptTabSet=next.activeNegativePromptTabSet;
      positivePromptTabSets=cacheOnlySelectedTabSet(next.positivePromptTabSets,activePositivePromptTabSet);
      negativePromptTabSets=cacheOnlySelectedTabSet(next.negativePromptTabSets,activeNegativePromptTabSet);""",
1
),
(
"""  function normalizeStoredPromptTabSets(value:unknown):Array<EditorTabsSetting|null>{
    const source=Array.isArray(value)?value:[];
    return Array.from({length:9},(_,index)=>isStoredEditorTabsSetting(source[index])?cloneEditorTabsSetting(source[index] as EditorTabsSetting):null);
  }""",
"""  function normalizeStoredPromptTabSets(value:unknown):Array<EditorTabsSetting|null>{
    const source=Array.isArray(value)?value:[];
    return Array.from({length:9},(_,index)=>isStoredEditorTabsSetting(source[index])?cloneEditorTabsSetting(source[index] as EditorTabsSetting):null);
  }
  function cacheOnlySelectedTabSet(value:unknown,selectedNumber:number):Array<EditorTabsSetting|null>{
    const source=Array.isArray(value)?value:[];
    const selected=normalizePromptTabSetNumber(selectedNumber);
    return Array.from({length:9},(_,index)=>index===selected-1&&isStoredEditorTabsSetting(source[index])?cloneEditorTabsSetting(source[index] as EditorTabsSetting):null);
  }""",
1
)
])

# Strengthen the existing Revision286 test without weakening or removing any earlier assertion.
path = "scripts/check-revision286-completed-removal.mjs"
s = read(path)
needle = "assert.match(library, /async function deleteNegativeImmediately\\(item:PromptSet\\)/);"
cache_assertions = """
assert.match(editor, /const durablePrivateEditorStateOverrides=new Map<string,string>\\(\\)/, 'emergency state fallback must not retain a second object graph');
assert.match(editor, /function cacheOnlySelectedTabSet\\(value:unknown,selectedNumber:number\\)/, 'active-set-only cache helper must exist');
assert.match(editor, /privateState\\.positivePromptTabSets=savedPositiveSets/, 'all Positive sets remain persisted');
assert.match(editor, /privateState\\.negativePromptTabSets=savedNegativeSets/, 'all Negative sets remain persisted');
assert.match(editor, /positivePromptTabSets=cacheOnlySelectedTabSet\\(savedPositiveSets,activePositivePromptTabSet\\)/, 'Positive runtime cache only retains the selected set');
assert.match(editor, /negativePromptTabSets=cacheOnlySelectedTabSet\\(savedNegativeSets,activeNegativePromptTabSet\\)/, 'Negative runtime cache only retains the selected set');
assert.match(editor, /const allSavedSets=normalizeStoredPromptTabSets\\(field==='positive'/, 'set switching loads a non-cached set from durable state on demand');
assert.match(editor, /positivePromptTabSets=cacheOnlySelectedTabSet\\(loadedPositiveSets,activePositivePromptTabSet\\)/, 'startup limits Positive cache to its selected set');
assert.match(editor, /negativePromptTabSets=cacheOnlySelectedTabSet\\(loadedNegativeSets,activeNegativePromptTabSet\\)/, 'startup limits Negative cache to its selected set');"""
if "cacheOnlySelectedTabSet" not in s:
    if s.count(needle) != 1: raise SystemExit("R286 test insertion anchor missing")
    s = s.replace(needle, needle + "\n" + cache_assertions, 1)
write("scripts/check-revision286-completed-removal.mjs", s)

# Keep the root cause and prevention notes with the source patch that applies this cache change.
path = "docs/REVISION286_COMPLETED_REMOVAL.md"
s = read(path)
extra = """

## Active tab-set memory cache bound

- Root cause: each Editor component retained cloned snapshots for all nine Positive and all nine Negative tab sets in long-lived JavaScript arrays. The durable private-state override Map also held a second parsed object graph of the full state, duplicating the serialized localStorage copy. This creates an avoidable in-memory cache of tab sets not currently selected.
- Change: persist all nine sets unchanged to the existing private-state JSON; long-lived runtime arrays now retain only the selected Positive set and the selected Negative set. Switching sets reads the durable snapshot, loads the chosen set, and trims runtime arrays back to the active entry. The serialized emergency override Map is used only as a string fallback when the localStorage mirror cannot be written, instead of keeping a second cloned object.
- Data protection: no SQLite record or saved tab-set JSON is deleted or filtered. All old/unselected sets remain in the serialized durable state and backup-compatible shape. The existing save/flush path runs before the in-memory cache is replaced. Copy/Undo/Redo/import restore paths rebuild the active cache from the full saved snapshot.
- Regression coverage: the existing Revision286 test now explicitly checks selected-set-only runtime caches, persistent full set arrays, on-demand switch, and the existing exit draft-flush wait. The Windows Svelte production build and every inherited regression test remain required gates.
- Limitation: this bounds JavaScript tab-set cache retention but does not prove process RSS is below 300 MiB. Mini can still retain its currently rendered Editor state; full WebView suspension remains a separate lifecycle change requiring careful GUI tests.
"""
if "## Active tab-set memory cache bound" not in s: s += extra
write(path, s)
print("Revision286 follow-up: active-set-only cache + serialized fallback + regression contract.")


# Preserve the ordinary draft read command. The Completed-function range removal accidentally
# swallowed this adjacent command, which is still required by every Editor's regular startup.
path = "src-tauri/src/lib.rs"
s = read(path)
draft_reader = """#[tauri::command]
fn get_draft(state: State<'_, AppState>) -> Result<Draft, String> {
    let conn = state.db.lock().map_err(|e| e.to_string())?;
    get_draft_conn(&conn)
}

"""
if not re.search(r"(?m)^fn get_draft\s*\(", s):
    anchor = "#[tauri::command]\nfn save_draft("
    if s.count(anchor) != 1:
        raise SystemExit("Revision286 follow-up: expected one save_draft command insertion anchor")
    s = s.replace(anchor, draft_reader + anchor, 1)
write(path, s)

# The completed branch was removed from this kind match. Keep the match exhaustive and fail closed.
old_negative_arm = """            "negative" => {
                let prompt=entry.prompt.as_deref().unwrap_or("").trim();
                if prompt.is_empty() { skipped+=1; continue; }
                if skip_duplicates && !known.insert(prompt.to_string()) { skipped+=1; continue; }
                tx.execute("INSERT INTO negative_sets(id,name,prompt,updated_at) VALUES(?1,?2,?3,?4)", params![format!("neg_{}",Uuid::new_v4().simple()),name,prompt,ts]).map_err(|e|e.to_string())?;
                imported+=1;
            }
        }
    }"""
new_negative_arm = """            "negative" => {
                let prompt=entry.prompt.as_deref().unwrap_or("").trim();
                if prompt.is_empty() { skipped+=1; continue; }
                if skip_duplicates && !known.insert(prompt.to_string()) { skipped+=1; continue; }
                tx.execute("INSERT INTO negative_sets(id,name,prompt,updated_at) VALUES(?1,?2,?3,?4)", params![format!("neg_{}",Uuid::new_v4().simple()),name,prompt,ts]).map_err(|e|e.to_string())?;
                imported+=1;
            }
            _ => return Err("未対応の一括登録先です".into()),
        }
    }"""
if old_negative_arm in s:
    s = s.replace(old_negative_arm, new_negative_arm, 1)
elif new_negative_arm not in s:
    raise SystemExit("Revision286 follow-up: bulk_import_prompts exhaustive-match anchor missing")
write(path, s)

# Strengthen the same R286 regression test for the preserved ordinary draft read command and
# the fail-closed fallback in the remaining bulk-import kinds.
path = "scripts/check-revision286-completed-removal.mjs"
s = read(path)
test_anchor = "assert.match(library, /async function deleteNegativeImmediately\\(item:PromptSet\\)/);"
rust_assertions = """
assert.match(rust, /fn get_draft\\(state: State<'_, AppState>\\)/, 'ordinary draft-load IPC must remain');
assert.match(rust, /"negative" => \\{[\\s\\S]*?_ => return Err\\("未対応の一括登録先です"\\.into\\(\\)\\)/, 'remaining bulk import match must be exhaustive and fail closed');
"""
if "ordinary draft-load IPC must remain" not in s:
    if s.count(test_anchor) != 1:
        raise SystemExit("Revision286 follow-up: Rust regression test anchor missing")
    s = s.replace(test_anchor, test_anchor + "\n" + rust_assertions, 1)
write(path, s)

# Record the Rust compiler-discovered regressions and prevention steps in the same implementation log.
path = "docs/REVISION286_COMPLETED_REMOVAL.md"
s = read(path)
extra = """

## Rust compile correction discovered after the frontend passed

- Root cause: the range-based Completed command removal also deleted the adjacent `get_draft` Tauri command, still required for regular Editor startup. Removing the Completed arm from `bulk_import_prompts` also left a Rust `match kind.as_str()` non-exhaustive.
- Correction: restore `get_draft` as a normal DB read command, and add a fail-closed `_ => Err("未対応の一括登録先です")` arm to the remaining parts/negative/collection bulk import route.
- Prevention: the Revision286 contract test now requires the normal draft-load command and exhaustive fail-closed bulk-import match. A successful Svelte check is not enough; Rust tests are a separate mandatory gate before packaging.
"""
if "## Rust compile correction discovered after the frontend passed" not in s: s += extra
write(path, s)
print("Revision286 follow-up: restored ordinary draft-load IPC and exhaustive bulk-import match.")


# Update earlier regression contracts that previously required all nine tab sets in the
# long-lived runtime arrays. The new contract keeps complete arrays in durable JSON and caches
# only the selected set in memory; this is a design change, not a reduction in backup coverage.
path = "scripts/check-revision243-backup-tabset-authority.mjs"
s = read(path)
replacements = [
    ("  'positivePromptTabSets=Array.from({length:9}',", "  'const loadedPositiveSets=normalizeStoredPromptTabSets(storedPositiveSets)',\n  'const loadedNegativeSets=normalizeStoredPromptTabSets(storedNegativeSets)',\n  'positivePromptTabSets=cacheOnlySelectedTabSet(loadedPositiveSets,activePositivePromptTabSet)',\n  'negativePromptTabSets=cacheOnlySelectedTabSet(loadedNegativeSets,activeNegativePromptTabSet)',", 1),
    ("assert.ok(handler.indexOf('positivePromptTabSets=Array.from({length:9}')<restoreAt,", "assert.ok(handler.indexOf('positivePromptTabSets=cacheOnlySelectedTabSet(loadedPositiveSets,activePositivePromptTabSet)')<restoreAt,", 1),
    ("assert.ok(handler.indexOf('negativePromptTabSets=Array.from({length:9}')<restoreAt,", "assert.ok(handler.indexOf('negativePromptTabSets=cacheOnlySelectedTabSet(loadedNegativeSets,activeNegativePromptTabSet)')<restoreAt,", 1),
    ("assert.ok(editor.includes('positivePromptTabSets[activePositivePromptTabSet-1]=cloneEditorTabsSetting(snapshot)'));", "assert.ok(editor.includes('savedPositiveSets[activePositivePromptTabSet-1]=cloneEditorTabsSetting(snapshot)'));", 1),
    ("assert.ok(editor.includes('negativePromptTabSets[activeNegativePromptTabSet-1]=cloneEditorTabsSetting(snapshot)'));", "assert.ok(editor.includes('savedNegativeSets[activeNegativePromptTabSet-1]=cloneEditorTabsSetting(snapshot)'));", 1),
    ("  'negativePromptTabSets=Array.from({length:9}',", "  'negativePromptTabSets=cacheOnlySelectedTabSet(loadedNegativeSets,activeNegativePromptTabSet)',", 1)
]
edit(path, replacements)

path = "scripts/check-revision244-durable-editor-state.mjs"
s = read(path)
old = "assert.ok(editor.includes('const durablePrivateEditorStateOverrides=new Map<string,PrivateEditorState>()'));"
new = "assert.ok(editor.includes('const durablePrivateEditorStateOverrides=new Map<string,string>()'), 'serialized fallback avoids a second full private-state object graph');"
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Revision286 cache follow-up: Revision244 durable override assertion anchor missing")
if "function cacheOnlySelectedTabSet(value:unknown,selectedNumber:number)" not in s:
    marker = "assert.ok(editor.includes('function primePrivateEditorStateFromSerialized('));"
    if s.count(marker) != 1: raise SystemExit("Revision286 cache follow-up: Revision244 cache assertion anchor missing")
    s = s.replace(marker, marker + "\nassert.ok(editor.includes('function cacheOnlySelectedTabSet(value:unknown,selectedNumber:number)'), 'inactive sets are loaded from durable JSON on demand');", 1)
write(path, s)
print("Revision286 follow-up: R243/R244 tests now verify durable all-set preservation and active-only runtime caching.")


# Remove stale wording from the normal-draft close path. Completed autosave no longer exists;
# keep the same wait/flush safety for regular drafts and never weaken the close guard.
path = "src/lib/Editor.svelte"
s = read(path)
old_message = "if(!saved)notify('完成品の自動保存を完了できませんでした。追加入力ウィンドウのローカル下書きは保存済みです。');"
new_message = "if(!saved)notify('追加入力ウィンドウの下書き保存の完了を確認できませんでした。ローカル下書きは保存済みです。');"
if old_message in s:
    if s.count(old_message) != 1: raise SystemExit("Revision286: stale completed-autosave notification appeared more than once")
    s = s.replace(old_message, new_message, 1)
elif new_message not in s:
    raise SystemExit("Revision286: expected regular-draft close notification anchor was not found")
old_comment = "      // Closing always flushes the debounced local draft write and any completed-record\n      // autosave. Individual close"
new_comment = "      // Closing always flushes the debounced local draft write and waits for regular\n      // in-flight draft persistence. Individual close"
if old_comment in s:
    if s.count(old_comment) != 1: raise SystemExit("Revision286: stale completed-autosave comment appeared more than once")
    s = s.replace(old_comment, new_comment, 1)
elif new_comment not in s:
    raise SystemExit("Revision286: expected close-comment anchor was not found")
write(path, s)

# Guard against reintroducing completed autosave terminology in the remaining normal-draft path.
path = "scripts/check-revision286-completed-removal.mjs"
s = read(path)
msg_assert = "assert.ok(!editor.includes('完成品の自動保存'), 'normal draft close path must not reference removed completed autosave');"
if msg_assert not in s:
    marker = "console.log('Revision286 completed-runtime removal, event-driven sync, legacy-data retention, and draft-exit-flush contract passed.');"
    if s.count(marker) != 1: raise SystemExit("Revision286: completion audit test output anchor missing")
    s = s.replace(marker, msg_assert + "\n" + marker, 1)
write(path, s)
print("Revision286 follow-up: align active-set cache regression contract and remove stale completed-autosave wording.")
