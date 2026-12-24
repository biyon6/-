#!/usr/bin/env python3
"""Verified Revision271 payload loader: responsive Mini buttons, titlebar search, scroll guard."""
from pathlib import Path
import base64
import gzip
import hashlib

root = Path(__file__).resolve().parent
encoded = (root / "revision271-patch.py.gz.b64").read_text(encoding="ascii").strip()
expected_encoded_sha256 = "7362356718563dd24fcfd23a8460b8712215c6c8c2f64f6735c5d51d28abf37a"
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision271 payload SHA-256 mismatch: {actual_encoded_sha256}")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "721dde7d674932f25aae1f9a3cd8b3be848fb3996d8eecc23e1663501aa260b6"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(f"Revision271 source SHA-256 mismatch: {actual_source_sha256}")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
