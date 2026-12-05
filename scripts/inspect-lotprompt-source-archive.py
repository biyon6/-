from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = "base/LotPrompt-v0.3.217-Revision249-CompleteSource.zip"
REQUIRED = (
    "package.json",
    "src/lib/Editor.svelte",
    "src/lib/Library.svelte",
    "src/lib/SettingsPanel.svelte",
    "src-tauri/src/lib.rs",
)


def inspect_zip(label: str, data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        packages = [name for name in names if name.endswith("/package.json") or name == "package.json"]
        results = []
        for package_path in packages[:20]:
            parent = package_path.rsplit("/", 1)[0] if "/" in package_path else ""
            package = json.loads(zf.read(package_path).decode("utf-8-sig"))
            prefix = f"{parent}/" if parent else ""
            present = {
                item: f"{prefix}{item}" in names
                for item in REQUIRED[1:]
            }
            results.append({
                "package_path": package_path,
                "version": package.get("version"),
                "has_app_sources": all(present.values()),
                "required_sources": present,
            })
        nested_zips = [name for name in names if name.lower().endswith(".zip")]
        print(f"ARCHIVE={label}")
        print(f"ENTRY_COUNT={len(names)}")
        print(f"NESTED_ZIPS={json.dumps(nested_zips[:40], ensure_ascii=False)}")
        print(f"PACKAGE_CANDIDATES={json.dumps(results, ensure_ascii=False)}")
        has_complete_app = any(item["has_app_sources"] for item in results)
        return {
            "label": label,
            "entry_count": len(names),
            "nested_zips": nested_zips,
            "packages": results,
            "has_complete_app": has_complete_app,
        }


def main() -> None:
    uploaded = ROOT / "LotPromptR172-main.zip"
    if uploaded.exists():
        result = inspect_zip(uploaded.name, uploaded.read_bytes())
        print(f"REPOSITORY_ZIP_CONTAINS_COMPLETE_APP_SOURCE={str(result['has_complete_app']).lower()}")
    else:
        print("REPOSITORY_ZIP_MISSING=true")

    base = ROOT / EXPECTED
    print(f"EXPECTED_REVISION249_BASE_PRESENT={str(base.is_file()).lower()}")
    if base.is_file():
        result = inspect_zip(EXPECTED, base.read_bytes())
        has_version_0217 = any(item["version"] == "0.3.217" for item in result["packages"])
        print(f"EXPECTED_BASE_VERSION_0_3_217={str(has_version_0217).lower()}")
        print(f"EXPECTED_BASE_HAS_COMPLETE_APP_SOURCE={str(result['has_complete_app']).lower()}")


if __name__ == "__main__":
    main()
