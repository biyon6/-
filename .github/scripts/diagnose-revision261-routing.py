#!/usr/bin/env python3
"""Read-only focused source diagnostic for Revision261; never publishes an installer."""
from pathlib import Path
import sys
ROOT=Path(sys.argv[1]).resolve()
def dump(rel,ranges):
 p=ROOT/rel; print(f"===== {rel} =====",flush=True)
 if not p.is_file(): print("FILE MISSING",flush=True); return
 lines=p.read_text(encoding="utf-8",errors="replace").splitlines()
 for a,b in ranges:
  print(f"--- {a}-{min(b,len(lines))} ---",flush=True)
  for n in range(max(1,a),min(b,len(lines))+1): print(f"{n}: {lines[n-1]}",flush=True)
dump("src/lib/Editor.svelte",[(3140,3270),(3570,3640),(3890,4050),(4210,4300)])
dump("src/lib/Library.svelte",[(3780,3950)])
dump("src/lib/PromptField.svelte",[(1,260)])
dump("src-tauri/src/lib.rs",[(190,265),(4510,4630),(4640,4770),(5270,5320)])
print("Read-only source excerpts only; intentional stop.",flush=True)
raise SystemExit("Intentional stop after focused source excerpts; no installer will be published.")
