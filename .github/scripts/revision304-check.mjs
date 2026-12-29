import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const patch = readFileSync('.github/scripts/patch-revision304-storage-comparison-dead-code-cleanup.py', 'utf8');
for (const token of [
  'OLD, NEW = "0.3.265", "0.3.266"',
  'storage_relative_key',
  '#[cfg(not(windows))]',
  '_ignored_active_completed_id = active_completed_id',
  'let conn = Connection::open_in_memory().unwrap();',
  'check:revision304-storage-comparison-dead-code-cleanup',
  'REVISION304_STORAGE_COMPARISON_DEAD_CODE_CLEANUP.md',
]) assert.ok(patch.includes(token), 'Revision304 patch contract includes ' + token);
for (const forbidden of [
  'UPDATE draft_state SET positive=?1,negative=?2,active_completed_id=NULL',
  'storage_ensure_migrated() -> Result<PathBuf, String> {',
]) assert.ok(!patch.includes(forbidden), 'Revision304 patch must not change storage migration or draft behavior: ' + forbidden);
console.log('Revision304 patch contract PASS: cleanup scope is narrow; migration and draft behavior remain intact.');
