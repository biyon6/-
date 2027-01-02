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
    pattern = re.compile(r'0(\\*)\.3(\\*)\.271')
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


def migrate_revision312_contract_expectations(source_root: Path) -> None:
    """Update inherited checks for behavior intentionally changed in Revision312.

    Assertions are kept and retargeted to the new API/retention policy; no test
    is skipped or removed. The focused R312 contract adds direct coverage.
    """
    scripts = source_root / "scripts"

    r235_path = scripts / "check-revision235-slot-safe-versioned-recovery.mjs"
    r235 = r235_path.read_text(encoding="utf-8")
    old_constant = "assert.ok(rust.includes('RECOVERY_VERSION_HISTORY_LIMIT: usize = 4'));"
    if r235.count(old_constant) != 1:
        raise RuntimeError("Revision312 could not uniquely migrate the Revision235 retention limit.")
    r235 = r235.replace(old_constant, "assert.ok(rust.includes('RECOVERY_VERSION_HISTORY_LIMIT: usize = 10'));", 1)
    start_marker = "const latestFour ="
    end_marker = "\nconsole.log('Revision235 passed:"
    start = r235.find(start_marker)
    end = r235.find(end_marker, start)
    if start < 0 or end < 0 or r235.find(start_marker, start + 1) >= 0:
        raise RuntimeError("Revision312 could not uniquely migrate the Revision235 rotation fixtures.")
    rotation_fixture = """const latestTen = (versions) => [...versions].sort((a,b)=>b-a).slice(0,10).sort((a,b)=>a-b);
const firstTen = Array.from({length:10}, (_,i)=>i+1);
assert.deepEqual(latestTen([1]), [1]);
assert.deepEqual(latestTen(firstTen), firstTen);
assert.deepEqual(latestTen([...firstTen,11]), Array.from({length:10}, (_,i)=>i+2));
assert.deepEqual(latestTen(Array.from({length:15}, (_,i)=>i+1)), Array.from({length:10}, (_,i)=>i+6));
"""
    r235 = r235[:start] + rotation_fixture + r235[end:]
    old_message = "and four exit snapshots rotate oldest-first."
    if r235.count(old_message) != 1:
        raise RuntimeError("Revision312 could not update the Revision235 retention diagnostic.")
    r235 = r235.replace(old_message, "and ten retained snapshots rotate oldest-first.", 1)
    r235_path.write_text(r235, encoding="utf-8", newline="\n")

    r289_path = scripts / "check-revision289-input-layout-selection-data-guard.mjs"
    r289 = r289_path.read_text(encoding="utf-8")
    old_preview = r"promptTextColorPreviewFor\\('lora'\\)"
    new_preview = r"promptTextColorPreviewFor\\('lora',promptTextColorPicker\\)"
    old_context = r"promptContextSelectionFor\\('lora'\\)"
    new_context = r"promptContextSelectionFor\\('lora',promptTextColorPicker,promptInputContextMenu\\)"
    preview_count = r289.count(old_preview)
    context_count = r289.count(old_context)
    if preview_count < 2 or context_count < 2:
        preview_lines = [line.strip() for line in r289.splitlines() if "promptTextColorPreviewFor" in line]
        context_lines = [line.strip() for line in r289.splitlines() if "promptContextSelectionFor" in line]
        raise RuntimeError(
            "Revision312 LoRA contract migration diagnostics: "
            f"preview matches={preview_count}, context matches={context_count}; "
            f"preview lines={preview_lines!r}; context lines={context_lines!r}"
        )
    r289 = r289.replace(old_preview, new_preview).replace(old_context, new_context)
    r289_path.write_text(r289, encoding="utf-8", newline="\n")

    r308_path = scripts / "check-revision308-selected-text-color-and-tabset-titles.mjs"
    r308 = r308_path.read_text(encoding="utf-8")
    old_positive = r"promptTextColorPreviewFor\\('positive'\\)"
    new_positive = r"promptTextColorPreviewFor\\('positive',promptTextColorPicker\\)"
    if r308.count(old_positive) != 1:
        raise RuntimeError("Revision312 could not locate the inherited Positive live-preview assertion.")
    r308 = r308.replace(old_positive, new_positive, 1)
    r308_path.write_text(r308, encoding="utf-8", newline="\n")

    updated = r235_path.read_text(encoding="utf-8")
    assert "RECOVERY_VERSION_HISTORY_LIMIT: usize = 10" in updated
    assert "const latestTen =" in updated and "const latestFour =" not in updated
    preview_check = r308_path.read_text(encoding="utf-8")
    assert r"promptTextColorPreviewFor\\('positive',promptTextColorPicker\\)" in preview_check
    print("Revision312 inherited regression contracts PASS: ten-version retention fixtures and updated live-preview/LoRA source contracts; tests retained.")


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
    migrate_revision312_contract_expectations(source_root)
    print(f"Revision312 patch applied: sha256={patch_hash}; encoded_sha256={encoded_hash}; bytes={len(patch_bytes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

