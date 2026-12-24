#!/usr/bin/env python3
"""Verified Revision270 loader for the search/IME/Mini titlebar correction."""
# Current payload restores all-match highlighting and removes unused count/index helpers.
from pathlib import Path
import base64
import gzip
import hashlib

root = Path(__file__).resolve().parent
encoded = (root / "revision270-patch.py.gz.b64").read_text(encoding="ascii").strip()
expected_encoded_sha256 = "769ef76ffcdb7e460d27f81ea7d06543c6ecbd882a042f04f21d6353052347fc"
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision270 payload SHA-256 mismatch: {actual_encoded_sha256}")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "dd7e1b36c9fc179358ce396bd9787f96a7aa81a54d74459cd2bb0abdb30ff75a"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(f"Revision270 source SHA-256 mismatch: {actual_source_sha256}")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
