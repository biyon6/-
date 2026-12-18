#!/usr/bin/env python3
"""Revision266 patch runner; verifies the segmented source payload before applying."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

root = Path(__file__).resolve().parent
parts = [root / f"revision266-payload-{i}.b64" for i in range(4)]
encoded = "".join(p.read_text(encoding="ascii").strip() for p in parts)
expected_payload_sha256 = "5fc17c5336386855a07df3302128fbe844545a673e9bff82df6a07eabebe3b4c"
actual_payload_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_payload_sha256 != expected_payload_sha256:
    raise RuntimeError(
        f"Revision266 concatenated payload SHA-256 mismatch: {actual_payload_sha256}"
    )
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "2ac762d4afc28797887f12a4933acc812c978af23eaf1bb04485ce15c0364098"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(
        f"Revision266 decompressed source SHA-256 mismatch: {actual_source_sha256}"
    )
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
