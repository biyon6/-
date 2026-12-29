import base64, gzip, hashlib
from pathlib import Path
import sys

payload_path = Path(__file__).with_name("revision299-patch.py.gz.b64")
payload = payload_path.read_bytes().strip()
if len(payload) != 9444:
    raise SystemExit(f"Revision299 payload length mismatch: {len(payload)}")
payload_sha256 = hashlib.sha256(payload).hexdigest()
if payload_sha256 != "4b88884b122a96b913b22a4a53f136de2a137c63193d9d6be1f1e5401129f31d":
    raise SystemExit(f"Revision299 payload SHA-256 mismatch: {payload_sha256}")
source = gzip.decompress(base64.b64decode(payload, validate=True))
source_sha256 = hashlib.sha256(source).hexdigest()
if len(source) != 25559 or source_sha256 != "faa8a515588c99a87ee044abd3b580766a209f90a1b568b35c62d0635c6d62dc":
    raise SystemExit(f"Revision299 source validation failed: size={len(source)} sha256={source_sha256}")
exec(compile(source.decode("utf-8"), "<revision299-drag-indicator-palette>", "exec"), {"__name__": "__main__", "__file__": str(__file__)})
