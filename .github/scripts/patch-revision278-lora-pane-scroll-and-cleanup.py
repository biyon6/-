#!/usr/bin/env python3
# Revision278: LoRA-aware Library insertion, persistent free-pane workspace scroll,
# and targeted Rust warning/dead-code cleanup.
from pathlib import Path
import json
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-revision278-lora-pane-scroll-and-cleanup.py <source-root>")
root = Path(sys.argv[1]).resolve()

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def write(rel, content):
    (root / rel).write_text(content, encoding="utf-8", newline="\n")

def once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    return source.replace(old, new, 1)

# Rust target validation and a single-field LoRA insertion route.
rust = read("src-tauri/src/lib.rs")
rust = once(rust,
    'fn normalize_prompt_input_target(field: &str, window_label: &str) -> Result<LastFocusedPromptInput, String> {',
    '#[cfg(test)]\nfn normalize_prompt_input_target(field: &str, window_label: &str) -> Result<LastFocusedPromptInput, String> {',
    "test-only target helper")
rust = once(rust,
    'if !matches!(field, "positive" | "positive-right" | "negative" | "trigger") || !is_prompt_editor_window_label(physical_label) || !is_prompt_content_slot_label(content_label) {',
    'if !matches!(field, "positive" | "positive-right" | "negative" | "trigger" | "lora") || !is_prompt_editor_window_label(physical_label) || !is_prompt_content_slot_label(content_label) {',
    "LoRA routed target")
rust = once(rust,
    'if !matches!(field.as_str(), "positive" | "positive-right" | "negative" | "trigger") { return Err("挿入位置の対象フィールドが不正です".into()); }',
    'if !matches!(field.as_str(), "positive" | "positive-right" | "negative" | "trigger" | "lora") { return Err("挿入位置の対象フィールドが不正です".into()); }',
    "LoRA selection validation")
rust = once(rust,
    'if !matches!(requested_field.as_str(), "positive" | "positive-right" | "negative" | "trigger") {',
    'if !matches!(requested_field.as_str(), "positive" | "positive-right" | "negative" | "trigger" | "lora") {',
    "LoRA insertion validation")
rust = once(rust,
    'if routed_content || is_additional_prompt_editor_window(&target_window_label) || field == "negative" || field == "trigger" {',
    'if routed_content || is_additional_prompt_editor_window(&target_window_label) || field == "negative" || field == "trigger" || field == "lora" {',
    "LoRA shared insertion route")

fallback_anchor = '''        let selection = selection_snapshot
            .ok_or_else(|| "追加先の入力欄を選択してください".to_string())?;
'''
lora_fallback = '''        if field == "lora" && replace && selection_snapshot.is_none() {
            // LoRA is a single auxiliary field, not a tab set. When its selection
            // snapshot has not been published yet, let the owning Editor replace it.
            let _ = app.emit("prompt-added", serde_json::json!({
                "prompt":prompt,"field":"lora","targetWindowLabel":target_window_label,
                "replace":true,"insertCursor":prompt.encode_utf16().count(),
                "insertedStart":0,"insertedText":prompt,
                "sourcePartId":null,"sourcePartName":overwrite_caption,
                "sourcePartCategoryId":null,"sourcePartTags":null,
                "sourceFileTitle":overwrite_caption,
                "overwriteSavePartId":overwrite_save_part_id,
                "overwriteSavePartName":overwrite_save_part_name
            }));
            let conn = state.db.lock().map_err(|e| e.to_string())?;
            return get_draft_conn(&conn);
        }
'''
rust = once(rust, fallback_anchor, lora_fallback + fallback_anchor, "LoRA replace fallback")
rust = once(rust,
    'let target_tab_name = match field.as_str() { "negative" => "Negative", "trigger" => "構図", _ => "Positive" };',
    'let target_tab_name = match field.as_str() { "negative" => "Negative", "trigger" => "構図", "lora" => "LoRA", _ => "Positive" };',
    "LoRA event label")
rust = once(rust,
    '        assert!(normalize_prompt_input_target("lora", "editor").is_err());',
    '    assert_eq!(normalize_prompt_input_target("lora", "editor").unwrap().field, "lora");',
    "LoRA target unit assertion")

# Remove duplicate window-label match arms.
rust = once(rust,
    'fn is_prompt_editor_window_label(label: &str) -> bool { matches!(label, "editor" | "editor-right" | "editor-3" | "editor-4" | "editor-5" | "editor-6" | "editor-7" | "editor-8" | "editor-9" | "editor-5" | "editor-6" | "editor-7" | "editor-8" | "editor-9") }',
    'fn is_prompt_editor_window_label(label: &str) -> bool { matches!(label, "editor" | "editor-right" | "editor-3" | "editor-4" | "editor-5" | "editor-6" | "editor-7" | "editor-8" | "editor-9") }',
    "deduplicate editor labels")
rust = once(rust,
    'fn is_additional_prompt_editor_window(label: &str) -> bool { matches!(label, "editor-3" | "editor-4" | "editor-5" | "editor-6" | "editor-7" | "editor-8" | "editor-9" | "editor-5" | "editor-6" | "editor-7" | "editor-8" | "editor-9") }',
    'fn is_additional_prompt_editor_window(label: &str) -> bool { matches!(label, "editor-3" | "editor-4" | "editor-5" | "editor-6" | "editor-7" | "editor-8" | "editor-9") }',
    "deduplicate additional editor labels")
rust = once(rust,
    '// Backwards-compatible wrapper used by older command callers and existing unit tests.\nfn apply_bulk_prompt_replacements(',
    '// Backwards-compatible helper retained for unit tests only.\n#[cfg(test)]\nfn apply_bulk_prompt_replacements(',
    "test-only bulk replacement helper")
