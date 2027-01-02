import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const workflow = readFileSync('.github/workflows/build-release.yml', 'utf8');
const loader = readFileSync('.github/scripts/patch-revision308-selected-text-color-and-tabset-titles.py', 'utf8');

for (const token of [
  'Revision308 selected-range text colors and independent Positive/Negative tab-set titles',
  'check:revision308-selected-text-color-and-tabset-titles',
  'Expected exactly 124 Revision203-308',
  'if ($checks.Count -ne 124)',
  'Lot.Prompt_0.3.271_x64-setup.exe',
  'LotPrompt-v0.3.271-Revision250-311-CompleteSource.zip',
  'v0.3.271',
  'EXPECTED_PATCH_SHA256',
  'EXPECTED_B64_SHA256',
  'EXPECTED_CHUNKS = 14',
  'subprocess.run(["git", "apply", "--check", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)]',
  'subprocess.run(["git", "apply", "--exclude=SOURCE-PATCH-MANIFEST.txt", str(patch_path)]',
  'revision308-payload-chunks',
]) {
  assert.ok(workflow.includes(token) || loader.includes(token),
    'Revision308 CI/build pipeline contract is missing: ' + token);
}

assert.ok(workflow.includes('.github/scripts/revision308-payload-chunks/**'),
  'workflow must trigger for a Revision308 payload update');
assert.ok(workflow.includes('.github/scripts/revision308-check.mjs'),
  'workflow must execute its Revision308 CI contract check');
assert.ok(workflow.includes('scripts/check-revision308-selected-text-color-and-tabset-titles.mjs'),
  'workflow must require the Revision308 targeted source check');
console.log('Revision308 CI contract PASS: verified payload loader, exact 14-chunk contract, 124 regressions and v0.3.271 release wiring.');
