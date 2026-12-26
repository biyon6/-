from pathlib import Path
import json, sys

root = Path(sys.argv[1]).resolve()

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def write(rel, value):
    (root / rel).write_text(value, encoding="utf-8", newline="")

def replace_once(source, old, new, label):
    n = source.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected one anchor, found {n}")
    return source.replace(old, new, 1)

# Older/current copies can legitimately differ in length. Do not guess recency from length.
p = "src/lib/Editor.svelte"
s = read(p)
old = """        const localScore=privateEditorStateContentScore(localState);
        const durableScore=privateEditorStateContentScore(durableState);
        let preferLocal=true;
        if(localRevision>0&&durableRevision>0&&localRevision!==durableRevision)preferLocal=localRevision>durableRevision;
        else if(localRevision>0&&durableRevision===0)preferLocal=true;
        else if(durableRevision>0&&localRevision===0)preferLocal=false;
        else if(localScore===0&&durableScore>0)preferLocal=false;
        else if(durableScore===0&&localScore>0)preferLocal=true;
"""
new = """        // Content length is not evidence of recency. Compare revisions only;
        // for legacy conflicts, prefer the synchronous local mirror after archiving both copies.
        let preferLocal=true;
        if(localRevision>0&&durableRevision>0&&localRevision!==durableRevision)preferLocal=localRevision>durableRevision;
        else if(durableRevision>0&&localRevision===0)preferLocal=false;
"""
s = replace_once(s, old, new, "snapshot winner selection")
start = s.find("  function privateEditorStateContentScore(value:PrivateEditorState|null):number{")
end = s.find("  function privateEditorStateHasSelectedSetDivergence", start)
if start < 0 or end < 0 or end <= start:
    raise SystemExit("R289: content score helper boundary mismatch")
s = s[:start] + s[end:]

anchor = """  async function hydratePrivateEditorStateFromDurableStore(label:PromptContentSlotLabel):Promise<void>{
"""
queue = """  const privateEditorStateWriteQueues=new Map<string,Promise<void>>();
  function queuePrivateEditorStateSave(label:string,privateStateJson:string,force=false):Promise<void>{
    const previous=privateEditorStateWriteQueues.get(label)??Promise.resolve();
    const queued=previous.catch(()=>undefined).then(async()=>{
      await call('save_editor_private_state',{contentWindowLabel:label,privateStateJson,force});
    });
    privateEditorStateWriteQueues.set(label,queued);
    void queued.finally(()=>{if(privateEditorStateWriteQueues.get(label)===queued)privateEditorStateWriteQueues.delete(label);}).catch(()=>undefined);
    return queued;
  }

"""
s = replace_once(s, anchor, queue + anchor, "per-slot save queue insertion")
s = replace_once(s,
"""    if(hadImportedTitles&&titlesRestored)delete (value as PrivateEditorState & {_importedPromptTabSetTitleState?:Record<string,string>})._importedPromptTabSetTitleState;
    const normalizedRaw=JSON.stringify(value);
""",
"""    if(hadImportedTitles&&titlesRestored){
      delete (value as PrivateEditorState & {_importedPromptTabSetTitleState?:Record<string,string>})._importedPromptTabSetTitleState;
      value._stateRevision=Math.max(Date.now(),privateEditorStateRevision(value)+1);
    }
    const normalizedRaw=JSON.stringify(value);
""", "imported metadata revision")
s = replace_once(s,
    "void call('save_editor_private_state',{contentWindowLabel:label,privateStateJson:normalizedRaw}).catch(error=>",
    "void queuePrivateEditorStateSave(label,normalizedRaw).catch(error=>", "queue imported metadata save")
s = replace_once(s,
    "try{await call('save_editor_private_state',{contentWindowLabel:label,privateStateJson:normalizedRaw});}",
    "try{await queuePrivateEditorStateSave(label,normalizedRaw);}", "queue hydration write")
s = replace_once(s,
    "return call('save_editor_private_state',{contentWindowLabel:activeWindowLabel,privateStateJson:privateStateJson!}).then(()=>undefined);",
    "return queuePrivateEditorStateSave(activeWindowLabel,privateStateJson!).then(()=>undefined);", "queue additional-slot write")
s = replace_once(s,
    "await call('save_editor_private_state',{contentWindowLabel:activeWindowLabel,privateStateJson});",
    "await queuePrivateEditorStateSave(activeWindowLabel,privateStateJson);", "queue normal editor write")
s = replace_once(s,
    "await call('save_editor_private_state',{contentWindowLabel:activeWindowLabel,privateStateJson:privateState});",
    "await queuePrivateEditorStateSave(activeWindowLabel,JSON.stringify(readPrivateEditorState()),true);", "queue explicit restore write")
write(p, s)

