from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = "base/LotPrompt-v0.3.217-Revision249-CompleteSource.zip"
REQUIRED = (
    "src/lib/Editor.svelte",
    "src/lib/Library.svelte",
    "src/lib/SettingsPanel.svelte",
    "src-tauri/src/lib.rs",
)


def inspect_zip(label: str, data: bytes, depth: int = 0) -> list[dict]:
    discovered = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        packages = [name for name in names if name.endswith("/package.json") or name == "package.json"]
        results = []
        for package_path in packages[:20]:
            prefix = package_path.rsplit("/", 1)[0] if "/" in package_path else ""
            package = json.loads(zf.read(package_path).decode("utf-8-sig"))
            present = {item: f"{prefix}/{item}" in names if prefix else item in names for item in REQUIRED}
            complete = all(present.values())
            record = {
                "package_path": package_path,
                "version": package.get("version"),
                "complete_app_source": complete,
                "required_sources": present,
            }
            results.append(record)
            discovered.append(record)

        nested_zips = [name for name in names if name.lower().endswith(".zip")]
        print(f"ARCHIVE={label}")
        print(f"ENTRY_COUNT={len(names)}")
        print(f"NESTED_ZIPS={json.dumps(nested_zips[:40], ensure_ascii=False)}")
        print(f"PACKAGE_CANDIDATES={json.dumps(results, ensure_ascii=False)}")
        print(f"DIRECT_COMPLETE_APP_SOURCE={str(any(item['complete_app_source'] for item in results)).lower()}")

        if depth < 2:
            for nested in nested_zips:
                try:
                    child_data = zf.read(nested)
                    discovered.extend(inspect_zip(f"{label}!/{nested}", child_data, depth + 1))
                except (zipfile.BadZipFile, RuntimeError, OSError) as error:
                    print(f"NESTED_ARCHIVE_READ_FAILED={label}!/{nested}: {error}")
    return discovered


def main() -> None:
    uploaded = ROOT / "LotPromptR172-main.zip"
    discovered: list[dict] = []
    if uploaded.is_file():
        discovered.extend(inspect_zip(uploaded.name, uploaded.read_bytes()))
    else:
        print("REPOSITORY_ZIP_MISSING=true")

    base = ROOT / EXPECTED
    print(f"EXPECTED_REVISION249_BASE_PRESENT={str(base.is_file()).lower()}")
    if base.is_file():
        discovered.extend(inspect_zip(EXPECTED, base.read_bytes()))

    has_revision249 = any(
        item["version"] == "0.3.217" and item["complete_app_source"]
        for item in discovered
    )
    print(f"ANY_ARCHIVE_CONTAINS_COMPLETE_VERSION_0_3_217_SOURCE={str(has_revision249).lower()}")
    print(f"EXPECTED_REVISION249_BASE_PATH_PRESENT={str(base.is_file()).lower()}")


if __name__ == "__main__":
    main()