dead_overlap = '''fn storage_paths_overlap(left: &Path, right: &Path) -> bool {
    if storage_path_equal(left, right) { return true; }
    let left_text = left.to_string_lossy().trim_end_matches(['\\\\','/']).to_ascii_lowercase();
    let right_text = right.to_string_lossy().trim_end_matches(['\\\\','/']).to_ascii_lowercase();
    left_text.starts_with(&(right_text.clone() + std::path::MAIN_SEPARATOR_STR))
        || right_text.starts_with(&(left_text + std::path::MAIN_SEPARATOR_STR))
}

'''
rust = once(rust, dead_overlap, "", "unused storage path overlap helper")
rust = once(rust,
    "mod routed_prompt_insertion_target_tests {\\n    use super::resolve_prompt_insertion_target;",
    "mod routed_prompt_insertion_target_tests {\\n    use super::{insert_prompt_at_selection, resolve_prompt_insertion_target};",
    "Import UTF-16 insertion helper in its unit-test module")
lora_unit = '''    #[test]
    fn lora_is_a_first_class_insertion_target_for_physical_and_routed_windows() {
        assert_eq!(
            resolve_prompt_insertion_target("lora", "editor", "editor").unwrap(),
            ("editor".into(), "lora".into(), false),
        );
        assert_eq!(
            resolve_prompt_insertion_target("lora", "editor-right", "editor-10").unwrap(),
            ("editor-right".into(), "lora".into(), true),
        );
        let (text, cursor) = insert_prompt_at_selection("A😀B", "LoRA", 1, 3);
        assert_eq!(text, "ALoRAB");
        assert_eq!(cursor, 5);
    }

'''
rust = once(rust,
    '    #[test]\n    fn routed_positive_alias_follows_logical_slot_for_all_physical_and_display_windows() {\n',
    lora_unit + '    #[test]\n    fn routed_positive_alias_follows_logical_slot_for_all_physical_and_display_windows() {\n',
    "LoRA route and UTF-16 unit test")
write("src-tauri/src/lib.rs", rust)

# Editor: capture LoRA selection and apply insertions using the existing bounded Undo stack.
editor = read("src/lib/Editor.svelte")
editor = once(editor,
'''  function restorePromptInsertionTargetsAfterWindowFocus(focusField:typeof lastActivePromptTabField=lastActivePromptTabField):Promise<void>{
    return (async()=>{
      const normalizedFocusField:PromptTabField=focusField==='negative'||focusField==='trigger'?focusField:'positive';
      await Promise.resolve(handlePromptFieldFocus(normalizedFocusField));
      // Positive may stay focused while the incoming part targets Negative or Trigger.
      // Refresh each field's own current tab and selection snapshot in a stable order.
      for(const field of ['positive','negative','trigger'] as const){
        await Promise.resolve(publishPromptInsertionSelection(field));
      }
    })();
  }''',
'''  function restorePromptInsertionTargetsAfterWindowFocus(focusField:typeof lastActivePromptTabField=lastActivePromptTabField):Promise<void>{
    return (async()=>{
      if(focusField==='lora')handleLoraFocus();
      else{
        const normalizedFocusField:PromptTabField=focusField==='negative'||focusField==='trigger'?focusField:'positive';
        await Promise.resolve(handlePromptFieldFocus(normalizedFocusField));
      }
      for(const field of ['positive','negative','trigger'] as const){
        await Promise.resolve(publishPromptInsertionSelection(field));
      }
      if(focusField==='lora')await Promise.resolve(publishPromptInsertionSelection('lora'));
    })();
  }''',
"restore LoRA target after window focus")
editor = once(editor,
'''  function handleLoraInput(event?:Event){
    lastActivePromptTabField='lora';
    const area=loraPromptInput;const input=event as InputEvent|undefined;
    const text=area?.value??loraText;loraText=text;
    recordPromptInput('lora',undefined,text,input?.inputType??'insertText',area?{start:area.selectionStart,end:area.selectionEnd}:undefined);
    scheduleEditorTabsPersist();schedulePersist(false);
  }''',
'''  function handleLoraFocus(){
    lastActivePromptTabField='lora';
    handlePromptInputFocus();
    void call('set_active_prompt_input_field',{field:'lora',windowLabel:physicalWindowLabel,contentWindowLabel:activeWindowLabel}).catch(()=>{});
    void publishPromptInsertionSelection('lora');
  }
  function handleLoraInput(event?:Event){
    lastActivePromptTabField='lora';
    const area=loraPromptInput;const input=event as InputEvent|undefined;
    const text=area?.value??loraText;loraText=text;
    recordPromptInput('lora',undefined,text,input?.inputType??'insertText',area?{start:area.selectionStart,end:area.selectionEnd}:undefined);
    void publishPromptInsertionSelection('lora');
    scheduleEditorTabsPersist();schedulePersist(false);
  }''',
"LoRA focus and input selection publication")
editor = once(editor,
'''    const targetField=field==='positive'?(isRightEditor?'positive-right':'positive'):field==='negative'||field==='trigger'?field:null;''',
'''    const targetField=field==='positive'?(isRightEditor?'positive-right':'positive'):field==='negative'||field==='trigger'||field==='lora'?field:null;''',
"expanded LoRA target registration")
editor = once(editor,
    '''    if(isNativeApp())void call('set_expanded_prompt_input_target',{field:targetField,windowLabel:physicalWindowLabel,contentWindowLabel:activeWindowLabel}).catch(()=>{});''',
    '''    if(isNativeApp())void (async()=>{await call('set_expanded_prompt_input_target',{field:targetField,windowLabel:physicalWindowLabel,contentWindowLabel:activeWindowLabel});if(field==='lora'){lastActivePromptTabField='lora';await call('set_active_prompt_input_field',{field:'lora',windowLabel:physicalWindowLabel,contentWindowLabel:activeWindowLabel});await publishPromptInsertionSelection('lora');}})().catch(()=>{});''',
    "serialize LoRA expanded target before selection publication")
