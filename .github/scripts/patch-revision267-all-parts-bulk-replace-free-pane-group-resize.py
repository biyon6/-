#!/usr/bin/env python3
"""Verified Revision267 patch loader for all-parts replacement and free-pane group resizing."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

root = Path(__file__).resolve().parent
encoded = (root / "revision267-patch.py.gz.b64").read_text(encoding="ascii").strip()
expected_encoded_sha256 = "4e1d427642ff15e44edec111b62702a7f9ac05e234e845d9de2377f20873e14b"
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision267 payload SHA-256 mismatch: {actual_encoded_sha256}")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "44f496cba10098dc84fe2b6fc5729dce19a10ec63b1fe4ed33b8d751646fc86b"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(f"Revision267 source SHA-256 mismatch: {actual_source_sha256}")
# The clean Revision249->266 CI source does not receive its manifest until the workflow's
# post-patch manifest step. Seed the narrow legacy manifest contract needed by the patcher;
# the workflow subsequently overwrites it with the full, hash-complete manifest.
app_root = Path(sys.argv[1]).resolve()
manifest_path = app_root / "SOURCE-PATCH-MANIFEST.txt"
if not manifest_path.is_file():
    manifest_seed = """LotPrompt source patch manifest
Target version: 0.3.233 (Revision250 + Revision251 + Revision252 + Revision253 + Revision254 + Revision255 + Revision256 + Revision257 + Revision258 + Revision259 + Revision260 + Revision261 + Revision262 + Revision263 + Revision264 + Revision265 + Revision266)
Apply order: Revision250, inherited test-contract migration, Revision251, Revision252, Revision253, Revision254, Revision255, Revision256, Revision257, Revision258, Revision259, Revision260, Revision261, Revision262, Revision263, Revision264, Revision265, Revision266.
"""
    manifest_path.write_text(manifest_seed, encoding="utf-8", newline="\n")

namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)

# Keep the generated handoff precise: group resize applies a shared final size,
# not a common delta (each pane can have a different initial size).
app_root = Path(sys.argv[1]).resolve()
log_path = app_root / "docs/REVISION267-REGRESSION-LOG.md"
log = log_path.read_text(encoding="utf-8")
old_note = "Ctrl/Metaトグル、共通delta、境界制約"
new_note = "Ctrl/Metaトグル、共通の制約付き最終幅／高さ、境界制約"
if log.count(old_note) != 1:
    raise RuntimeError("Revision267 group-resize handoff wording anchor mismatch")
log_path.write_text(log.replace(old_note, new_note, 1), encoding="utf-8", newline="\\n")