# Native side rejects stale/ambiguous versioned saves and archives both candidates before erroring.
p = "src-tauri/src/lib.rs"
s = read(p)
anchor = """fn private_editor_state_path(data_dir: &Path, label: &str) -> PathBuf {
    data_dir.join("editor-private-state").join(format!("{label}.json"))
}
"""
helper = """fn private_editor_state_path(data_dir: &Path, label: &str) -> PathBuf {
    data_dir.join("editor-private-state").join(format!("{label}.json"))
}

fn private_editor_state_revision(body: &str) -> Option<u64> {
    serde_json::from_str::<serde_json::Value>(body).ok()?
        .get("_stateRevision")?.as_u64()
}

fn private_editor_state_write_is_stale(current_body: &str, incoming_body: &str) -> bool {
    let (Ok(current), Ok(incoming)) = (
        serde_json::from_str::<serde_json::Value>(current_body),
        serde_json::from_str::<serde_json::Value>(incoming_body),
    ) else { return false; };
    if current == incoming { return false; }
    match (
        private_editor_state_revision(current_body),
        private_editor_state_revision(incoming_body),
    ) {
        (Some(current_revision), Some(incoming_revision)) => incoming_revision <= current_revision,
        (Some(_), None) => true,
        _ => false,
    }
}
"""
s = replace_once(s, anchor, helper, "native revision guard insertion")
s = replace_once(s,
"""fn save_editor_private_state(
    state: State<'_, AppState>,
    content_window_label: String,
    private_state_json: String,
) -> Result<(), String> {
""",
"""fn save_editor_private_state(
    state: State<'_, AppState>,
    content_window_label: String,
    private_state_json: String,
    force: Option<bool>,
) -> Result<(), String> {
""", "native save signature")
s = replace_once(s,
"""    let directory = state.data_dir.join("editor-private-state");
    fs::create_dir_all(&directory).map_err(|error| format!("入力ウィンドウの保存先を作成できません: {error}"))?;
    write_file_atomically(&private_editor_state_path(&state.data_dir, &content_window_label), &private_state_json)
}

#[cfg(test)]
mod editor_private_state_conflict_backup_tests {
""",
"""    let directory = state.data_dir.join("editor-private-state");
    fs::create_dir_all(&directory).map_err(|error| format!("入力ウィンドウの保存先を作成できません: {error}"))?;
    let path = private_editor_state_path(&state.data_dir, &content_window_label);
    if force != Some(true) {
        match fs::read_to_string(&path) {
            Ok(current_body) if valid_private_editor_state_json(&current_body)
                && private_editor_state_write_is_stale(&current_body, &private_state_json) => {
                let recovery_path = write_editor_private_state_conflict_backup(
                    &state.data_dir, &content_window_label, &private_state_json, &current_body,
                )?;
                return Err(format!("古い入力状態の保存を拒否しました。上書きせず両方を保全しました: {recovery_path}"));
            }
            Ok(_) => {}
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
            Err(error) => return Err(format!("入力ウィンドウ {content_window_label} の保存状態を確認できません: {error}")),
        }
    }
    write_file_atomically(&path, &private_state_json)
}

#[cfg(test)]
mod private_editor_state_revision_guard_tests {
    use super::{private_editor_state_revision, private_editor_state_write_is_stale};

    #[test]
    fn stale_writes_are_rejected_without_reclassifying_by_length() {
        let current = r#"{"_stateRevision":20,"tabs":{"positive":[{"id":"p","text":"newer"}],"negative":[]}}"#;
        let stale = r#"{"_stateRevision":19,"tabs":{"positive":[{"id":"p","text":"older"}],"negative":[]}}"#;
        let equal_revision_conflict = r#"{"_stateRevision":20,"tabs":{"positive":[{"id":"p","text":"different"}],"negative":[]}}"#;
        let legacy = r#"{"tabs":{"positive":[{"id":"p","text":"legacy"}],"negative":[]}}"#;
        let newer = r#"{"_stateRevision":21,"tabs":{"positive":[{"id":"p","text":"newest"}],"negative":[]}}"#;
        assert_eq!(private_editor_state_revision(current), Some(20));
        assert!(private_editor_state_write_is_stale(current, stale));
        assert!(private_editor_state_write_is_stale(current, equal_revision_conflict));
        assert!(private_editor_state_write_is_stale(current, legacy));
        assert!(!private_editor_state_write_is_stale(current, newer));
        assert!(!private_editor_state_write_is_stale(current, current));
    }
}

#[cfg(test)]
mod editor_private_state_conflict_backup_tests {
""", "native stale-write guard and unit test")
write(p, s)