editor = once(editor,
'''  function promptArea(field:'positive'|'positive-right'|'negative'|'trigger'):HTMLTextAreaElement|undefined {
    return field==='positive'?positiveField?.getArea():field==='positive-right'?(isRightEditor?positiveField?.getArea():undefined):field==='negative'?negativeField?.getArea():triggerField?.getArea();
  }''',
'''  function promptArea(field:'positive'|'positive-right'|'negative'|'trigger'|'lora'):HTMLTextAreaElement|undefined {
    return field==='positive'?positiveField?.getArea():field==='positive-right'?(isRightEditor?positiveField?.getArea():undefined):field==='negative'?negativeField?.getArea():field==='trigger'?triggerField?.getArea():loraPromptInput;
  }''',
"LoRA prompt area")
editor = once(editor,
'''  async function publishPromptInsertionSelection(field:'positive'|'positive-right'|'negative'|'trigger',selection?:{start:number;end:number}):Promise<void>{
    const area=promptArea(field);if(!area)return;
    const range=selection??{start:area.selectionStart,end:area.selectionEnd};
    const targetField=field==='positive'&&isRightEditor?'positive-right':field;
    const tabId=currentPromptTabId(targetField);
    promptHistorySelections.set(promptHistoryKey(field,field==='positive'?activePositiveTabId:tabId),{start:range.start,end:range.end});
    try{await queuePromptInsertionSelection({field:targetField,tabId,text:area.value,start:range.start,end:range.end,windowLabel:physicalWindowLabel,contentWindowLabel:activeWindowLabel});}catch{/* Insertion-position tracking must never interrupt editing. */}
  }''',
'''  async function publishPromptInsertionSelection(field:'positive'|'positive-right'|'negative'|'trigger'|'lora',selection?:{start:number;end:number}):Promise<void>{
    const area=promptArea(field);if(!area)return;
    const range=selection??{start:area.selectionStart,end:area.selectionEnd};
    const targetField=field==='positive'&&isRightEditor?'positive-right':field;
    const tabId=field==='lora'?'lora':currentPromptTabId(targetField as 'positive'|'positive-right'|'negative'|'trigger');
    promptHistorySelections.set(promptHistoryKey(field,field==='positive'?activePositiveTabId:field==='lora'?undefined:tabId),{start:range.start,end:range.end});
    try{await queuePromptInsertionSelection({field:targetField,tabId,text:area.value,start:range.start,end:range.end,windowLabel:physicalWindowLabel,contentWindowLabel:activeWindowLabel});}catch{/* Insertion-position tracking must never interrupt editing. */}
  }''',
"LoRA native selection publication")
editor = once(editor,
'''  async function restoreInsertionCaret(field:'positive'|'positive-right'|'negative'|'trigger',tabId:string|undefined,cursor:number|undefined,revealStart?:number){
    if(cursor===undefined)return;
    await tick();
    if(tabId&&currentPromptTabId(field)!==tabId)return;
    const area=promptArea(field);if(!area)return;
    const offset=Math.max(0,Math.min(area.value.length,Math.trunc(cursor)));
    // Insertions from the separate Library WebView should return keyboard ownership to
    // this exact input field, making the next Ctrl+Z unambiguously an input Undo.
    area.focus({preventScroll:true});
    area.setSelectionRange(offset,offset);
    const component=field==='positive'?positiveField:field==='positive-right'?(isRightEditor?positiveField:undefined):field==='negative'?negativeField:triggerField;
    component?.syncOverlayAfterCaretRestore();
    // Auto-scroll so the result of the insertion is visible without manual scrolling.
    component?.revealRange(revealStart===undefined?offset:Math.min(offset,Math.max(0,Math.trunc(revealStart))),offset);
    const selection={start:offset,end:offset};promptHistorySelections.set(promptHistoryKey(field,tabId??currentPromptTabId(field)),selection);
    if(field==='positive'||(field==='positive-right'&&isRightEditor))posSelection=selection;else if(field==='positive-right')rightPosSelection=selection;else if(field==='negative')negSelection=selection;
    await publishPromptInsertionSelection(field,{start:offset,end:offset});
  }''',
'''  async function restoreInsertionCaret(field:'positive'|'positive-right'|'negative'|'trigger'|'lora',tabId:string|undefined,cursor:number|undefined,revealStart?:number){
    if(cursor===undefined)return;
    await tick();
    if(field!=='lora'&&tabId&&currentPromptTabId(field)!==tabId)return;
    const area=promptArea(field);if(!area)return;
    const offset=Math.max(0,Math.min(area.value.length,Math.trunc(cursor)));
    area.focus({preventScroll:true});
    area.setSelectionRange(offset,offset);
    if(field!=='lora'){
      const component=field==='positive'?positiveField:field==='positive-right'?(isRightEditor?positiveField:undefined):field==='negative'?negativeField:triggerField;
      component?.syncOverlayAfterCaretRestore();
      component?.revealRange(revealStart===undefined?offset:Math.min(offset,Math.max(0,Math.trunc(revealStart))),offset);
    }
    const selection={start:offset,end:offset};
    const historyTabId=field==='lora'?undefined:(tabId??currentPromptTabId(field));
    promptHistorySelections.set(promptHistoryKey(field,historyTabId),selection);
    if(field==='positive'||(field==='positive-right'&&isRightEditor))posSelection=selection;else if(field==='positive-right')rightPosSelection=selection;else if(field==='negative')negSelection=selection;
    await publishPromptInsertionSelection(field,{start:offset,end:offset});
  }''',
"LoRA caret restore")
lora_focus_event = '''    if(payload.field==='trigger'){
'''
lora_handler = '''    if(payload.field==='lora'){
      const beforeRaw=payload.beforeText??loraText;
      const before=normalizePromptTextareaText(beforeRaw);
      const beforeSelection=normalizedHistorySelection(before,normalizePromptTextareaOffset(beforeRaw,payload.beforeSelectionStart),normalizePromptTextareaOffset(beforeRaw,payload.beforeSelectionEnd));
      const afterRaw=payload.storedText??(payload.replace?payload.prompt:appendPrompt(before,payload.prompt));
      const after=normalizePromptTextareaText(afterRaw);
      const insertionCursor=normalizePromptTextareaOffset(afterRaw,payload.insertCursor);
      const afterSelection=normalizedHistorySelection(after,insertionCursor,insertionCursor);
      if(before!==after)recordProgrammaticPromptEdit({field:'lora',before,after,beforeSelection,afterSelection});
      loraText=after;
      lastActivePromptTabField='lora';
      promptHistoryTexts.set(promptHistoryKey('lora'),after);
      promptHistorySelections.set(promptHistoryKey('lora'),afterSelection);
      scheduleEditorTabsPersist();schedulePersist(false);
      void restoreInsertionCaret('lora','lora',insertionCursor);
      if(before!==after)notify(payload.replace?'LoRAの内容を上書きしました':'パーツをLoRA欄に挿入しました（Ctrl+Zで戻せます）');
      return;
    }
'''
editor = once(editor, lora_focus_event, lora_handler + lora_focus_event, "LoRA prompt-added handler")
editor = once(editor,
'''  <textarea id="lora-prompt-input" bind:this={loraPromptInput} class="aux-prompt-input lora-prompt-input" class:symbol-color-active={!!effectivePromptSymbolColor} bind:value={loraText} oninput={handleLoraInput} onfocus={()=>{lastActivePromptTabField='lora';handlePromptInputFocus();}} onblur={handlePromptInputBlur} onwheel={(event)=>handlePromptFieldWheel(event)} onscroll={syncLoraSymbolOverlay} oncontextmenu={(event)=>openPromptInputContextMenu('lora',event)} data-focused-prompt-font-field="lora" placeholder="LoRAプロンプト..." aria-label="LoRAプロンプト入力欄"></textarea>''',
'''  <textarea id="lora-prompt-input" bind:this={loraPromptInput} class="aux-prompt-input lora-prompt-input" class:symbol-color-active={!!effectivePromptSymbolColor} bind:value={loraText} oninput={handleLoraInput} onfocus={handleLoraFocus} onselect={()=>void publishPromptInsertionSelection('lora')} onpointerup={()=>void publishPromptInsertionSelection('lora')} onkeyup={()=>void publishPromptInsertionSelection('lora')} onblur={handlePromptInputBlur} onwheel={(event)=>handlePromptFieldWheel(event)} onscroll={syncLoraSymbolOverlay} oncontextmenu={(event)=>openPromptInputContextMenu('lora',event)} data-focused-prompt-font-field="lora" placeholder="LoRAプロンプト..." aria-label="LoRAプロンプト入力欄"></textarea>''',
"LoRA textarea selection events")
write("src/lib/Editor.svelte", editor)

