from pathlib import Path
import json
import re
import sys

root = Path(sys.argv[1]).resolve()

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def write(rel, text):
    (root / rel).write_text(text, encoding="utf-8", newline="")

def replace_once(rel, old, new, label):
    path = root / rel
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"R290 {rel} {label}: expected one anchor, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="")

# Each native WebView uses a single route. Do not eagerly import all five page components.
app_path = "src/App.svelte"
old_imports = """  import Library from './lib/Library.svelte';
  import Editor from './lib/Editor.svelte';
  import BulkReplaceWindow from './lib/BulkReplaceWindow.svelte';
  import SaveCategoryPicker from './lib/SaveCategoryPicker.svelte';
  import PromptTabPopout from './lib/PromptTabPopout.svelte';
"""
new_imports = """  // Each WebView mounts one route; load only that view to limit per-window JS module/heap work.
  let ViewComponent: any = null;
  let viewLoadError = '';
"""
replace_once(app_path, old_imports, new_imports, "remove eager view imports")

old_tail = """  const editorWindowLabel = (view === 'editor-right' || view === 'editor-3' || view === 'editor-4' || view === 'editor-5' || view === 'editor-6' || view === 'editor-7' || view === 'editor-8' || view === 'editor-9' ? view : 'editor') as import('./lib/types').PromptEditorWindowLabel;
  const editorSide: 'L' | 'R' = view === 'editor-right' ? 'R' : 'L';
</script>

{#if tabPopoutWindow}
  <PromptTabPopout />
{:else if bulkReplaceWindow}
  <BulkReplaceWindow />
{:else if saveCategoryPickerWindow}
  <SaveCategoryPicker />
{:else if editorWindow}
  <Editor windowSide={editorSide} windowLabel={editorWindowLabel} />
{:else}
  <Library />
{/if}
"""
new_tail = """  const editorWindowLabel = (view === 'editor-right' || view === 'editor-3' || view === 'editor-4' || view === 'editor-5' || view === 'editor-6' || view === 'editor-7' || view === 'editor-8' || view === 'editor-9' ? view : 'editor') as import('./lib/types').PromptEditorWindowLabel;
  const editorSide: 'L' | 'R' = view === 'editor-right' ? 'R' : 'L';
  onMount(() => {
    let cancelled = false;
    const loadView = async () => {
      try {
        const loadedModule = tabPopoutWindow
          ? await import('./lib/PromptTabPopout.svelte')
          : bulkReplaceWindow
            ? await import('./lib/BulkReplaceWindow.svelte')
            : saveCategoryPickerWindow
              ? await import('./lib/SaveCategoryPicker.svelte')
              : editorWindow
                ? await import('./lib/Editor.svelte')
                : await import('./lib/Library.svelte');
        if (!cancelled) ViewComponent = loadedModule.default;
      } catch (error) {
        if (!cancelled) {
          viewLoadError = String(error);
          console.error('Lot Prompt view chunk failed to load', error);
        }
      }
    };
    void loadView();
    return () => { cancelled = true; };
  });
</script>

{#if ViewComponent && editorWindow}
  <svelte:component this={ViewComponent} windowSide={editorSide} windowLabel={editorWindowLabel} />
{:else if ViewComponent}
  <svelte:component this={ViewComponent} />
{:else if viewLoadError}
  <main role="alert" class="view-load-error">画面の読み込みに失敗しました。アプリを再起動してください。</main>
{:else}
  <main role="status" aria-live="polite" class="view-loading">読み込み中…</main>
{/if}
"""
replace_once(app_path, old_imports, new_imports, "remove eager view imports") if False else None
replace_once(app_path, old_tail, new_tail, "install route-specific component loader")

for rel in ("src/lib/Editor.svelte", "src/lib/Library.svelte"):
    replace_once(rel, "0.3.253", "0.3.254", "version badge")

pkg_path = root / "package.json"
pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
if pkg.get("version") != "0.3.253":
    raise SystemExit("R290 package.json version mismatch")
