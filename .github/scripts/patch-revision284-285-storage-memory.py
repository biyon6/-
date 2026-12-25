#!/usr/bin/env python3
"""Verify and apply the reviewed Revision284-285 storage/memory patch payload."""
from __future__ import annotations
import base64
import gzip
import hashlib
from pathlib import Path
import runpy
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
PAYLOAD_PATH = SCRIPT_DIR / "revision284-285-patch.py.gz.b64"
EXPECTED_TEXT_SIZE = 14504
EXPECTED_TEXT_SHA256 = "892045f38bfc3e879c2946f9ec2b420eec65c139e30d9f22a10c97d9ef0670d3"
EXPECTED_PATCH_SHA256 = "d275865479342237848aa108ca0d7c8b967d04340518182740103704c4db7000"
text = PAYLOAD_PATH.read_text(encoding="ascii").strip()
if len(text) != EXPECTED_TEXT_SIZE:
    raise SystemExit(f"Revision284-285 payload size mismatch: {len(text)}")
actual_text_hash = hashlib.sha256(text.encode("ascii")).hexdigest()
if actual_text_hash != EXPECTED_TEXT_SHA256:
    raise SystemExit(f"Revision284-285 payload SHA-256 mismatch: {actual_text_hash}")
patch = gzip.decompress(base64.b64decode(text, validate=True))
actual_patch_hash = hashlib.sha256(patch).hexdigest()
if actual_patch_hash != EXPECTED_PATCH_SHA256:
    raise SystemExit(f"Decoded Revision284-285 patch SHA-256 mismatch: {actual_patch_hash}")
if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-revision284-285-storage-memory.py <source-root>")
# Run the verified patch with the caller's source-root argument in the same process.
exec(compile(patch.decode("utf-8"), str(PAYLOAD_PATH.with_name("revision284-285-patch.py")), "exec"),
     {"__name__": "__main__", "__file__": str(PAYLOAD_PATH.with_name("revision284-285-patch.py")), "__package__": None})