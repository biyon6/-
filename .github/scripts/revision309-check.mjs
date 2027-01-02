import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const workflow = readFileSync('.github/workflows/build-release.yml', 'utf8');
const loader = readFileSync('.github/scripts/patch-revision309-selection-color-tab-titles.py', 'utf8');
for (const token of [
  'Revision309 repairs actual selection overlay and expands Positive/Negative tab sets to 18',
  'check:revision309-selection-color-tab-titles',
  'check:revision310-live-text-color-picker',
  'RUN_REGRESSION_CHECK=check:revision309-selection-color-tab-titles',
  'RUN_REGRESSION_CHECK=check:revision311-manual-update-versioned-recovery',
  'RUN_REGRESSION_CHECK=check:revision312-selection-overlay-and-recovery-retention',
  'Expected exactly 124 Revision203-308',
  'if ($checks.Count -ne 124)',
  'Lot.Prompt_0.3.272_x64-setup.exe',
  'LotPrompt-v0.3.272-Revision250-312-CompleteSource.zip',
  'EXPECTED_PATCH_SHA256',
  'EXPECTED_B64_SHA256',
  'revision309-patch.bz2.b64',
  'subprocess.run(["git", "apply", "--check", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)]',
  'subprocess.run(["git", "apply", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)]',
]) assert.ok(workflow.includes(token) || loader.includes(token), 'Revision309 workflow/loader contract is missing: ' + token);
assert.ok(workflow.includes('.github/scripts/patch-revision309-selection-color-tab-titles.py'));
assert.ok(workflow.includes('.github/scripts/revision309-patch.bz2.b64'));
assert.ok(workflow.includes('.github/scripts/revision309-check.mjs'));
assert.ok(workflow.includes('scripts/check-revision309-selection-color-tab-titles.mjs'));
assert.ok(workflow.includes('REVISION_TOTAL_CHECK_COUNT=$($checks.Count + 4)'));
assert.ok(workflow.includes('RUN_REGRESSION_CHECK=check:revision310-live-text-color-picker'));
console.log('Revision309 CI contract PASS: payload, loader, source test, 124 inherited checks and installer workflow wiring.');