pkg["version"] = "0.3.254"
pkg.setdefault("scripts", {})["check:revision290-route-lazy-loading-memory"] = "node scripts/check-revision290-route-lazy-loading-memory.mjs"
pkg_path.write_text(json.dumps(pkg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")

lock_path = root / "package-lock.json"
lock = json.loads(lock_path.read_text(encoding="utf-8"))
if lock.get("version") != "0.3.253" or lock.get("packages", {}).get("", {}).get("version") != "0.3.253":
    raise SystemExit("R290 package-lock root version mismatch")
lock["version"] = "0.3.254"
lock["packages"][""]["version"] = "0.3.254"
lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")

tauri_path = root / "src-tauri/tauri.conf.json"
tauri = json.loads(tauri_path.read_text(encoding="utf-8"))
if tauri.get("version") != "0.3.253":
    raise SystemExit("R290 tauri.conf.json version mismatch")
tauri["version"] = "0.3.254"
tauri_path.write_text(json.dumps(tauri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")

replace_once("src-tauri/Cargo.toml", 'version = "0.3.253"', 'version = "0.3.254"', "Cargo.toml version")
cargo_lock = read("src-tauri/Cargo.lock")
cargo_lock, count = re.subn(
    r'(\[\[package\]\]\nname = "prompt-studio"\nversion = ")0\.3\.253("\n)',
    r'\g<1>0.3.254\2', cargo_lock, count=1)
if count != 1:
    raise SystemExit("R290 Cargo.lock application package stanza mismatch")
write("src-tauri/Cargo.lock", cargo_lock)

# Carry forward all inherited version contracts; include both escaped RegExp spellings.
migrated = 0
for path in (root / "scripts").glob("check-revision*.mjs"):
    old = path.read_text(encoding="utf-8")
    new = old.replace(r"0\\.3\\.253", r"0\\.3\\.254")
    new = new.replace(r"0\.3\.253", r"0\.3\.254")
    new = new.replace("0.3.253", "0.3.254")
    if new != old:
        path.write_text(new, encoding="utf-8", newline="")
        migrated += 1
if migrated < 80:
    raise SystemExit(f"R290 migrated unexpectedly few version contracts: {migrated}")

# Revision233's old assertion required the now-removed static Svelte tag. Preserve
# its coverage by asserting that the detached-tab route is dynamically imported.
r233 = root / "scripts/check-revision233-tab-drag-popout.mjs"
r233_text = r233.read_text(encoding="utf-8")
old_r233 = "assert.ok(app.includes('<PromptTabPopout />'))"
new_r233 = "assert.ok(app.includes(\"import('./lib/PromptTabPopout.svelte')\"), 'detached-tab window must load the popout route')"
if r233_text.count(old_r233) != 1:
    raise SystemExit("R290 Revision233 contract migration anchor mismatch")
r233.write_text(r233_text.replace(old_r233, new_r233, 1), encoding="utf-8", newline="")

write("scripts/check-revision290-route-lazy-loading-memory.mjs", r'''import assert from 'node:assert/strict';
import fs from 'node:fs';

const app = fs.readFileSync('src/App.svelte', 'utf8');
const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8'));
const lock = JSON.parse(fs.readFileSync('package-lock.json', 'utf8'));
const tauri = JSON.parse(fs.readFileSync('src-tauri/tauri.conf.json', 'utf8'));

assert.equal(pkg.version, '0.3.254');
assert.equal(lock.version, '0.3.254');
assert.equal(lock.packages[''].version, '0.3.254');
assert.equal(tauri.version, '0.3.254');
for (const view of ['Library', 'Editor', 'BulkReplaceWindow', 'SaveCategoryPicker', 'PromptTabPopout']) {
  assert.ok(app.includes("import('./lib/" + view + ".svelte')"), 'route must dynamically import ' + view);
  assert.doesNotMatch(app, new RegExp("import\\s+" + view + "\\s+from\\s+['\"]\\.\\/lib\\/" + view + "\\.svelte['\"]"),
    view + ' must not be eagerly imported by every WebView');
}
assert.match(app, /const loadedModule = tabPopoutWindow[\s\S]*await import\('\.\/lib\/Library\.svelte'\)/);
assert.match(app, /if \(!cancelled\) ViewComponent = loadedModule\.default/);
assert.match(app, /if \(!cancelled\) \{\s*viewLoadError = String\(error\)/);
assert.match(app, /windowSide=\{editorSide\} windowLabel=\{editorWindowLabel\}/,
  'Editor-specific window routing props must remain intact');
assert.match(app, /get_storage_webview_probe/,
  'the existing storage migration/persistence probe must remain intact');
console.log('Revision290 route lazy-loading source checks passed.');
''')

write("scripts/verify-revision290-lazy-chunks.mjs", r'''import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const dir = 'dist/assets';
const files = fs.readdirSync(dir);
const jsFiles = files.filter(file => file.endsWith('.js'));
const entryFiles = jsFiles.filter(file => /^index-[\w-]+\.js$/.test(file));
assert.ok(entryFiles.length >= 1, 'Vite entry JS chunk must exist');
const entry = entryFiles.map(file => fs.readFileSync(path.join(dir, file), 'utf8')).join('\n');
const dynamicImports = [...entry.matchAll(/import\((?:\"|')\.\/[^\"']+\.js(?:\"|')\)/g)];
assert.ok(dynamicImports.length >= 4, 'expected route-specific lazy JS imports; found ' + dynamicImports.length);
for (const view of ['Editor', 'Library', 'BulkReplaceWindow', 'SaveCategoryPicker', 'PromptTabPopout']) {
  assert.ok(jsFiles.some(file => file.includes(view)), 'expected a separate lazy chunk containing ' + view);
}
console.log('Revision290 bundle split passed: ' + jsFiles.length + ' JS chunks, ' + dynamicImports.length + ' dynamic imports in entry.');
''')

write("docs/REVISION290_WEBVIEW_LAZY_LOADING.md", """# Revision290 — route-specific WebView lazy loading

Date: 2026-12-26 JST

## Problem
src/App.svelte statically imported Library, Editor, BulkReplaceWindow, SaveCategoryPicker and PromptTabPopout even though each native WebView chooses exactly one view from its ?view= route. Every WebView therefore loaded/evaluated major view modules it never mounted.

## Change
- Replace five root static component imports with route-selected dynamic imports.
- Mount only the component selected by the existing route flags. Preserve Editor windowSide and windowLabel props and the storage migration probe.
- Keep existing windows, startup preferences and all saved data intact. No SQLite/localStorage/prompt/tab data is deleted or migrated.
- Catch failed dynamic chunk loading and show a recovery message.
- Check route imports before build and check separate route chunks after build.

## Expected effect and limits
Each WebView should parse/evaluate its selected view and shared dependencies instead of all five page modules. This reduces avoidable module/code and associated heap work but does not remove the WebView2 browser, renderer or GPU baseline. Actual private working set must be compared on the user's PC with the same open windows and Library data. No specific RAM reduction is guaranteed without that measurement.

## Acceptance
All inherited R203–R289 checks remain enabled. Also verify Library, all nine Editor routes, right-Positive routing, Mini mode, bulk replace, category picker, and detached-tab popout. Compare total LotPrompt and child msedgewebview2 Private Working Set at stable idle.
""")
write("docs/REVISION290_TEST_RESULTS.md", """# Revision290 test results

- Source check: scripts/check-revision290-route-lazy-loading-memory.mjs.
- Post-build chunk check: scripts/verify-revision290-lazy-chunks.mjs.
- CI must record inherited regression checks, source redundancy audit, production build, chunk split check, Rust tests, Windows installer verification, migration/repeat-startup/stale-PID tests and release-asset readback.
- User-machine memory delta is not measured by the CI environment.
""")

print(f"R290 patch applied; {migrated} existing version-contract files migrated.")
