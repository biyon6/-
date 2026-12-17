#!/usr/bin/env python3
"""Read-only function-level diagnostics for Revision261; intentionally never builds/releases."""
from pathlib import Path
import sys
ROOT=Path(sys.argv[1]).resolve()
def dump_terms(rel, terms, radius=6, max_hits=40):
 p=ROOT/rel; print(f"===== {rel} =====",flush=True)
 if not p.is_file(): print("FILE MISSING",flush=True); return
 lines=p.read_text(encoding="utf-8",errors="replace").splitlines()
 hits=[]
 for i,line in enumerate(lines):
  if any(t.lower() in line.lower() for t in terms): hits.append(i)
 print(f"{len(lines)} lines; {len(hits)} matched lines",flush=True)
 if len(hits)>max_hits: hits=hits[:max_hits//2]+hits[-(max_hits-max_hits//2):]
 spans=[]
 for i in hits: spans.append((max(0,i-radius),min(len(lines),i+radius+1),", ".join(t for t in terms if t.lower() in lines[i].lower())))
 merged=[]
 for a,b,label in spans:
  if merged and a<=merged[-1][1]+1: merged[-1]=(merged[-1][0],max(merged[-1][1],b),merged[-1][2]+"; "+label)
  else: merged.append((a,b,label))
 for a,b,label in merged:
  print(f"--- lines {a+1}-{b}; {label} ---",flush=True)
  for i in range(a,b): print(f"{i+1}: {lines[i]}",flush=True)
dump_terms("src/lib/Editor.svelte",["queuePromptInsertionSelection","set_prompt_window_content","set_active_prompt_window","set_active_prompt_input_field","activeWindowLabel","physicalWindowLabel","overwriteSavePartId","triggerTabs=[...triggerTabs","displayContentSlot","closeAll","close_all","isPromptEditorWindowLabel"],3,65)
dump_terms("src/lib/Library.svelte",["set_prompt_window_content","set_active_prompt_window","set_active_prompt_input_field","get_active_prompt_window","is_prompt_window_maximized","LastFocusedPromptInput","addPart(part","targetWindowLabel","windowLabel:target","overwrite"],3,60)
dump_terms("src/lib/backend.ts",["queue_prompt_insertion_selection","set_prompt_window_content","set_active_prompt_window","set_active_prompt_input_field","prompt_window_content","contentWindowLabel","overwriteSavePartId"],3,65)
dump_terms("src-tauri/src/lib.rs",["fn is_prompt_editor_window_label","fn is_additional_prompt_editor_window","fn normalize_routed_prompt_input_target","fn set_prompt_window_content","fn queue_prompt_insertion_selection","fn set_active_prompt_window","fn set_active_prompt_input_field","fn add_to_draft","prompt_window_content","content_window_label","set_prompt_window_content"],4,80)
print("Diagnostics only; intentional stop before app build/release.",flush=True)
raise SystemExit("Intentional stop after routing diagnostics.")
