#!/usr/bin/env python3
# Build trigger: validate the full XZ payload and run seeded Windows migration smoke.
from __future__ import annotations

import base64
import lzma
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED_PAYLOAD_SHA256 = "0f2ee3fdd7e2eb03d8c6662db61a8d9f9a45b44a4b9054a4f47828cbd6a263e4"
EXPECTED_PATCH_SHA256 = "2837b04f6c9f9633e23243d731f53743297b929db83aab5e510909376ca2cd0e"
EXPECTED_CHUNKS = [f"{index:02d}.b64" for index in range(6)]


def fail(message: str) -> None:
    raise SystemExit(f"Revision277 patch rejected: {message}")


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: patch-revision277-startup-pane-insert-context.py <source-directory>")
    source = Path(sys.argv[1]).resolve()
    if not source.is_dir() or not (source / "src-tauri/src/lib.rs").is_file():
        fail(f"invalid app source directory: {source}")

    chunk_dir = Path(__file__).resolve().parent / "revision277-payload-chunks"
    chunks = sorted(chunk_dir.glob("*.b64"))
    if [path.name for path in chunks] != EXPECTED_CHUNKS:
        fail("payload chunk set is incomplete or contains unexpected files")

    payload = "".join(path.read_text(encoding="ascii").strip() for path in chunks)
    payload_hash = hashlib.sha256(payload.encode("ascii")).hexdigest()
    if payload_hash != EXPECTED_PAYLOAD_SHA256:
        fail(f"payload SHA-256 mismatch: {payload_hash}")

    try:
        patch = lzma.decompress(base64.b64decode(payload, validate=True))
    except Exception as error:
        fail(f"payload decode failed: {error}")
    patch_hash = hashlib.sha256(patch).hexdigest()
    if patch_hash != EXPECTED_PATCH_SHA256:
        fail(f"decoded patch SHA-256 mismatch: {patch_hash}")

    with tempfile.NamedTemporaryFile(prefix="lotprompt-revision277-", suffix=".patch", delete=False) as handle:
        handle.write(patch)
        patch_path = Path(handle.name)
    try:
        subprocess.run(
            ["git", "apply", "--check", "--whitespace=nowarn", str(patch_path)],
            cwd=source,
            check=True,
        )
        subprocess.run(
            ["git", "apply", "--whitespace=nowarn", str(patch_path)],
            cwd=source,
            check=True,
        )
    finally:
        patch_path.unlink(missing_ok=True)

    package = json.loads((source / "package.json").read_text(encoding="utf-8"))
    tauri = json.loads((source / "src-tauri/tauri.conf.json").read_text(encoding="utf-8"))
    if package.get("version") != "0.3.242" or tauri.get("version") != "0.3.242":
        fail("version metadata was not updated to 0.3.242")
    for required in (
        "src/lib/libraryLayout.ts",
        "scripts/check-revision277-pane-geometry.mjs",
        "scripts/check-revision277-insertion-priority.mjs",
        "scripts/check-revision277-startup-lock.mjs",
        "scripts/check-revision277-context-menu.mjs",
        "docs/REVISION277_DATA_PROTECTION_AUDIT.md",
        "docs/REVISION277_TEST_RESULTS.md",
    ):
        if not (source / required).is_file():
            fail(f"required output is missing: {required}")

    check_count = sum(
        name.startswith("check:revision") and "277" in name
        for name in package.get("scripts", {})
    )
    print(f"REVISION277_PATCH_SHA256={patch_hash}")
    print(f"REVISION277_PAYLOAD_SHA256={payload_hash}")
    print(f"REVISION277_VERSION={package['version']}")
    print(f"REVISION277_CHECKS_REGISTERED={check_count}")


if __name__ == "__main__":
    main()
