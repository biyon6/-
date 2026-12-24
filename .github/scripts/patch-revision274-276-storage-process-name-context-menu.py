#!/usr/bin/env python3
"""Apply the reviewed Revision274-276 patch to the exact Revision273 source, with payload integrity checks."""
from pathlib import Path
import base64
import gzip
import hashlib
import json
import subprocess
import sys

scripts_root = Path(__file__).resolve().parent
encoded_path = scripts_root / "revision274-276-patch.gz.b64"
encoded = encoded_path.read_text(encoding="ascii").strip()
expected_encoded_size = 53048
expected_encoded_sha256 = "5c4384e5e18ece9b138f5034ae9c7a66828f73033f5d08775b9b94f642d97e66"
if len(encoded) != expected_encoded_size:
    raise RuntimeError(f"Revision274-276 payload length mismatch: {len(encoded)}")
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision274-276 payload SHA-256 mismatch: {actual_encoded_sha256}")

patch_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_patch_sha256 = "64707fec1b500aec8f9d92af32196c0fec61ab3a4d30a11b17eab2b7317eaae4"
actual_patch_sha256 = hashlib.sha256(patch_bytes).hexdigest()
if actual_patch_sha256 != expected_patch_sha256:
    raise RuntimeError(f"Revision274-276 decoded patch SHA-256 mismatch: {actual_patch_sha256}")

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-revision274-276-storage-process-name-context-menu.py <source-root>")
root = Path(sys.argv[1]).resolve()
package_path = root / "package.json"
package = json.loads(package_path.read_text(encoding="utf-8"))
if package.get("version") != "0.3.240":
    raise RuntimeError(f"Expected exact Revision273 source version 0.3.240; got {package.get('version')!r}")

# Fail before applying if any base-file path or hunk is inconsistent.
subprocess.run(["git", "apply", "--check", "-"], cwd=root, input=patch_bytes, check=True)
subprocess.run(["git", "apply", "-"], cwd=root, input=patch_bytes, check=True)

# Version-only assertions existed in checks from older revisions too. Update the literals
# rather than removing or disabling any inherited check.
for test_path in sorted((root / "scripts").glob("check-*.mjs")):
    original = test_path.read_text(encoding="utf-8")
    updated = original.replace("0.3.240", "0.3.241").replace(r"0\.3\.240", r"0\.3\.241")
    if updated != original:
        test_path.write_text(updated, encoding="utf-8", newline="\n")

package = json.loads(package_path.read_text(encoding="utf-8"))
tauri = json.loads((root / "src-tauri/tauri.conf.json").read_text(encoding="utf-8"))
cargo = (root / "src-tauri/Cargo.toml").read_text(encoding="utf-8")
if package.get("version") != "0.3.241" or tauri.get("version") != "0.3.241":
    raise RuntimeError("Version mismatch after Revision274-276 patch.")
if 'version = "0.3.241"' not in cargo:
    raise RuntimeError("Rust crate version mismatch after Revision274-276 patch.")
if tauri.get("identifier") != "jp.promptstudio" or tauri.get("mainBinaryName") != "LotPrompt":
    raise RuntimeError("Process-name patch changed or failed to preserve the expected identity boundary.")
if not (root / "docs/REVISION274-276-DATA-PROTECTION-LOG.md").is_file():
    raise RuntimeError("Required Revision274-276 handoff log is missing.")
print("Applied Revision274-276 patch with verified payload and preserved all inherited checks.")
