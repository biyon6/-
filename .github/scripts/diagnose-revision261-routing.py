#!/usr/bin/env python3
"""Temporary, read-only targeted diagnostic for Revision261; no app source writes."""
from pathlib import Path
import sys

ROOT=Path(sys.argv[1]).resolve()
def dump(rel, ranges=(), terms=()):
    p=ROOT/rel
    print(f"===== TARGETED DIAGNOSTIC {rel} =====",flush=True)
    if not p.is_file():
        print("FILE MISSING",flush=True); return
    lines=p.read_text(encoding="utf-8",errors="replace").splitlines()
    spans=[]
    for a,b in ranges:
        spans.append((max(0,a-1),min(len(lines),b),f"fixed lines {a}-{min(b,len(lines))}"))
    for term in terms:
        hits=[i for i,line in enumerate(lines) if term.lower() in line.lower()]
        # Keep every location for high-value ID/overwrite/call-boundary terms, at most 14 context blocks.
        if len(hits)>14: hits=hits[:7]+hits[-7:]
        for i in hits:
            a,b=max(0,i-5),min(len(lines),i+7)
            spans.append((a,b,f"term {term!r}, line {i+1}"))
    spans.sort()
    merged=[]
    for a,b,label in spans:
        if merged and a<=merged[-1][1]+2:
            merged[-1]=(merged[-1][0],max(merged[-1][1],b),merged[-1][2]+"; "+label)
        else: merged.append((a,b,label))
    for a,b,label in merged[:85]:
        print(f"--- {label} ---",flush=True)
        for i in range(a,b):
            print(f"{i+1}: {lines[i]}",flush=True)
    if len(merged)>85: print(f"... {len(merged)-85} blocks omitted",flush=True)

dump("src/lib/Editor.svelte",
     ranges=[(104,135),(195,225),(410,445),(525,545),(545,640)],
     terms=["set_active_prompt_window","set_active_prompt_input_field","overwriteSavePartId","上書き挿入","prompt-added","switchDisplayedContent","resolveDisplayedContentLabel","activeWindowLabel =","activeWindowLabel=","isPromptEditorWindowLabel"])
dump("src/lib/Library.svelte",terms=["overwriteSavePartId","上書き挿入","prompt-added","targetWindowLabel","activeWindowLabel","insert_part","add_prompt","field:","replace:"])
dump("src/lib/backend.ts",
     ranges=[(30,48)],
     terms=["get_active_prompt_window","set_active_prompt_window","set_active_prompt_input_field","overwriteSavePartId","上書き挿入","targetWindowLabel","activeWindowLabel","resolve_prompt_insertion_target"])
dump("src/App.svelte",ranges=[(1,45)],terms=["set_active_prompt_window","set_active_prompt_input_field","activeWindowLabel","editorWindowLabel"])
dump("src-tauri/src/lib.rs",ranges=[(225,275),(1688,1760)],terms=["対象ウィンドウはプロンプト入力ウィンドウに限られます","fn set_active_prompt_window","fn set_active_prompt_input_field","fn resolve_prompt_insertion_target","overwrite_save_part_id","pub fn insert_prompt","replace: bool"])
print("Read-only diagnostic complete; exit is intentional to prevent an unverified installer.",flush=True)
raise SystemExit("Intentional stop after targeted diagnostic; no installer will be published.")
