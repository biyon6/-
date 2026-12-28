import base64, gzip, hashlib
from pathlib import Path
import sys

payload_path = Path(__file__).with_name("revision298-patch.py.gz.b64")
payload = payload_path.read_bytes().strip()
if len(payload) != 12292:
    raise SystemExit(f"Revision298 payload length mismatch: {len(payload)}")
payload_sha256 = hashlib.sha256(payload).hexdigest()
if payload_sha256 != "9496526f7506c32cdf57053e5a4d5bdd7e2b205c047ef2aa46dccc127855ca67":
    raise SystemExit(f"Revision298 payload SHA-256 mismatch: {payload_sha256}")
source = gzip.decompress(base64.b64decode(payload, validate=True))
source_sha256 = hashlib.sha256(source).hexdigest()
if source_sha256 != "7852c04a6d0c453251997faf25279c9c814414d30c5164691ad24c52dc1283ed":
    raise SystemExit(f"Revision298 source SHA-256 mismatch: {source_sha256}")
exec(compile(source.decode("utf-8"), "<revision298-search-order-and-drag-insertion>", "exec"), {"__name__": "__main__", "__file__": __file__})
