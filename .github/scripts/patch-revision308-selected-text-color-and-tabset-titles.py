from __future__ import annotations

import base64
import bz2
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED_PATCH_SHA256 = "837b55ee0370443c93111177953538bd410c72be569bfb436badbb2535fe4dfb"
EXPECTED_B64_SHA256 = "ccd80e09fbb2076d3ff26b5c861080f073f7289e625ff9f69451eb6822a47bf8"
EXPECTED_CHUNKS = 14


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: patch-revision308.py <source-root>", file=sys.stderr)
        return 2

    source_root = Path(sys.argv[1]).resolve()
    chunk_root = Path(__file__).resolve().parent / "revision308-payload-chunks"
    chunks = sorted(chunk_root.glob("*.b64"), key=lambda p: p.name)
    expected_names = [f"{i:02d}.b64" for i in range(EXPECTED_CHUNKS)]
    actual_names = [p.name for p in chunks]
    if actual_names != expected_names:
        raise SystemExit(f"Revision308 payload chunk set mismatch: {actual_names!r}")

    encoded = "".join(p.read_text(encoding="ascii").strip() for p in chunks)
    encoded_hash = hashlib.sha256(encoded.encode("ascii")).hexdigest()
    if encoded_hash != EXPECTED_B64_SHA256:
        raise SystemExit(f"Revision308 encoded payload SHA-256 mismatch: {encoded_hash}")

    patch_bytes = bz2.decompress(base64.b64decode(encoded, validate=True))
    patch_hash = hashlib.sha256(patch_bytes).hexdigest()
    if patch_hash != EXPECTED_PATCH_SHA256:
        raise SystemExit(f"Revision308 patch SHA-256 mismatch: {patch_hash}")

    with tempfile.TemporaryDirectory(prefix="revision308-") as temp_dir:
        patch_path = Path(temp_dir) / "revision308.patch"
        patch_path.write_bytes(patch_bytes)
        subprocess.run(["git", "apply", "--check", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)], cwd=source_root, check=True)
        subprocess.run(["git", "apply", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)], cwd=source_root, check=True)

    print(
        f"Revision308 patch applied: sha256={patch_hash}; "
        f"encoded_sha256={encoded_hash}; chunks={len(chunks)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