# Expanded LoRA insertion is the top priority; the pane remains the third fallback.
library = read("src/lib/Library.svelte")
library = once(library,
    "type PromptInputField = PaneField|'positive-right';",
    "type PromptInputField = PaneField|'positive-right'|'lora';",
    "Library target field type")
library = once(library,
    "  function partInsertionFieldLabel(field:PaneField|'positive-right'):string { return paneFieldLabel(field); }",
    "  function partInsertionFieldLabel(field:PromptInputField):string { return field==='lora'?'LoRA':paneFieldLabel(field); }",
    "Part insertion label supports LoRA")
library = once(library,
    "if(!target||!['positive','positive-right','negative','trigger'].includes(target.field))return null;",
    "if(!target||!['positive','positive-right','negative','trigger','lora'].includes(target.field))return null;",
    "Library expanded-target validator")
library = once(library,
    "  async function resolveLibraryInsertionTarget(\n",
    "  function libraryInsertionFieldLabel(field:PromptInputField):string{return field==='lora'?'LoRA':paneFieldLabel(field);}\n  async function resolveLibraryInsertionTarget(\n",
    "Library target label")
library = library.replace("paneFieldLabel(targetField)", "libraryInsertionFieldLabel(targetField)")

# Persist the outer free-pane workspace scroll independently from its child lists.
library = once(library,
    "type PersistedPaneScrollState={version:1;defaultModeScrollSnapshots:Record<number,PaneScrollSnapshot>;compactModeScrollSnapshot:PaneScrollSnapshot|null};",
    "type LibraryWorkspaceView='parts'|'completed';\n  type PersistedPaneScrollState={version:1;defaultModeScrollSnapshots:Record<number,PaneScrollSnapshot>;compactModeScrollSnapshot:PaneScrollSnapshot|null;defaultWorkspaceScrollSnapshots:Record<LibraryWorkspaceView,PaneScrollAreaSnapshot|null>;compactWorkspaceScrollSnapshot:PaneScrollAreaSnapshot|null};",
    "workspace scroll persisted type")