# Tighten test coverage and correct R288's regression contract to preserve the + button's original position.
p = "scripts/check-revision289-input-layout-selection-data-guard.mjs"
s = read(p)
s = replace_once(s,
"""assert.match(editor, /privateEditorStateHasSelectedSetDivergence/);
assert.match(editor, /base\\.positive=mergeRestoredTabArray\\(currentPositive,selected\\.positive\\)/);
""",
"""assert.match(editor, /privateEditorStateHasSelectedSetDivergence/);
assert.doesNotMatch(editor, /privateEditorStateContentScore/, 'content length is not a recency marker');
assert.match(editor, /function queuePrivateEditorStateSave\\(/, 'durable writes are serialized per content slot');
assert.match(editor, /queuePrivateEditorStateSave\\(activeWindowLabel,privateStateJson!\\)/);
assert.match(rust, /fn private_editor_state_revision\\(/);
assert.match(rust, /fn private_editor_state_write_is_stale\\(/);
assert.match(rust, /private_editor_state_write_is_stale\\(&current_body, &private_state_json\\)/);
assert.match(rust, /force: Option<bool>/);
assert.match(rust, /mod private_editor_state_revision_guard_tests/);
assert.match(editor, /base\\.positive=mergeRestoredTabArray\\(currentPositive,selected\\.positive\\)/);
""", "R289 safety regression assertions")
write(p, s)

p = "scripts/check-revision288-input-tab-layout.mjs"
s = read(p)
s = replace_once(s,
"""assert.match(groupRule, /flex:\\s*1\\s+1\\s+0%\\s*!important/,
  'tab control groups must flex into the remaining heading width');""",
"""assert.match(groupRule, /flex:\\s*0\\s+1\\s+auto\\s*!important/,
  'the tab group remains content-sized so + stays beside the last tab');
assert.match(groupRule, /width:\\s*auto\\s*!important/);
assert.match(groupRule, /max-width:\\s*calc\\(100%\\s*-\\s*190px\\)\\s*!important/);""", "R288 tab group sizing")
s = replace_once(s,
"""assert.match(stripRule, /overflow-x:\\s*auto\\s*!important/,
  'tab lists must remain horizontally scrollable when the window is narrow or many tabs exist');""",
"""assert.match(stripRule, /flex:\\s*0\\s+1\\s+auto\\s*!important/);
assert.match(stripRule, /width:\\s*max-content\\s*!important/);
assert.match(stripRule, /max-width:\\s*calc\\(100%\\s*-\\s*40px\\)\\s*!important/);
assert.match(css, /\\.prompt-tab-strip\\s*\\{[^}]*overflow-x:\\s*auto/s);""", "R288 strip sizing")
s = replace_once(s,
"""assert.match(css, /@media\\s*\\(max-width:\\s*850px\\)[\\s\\S]*?\\.field-heading\\s*>\\s*\\.field-actions\\s*>\\s*button:not\\(\\.tab-set-selector-button\\)\\s*\\{[^}]*width:\\s*24px\\s*!important/s,
  'input action buttons must compact before tab space collapses in smaller windows');""",
"""assert.match(css, /@media\\s*\\(max-width:\\s*700px\\)\\s*\\{[\\s\\S]*?\\.field-heading\\s+\\{\\s*flex-wrap:\\s*nowrap\\s*!important/s,
  'narrow input headings stay in one horizontal row');""", "R288 narrow layout")
write(p, s)

# Register the R289 regression file: the prior workflow expected 107 checks but only ran 106.
path = "package.json"
package = json.loads(read(path))
scripts = package.setdefault("scripts", {})
key = "check:revision289-input-layout-selection-data-guard"
command = "node scripts/check-revision289-input-layout-selection-data-guard.mjs"
if key in scripts and scripts[key] != command:
    raise SystemExit("R289 regression script key exists with a different command")
scripts[key] = command
write(path, json.dumps(package, ensure_ascii=False, indent=2) + "\n")

# Preserve the implementation and verification record in the app's own source docs.
for rel, heading, body in [
    ("docs/REVISION289_INPUT_UI_AND_DATA_SAFETY.md", "### Follow-up: queued and stale-write protection", """
- Durable writes are serialized per logical content slot within each Editor WebView.
- Rust rejects stale versioned writes and preserves both incoming/current snapshots in a unique recovery bundle; explicit restore is the only path that bypasses the guard.
- Conflict resolution no longer uses text length as a recency proxy. When revisions cannot be compared, the local synchronous mirror wins after both copies are archived.
- The R288 tab contract checks intrinsic tab sizing so the + button stays beside the tab strip.
"""),
    ("docs/REVISION289_TEST_RESULTS.md", "### Safety/UI follow-up", """
- Added per-slot serialized durable writes and native stale-version rejection with non-destructive recovery bundles.
- Removed the length-based tie-breaker for divergent input snapshots.
- Updated R288 and R289 regression contracts and registered the R289 check in package.json.
- CI must pass all 107 regression checks, frontend, Rust tests, installer and migration/restart smoke tests. Manual desktop GUI acceptance remains separate.
""")
]:
    doc = read(rel)
    if heading not in doc:
        write(rel, doc + "\n\n" + heading + "\n" + body.strip() + "\n")

print("R289 follow-up applied: serialized saves, stale-write protection, corrected tab contract, and registered regression test.")
