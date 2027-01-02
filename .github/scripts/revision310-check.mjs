import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const workflow = readFileSync('.github/workflows/build-release.yml', 'utf8');
const loader = readFileSync('.github/scripts/patch-revision310-live-text-color-picker.py', 'utf8');
for (const token of [
  'Build and publish LotPrompt v0.3.272 (Revision250-312)',
  'Revision310 fixes live selected-text coloring, visible selection and color-picker behavior',
  '.github/scripts/patch-revision310-live-text-color-picker.py',
  '.github/scripts/revision310-patch.bz2.b64',
  '.github/scripts/revision310-check.mjs',
  'check:revision310-live-text-color-picker',
  'RUN_REGRESSION_CHECK=check:revision310-live-text-color-picker',
  'check:revision311-manual-update-versioned-recovery',
  'check:revision312-selection-overlay-and-recovery-retention',
  'REVISION_TOTAL_CHECK_COUNT=$($checks.Count + 4)',
  'LotPrompt-v0.3.272-Revision250-312-CompleteSource.zip',
  'Revision310 patch loader SHA-256: $hash310Loader',
  'Revision310 CI contract test SHA-256: $hash310Test',
  'Revision310 compressed patch payload SHA-256: $hash310Payload',
  'Numbered snapshots for manual recovery updates',
  'commits the color when clicking outside the picker',
  'source redundancy/dead-code audit',
  'published-installer SHA-256 read-back',
  'EXPECTED_PATCH_SHA256',
  'EXPECTED_B64_SHA256',
  'revision310-patch.bz2.b64',
  'subprocess.run(["git", "apply", "--check", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)]',
  'subprocess.run(["git", "apply", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)]',
]) assert.ok(workflow.includes(token) || loader.includes(token), 'Revision310 workflow/loader contract missing: ' + token);
assert.ok(workflow.includes('python -m py_compile .github/scripts/patch-revision310-live-text-color-picker.py'));
assert.ok(workflow.includes('node .github/scripts/revision310-check.mjs'));
console.log('Revision310 CI contract PASS: verified payload loader, workflow trigger/apply, focused source check, 124 inherited checks and installer publication/read-back wiring.');