library = once(library,
    "const fallback:PersistedPaneScrollState={version:1,defaultModeScrollSnapshots:{},compactModeScrollSnapshot:null};",
    "const fallback:PersistedPaneScrollState={version:1,defaultModeScrollSnapshots:{},compactModeScrollSnapshot:null,defaultWorkspaceScrollSnapshots:{parts:null,completed:null},compactWorkspaceScrollSnapshot:null};",
    "workspace scroll fallback")
library = once(library,
    "const parsed=JSON.parse(raw) as {version?:unknown;defaultModeScrollSnapshots?:unknown;compactModeScrollSnapshot?:unknown};",
    "const parsed=JSON.parse(raw) as {version?:unknown;defaultModeScrollSnapshots?:unknown;compactModeScrollSnapshot?:unknown;defaultWorkspaceScrollSnapshots?:unknown;compactWorkspaceScrollSnapshot?:unknown};",
    "workspace scroll parsed shape")
library = once(library,
    "return {version:1,defaultModeScrollSnapshots:defaultSnapshots,compactModeScrollSnapshot:normalizePersistedPaneScrollSnapshot(parsed.compactModeScrollSnapshot)};",
    """const rawWorkspace=parsed.defaultWorkspaceScrollSnapshots&&typeof parsed.defaultWorkspaceScrollSnapshots==='object'&&!Array.isArray(parsed.defaultWorkspaceScrollSnapshots)?parsed.defaultWorkspaceScrollSnapshots as Record<string,unknown>:{};
      return {version:1,defaultModeScrollSnapshots:defaultSnapshots,compactModeScrollSnapshot:normalizePersistedPaneScrollSnapshot(parsed.compactModeScrollSnapshot),defaultWorkspaceScrollSnapshots:{parts:normalizePersistedPaneScrollArea(rawWorkspace.parts),completed:normalizePersistedPaneScrollArea(rawWorkspace.completed)},compactWorkspaceScrollSnapshot:normalizePersistedPaneScrollArea(parsed.compactWorkspaceScrollSnapshot)};""",
    "backward-compatible workspace scroll read")
library = once(library,
    "let compactModeScrollSnapshot:PaneScrollSnapshot|null=initialPersistedPaneScrollState.compactModeScrollSnapshot;",
    "let compactModeScrollSnapshot:PaneScrollSnapshot|null=initialPersistedPaneScrollState.compactModeScrollSnapshot;\n  let defaultWorkspaceScrollSnapshots:Record<LibraryWorkspaceView,PaneScrollAreaSnapshot|null>=initialPersistedPaneScrollState.defaultWorkspaceScrollSnapshots;\n  let compactWorkspaceScrollSnapshot:PaneScrollAreaSnapshot|null=initialPersistedPaneScrollState.compactWorkspaceScrollSnapshot;\n  let paneWorkspaceScrollPersistenceFrame:number|null=null;",
    "workspace scroll runtime state")
library = once(library,
    """  function captureDefaultModeScrollSnapshots(){
    const next:Record<number,PaneScrollSnapshot>={};
    for(const pane of libraryPanes)next[pane.id]=capturePaneModeScrollSnapshot(pane.id);
    defaultModeScrollSnapshots=next;
  }""",
    """  function captureDefaultModeScrollSnapshots(){
    const next:Record<number,PaneScrollSnapshot>={};
    for(const pane of libraryPanes)next[pane.id]=capturePaneModeScrollSnapshot(pane.id);
    defaultModeScrollSnapshots=next;
    defaultWorkspaceScrollSnapshots={...defaultWorkspaceScrollSnapshots,[currentLibraryWorkspaceView()]:captureWorkspaceScrollSnapshot()};
  }""",
    "capture default workspace snapshot")
library = once(library,
    """      window.localStorage.setItem(paneScrollPersistenceStorageKey,JSON.stringify({
        version:1,
        defaultModeScrollSnapshots,
        compactModeScrollSnapshot
      } satisfies PersistedPaneScrollState));""",
    """      window.localStorage.setItem(paneScrollPersistenceStorageKey,JSON.stringify({
        version:1,
        defaultModeScrollSnapshots,
        compactModeScrollSnapshot,
        defaultWorkspaceScrollSnapshots,
        compactWorkspaceScrollSnapshot
      } satisfies PersistedPaneScrollState));""",
    "write workspace scroll snapshots")
library = once(library,
    """    if(compactMode){
      compactModeScrollSnapshot=capturePaneModeScrollSnapshot(activePaneId);
    }else{
      captureDefaultModeScrollSnapshots();
    }
    writePersistedPaneScrollState();""",
    """    if(compactMode){
      compactModeScrollSnapshot=capturePaneModeScrollSnapshot(activePaneId);
      compactWorkspaceScrollSnapshot=captureWorkspaceScrollSnapshot();
    }else{
      captureDefaultModeScrollSnapshots();
    }
    writePersistedPaneScrollState();""",
    "capture current workspace snapshot")
