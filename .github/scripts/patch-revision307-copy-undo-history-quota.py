#!/usr/bin/env python3
from __future__ import annotations
import json, sys
from pathlib import Path

OLD, NEW = "0.3.268", "0.3.269"
root = Path(sys.argv[1]).resolve()

def read(rel):
    p = root / rel
    if not p.is_file():
        raise SystemExit(f"Revision307 required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8", newline="\n")

def once(value, before, after, label):
    count = value.count(before)
    if count != 1:
        raise SystemExit(f"Revision307 {label}: expected exactly one anchor, found {count}")
    return value.replace(before, after, 1)

helper = r'''export type PromptCopyHistoryEntryLike = { sequence: number };
export type PromptCopyHistoryStateLike<TEntry extends PromptCopyHistoryEntryLike> = {
  undo: TEntry[];
  redo: TEntry[];
};
export type PromptCopyHistoryStorageLike = {
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
};
export type PromptCopyHistoryWriteResult<TEntry extends PromptCopyHistoryEntryLike> = {
  history: PromptCopyHistoryStateLike<TEntry>;
  persisted: boolean;
};

function safelySerialize<TEntry extends PromptCopyHistoryEntryLike>(
  history: PromptCopyHistoryStateLike<TEntry>,
): string | null {
  try {
    const serialized = JSON.stringify(history);
    return typeof serialized === 'string' ? serialized : null;
  } catch {
    return null;
  }
}

export function trimPromptCopyHistoryToLimit<TEntry extends PromptCopyHistoryEntryLike>(
  history: PromptCopyHistoryStateLike<TEntry>,
  maxEntries = 6,
  maxSerializedChars = 96 * 1024,
): { history: PromptCopyHistoryStateLike<TEntry>; serialized: string | null; fits: boolean } {
  const countLimit = Math.max(1, Math.floor(maxEntries));
  const charLimit = Math.max(1, Math.floor(maxSerializedChars));
  const bounded: PromptCopyHistoryStateLike<TEntry> = {
    undo: history.undo.slice(-countLimit),
    redo: history.redo.slice(-countLimit),
  };

  while (true) {
    const serialized = safelySerialize(bounded);
    if (serialized !== null && serialized.length <= charLimit) {
      return { history: bounded, serialized, fits: true };
    }

    const candidates: Array<{ stack: 'undo' | 'redo'; sequence: number }> = [];
    if (bounded.undo.length > 1) candidates.push({ stack: 'undo', sequence: bounded.undo[0].sequence });
    if (bounded.redo.length > 1) candidates.push({ stack: 'redo', sequence: bounded.redo[0].sequence });
    if (candidates.length) {
      candidates.sort((a, b) => a.sequence - b.sequence);
      if (candidates[0].stack === 'undo') bounded.undo.shift();
      else bounded.redo.shift();
      continue;
    }

    if (bounded.undo.length && bounded.redo.length) {
      if (bounded.undo[0].sequence <= bounded.redo[0].sequence) bounded.undo.shift();
      else bounded.redo.shift();
      continue;
    }

    // A single oversized entry remains usable in this session, never as an
    // unbounded persistent localStorage value.
    return { history: bounded, serialized, fits: false };
  }
}

export function writeBoundedPromptCopyHistory<TEntry extends PromptCopyHistoryEntryLike>(
  storage: PromptCopyHistoryStorageLike,
  key: string,
  history: PromptCopyHistoryStateLike<TEntry>,
  sessionFallback: Map<string, PromptCopyHistoryStateLike<TEntry>>,
  maxEntries = 6,
  maxSerializedChars = 96 * 1024,
): PromptCopyHistoryWriteResult<TEntry> {
  const prepared = trimPromptCopyHistoryToLimit(history, maxEntries, maxSerializedChars);
  const bounded = prepared.history;

  if (!prepared.fits || prepared.serialized === null) {
    try { storage.removeItem(key); } catch { /* In-memory Undo remains available. */ }
    sessionFallback.set(key, bounded);
    return { history: bounded, persisted: false };
  }

  try {
    storage.setItem(key, prepared.serialized);
    sessionFallback.delete(key);
    return { history: bounded, persisted: true };
  } catch {
    // Reclaim only this history key. Prompt text, tab-set data and unrelated
    // storage keys remain untouched.
    try { storage.removeItem(key); } catch { /* Retry the bounded write anyway. */ }
    try {
      storage.setItem(key, prepared.serialized);
      sessionFallback.delete(key);
      return { history: bounded, persisted: true };
    } catch {
      sessionFallback.set(key, bounded);
      return { history: bounded, persisted: false };
    }
  }
}
'''
write("src/lib/promptCopyHistoryPersistence.ts", helper)

