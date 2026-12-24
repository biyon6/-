#!/usr/bin/env python3
# Revision280: production data-safe pane geometry patch loader.
from pathlib import Path
import base64
import gzip
import hashlib
import sys

EXPECTED_ENCODED_SIZE = 9804
EXPECTED_ENCODED_SHA256 = "a63233756092257579fcf59d9fde1a129b2379af087b5c0db9fd2692e1749739"
EXPECTED_PATCH_SHA256 = "45090565f605312bc4e08c53416a52f4fe95b0b8addf50045844757a9b337b68"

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