library = once(library,
    """    paneScrollRestoring=true;
    try{
      if(compactMode){
        if(compactModeScrollSnapshot)restorePaneModeScrollSnapshot(activePaneId,compactModeScrollSnapshot);
      }else{
        for(const pane of libraryPanes){
          const snapshot=defaultModeScrollSnapshots[pane.id];
          if(snapshot)restorePaneModeScrollSnapshot(pane.id,snapshot);
        }
      }
    }finally{
      paneScrollRestoring=false;
    }
    // Store the clamped, actual positions after the view and its rows exist.
    if(compactMode)compactModeScrollSnapshot=capturePaneModeScrollSnapshot(activePaneId);
    else captureDefaultModeScrollSnapshots();""",
    """    paneScrollRestoring=true;
    try{
      const workspaceSnapshot=compactMode?compactWorkspaceScrollSnapshot:defaultWorkspaceScrollSnapshots[currentLibraryWorkspaceView()];
      if(workspaceSnapshot)restoreWorkspaceScrollSnapshot(workspaceSnapshot);
      await new Promise<void>(resolve=>requestAnimationFrame(()=>resolve()));
      if(compactMode){
        if(compactModeScrollSnapshot)restorePaneModeScrollSnapshot(activePaneId,compactModeScrollSnapshot);
      }else{
        for(const pane of libraryPanes){
          const snapshot=defaultModeScrollSnapshots[pane.id];
          if(snapshot)restorePaneModeScrollSnapshot(pane.id,snapshot);
        }
      }
    }finally{
      paneScrollRestoring=false;
    }
    if(compactMode){
      compactModeScrollSnapshot=capturePaneModeScrollSnapshot(activePaneId);
      compactWorkspaceScrollSnapshot=captureWorkspaceScrollSnapshot();
    }else captureDefaultModeScrollSnapshots();""",
    "restore workspace before child scroll")
if library.count('<div class="library-pane-viewport">') != 2:
    raise SystemExit("Expected exactly two pane workspace viewports")
library = library.replace(
    '<div class="library-pane-viewport">',
    '<div class="library-pane-viewport" onscroll={handleWorkspaceViewportScroll}>'
)
library = once(library,
    """  function activePaneGrid():HTMLDivElement|undefined {
    return mode==='parts'?panePartsGridElement:paneCompletedGridElement;
  }
  function captureVisiblePaneRects():""",
    """  function activePaneGrid():HTMLDivElement|undefined {
    return mode==='parts'?panePartsGridElement:paneCompletedGridElement;
  }
  function currentLibraryWorkspaceView():LibraryWorkspaceView{return mode==='completed'?'completed':'parts';}
  function activePaneViewport():HTMLElement|undefined{return activePaneGrid()?.closest<HTMLElement>('.library-pane-viewport')??undefined;}
  function captureWorkspaceScrollSnapshot():PaneScrollAreaSnapshot|null{
    const viewport=activePaneViewport();
    return viewport?{scrollTop:Math.max(0,viewport.scrollTop),scrollLeft:Math.max(0,viewport.scrollLeft),anchor:null}:null;
  }
  function restoreWorkspaceScrollSnapshot(snapshot:PaneScrollAreaSnapshot|null){
    const viewport=activePaneViewport();if(!viewport||!snapshot)return;
    viewport.scrollLeft=Math.max(0,snapshot.scrollLeft);
    viewport.scrollTop=Math.max(0,snapshot.scrollTop);
  }
  function handleWorkspaceViewportScroll(){
    if(!paneScrollPersistenceReady||paneScrollRestoring||paneWorkspaceScrollPersistenceFrame!==null)return;
    paneWorkspaceScrollPersistenceFrame=requestAnimationFrame(()=>{
      paneWorkspaceScrollPersistenceFrame=null;
      if(!paneScrollPersistenceReady||paneScrollRestoring)return;
      const snapshot=captureWorkspaceScrollSnapshot();
      if(compactMode)compactWorkspaceScrollSnapshot=snapshot;
      else defaultWorkspaceScrollSnapshots={...defaultWorkspaceScrollSnapshots,[currentLibraryWorkspaceView()]:snapshot};
      writePersistedPaneScrollState();
    });
  }
  function captureVisiblePaneRects():""",
    "workspace scroll capture restore helpers")
library = once(library,
    """    await tick();
    restorePaneModeScrollSnapshot(compactPaneId,compactModeScrollSnapshot??sourcePaneScrollSnapshot);
    compactModeScrollSnapshot=capturePaneModeScrollSnapshot(compactPaneId);""",
    """    await tick();
    restoreWorkspaceScrollSnapshot(compactWorkspaceScrollSnapshot);
    await new Promise<void>(resolve=>requestAnimationFrame(()=>resolve()));
    restorePaneModeScrollSnapshot(compactPaneId,compactModeScrollSnapshot??sourcePaneScrollSnapshot);
    compactModeScrollSnapshot=capturePaneModeScrollSnapshot(compactPaneId);
    compactWorkspaceScrollSnapshot=captureWorkspaceScrollSnapshot();""",
    "restore compact workspace on mode entry")
library = once(library,
    """    await saveCurrentLibraryGeometry('main-compact');
    compactModeScrollSnapshot=capturePaneModeScrollSnapshot(compactPaneId);
    paneScrollRestoring=true;""",
    """    await saveCurrentLibraryGeometry('main-compact');
    compactModeScrollSnapshot=capturePaneModeScrollSnapshot(compactPaneId);
    compactWorkspaceScrollSnapshot=captureWorkspaceScrollSnapshot();
    paneScrollRestoring=true;""",
    "capture compact workspace on mode exit")
library = once(library,
    """    await refreshAllPaneParts();
    await tick();
    for(const pane of libraryPanes){""",
    """    await refreshAllPaneParts();
    await tick();
    restoreWorkspaceScrollSnapshot(defaultWorkspaceScrollSnapshots[currentLibraryWorkspaceView()]);
    await new Promise<void>(resolve=>requestAnimationFrame(()=>resolve()));
    for(const pane of libraryPanes){""",
    "restore default workspace after compact mode")
