from __future__ import annotations
import base64, bz2, hashlib, subprocess, sys, tempfile
from pathlib import Path
EXPECTED_PATCH_SHA256 = "b992060b0c21bda199de892182c17905a2cf134ef4c685c00783b4c748d88b0e"
EXPECTED_B64_SHA256 = "9561232cade8138566261c0f0a0faaa69e21425d368bb69395b0d0b02242d364"
def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: patch-revision309-selection-color-tab-titles.py <source-root>", file=sys.stderr)
        return 2
    source_root = Path(sys.argv[1]).resolve()
    encoded_path = Path(__file__).resolve().with_name("revision309-patch.bz2.b64")
    encoded = encoded_path.read_text(encoding="ascii").strip()
    encoded_hash = hashlib.sha256(encoded.encode("ascii")).hexdigest()
    if encoded_hash != EXPECTED_B64_SHA256:
        raise SystemExit(f"Revision309 encoded payload SHA-256 mismatch: {encoded_hash}")
    patch_bytes = bz2.decompress(base64.b64decode(encoded, validate=True))
    patch_hash = hashlib.sha256(patch_bytes).hexdigest()
    if patch_hash != EXPECTED_PATCH_SHA256:
        raise SystemExit(f"Revision309 patch SHA-256 mismatch: {patch_hash}")
    with tempfile.TemporaryDirectory(prefix="revision309-") as temp_dir:
        patch_path = Path(temp_dir) / "revision309.patch"
        patch_path.write_bytes(patch_bytes)
        subprocess.run(["git", "apply", "--check", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)], cwd=source_root, check=True)
        subprocess.run(["git", "apply", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)], cwd=source_root, check=True)
    print(f"Revision309 patch applied: sha256={patch_hash}; encoded_sha256={encoded_hash}; bytes={len(patch_bytes)}")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
