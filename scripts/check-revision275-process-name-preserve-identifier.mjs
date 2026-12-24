import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read=p=>readFileSync(p,'utf8');
const tauri=JSON.parse(read('src-tauri/tauri.conf.json'));
assert.equal(tauri.version,'0.3.241'); assert.equal(tauri.identifier,'jp.promptstudio'); assert.equal(tauri.mainBinaryName,'LotPrompt');
assert.match(read('src-tauri/Cargo.toml'),/name = "prompt-studio"/);
const hooks=read('src-tauri/windows/nsis-hooks.nsh'); assert.match(hooks,/NSIS_HOOK_PREINSTALL/); assert.match(hooks,/CheckIfAppIsRunning .*prompt-studio\.exe/); assert.match(hooks,/Delete .*prompt-studio\.exe/);
const native=read('src-tauri/src/lib.rs'); assert.match(native,/jp\.promptstudio/); assert.ok(!native.includes('join("PromptStudio")'),'active data resolver no longer uses legacy folder');
console.log('Revision275 process name / identifier separation verified.');
