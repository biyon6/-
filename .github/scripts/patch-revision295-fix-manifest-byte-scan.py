from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
path = root / "src-tauri/src/lib.rs"
text = path.read_text(encoding="utf-8")

old = """    let obsolete_manifest_payload_present = !manifest.app_files.is_empty() || ["\\"webviewFiles\\"", "\\"recoveryFiles\\"", "\\"targetTransformedFiles\\"", "\\"excludedTranslationDirs\\"", "\\"excludedWebviewVolatile\\"", "\\"webviewProbeToken\\"", "\\"webviewProbeLastSession\\"", "\\"webviewRestartVerified\\""].iter().any(|key| contents.contains(key));"""
new = """    let obsolete_manifest_payload_present = !manifest.app_files.is_empty() || ["\\"webviewFiles\\"", "\\"recoveryFiles\\"", "\\"targetTransformedFiles\\"", "\\"excludedTranslationDirs\\"", "\\"excludedWebviewVolatile\\"", "\\"webviewProbeToken\\"", "\\"webviewProbeLastSession\\"", "\\"webviewRestartVerified\\""].iter().any(|key| contents.windows(key.len()).any(|window| window == key.as_bytes()));"""

if text.count(old) != 1:
    raise SystemExit(f"R295 manifest byte-scan anchor count mismatch: {text.count(old)}")
path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="")

docs = root / "docs/REVISION295_R293_MANIFEST_BYTE_SCAN_FIX.md"
docs.write_text("""# Revision295 — fix legacy manifest byte scan

R293 compacted the migration manifest and retained a compatibility check for older manifest payloads. The source file is read as bytes, so using the string contains overload was a type error on Windows Rust builds.

R295 replaces that call with a byte-window scan against key.as_bytes().

No persistent data format, migration behavior, comparison retirement, memory-trim policy, UI, or existing regression test is changed.
""", encoding="utf-8", newline="")

print("R295 applied: legacy manifest compatibility scan now compares byte slices without allocating a second copy.")
