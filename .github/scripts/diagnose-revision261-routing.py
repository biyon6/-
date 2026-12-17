#!/usr/bin/env python3
"""Read-only targeted diagnostics for Revision261; never builds or releases."""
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
dump("src/lib/backend.ts",[(1,90),(345,400)])
dump("src/lib/Editor.svelte",[(40,65),(3190,3220),(3918,3965)])
dump("src/lib/Library.svelte",[(3898,3922)])
dump("src-tauri/src/lib.rs",[(205,263),(1625,1648),(4526,4610),(4695,4760),(5618,5655),(6450,6536)])
print("Read-only targeted diagnostics complete.",flush=True)
raise SystemExit("Intentional stop; no installer is published.")
