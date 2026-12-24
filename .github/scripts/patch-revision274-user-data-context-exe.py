#!/usr/bin/env python3
"""Verify and apply the compressed Revision274 patch assembled from immutable chunks."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

HERE = Path(__file__).resolve().parent
CHUNKS = HERE / "revision274-payload-chunks"
PARTS = [CHUNKS / f"{index:02d}.b64" for index in range(12)]
encoded = "".join(path.read_text(encoding="ascii").strip() for path in PARTS)
def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

if len(encoded) != 26356:
    raise RuntimeError(f"Revision274 base64 size mismatch: {len(encoded)}")
if sha(encoded.encode("ascii")) != "9ee7a51b2f232777b02e56e0646b75ec1b14866661e04592bcd47f51de69e576":
    raise RuntimeError("Revision274 base64 payload SHA-256 mismatch")

compressed = base64.b64decode(encoded, validate=True)
if len(compressed) != 19766:
    raise RuntimeError(f"Revision274 gzip size mismatch: {len(compressed)}")
if sha(compressed) != "be55058a196c14c1642053d216681f6522396de0ce14b483bfb19c4b53e1936a":
    raise RuntimeError("Revision274 gzip SHA-256 mismatch")

source = gzip.decompress(compressed)
if len(source) != 77271:
    raise RuntimeError(f"Revision274 source size mismatch: {len(source)}")
if sha(source) != "eaa1a7fa6f02cdfcc1d2651525cb884da039de3c662794caea2dc3e2012d9c5d":
    raise RuntimeError("Revision274 decoded source SHA-256 mismatch")

# Store the exact checked payload for source-manifest hashing.
(HERE / "revision274-patch.py.gz.b64").write_text(encoded + "\n", encoding="ascii")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
