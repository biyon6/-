from __future__ import annotations
import base64, bz2, hashlib, subprocess, sys, tempfile
from pathlib import Path
EXPECTED_PATCH_SHA256 = "85496a860d775a2a4111e7e4183fb890af22c0d57e7ecdeab43507eeb913d138"
EXPECTED_B64_SHA256 = "20e3c3141f5fb74c3e115a2e1006d9544958dbb78fe37fd54605422b5cc4b1f4"
def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: patch-revision310-live-text-color-picker.py <source-root>", file=sys.stderr)
        return 2
    source_root = Path(sys.argv[1]).resolve()
    encoded_path = Path(__file__).resolve().with_name("revision310-patch.bz2.b64")
    encoded = encoded_path.read_text(encoding="ascii").strip()
    encoded_hash = hashlib.sha256(encoded.encode("ascii")).hexdigest()
    if encoded_hash != EXPECTED_B64_SHA256:
        raise SystemExit(f"Revision310 encoded payload SHA-256 mismatch: {encoded_hash}")
    patch_bytes = bz2.decompress(base64.b64decode(encoded, validate=True))
    patch_hash = hashlib.sha256(patch_bytes).hexdigest()
    if patch_hash != EXPECTED_PATCH_SHA256:
        raise SystemExit(f"Revision310 patch SHA-256 mismatch: {patch_hash}")
    with tempfile.TemporaryDirectory(prefix="revision310-") as temp_dir:
        patch_path = Path(temp_dir) / "revision310.patch"
        patch_path.write_bytes(patch_bytes)
        subprocess.run(["git", "apply", "--check", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)], cwd=source_root, check=True)
        subprocess.run(["git", "apply", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)], cwd=source_root, check=True)
    print(f"Revision310 patch applied: sha256={patch_hash}; encoded_sha256={encoded_hash}; bytes={len(patch_bytes)}")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
