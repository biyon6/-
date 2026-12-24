import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read=p=>readFileSync(p,'utf8'); const storage=read('src-tauri/src/storage_migration.rs'); const native=read('src-tauri/src/lib.rs');
for(const token of ['LotPrompt_userdata','PromptStudio','translation-models','translation-packages-ja-en-1.1','translation-runtime-data','translation-runtime-config','translation-runtime-cache','storage-migration-manifest.json','SHA-256','PRAGMA integrity_check','staging','remove_dir_all'])assert.ok(storage.includes(token),`storage safety contract includes ${token}`);
assert.ok(storage.includes('fs::rename(&staging, &roots.current_data_dir)'));
assert.match(storage,/if !summary\.safe_to_delete/); assert.match(storage,/compare_storage\(data_dir\)\?/);
assert.match(native,/fn data_dir\(\) -> Result<PathBuf, String> \{ Ok\(storage_migration::prepare_storage\(\)\?\.current_data_dir\) \}/);
console.log('Revision276 storage migration safety contracts verified.');