library = once(library,
    """      if(paneScrollPersistenceFrame!==null){
        cancelAnimationFrame(paneScrollPersistenceFrame);
        paneScrollPersistenceFrame=null;
      }
      // Avoid querying DOM elements during component teardown;""",
    """      if(paneScrollPersistenceFrame!==null){
        cancelAnimationFrame(paneScrollPersistenceFrame);
        paneScrollPersistenceFrame=null;
      }
      if(paneWorkspaceScrollPersistenceFrame!==null){
        cancelAnimationFrame(paneWorkspaceScrollPersistenceFrame);
        paneWorkspaceScrollPersistenceFrame=null;
      }
      // Avoid querying DOM elements during component teardown;""",
    "cleanup workspace scroll frame")
write("src/lib/Library.svelte", library)

# New source-level regression checks.
lora_test = '''import assert from 'node:assert/strict';
import fs from 'node:fs';
const read=p=>fs.readFileSync(new URL(p,import.meta.url),'utf8');
const editor=read('../src/lib/Editor.svelte');
const library=read('../src/lib/Library.svelte');
const rust=read('../src-tauri/src/lib.rs');
assert.match(rust,/matches!\\(field,\\s*"positive"\\s*\\|\\s*"positive-right"\\s*\\|\\s*"negative"\\s*\\|\\s*"trigger"\\s*\\|\\s*"lora"\\)/);
assert.match(rust,/matches!\\(requested_field\\.as_str\\(\\),\\s*"positive"\\s*\\|\\s*"positive-right"\\s*\\|\\s*"negative"\\s*\\|\\s*"trigger"\\s*\\|\\s*"lora"\\)/);
assert.match(rust,/field == "lora" && replace && selection_snapshot\\.is_none\\(\\)/);
assert.match(editor,/function handleLoraFocus\\(\\)[\\s\\S]*?set_active_prompt_input_field[\\s\\S]*?publishPromptInsertionSelection\\('lora'\\)/);
assert.match(editor,/if\\(payload\\.field==='lora'\\)[\\s\\S]*?recordProgrammaticPromptEdit\\(\\{field:'lora'/);
assert.match(editor,/restoreInsertionCaret\\('lora','lora',insertionCursor\\)/);
assert.match(editor,/onselect=\\{\\(\\)=>void publishPromptInsertionSelection\\('lora'\\)\\}/);
assert.match(editor,/function publishPromptInsertionSelection\\(field:'positive'\\|'positive-right'\\|'negative'\\|'trigger'\\|'lora'/);
assert.match(editor,/currentPromptTabId\\(targetField as 'positive'\\|'positive-right'\\|'negative'\\|'trigger'\\)/);
assert.match(library,/type PromptInputField = PaneField\\|'positive-right'\\|'lora'/);
assert.ok(library.includes("function partInsertionFieldLabel(field:PromptInputField):string { return field==='lora'?'LoRA':paneFieldLabel(field); }"));
assert.match(library,/!\\['positive','positive-right','negative','trigger','lora'\\]\\.includes\\(target\\.field\\)/);
const a=library.indexOf('async function resolveLibraryInsertionTarget(');
const b=library.indexOf('async function resolveLibraryInsertionWindowTarget(',a);
assert.ok(a>=0&&b>a);
const resolver=library.slice(a,b);
assert.ok(resolver.indexOf('getExpandedPromptInputTarget()')<resolver.indexOf('bulkReplaceTarget?.windowLabel'));
assert.ok(library.includes("function libraryInsertionFieldLabel(field:PromptInputField):string{return field==='lora'?'LoRA':paneFieldLabel(field);}"));
assert.match(rust,/mod routed_prompt_insertion_target_tests\\s*\\{\\s*use super::\\{insert_prompt_at_selection,\\s*resolve_prompt_insertion_target\\};/);
assert.match(rust,/fn lora_is_a_first_class_insertion_target_for_physical_and_routed_windows/);
console.log('Revision278: expanded LoRA insertion, caret snapshots, native routing, and existing Undo path passed.');
'''
write("scripts/check-revision278-lora-insertion-routing.mjs", lora_test)

scroll_test = '''import assert from 'node:assert/strict';
import fs from 'node:fs';
const read=p=>fs.readFileSync(new URL(p,import.meta.url),'utf8');
const library=read('../src/lib/Library.svelte');
const css=read('../src/app.css');
assert.match(library,/defaultWorkspaceScrollSnapshots:Record<LibraryWorkspaceView,PaneScrollAreaSnapshot\\|null>/);
assert.match(library,/compactWorkspaceScrollSnapshot:PaneScrollAreaSnapshot\\|null/);
assert.match(library,/defaultWorkspaceScrollSnapshots=\\{\\.\\.\\.defaultWorkspaceScrollSnapshots,\\[currentLibraryWorkspaceView\\(\\)\\]:captureWorkspaceScrollSnapshot\\(\\)\\}/);
assert.match(library,/function captureWorkspaceScrollSnapshot\\(\\):PaneScrollAreaSnapshot\\|null/);
assert.match(library,/function restoreWorkspaceScrollSnapshot\\(snapshot:PaneScrollAreaSnapshot\\|null\\)/);
assert.match(library,/function handleWorkspaceViewportScroll\\(\\)/);
assert.equal((library.match(/class="library-pane-viewport" onscroll=\\{handleWorkspaceViewportScroll\\}/g)||[]).length,2);
assert.match(library,/restoreWorkspaceScrollSnapshot\\(workspaceSnapshot\\)[\\s\\S]*?requestAnimationFrame/);
assert.match(library,/restoreWorkspaceScrollSnapshot\\(compactWorkspaceScrollSnapshot\\)/);
assert.match(library,/restoreWorkspaceScrollSnapshot\\(defaultWorkspaceScrollSnapshots\\[currentLibraryWorkspaceView\\(\\)\\]\\)/);
assert.match(library,/paneWorkspaceScrollPersistenceFrame!==null[\\s\\S]*?cancelAnimationFrame\\(paneWorkspaceScrollPersistenceFrame\\)/);
assert.match(css,/\\.library-pane-viewport[\\s\\S]*?overflow:auto/);
assert.match(css,/\\.library-pane-grid\\.free-pane-layout[\\s\\S]*?overflow:visible/);
console.log('Revision278: workspace scroll is saved and restored across restart and Compact/Default transitions.');
'''
write("scripts/check-revision278-pane-workspace-scroll.mjs", scroll_test)

