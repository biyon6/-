#!/usr/bin/env python3
# Build trigger: verify legacy file hashing uses heap-backed chunks and does not exhaust the Windows stack.
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-revision277-heap-hash-buffers.py <source-root>")
root = Path(sys.argv[1]).resolve()
rust_path = root / "src-tauri/src/lib.rs"
s = rust_path.read_text(encoding="utf-8")

old_translation = "let mut buffer = [0u8; 1024 * 1024];"
new_translation = "let mut buffer = vec![0u8; 64 * 1024];"
if s.count(old_translation) != 1:
    raise SystemExit(f"Expected one 1 MiB translation hash stack buffer, found {s.count(old_translation)}")
s = s.replace(old_translation, new_translation)

old_storage = "let mut buffer = [0_u8; 1024 * 1024];"
new_storage = "let mut buffer = vec![0_u8; 64 * 1024];"
if s.count(old_storage) != 2:
    raise SystemExit(f"Expected two 1 MiB u8 stack buffers (download and storage hash), found {s.count(old_storage)}")
s = s.replace(old_storage, new_storage)

test_anchor = """    #[test]
    fn conflicting_target_files_fail_closed() {
"""
test_addition = """    #[test]
    fn sha256_file_helpers_use_heap_buffers_and_process_files_larger_than_multiple_chunks() {
        let root = temp_root("heap-hash-buffer");
        let path = root.join("large-payload.bin");
        let payload: Vec<u8> = (0..(256 * 1024 + 137)).map(|index| (index % 251) as u8).collect();
        fs::write(&path, &payload).unwrap();
        let expected = format!("{:x}", Sha256::digest(&payload));
        assert_eq!(storage_hash_file(&path).unwrap(), expected);
        assert_eq!(sha256_file(&path).unwrap(), expected);
        let _ = fs::remove_dir_all(root);
    }

"""
if s.count(test_anchor) != 1:
    raise SystemExit(f"Expected one migration test insertion anchor, found {s.count(test_anchor)}")
s = s.replace(test_anchor, test_addition + test_anchor, 1)

rust_path.write_text(s, encoding="utf-8", newline="\n")

test_path = root / "scripts/check-revision276-storage-migration-safety.mjs"
test = test_path.read_text(encoding="utf-8")
marker = "assert.ok(rust.includes('storage_hash_file(&copied)? != record.sha256'));"
if test.count(marker) != 1:
    raise SystemExit("Storage safety assertion marker is not unique")
test = test.replace(
    marker,
    marker + "\n" +
    "assert.match(rust,/fn storage_hash_file[\\s\\S]*?let mut buffer = vec!\\[0_u8; 64 \\* 1024\\]/,'migration hashing must use a heap-backed 64 KiB buffer on Windows');\n" +
    "assert.match(rust,/fn sha256_file[\\s\\S]*?let mut buffer = vec!\\[0u8; 64 \\* 1024\\]/,'translation model hash verification must not allocate a 1 MiB stack buffer');\n" +
    "assert.doesNotMatch(rust,/let mut buffer = \\[0[_u8]*; 1024 \\* 1024\\]/,'no 1 MiB local byte-array buffers may remain in startup hashing or translation streaming');",
    1,
)
test_path.write_text(test, encoding="utf-8", newline="\n")

audit_path = root / "docs/REVISION277_DATA_PROTECTION_AUDIT.md"
audit = audit_path.read_text(encoding="utf-8")
section = """## Windows stack-overflow root cause and correction

The seeded Windows migration smoke proved the process was exiting with `0xC00000FD` while scanning the legacy PromptStudio tree. The scan itself is iterative; the actual overflow came from `storage_hash_file`, which allocated a 1 MiB local byte array on the Windows main thread's default 1 MiB stack. The first legacy file hash exhausted the stack before the scan completed. The empty-profile smoke did not hash any legacy files and therefore missed the defect.

Revision277 changes all three 1 MiB local buffers in `storage_hash_file`, `sha256_file`, and `download_translation_model` to 64 KiB heap-backed `Vec<u8>` buffers. This avoids consuming the thread stack and reduces transient buffer size. A Rust test hashes a deterministic 256 KiB + 137 byte file through both hash helpers to verify multi-chunk correctness. The existing storage safety regression script asserts that no 1 MiB local byte-array buffer remains in Rust source.

"""
if "Windows stack-overflow root cause and correction" not in audit:
    marker = "## Regression and verification"
    if marker not in audit:
        raise SystemExit("Audit section anchor missing")
    audit = audit.replace(marker, section + marker, 1)
audit_path.write_text(audit, encoding="utf-8", newline="\n")

results_path = root / "docs/REVISION277_TEST_RESULTS.md"
results = results_path.read_text(encoding="utf-8")
results += "\n## Windows stack-overflow correction\n\nThe startup diagnostics localized the crash to the first legacy data scan. The root cause was a 1 MiB stack-local byte array in storage_hash_file, matching the default Windows thread stack size. All three 1 MiB local buffers (storage hash, translation model hash, translation model download) are now 64 KiB heap buffers. A Rust test validates both SHA-256 helpers against a 256 KiB + 137 byte payload spanning multiple chunks. Windows CI must pass the seeded legacy migration test after this correction.\n"
results_path.write_text(results, encoding="utf-8", newline="\n")

print("Revision277 64 KiB heap hash-buffer fix and regression assertions applied.")
