#!/usr/bin/env python3
"""Verified Revision269 patch loader for the dark Editor find panel and Mini pin toggle."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

root = Path(__file__).resolve().parent
encoded = (root / "revision269-patch.py.gz.b64").read_text(encoding="ascii").strip()
expected_encoded_sha256 = "f95fce2660cd73f2a9e8087abf7f1329cfa8c417be3d2071cb73428642a8957b"
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision269 payload SHA-256 mismatch: {actual_encoded_sha256}")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "8aaff4041615b7e02d35592e1445df475cf59f3965d51307516dec79517ce1bf"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(f"Revision269 source SHA-256 mismatch: {actual_source_sha256}")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