editor = read("src/lib/Editor.svelte")
editor = once(editor, 'import { mergeRestoredTabArray } from "./restoreTabMerge.js";', 'import { mergeRestoredTabArray } from "./restoreTabMerge.js";\n  import { writeBoundedPromptCopyHistory } from \'./promptCopyHistoryPersistence\';', "bounded-history helper import")
editor = once(editor, "  const PROMPT_COPY_HISTORY_LIMIT = 6;\n  let promptCopyRedoAvailable = false;", "  const PROMPT_COPY_HISTORY_LIMIT = 6;\n  const PROMPT_COPY_HISTORY_STORAGE_CHAR_LIMIT = 96 * 1024;\n  const promptCopyHistoryFallbackByKey = new Map<string,PromptCopyHistoryState>();\n  let promptCopyRedoAvailable = false;", "bounded-history constants and session fallback")
editor = once(
    editor,
    """  function readPromptCopyHistory(label:PromptContentSlotLabel=activeWindowLabel):PromptCopyHistoryState{
    try{
      const parsed=JSON.parse(localStorage.getItem(promptCopyHistoryStorageKey(label))??'null');
      return {undo:Array.isArray(parsed?.undo)?parsed.undo.filter(validPromptCopyHistoryEntry):[],redo:Array.isArray(parsed?.redo)?parsed.redo.filter(validPromptCopyHistoryEntry):[]};
    }catch{return {undo:[],redo:[]};}
  }
  function writePromptCopyHistory(history:PromptCopyHistoryState,label:PromptContentSlotLabel=activeWindowLabel):void{
    const key=promptCopyHistoryStorageKey(label);
    while(true){
      try{localStorage.setItem(key,JSON.stringify(history));promptCopyRedoAvailable=history.redo.length>0;return;}
      catch(error){
        // Large prompt collections can approach WebView localStorage's quota. Keep the
        // newest undo operation and drop only older history entries before giving up.
        if(history.undo.length>1){history.undo.shift();continue;}
        if(history.redo.length>1){history.redo.shift();continue;}
        throw error;
      }
    }
  }""",
    """  function readPromptCopyHistory(label:PromptContentSlotLabel=activeWindowLabel):PromptCopyHistoryState{
    const key=promptCopyHistoryStorageKey(label);
    const sessionHistory=promptCopyHistoryFallbackByKey.get(key);
    if(sessionHistory)return {undo:[...sessionHistory.undo],redo:[...sessionHistory.redo]};
    try{
      const parsed=JSON.parse(localStorage.getItem(key)??'null');
      return {undo:Array.isArray(parsed?.undo)?parsed.undo.filter(validPromptCopyHistoryEntry):[],redo:Array.isArray(parsed?.redo)?parsed.redo.filter(validPromptCopyHistoryEntry):[]};
    }catch{return {undo:[],redo:[]};}
  }
  function writePromptCopyHistory(history:PromptCopyHistoryState,label:PromptContentSlotLabel=activeWindowLabel):boolean{
    const key=promptCopyHistoryStorageKey(label);
    const result=writeBoundedPromptCopyHistory(localStorage,key,history,promptCopyHistoryFallbackByKey,PROMPT_COPY_HISTORY_LIMIT,PROMPT_COPY_HISTORY_STORAGE_CHAR_LIMIT);
    promptCopyRedoAvailable=result.history.redo.length>0;
    return result.persisted;
  }""",
    "quota-safe history read/write",
)
editor = once(
    editor,
    """  function recordPromptCopyAction(before:PrivateEditorState,after:PrivateEditorState,description:string,focusField:PromptCopyFocusField):PromptCopyHistoryEntry{
    const history=readPromptCopyHistory();
    const entry:PromptCopyHistoryEntry={id:activeWindowLabel+'-'+Date.now()+'-'+Math.random().toString(36).slice(2,8),sequence:++promptEditorActionSequence,description,focusField,before:clonePrivateEditorStateForHistory(before),after:clonePrivateEditorStateForHistory(after)};
    history.undo.push(entry);
    if(history.undo.length>PROMPT_COPY_HISTORY_LIMIT)history.undo.splice(0,history.undo.length-PROMPT_COPY_HISTORY_LIMIT);
    history.redo=[];
    writePromptCopyHistory(history);
    return entry;
  }""",
    """  function recordPromptCopyAction(before:PrivateEditorState,after:PrivateEditorState,description:string,focusField:PromptCopyFocusField):boolean{
    const history=readPromptCopyHistory();
    const entry:PromptCopyHistoryEntry={id:activeWindowLabel+'-'+Date.now()+'-'+Math.random().toString(36).slice(2,8),sequence:++promptEditorActionSequence,description,focusField,before:clonePrivateEditorStateForHistory(before),after:clonePrivateEditorStateForHistory(after)};
    history.undo.push(entry);
    if(history.undo.length>PROMPT_COPY_HISTORY_LIMIT)history.undo.splice(0,history.undo.length-PROMPT_COPY_HISTORY_LIMIT);
    history.redo=[];
    return writePromptCopyHistory(history);
  }""",
    "best-effort copy-history recording",
)
tick = chr(96)
dollar = chr(36)
old_set_description = tick + dollar + "{field==='positive'?'Positive':'Negative'}タブセット " + dollar + "{sourceSetNumber} → " + dollar + "{destinationSetNumber} のコピー" + tick
old_set_notify = tick + dollar + "{getPromptTabSetTitle(sourceSetNumber)}を" + dollar + "{getPromptTabSetTitle(destinationSetNumber)}にコピーしました（Ctrl+Zで元に戻せます）" + tick
old_set_call = "      recordPromptCopyAction(before,after," + old_set_description + ",field);\n      notify(" + old_set_notify + ");"
new_set_call = """      const historyPersisted=recordPromptCopyAction(before,after,(field==='positive'?'Positive':'Negative')+'タブセット '+sourceSetNumber+' → '+destinationSetNumber+' のコピー',field);
      notify(getPromptTabSetTitle(sourceSetNumber)+'を'+getPromptTabSetTitle(destinationSetNumber)+'にコピーしました'+(historyPersisted?'（Ctrl+Zで元に戻せます）':'（保存領域不足のため、取り消し履歴はこのセッション中のみ保持されます）'));"""
