#!/usr/bin/env python3
"""Temporary CI source diagnostic for Revision261; does not edit the source tree."""
from pathlib import Path
import re, sys

ROOT = Path(sys.argv[1]).resolve()
FILES = {
    "src/lib/Editor.svelte": [
        r"physicalWindowLabel", r"activeWindowLabel", r"PromptEditorWindowLabel",
        r"miniControllerPartnerWindow", r"overwriteSavePartId", r"上書き挿入",
        r"入力ウィンドウにのみ行えます", r"function .*?(?:window|Window|insert|Insert|switch|Switch|overwrite|Overwrite|mini|Mini|close|Close)",
        r"editor-(?:right|\\d+)", r"window\\.label", r"getCurrentWindow\\(",
    ],
    "src/App.svelte": [
        r"physicalWindowLabel", r"activeWindowLabel", r"PromptEditorWindowLabel",
        r"入力ウィンドウにのみ行えます", r"editor-(?:right|\\d+)",
        r"window\\.label", r"getCurrentWindow\\(", r"function .*?(?:window|Window|switch|Switch|close|Close|mini|Mini)",
    ],
    "src/lib/backend.ts": [
        r"入力ウィンドウにのみ行えます", r"PromptEditorWindowLabel", r"editor-(?:right|\\d+)",
        r"miniController", r"windowLabel", r"window_label", r"physicalWindow",
    ],
    "src-tauri/src/lib.rs": [
        r"入力ウィンドウにのみ行えます", r"PromptEditorWindowLabel", r"editor-(?:right|\\d+)",
        r"mini_controller", r"window_label", r"windowLabel", r"physical_window",
        r"input window", r"入力ウィンドウ",
    ],
}
for rel, patterns in FILES.items():
    path = ROOT / rel
    print(f"===== REVISION261 DIAGNOSTIC {rel} =====", flush=True)
    if not path.is_file():
        print("FILE MISSING", flush=True)
        continue
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    hits = []
    for i, line in enumerate(lines):
        if any(re.search(p, line, re.IGNORECASE) for p in patterns):
            if not any(abs(i - old) <= 4 for old in hits):
                hits.append(i)
    selected = []
    for i in hits:
        start, end = max(0, i-3), min(len(lines), i+5)
        if selected and start <= selected[-1][1]:
            selected[-1] = (selected[-1][0], max(selected[-1][1], end))
        else:
            selected.append((start, end))
    for start, end in selected[:32]:
        print(f"--- lines {start+1}-{end} ---", flush=True)
        for j in range(start, end):
            print(f"{j+1}: {lines[j]}", flush=True)
    if len(selected) > 32:
        print(f"... {len(selected)-32} context blocks omitted", flush=True)
print("Revision261 diagnostic stopped before manifest/build/release; no application source changes were made.", flush=True)
raise SystemExit("Intentional stop after source diagnostic; no installer will be published.")
