#!/usr/bin/env python3
"""Verified Revision273 loader: hide Library scrollbars, rescue panes, persist Mini pin and suppress blank context menus."""
# Final payload was reassembled from individually checked chunks; its size and SHA-256 are enforced by CI.
# CI seeds the generated base-manifest version marker before applying this patch; final manifest is rebuilt from verified hashes afterward.
from pathlib import Path
import base64, gzip, hashlib
root = Path(__file__).resolve().parent
encoded = (root / "revision273-patch.py.gz.b64").read_text(encoding="ascii").strip()
if len(encoded) != 13276 or hashlib.sha256(encoded.encode("ascii")).hexdigest() != "8b2e711b437e445ed3d85401bb995a40df29d89ef2dae5c41dfecac8d815bcb9":
    raise RuntimeError("Revision273 payload transfer integrity check failed")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
if hashlib.sha256(source_bytes).hexdigest() != "439365fdc02a66f05f61b3a2e4c9619c503ce389e3bee16b2bb98832963e4c28":
    raise RuntimeError("Revision273 source payload SHA-256 mismatch")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