editor = once(editor, old_set_call, new_set_call, "tab-set copy success handling")

old_window_call = "        recordPromptCopyAction(before,after," + tick + "表示ウィンドウのコピー（" + dollar + "{promptWindowTitleForCopy(sourceLabel)}）" + tick + ",'positive');\n        notify(response?promptWindowTitleForCopy(sourceLabel)+'から内容をコピーしました':promptWindowTitleForCopy(sourceLabel)+'の保存済み内容をコピーしました。コピー元から最新状態を取得できなかったため、未保存の変更は含まれない可能性があります。');"
new_window_call = """        const historyPersisted=recordPromptCopyAction(before,after,'表示ウィンドウのコピー（'+promptWindowTitleForCopy(sourceLabel)+'）','positive');
        const copyResultText=response?promptWindowTitleForCopy(sourceLabel)+'から内容をコピーしました':promptWindowTitleForCopy(sourceLabel)+'の保存済み内容をコピーしました。コピー元から最新状態を取得できなかったため、未保存の変更は含まれない可能性があります。';
        notify(copyResultText+(historyPersisted?'':'（保存領域不足のため、取り消し履歴はこのセッション中のみ保持されます）'));"""
editor = once(editor, old_window_call, new_window_call, "window copy success handling")
write("src/lib/Editor.svelte", editor)

