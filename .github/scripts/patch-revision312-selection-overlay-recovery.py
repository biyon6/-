from pathlib import Path
import base64, bz2, hashlib, subprocess, sys, tempfile

EXPECTED_PATCH_SHA256 = "928f3f81538acfe97bb3121348e3e4c1a36fea7c177fe3d605fd0852eb9ff06a"
EXPECTED_B64_SHA256 = "d04b4aeb556f814a423e181f56f923898086f07ac423e6c2126bb132cfd62ff2"


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: patch-revision312-selection-overlay-recovery.py <source-root>", file=sys.stderr)
        return 2
    source_root = Path(sys.argv[1]).resolve()
    encoded_path = Path(__file__).resolve().with_name("revision312-patch.bz2.b64")
    encoded = encoded_path.read_text(encoding="ascii").strip()
    encoded_hash = hashlib.sha256(encoded.encode("ascii")).hexdigest()
    if encoded_hash != EXPECTED_B64_SHA256:
        raise SystemExit(f"Revision312 encoded payload SHA-256 mismatch: {encoded_hash}")
    patch_bytes = bz2.decompress(base64.b64decode(encoded, validate=True))
    patch_hash = hashlib.sha256(patch_bytes).hexdigest()
    if patch_hash != EXPECTED_PATCH_SHA256:
        raise SystemExit(f"Revision312 patch SHA-256 mismatch: {patch_hash}")
    with tempfile.TemporaryDirectory(prefix="revision312-") as temp_dir:
        patch_path = Path(temp_dir) / "revision312.patch"
        patch_path.write_bytes(patch_bytes)
        subprocess.run(
            ["git", "apply", "--check", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)],
            cwd=source_root,
            check=True,
        )
        subprocess.run(
            ["git", "apply", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)],
            cwd=source_root,
            check=True,
        )
    print(f"Revision312 patch applied: sha256={patch_hash}; encoded_sha256={encoded_hash}; bytes={len(patch_bytes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
