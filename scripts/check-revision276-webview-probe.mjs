import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read=p=>readFileSync(p,'utf8'); const app=read('src/App.svelte'); const native=read('src-tauri/src/lib.rs'); const storage=read('src-tauri/src/storage_migration.rs'); const tauri=JSON.parse(read('src-tauri/tauri.conf.json'));
assert.match(app,/localStorage\.setItem\(key,key\)/); assert.match(app,/record_webview_migration_probe/); assert.match(native,/data_directory\(storage_migration::webview_data_dir/); assert.match(native,/window\.data_directory = Some\(storage_migration::webview_data_dir\(&dir\)\)/); assert.match(native,/fn record_webview_migration_probe/); assert.equal(tauri.identifier,'jp.promptstudio'); assert.ok(storage.includes('current_webview_dir')&&storage.includes('legacy_webview_dir'));
console.log('Revision276 WebView migration probe contracts verified.');
