#!/usr/bin/env python3
"""Verified Revision268 patch loader for independent pane resizing and layout Undo/Redo."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

root = Path(__file__).resolve().parent
encoded = (root / "revision268-patch.py.gz.b64").read_text(encoding="ascii").strip()
expected_encoded_sha256 = "af97ca55eb7a169f13928989af195f6ad0e98408cabbbb054929cbb58ec2bb0a"
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision268 payload SHA-256 mismatch: {actual_encoded_sha256}")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "fdd36559eafc6c01a952bdcb9be98ba93fba3862685f5106962e12e0f6ff9738"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(f"Revision268 source SHA-256 mismatch: {actual_source_sha256}")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
