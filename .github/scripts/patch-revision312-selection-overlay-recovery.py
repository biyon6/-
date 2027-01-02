from pathlib import Path
import base64, bz2, hashlib, re, subprocess, sys, tempfile

EXPECTED_PATCH_SHA256 = "928f3f81538acfe97bb3121348e3e4c1a36fea7c177fe3d605fd0852eb9ff06a"
EXPECTED_B64_SHA256 = "d04b4aeb556f814a423e181f56f923898086f07ac423e6c2126bb132cfd62ff2"


def migrate_current_version_contracts(source_root: Path) -> None:
    """Update inherited source tests that assert the current release version.

    Earlier revision tests are intentionally retained and executed. When the
    package version advances, their current-version expectations must advance
    too; changing only package metadata otherwise makes unrelated historic
    behavior checks fail before testing that behavior.
    """
    pattern = re.compile(r'0(\\*)\\.3(\\*)\\.271')
    test_files = sorted((source_root / "scripts").glob("check-revision*.mjs"))
    if not test_files:
        raise RuntimeError("Revision312 could not find inherited revision contract tests.")

    changed_files = 0
    changed_refs = 0
    for path in test_files:
        original = path.read_text(encoding="utf-8")
        updated, count = pattern.subn(
            lambda match: "0" + match.group(1) + ".3" + match.group(2) + ".272",
            original,
        )
        if count:
            path.write_text(updated, encoding="utf-8", newline="\n")
            changed_files += 1
            changed_refs += count

    remaining = []
    for path in test_files:
        if pattern.search(path.read_text(encoding="utf-8")):
            remaining.append(path.name)
    if changed_files < 19 or changed_refs < 40 or remaining:
        raise RuntimeError(
            "Revision312 inherited version-contract migration was incomplete: "
            f"changed_files={changed_files}, changed_refs={changed_refs}, "
            f"remaining={remaining}"
        )
    print(
        "Revision312 inherited version contracts PASS: "
        f"updated_files={changed_files}; updated_references={changed_refs}; "
        "all historical regression tests retained."
    )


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
    migrate_current_version_contracts(source_root)
    print(f"Revision312 patch applied: sha256={patch_hash}; encoded_sha256={encoded_hash}; bytes={len(patch_bytes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
