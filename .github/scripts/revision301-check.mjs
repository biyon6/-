import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const patch = readFileSync('.github/scripts/patch-revision301-library-window-chrome.py', 'utf8');
for (const required of [
  'Revision300: Library frame palette.',
  '.app-shell.library-shell > .topbar',
  '.app-shell.library-shell > .library-controls',
  'check:revision301-library-window-chrome',
  '0.3.263',
  'DEVELOPMENT-HANDOFF-REVISION173.md',
  'docs/REVISION301_LIBRARY_WINDOW_CHROME.md',
]) assert.ok(patch.includes(required), 'Revision301 patch contract contains ' + required);
for (const forbidden of [
  '.app-shell.library-shell .library-layout',
  '.app-shell.library-shell .library-target-pane',
  '.app-shell.library-shell .part-row',
  '.app-shell.library-shell .category-tile',
]) assert.ok(!patch.includes(forbidden), 'Revision301 must not recolor internal surface selector ' + forbidden);
console.log('Revision301 patch contract PASS: target limited to titlebar and mode-controls row.');
