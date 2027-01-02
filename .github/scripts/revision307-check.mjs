// Revision308 CI retry: trigger through a path already watched by the default-branch workflow.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const patch = readFileSync('.github/scripts/patch-revision307-copy-undo-history-quota.py', 'utf8');
const workflow = readFileSync('.github/workflows/build-release.yml', 'utf8');
for (const token of [
  'OLD, NEW = "0.3.268", "0.3.269"',
  'src/lib/promptCopyHistoryPersistence.ts',
  'PROMPT_COPY_HISTORY_STORAGE_CHAR_LIMIT = 96 * 1024',
  'writeBoundedPromptCopyHistory(localStorage,key,history,promptCopyHistoryFallbackByKey',
  'sessionHistory=promptCopyHistoryFallbackByKey.get(key)',
  'function recordPromptCopyAction(before:PrivateEditorState,after:PrivateEditorState,description:string,focusField:PromptCopyFocusField):boolean',
  '保存領域不足のため、取り消し履歴はこのセッション中のみ保持されます',
  'check:revision307-copy-undo-history-quota',
  'QuotaExceededError',
  'trimPromptCopyHistoryToLimit',
  'saved-prompt-data',
  'docs/REVISION307_COPY_UNDO_HISTORY_QUOTA.md',
]) assert.ok(patch.includes(token), 'Revision307 source patch must include: ' + token);
assert.ok(workflow.includes('.github/scripts/patch-revision307-copy-undo-history-quota.py'), 'workflow watches the Revision307 patch');
assert.ok(workflow.includes('.github/scripts/revision307-check.mjs'), 'workflow watches the Revision307 patch contract');
assert.ok(workflow.includes('Apply Revision307 bounded copy Undo history persistence'), 'workflow applies Revision307 after Revision306');
assert.ok(workflow.includes('check:revision307-copy-undo-history-quota'), 'workflow requires the generated quota regression test');
assert.ok(workflow.includes('Expected exactly 124 Revision203-308'), 'workflow enforces all 123 inherited/current checks');
assert.ok(workflow.includes('if ($checks.Count -ne 124)'), 'workflow compares the actual regression count against 123');
assert.ok(workflow.includes('Revision307 copy Undo history quota patch SHA-256'), 'manifest records Revision307 patch hash');
assert.ok(workflow.includes('scripts/check-revision307-copy-undo-history-quota.mjs'), 'workflow requires the generated regression test');
assert.ok(workflow.includes('docs/REVISION307_COPY_UNDO_HISTORY_QUOTA.md'), 'workflow requires the generated handoff note');
assert.ok(workflow.includes('Lot.Prompt_0.3.271_x64-setup.exe'), 'release artifact version is synchronized');
assert.ok(!workflow.includes('Expected exactly 123 Revision203-307'), 'old check count is not retained');
assert.ok(workflow.includes('check:revision308-selected-text-color-and-tabset-titles'), 'Revision308 focused check is added after applying its patch');
console.log('Revision307 patch contract PASS: scoped quota-safe history fallback, focused test, version and release pipeline wiring.');
