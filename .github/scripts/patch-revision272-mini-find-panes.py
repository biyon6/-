#!/usr/bin/env python3
"""Verified Revision272 loader for Mini geometry, Ctrl+F toggle and free-pane behavior."""
from pathlib import Path
import base64, gzip, hashlib
root = Path(__file__).resolve().parent
encoded = (root / "revision272-patch.py.gz.b64").read_text(encoding="ascii").strip()
if hashlib.sha256(encoded.encode("ascii")).hexdigest() != "8d1ccd015ec7f7dc666589d038569ced02d946d5a94c9dd233d0282682283673":
    raise RuntimeError("Revision272 payload SHA-256 mismatch")
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
if hashlib.sha256(source_bytes).hexdigest() != "23d70791e7f17fec35f48ef4288d40b067b0a0c2a5488a20a22a05ac1054c96c":
    raise RuntimeError("Revision272 source SHA-256 mismatch")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)
