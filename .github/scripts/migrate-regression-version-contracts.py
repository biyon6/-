#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CHECK_PATTERN = re.compile(
    r"^check:revision(20[3-9]|2[1-4][0-9]|2[5-6][0-9]|26[7-9]|270|271|272|273|274|275|276|277|278|279|280)(?:-|$)"
)
TEST_PATH_PATTERN = re.compile(r"""(?P<path>scripts/check-revision[^\s'"]+\.(?:mjs|js|ts))""")
VERSION_PATTERN = re.compile(r"(?<!\d)\d+\.\d+\.\d+(?!\d)")


def fail(message: str) -> None:
    raise SystemExit(message)


if len(sys.argv) != 2:
    fail("Usage: migrate-regression-version-contracts.py <source-root>")

root = Path(sys.argv[1]).resolve()
package_path = root / "package.json"
tauri_path = root / "src-tauri" / "tauri.conf.json"
cargo_path = root / "src-tauri" / "Cargo.toml"

package = json.loads(package_path.read_text(encoding="utf-8"))
tauri = json.loads(tauri_path.read_text(encoding="utf-8"))
target = str(package["version"])

if str(tauri.get("version")) != target:
    fail("package.json and tauri.conf.json version authority mismatch.")

cargo = cargo_path.read_text(encoding="utf-8")
cargo_match = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', cargo)
if not cargo_match or cargo_match.group(1) != target:
    fail("Cargo.toml version authority does not match package.json.")

checks = [(name, str(command)) for name, command in package["scripts"].items() if CHECK_PATTERN.match(name)]
if len(checks) != 97:
    fail(f"Expected the exact 97 inherited/current regression checks; found {len(checks)}.")

paths: dict[str, str] = {}
for name, command in checks:
    match = TEST_PATH_PATTERN.search(command)
    if not match:
        fail(f"Could not resolve the test file for {name}: {command}")
    relative = match.group("path").replace("/", "\\") if sys.platform == "win32" else match.group("path")
    path = root / relative
    if not path.is_file():
        fail(f"Regression test file is missing: {match.group('path')}")
    paths[match.group("path")] = name

if len(paths) != 97:
    fail(f"Expected 97 unique regression test files; found {len(paths)}.")

version_counts: dict[str, int] = {}
for relative in paths:
    for line in (root / relative).read_text(encoding="utf-8").splitlines():
        if re.search(r"(?i)version|version-tag|Cargo\.(?:toml|lock)", line):
            for version in VERSION_PATTERN.findall(line):
                version_counts[version] = version_counts.get(version, 0) + 1

stale = sorted(version for version in version_counts if version != target)
if len(stale) > 1:
    fail(f"Regression version assertions contain multiple non-target versions: {', '.join(stale)}")

if not stale:
    print(f"REGRESSION_VERSION_CONTRACTS_ALREADY_CURRENT={target}")
    print(f"REGRESSION_VERSION_CHECKS={len(checks)}")
    print(f"REGRESSION_VERSION_FILES={len(paths)}")
    raise SystemExit(0)

previous = stale[0]
variants = [
    (previous, target),
    (previous.replace(".", "\."), target.replace(".", "\.")),
    (previous.replace(".", "\\."), target.replace(".", "\\.")),
]

changed_files = 0
replaced = 0
for relative in paths:
    path = root / relative
    original = path.read_text(encoding="utf-8")
    lines = original.splitlines()
    file_changed = False

    for index, line in enumerate(lines):
        if not re.search(r"(?i)version|version-tag|Cargo\.(?:toml|lock)", line):
            continue
        updated = line
        for old, new in variants:
            count = updated.count(old)
            if count:
                updated = updated.replace(old, new)
                replaced += count
        if updated != line:
            lines[index] = updated
            file_changed = True

    if file_changed:
        path.write_text("\n".join(lines) + ("\n" if original.endswith("\n") else ""), encoding="utf-8")
        changed_files += 1

remaining = 0
for relative in paths:
    for line in (root / relative).read_text(encoding="utf-8").splitlines():
        if re.search(r"(?i)version|version-tag|Cargo\.(?:toml|lock)", line):
            for old, _ in variants:
                remaining += line.count(old)

if remaining:
    fail(f"Stale regression version contracts remain after migration: {remaining} reference(s) to {previous}.")
if not changed_files or not replaced:
    fail(f"Regression version migration made no effective changes although stale version {previous} was detected.")

print(f"REGRESSION_VERSION_PREVIOUS={previous}")
print(f"REGRESSION_VERSION_TARGET={target}")
print(f"REGRESSION_VERSION_CHECKS={len(checks)}")
print(f"REGRESSION_VERSION_FILES={changed_files}")
print(f"REGRESSION_VERSION_ASSERTIONS_UPDATED={replaced}")
