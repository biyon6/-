#!/usr/bin/env python3
"""Verified loader for the Revision265 patch source payload. Payload SHA-256 is checked before execution."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

payload_path = Path(__file__).with_name("revision265-patch.py.gz.b64")
source_bytes = gzip.decompress(base64.b64decode(payload_path.read_text(encoding="ascii"), validate=True))
expected_sha256 = "e35dc06d7fdb472b427064d57715c3ae730c126d8d022eee4d3220b7056d0925"
actual_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_sha256 != expected_sha256:
    raise RuntimeError(f"Revision265 patch payload SHA-256 mismatch: {actual_sha256}")
source = source_bytes.decode("utf-8")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve(),)}
exec(compile(source, str(Path(__file__).resolve()), "exec"), namespace)
