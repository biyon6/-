import base64, gzip, hashlib
from pathlib import Path
import sys

payload_path = Path(__file__).with_name("revision300-patch.py.gz.b64")
payload = payload_path.read_bytes().strip()
if len(payload) != 5144:
    raise SystemExit(f"Revision300 payload length mismatch: {len(payload)}")
source = gzip.decompress(base64.b64decode(payload, validate=True))
if hashlib.sha256(payload).hexdigest() != "1b3037d226d3efb9200e0ba731eff962cb272ad21f1448efe774a25f4caf1dae":
    raise SystemExit("Revision300 payload SHA-256 mismatch")
if len(source) != 12914 or hashlib.sha256(source).hexdigest() != "b8562c50bab5d0670e26faa749f31005a1afa7b92b6245261c5f0969f48b3ce3":
    raise SystemExit("Revision300 source SHA-256 mismatch")
exec(compile(source.decode("utf-8"), "<revision300-library-frame-palette>", "exec"), {"__name__": "__main__", "__file__": str(__file__)})
