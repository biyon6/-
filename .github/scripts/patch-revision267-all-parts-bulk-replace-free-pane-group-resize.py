#!/usr/bin/env python3
"""Verified Revision267 patch loader for bulk replacement and free-pane group resize."""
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
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
