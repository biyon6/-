import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read=p=>readFileSync(p,'utf8'); const settings=read('src/lib/SettingsPanel.svelte'); const native=read('src-tauri/src/lib.rs'); const storage=read('src-tauri/src/storage_migration.rs');
for(const token of ['内容を照合','旧保存先を削除','safeToDelete','unresolvedCount','translationExcludedCount','SQLite','WebView probe'])assert.ok(settings.includes(token),`comparison UI includes ${token}`);
assert.match(settings,/disabled=\{!storageComparison\?\.safeToDelete/); assert.match(native,/fn compare_storage_data/); assert.match(native,/fn delete_legacy_storage_data/);
for(const token of ['current_updated','legacy_updated','current_missing','legacy_only_post_migration','current_only_post_migration'])assert.ok(storage.includes(token),`comparison classification ${token}`);
console.log('Revision276 storage comparison contracts verified.');
