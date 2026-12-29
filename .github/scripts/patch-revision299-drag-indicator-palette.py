import base64, gzip, hashlib
from pathlib import Path
import sys

payload_path = Path(__file__).with_name("revision299-patch.py.gz.b64")
payload = payload_path.read_bytes().strip()
if len(payload) != 14988:
    raise SystemExit(f"Revision299 payload length mismatch: {len(payload)}")
payload_sha256 = hashlib.sha256(payload).hexdigest()
if payload_sha256 != "f351164aec7e92f2061ca703050d698a24ebcc595dc23771472104b739c099dc":
    raise SystemExit(f"Revision299 payload SHA-256 mismatch: {payload_sha256}")
source = gzip.decompress(base64.b64decode(payload, validate=True))
source_sha256 = hashlib.sha256(source).hexdigest()
if source_sha256 != "f1a96a1ed5203c2fa282be4fbeb16dac91e1d9294a99f77182fc417ed0e95ed1":
    raise SystemExit(f"Revision299 source SHA-256 mismatch: {source_sha256}")
exec(compile(source.decode("utf-8"), "<revision299-drag-indicator-palette>", "exec"), {"__name__": "__main__", "__file__": str(__file__)})
