from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def write(rel, value):
    (root / rel).write_text(value, encoding="utf-8", newline="")

lib = root / "src-tauri/src/lib.rs"
s = lib.read_text(encoding="utf-8")
broken = "    #[test]\n}\n\n\nfn data_dir() -> Result<PathBuf, String> {"
if broken not in s:
    raise SystemExit("R294 expected trailing empty test attribute was not found")
s = s.replace(broken, "}\n\n\nfn data_dir() -> Result<PathBuf, String> {", 1)
while "    #[test]\n    #[test]\n" in s:
    s = s.replace("    #[test]\n    #[test]\n", "    #[test]\n", 1)
lib.write_text(s, encoding="utf-8", newline="")

write("docs/REVISION294_R293_RUST_TEST_CLEANUP.md", """# Revision294 — complete R293 Rust-test cleanup

R293 correctly removed the permanent storage-comparison/delete/probe implementation and added the idle working-set trim, but its generated source left one empty test attribute after removing obsolete comparison-only test bodies.

R294 removes the final empty test attribute and duplicate adjacent test attributes. No production behavior, persistent data format, migration path, memory-trim policy, or UI behavior is changed.

The existing R293 regression contract is strengthened so this generated Rust-test-module artifact cannot recur.
""")

print("R294 applied: fixed R293 generated Rust test cleanup.")
