#!/usr/bin/env python3
# Revision280: production data-safe pane geometry patch loader.
from pathlib import Path
import base64
import gzip
import hashlib
import sys

EXPECTED_ENCODED_SIZE = 10020
EXPECTED_ENCODED_SHA256 = "081c06f42bb19f1787e9ef74b04c1fbcafc97a78514bc2d1baeb16ccef220923"
EXPECTED_PATCH_SHA256 = "c2499471695ea67e9884fe08ff65e79f29cc3f1598a249f7e4a82946a6da3764"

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
