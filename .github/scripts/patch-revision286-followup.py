from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def read(rel: str) -> str:
    return (root / rel).read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    (root / rel).write_text(content, encoding="utf-8", newline="")

# The completed-mode cut shared an anchor with an adjacent, still-supported Negative-set
# deletion handler. Restore that unrelated handler rather than sacrificing existing CRUD.
path = "src/lib/Library.svelte"
s = read(path)
handler = """  async function deleteNegativeImmediately(item:PromptSet){
    try{await call('delete_negative_set',{setId:item.id});notify(`Negativeセット「${item.name}」を削除しました（Ctrl+Zで復元できます）`);}
    catch(error){notify(`Negativeセットを削除できませんでした: ${error}`);}
  }

"""
if "async function deleteNegativeImmediately(item:PromptSet)" not in s:
    anchor = "  async function deletePartImmediately(part:Part){"
    if s.count(anchor) != 1:
        raise SystemExit("Revision286 follow-up: expected one deletePartImmediately anchor")
    s = s.replace(anchor, handler + anchor, 1)
write(path, s)

# Removing the Completed save destination left an empty disjunction in the category
# refresh error guard. Preserve the remaining supported part-save dialog conditions.
path = "src/lib/Editor.svelte"
s = read(path)
old = "saveDialog==='part-selection'||)){"
new = "saveDialog==='part-selection')){"
if s.count(old) != 1:
    raise SystemExit(f"Revision286 follow-up: malformed category guard count is {s.count(old)}")
s = s.replace(old, new, 1)
write(path, s)

# Make the Revision286 contract explicitly protect the independent Negative-set delete path.
path = "scripts/check-revision286-completed-removal.mjs"
s = read(path)
needle = "console.log('Revision286 completed-runtime removal, event-driven sync, legacy-data retention, and draft-exit-flush contract passed.');"
assertion = "assert.match(library, /async function deleteNegativeImmediately\\(item:PromptSet\\)/);\n"
if assertion not in s:
    if s.count(needle) != 1:
        raise SystemExit("Revision286 follow-up: regression-test insertion anchor missing")
    s = s.replace(needle, assertion + needle, 1)
write(path, s)

# Append a permanent root-cause/prevention note to the application handoff artifacts.
path = "docs/REVISION286_COMPLETED_REMOVAL.md"
s = read(path)
extra = """

## Follow-up correction found by production Svelte validation

- Root cause: the first feature-removal patch cut the Completed delete handler through the adjacent Negative-set delete handler because both shared the same function-range boundary. It also removed the Completed clause from a compact save-category condition but left an empty `||` operand.
- Correction: restore `deleteNegativeImmediately` unchanged for the supported Negative-set manager and close the category-refresh guard around only the remaining part-save dialog states.
- Prevention: a Revision286 regression assertion now explicitly requires the Negative-set delete handler; the Windows `svelte-check` remains a required release gate. Do not broaden function cuts across adjacent handlers or treat source-regex tests as a substitute for the compiler.
"""
if "## Follow-up correction found by production Svelte validation" not in s:
    s += extra
write(path, s)
print("Revision286 follow-up: restored Negative-set deletion, fixed category guard, and strengthened regression contract.")