pkg = json.loads(read("package.json"))
if pkg.get("version") != OLD: raise SystemExit(f"Revision307 package version must be {OLD}")
pkg["version"] = NEW
scripts = pkg.get("scripts", {})
name = "check:revision307-copy-undo-history-quota"
if name in scripts: raise SystemExit("Revision307 test command already exists")
scripts[name] = "node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision307-copy-undo-history-quota.mjs"
pkg["scripts"] = dict(sorted(scripts.items()))
write("package.json", json.dumps(pkg, ensure_ascii=False, indent=2) + "\n")

lock = json.loads(read("package-lock.json"))
if lock.get("version") != OLD or lock.get("packages", {}).get("", {}).get("version") != OLD: raise SystemExit("Revision307 package-lock version mismatch")
lock["version"] = NEW
lock["packages"][""]["version"] = NEW
write("package-lock.json", json.dumps(lock, ensure_ascii=False, indent=2) + "\n")

tauri = json.loads(read("src-tauri/tauri.conf.json"))
if tauri.get("version") != OLD: raise SystemExit("Revision307 Tauri version mismatch")
tauri["version"] = NEW
write("src-tauri/tauri.conf.json", json.dumps(tauri, ensure_ascii=False, indent=2) + "\n")
cargo = once(read("src-tauri/Cargo.toml"), f'version = "{OLD}"', f'version = "{NEW}"', "Cargo.toml version")
write("src-tauri/Cargo.toml", cargo)
cargo_lock = once(read("src-tauri/Cargo.lock"), f'name = "prompt-studio"\nversion = "{OLD}"', f'name = "prompt-studio"\nversion = "{NEW}"', "Cargo.lock version")
write("src-tauri/Cargo.lock", cargo_lock)

for rel in ("src/lib/Library.svelte", "src/lib/Editor.svelte"):
    write(rel, once(read(rel), f'>{OLD}</span>', f'>{NEW}</span>', rel + " version badge"))

for path in sorted((root / "scripts").glob("check-revision*.mjs")):
    content = path.read_text(encoding="utf-8")
    migrated = (content.replace(OLD, NEW)
      .replace(OLD.replace(".", r"\."), NEW.replace(".", r"\."))
      .replace(OLD.replace(".", r"\\."), NEW.replace(".", r"\\.")))
    if migrated != content: path.write_text(migrated, encoding="utf-8", newline="\n")

