import base64, gzip, hashlib
from pathlib import Path
import sys

payload_path = Path(__file__).with_name("revision299-patch.py.gz.b64")
payload = payload_path.read_bytes().strip()
if len(payload) != 16552:
    raise SystemExit(f"Revision299 payload length mismatch: {len(payload)}")
payload_sha256 = hashlib.sha256(payload).hexdigest()
if payload_sha256 != "23374f22ca34928761062ea3ec17f58061856c89f86ba6166f46eeda099aa034":
    raise SystemExit(f"Revision299 payload SHA-256 mismatch: {payload_sha256}")
source = gzip.decompress(base64.b64decode(payload, validate=True))
source_sha256 = hashlib.sha256(source).hexdigest()
if source_sha256 != "c6e846143ce023e2d7fed281b3196fb03c86750e7fd72d9506635d3acd66fd21":
    raise SystemExit(f"Revision299 source SHA-256 mismatch: {source_sha256}")
exec(compile(source.decode("utf-8"), "<revision299-drag-indicator-palette>", "exec"), {"__name__": "__main__", "__file__": str(__file__)})
