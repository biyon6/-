#!/usr/bin/env python3
"""Verified Revision273 loader for hidden scrollbars, pane rescue, Mini topmost and tab context menus."""
from pathlib import Path
import base64, gzip, hashlib
root = Path(__file__).resolve().parent
encoded = (root / "revision273-patch.py.gz.b64").read_text(encoding="ascii").strip()
expected_encoded_sha256 = "3c18852abc47a03eae41834f0cfedbfbf6641e3105c9db1c6db49bcaf7c6c429"
actual_encoded_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_encoded_sha256 != expected_encoded_sha256:
    raise RuntimeError(f"Revision273 payload SHA-256 mismatch: {actual_encoded_sha256}")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "af3397fc812a35655a651b8a8bcffe31c57c53dfc0108858911d8f04a9ed2f88"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(f"Revision273 source SHA-256 mismatch: {actual_source_sha256}")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
