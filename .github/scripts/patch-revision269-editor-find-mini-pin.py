#!/usr/bin/env python3
"""Verified Revision269 patch loader for the dark Editor find panel and Mini pin toggle."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

root = Path(__file__).resolve().parent
encoded = (root / "revision269-patch.py.gz.b64").read_text(encoding="ascii").strip()
expected_encoded_sha256 = "754e50975cd3f0a1ef22d50cbd76328cadd238d4e7504088c63d8707459259ed"
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision269 payload SHA-256 mismatch: {actual_encoded_sha256}")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "137bfe0c8c1bc9337f1337571c001a0fcbf31d24984a5ff946fbb1a586353571"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(f"Revision269 source SHA-256 mismatch: {actual_source_sha256}")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
