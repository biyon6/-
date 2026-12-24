#!/usr/bin/env python3
# Revision280: production data-safe pane geometry patch loader.
from pathlib import Path
import base64
import gzip
import hashlib
import sys

EXPECTED_ENCODED_SIZE = 5632
EXPECTED_ENCODED_SHA256 = "09c9de67d57719ed9ddbb3864e345498e026937e89024aced6fe6723e2aa7380"
EXPECTED_PATCH_SHA256 = "722e1792d87ea1bc70a209f889232ac261f9003e1ff51e48958004587e49ef91"

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-revision280-pane-layout.py <source-root>")

root = Path(sys.argv[1]).resolve()
encoded = (Path(__file__).resolve().parent / "revision280-patch.py.gz.b64").read_text(encoding="ascii").strip()
if len(encoded) != EXPECTED_ENCODED_SIZE:
    raise SystemExit(f"Revision280 payload length mismatch: {len(encoded)}")
if hashlib.sha256(encoded.encode("ascii")).hexdigest() != EXPECTED_ENCODED_SHA256:
    raise SystemExit("Revision280 payload SHA-256 mismatch")
try:
    patch = gzip.decompress(base64.b64decode(encoded, validate=True))
except Exception as exc:
    raise SystemExit(f"Revision280 payload decode failed: {exc}") from exc
if hashlib.sha256(patch).hexdigest() != EXPECTED_PATCH_SHA256:
    raise SystemExit("Revision280 decoded patch SHA-256 mismatch")
namespace = {"__name__":"__main__", "__file__":str(Path(__file__).resolve()), "sys":sys}
exec(compile(patch.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