test = r'''import assert from 'node:assert/strict';
import { writeBoundedPromptCopyHistory, trimPromptCopyHistoryToLimit } from '../src/lib/promptCopyHistoryPersistence.ts';

class QuotaStorage {
  constructor(limit) { this.limit = limit; this.values = new Map(); }
  getItem(key) { return this.values.has(key) ? this.values.get(key) : null; }
  removeItem(key) { this.values.delete(key); }
  setItem(key, value) {
    let used = 0;
    for (const [storedKey, storedValue] of this.values) {
      if (storedKey !== key) used += storedKey.length + storedValue.length;
    }
    if (used + key.length + value.length > this.limit) {
      const error = new Error('Storage quota exceeded');
      error.name = 'QuotaExceededError';
      throw error;
    }
    this.values.set(key, String(value));
  }
}
const entry = (sequence, payload = 'ok') => ({ sequence, payload });
const key = 'lot-prompt-copy-undo-history-v1:editor-6';

{
  const storage = new QuotaStorage(50000);
  const fallback = new Map();
  const history = { undo: Array.from({ length: 10 }, (_, i) => entry(i + 1)), redo: [] };
  const result = writeBoundedPromptCopyHistory(storage, key, history, fallback, 6, 10000);
  assert.equal(result.persisted, true);
  const stored = JSON.parse(storage.getItem(key));
  assert.equal(stored.undo.length, 6);
  assert.equal(stored.undo[0].sequence, 5);
  assert.equal(fallback.has(key), false);
}

{
  const history = { undo: Array.from({ length: 5 }, (_, i) => entry(i + 1, 'x'.repeat(110))), redo: [] };
  const prepared = trimPromptCopyHistoryToLimit(history, 6, 270);
  assert.equal(prepared.fits, true);
  assert.ok(prepared.serialized.length <= 270);
  assert.equal(prepared.history.undo.at(-1).sequence, 5);
  assert.ok(prepared.history.undo.length < history.undo.length);
}

{
  const storage = new QuotaStorage(160);
  storage.setItem('saved-prompt-data', 'p'.repeat(110));
  const fallback = new Map();
  const history = { undo: [entry(42, 'z'.repeat(60))], redo: [] };
  const result = writeBoundedPromptCopyHistory(storage, key, history, fallback, 6, 1000);
  assert.equal(result.persisted, false);
  assert.equal(storage.getItem('saved-prompt-data'), 'p'.repeat(110));
  assert.equal(fallback.get(key).undo[0].sequence, 42);
  assert.equal(storage.getItem(key), null);
}

{
  const storage = new QuotaStorage(50000);
  storage.setItem('saved-prompt-data', 'safe');
  const fallback = new Map();
  const history = { undo: [entry(99, 'x'.repeat(1000))], redo: [] };
  const result = writeBoundedPromptCopyHistory(storage, key, history, fallback, 6, 120);
  assert.equal(result.persisted, false);
  assert.equal(result.history.undo.length, 1);
  assert.equal(fallback.get(key).undo[0].sequence, 99);
  assert.equal(storage.getItem('saved-prompt-data'), 'safe');
  assert.equal(storage.getItem(key), null);
}
console.log('Revision307 PASS: entry count and serialized-size caps; QuotaExceededError degrades to session history without touching saved prompt data.');
'''
write("scripts/check-revision307-copy-undo-history-quota.mjs", test)
doc = """# Revision307 — Copy Undo history quota handling

## Symptom and cause
Copying a Positive/Negative tab set could fail with QuotaExceededError for the lot-prompt-copy-undo-history-v1 key. Each Undo entry stores complete before/after private Editor snapshots, including multiple tab sets. The writer previously discarded old entries until only one remained, then rethrew the quota error; callers consequently rolled back the copy itself.

## Change
- Keep the existing six-entry cap per Undo/Redo direction and add a 96 KiB serialized-character budget per content-slot history key.
- Prune oldest history entries until the persisted JSON fits the budget.
- If a single entry is too large or WebView localStorage remains full, retain a bounded history in session memory and let the copy/Undo/Redo operation proceed.
- On quota failure, remove only the relevant copy-history key before one retry. Prompt text, saved tab sets, database records and unrelated localStorage keys are never removed.
- Show a session-only Undo notice when history cannot be persisted across restart.

## Impact and prevention
Only tab-set/window-copy Undo history persistence and its success notice change. Copy content transformation, saved tab-set formats, SQLite records, input routing and ordinary text Undo/Redo are unchanged. The fallback is scoped to the exact content-slot history key and is released with the Editor WebView.

## Tests
check:revision307-copy-undo-history-quota exercises history-count trimming, serialized-size trimming, quota-exhausted fallback, retention of unrelated saved data, and an individually oversized history entry. The build also runs the inherited Revision203–307 regression suite, Svelte checking, Vite build, Rust tests, data-migration/startup smoke tests, NSIS build, and published installer hash read-back.

## Known limitation
If quota prevents persistent storage, copy history survives only for the current Editor WebView session; the prompt/tab-set copy itself remains applied and saved through the existing data path.
"""
write("docs/REVISION307_COPY_UNDO_HISTORY_QUOTA.md", doc)
write("docs/REVISION307_COPY_UNDO_HISTORY_QUOTA.md", doc)
changelog = read("CHANGELOG.md")
marker = "## v0.3.269 — Revision307: コピーUndo履歴の容量超過対策"
if marker in changelog: raise SystemExit("Revision307 changelog entry already exists")
entry = """## v0.3.269 — Revision307: コピーUndo履歴の容量超過対策

- コピーUndo履歴を1方向あたり最大6件・シリアライズ文字数96 KiBに制限し、古い履歴から削って保存サイズを抑制。
- localStorage容量不足や単独の巨大履歴で永続化できない場合も、該当する履歴キーだけを整理し、当該セッション内のUndo/Redoへフォールバックしてコピー操作を失敗させない。
- 保存領域不足時は取り消し履歴がセッション内のみとなることを通知。本文、タブセットデータ、SQLiteの保存データ、その他のlocalStorageキーは削除しない。
- 容量上限、QuotaExceededError、非対象データ保持を検証する専用回帰テストを追加。

"""
write("CHANGELOG.md", entry + changelog)
print("Revision307 patch applied.")
