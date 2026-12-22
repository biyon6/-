#!/usr/bin/env python3
"""Verified Revision268 patch loader for independent pane resizing and layout Undo/Redo."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

root = Path(__file__).resolve().parent
encoded = (root / "revision268-patch.py.gz.b64").read_text(encoding="ascii").strip()
expected_encoded_sha256 = "0188b793a70f607a856d0c38a8b62bd2e4a1c803fd2b9aa4e6db184f83dde25c"
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision268 payload SHA-256 mismatch: {actual_encoded_sha256}")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "b17765685ed843b5b565b84f36e1c241ba39065a3c971e9af18cc4e9876709f4"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(f"Revision268 source SHA-256 mismatch: {actual_source_sha256}")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