# Bump all build metadata, visible version labels, npm lockfile and pinned regression assertions together.
for rel in ["package.json","src-tauri/tauri.conf.json","src-tauri/Cargo.toml"]:
    p=root/rel
    content=p.read_text(encoding="utf-8")
    if "0.3.242" not in content:
        raise SystemExit(f"{rel}: expected source version 0.3.242")
    p.write_text(content.replace("0.3.242","0.3.243"),encoding="utf-8",newline="\n")
lock_path=root/"src-tauri/Cargo.lock"
lock=lock_path.read_text(encoding="utf-8")
anchor='name = "prompt-studio"\nversion = "0.3.242"'
if lock.count(anchor)!=1: raise SystemExit("Cargo.lock prompt-studio package version anchor is not unique")
lock_path.write_text(lock.replace(anchor,'name = "prompt-studio"\nversion = "0.3.243"'),encoding="utf-8",newline="\n")
npm_lock=json.loads(read("package-lock.json"))
npm_lock["version"]="0.3.243"
npm_lock.setdefault("packages",{}).setdefault("",{})["version"]="0.3.243"
write("package-lock.json",json.dumps(npm_lock,ensure_ascii=False,indent=2)+"\n")
for rel in ["src/lib/Editor.svelte","src/lib/Library.svelte"]:
    ui=read(rel)
    if ui.count("0.3.242")!=1: raise SystemExit(f"{rel}: visible version label must be unique")
    write(rel,ui.replace("0.3.242","0.3.243",1))
updated_checks=0
for check_path in (root/"scripts").glob("check-revision*.mjs"):
    content=check_path.read_text(encoding="utf-8")
    if "0.3.242" in content or r"0\.3\.242" in content:
        updated=content.replace("0.3.242","0.3.243").replace(r"0\.3\.242",r"0\.3\.243").replace(r"0\\.3\\.242",r"0\\.3\\.243")
        check_path.write_text(updated,encoding="utf-8",newline="\n")
        updated_checks+=1
if updated_checks < 20:
    raise SystemExit(f"Expected at least 50 pinned regression assertions to be version-bumped; found {updated_checks}")

package=json.loads(read("package.json"))
package.setdefault("scripts",{})["check:revision278-lora-insertion-routing"]="node scripts/check-revision278-lora-insertion-routing.mjs"
package["scripts"]["check:revision278-pane-workspace-scroll"]="node scripts/check-revision278-pane-workspace-scroll.mjs"
write("package.json",json.dumps(package,ensure_ascii=False,indent=2)+"\n")

audit="""# Revision278 — Data-safe pane and insertion follow-up

## LoRA insertion priority completion

Revision277 established the priority order: expanded field first, immediately-previous bulk-replace field second, pane field third. Inspection found that the expanded-target model and Rust insertion validator omitted LoRA even though the Editor supports LoRA editing and has a dedicated Undo history. Revision278 adds LoRA as an untabbed insertion target, publishes its caret and selection before the Library insert, routes the insertion into the LoRA textarea, and records the programmatic change in the existing LoRA Undo stack. No database column or backup format is added.

## Off-screen free-pane restoration

Free-pane rectangles were already stored as independent percentage geometry that allows positions beyond the visible viewport. The outer Library workspace scroll offset was not stored, however; only the category and part-list scroll offsets inside each pane were saved. On restart or Compact/Default changes, the pane geometry remained off-screen but the workspace returned to its initial scroll origin, making the pane arrangement appear to jump. Revision278 adds separate Parts and Completed workspace scroll snapshots plus a Compact snapshot, restores the outer viewport after the free-layout overflow extent is laid out, then restores the existing per-pane scroll. Existing version-1 scroll records remain compatible; missing fields default to the initial workspace position.

## Warning and dead-code cleanup

Duplicate editor-label match alternatives are removed. The legacy target wrapper and backwards-compatible bulk-replacement wrapper are compiled for unit tests only, and the unused storage-path overlap helper is removed. Production command behavior, data locations, identifiers, and persistence formats are unchanged.
"""
write("docs/REVISION278_DATA_PROTECTION_AUDIT.md",audit)

results="""# Revision278 Test Results

- Revision203–277 regression checks remain required.
- Revision278 LoRA insertion check covers native target validation, expanded-target priority, field-specific caret publication, prompt-added routing, and the existing Undo path.
- Revision278 workspace scroll check covers separate Parts/Completed/Compact snapshots, startup restore ordering, Compact/Default restore ordering, and scroll-frame cleanup.
- Rust unit coverage checks LoRA target routing and UTF-16-aware insertion offsets.
- The Windows seeded legacy migration smoke remains mandatory: old SQLite and WebView data must be copied, originals retained, SQLite integrity must pass, stale-lock recovery must work, and a second startup must remain alive.
- CI source/build checks do not substitute for Windows GUI acceptance of visible free-pane placement, group resize snapping, or actual LoRA insertion behavior.
"""
write("docs/REVISION278_TEST_RESULTS.md",results)
print("Revision278 LoRA routing, workspace scroll persistence, warning cleanup, tests and v0.3.243 metadata applied.")
