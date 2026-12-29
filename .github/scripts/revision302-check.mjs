import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const patch = readFileSync('.github/scripts/patch-revision302-mode-switch-backing.py', 'utf8');
for (const required of [
  'OLD = "0.3.263"',
  'NEW = "0.3.264"',
  '.app-shell.library-shell .library-controls .mode-switch',
  'background-color: #212121 !important;',
  'check-revision302-mode-switch-backing',
  'scripts/check-revision300-library-frame-palette.mjs',
  'scripts/check-revision301-library-window-chrome.mjs',
  'docs/REVISION302_MODE_SWITCH_BACKING.md',
]) assert.ok(patch.includes(required), 'Revision302 patch contract includes ' + required);
for (const forbidden of [
  '.app-shell.library-shell .library-layout',
  '.app-shell.library-shell .library-target-pane',
  '.app-shell.library-shell .part-row',
  '.app-shell.library-shell .category-tile',
  '.app-shell.library-shell .library-controls .mode-switch button',
]) assert.ok(!patch.includes(forbidden), 'Revision302 must not target inner surfaces/buttons: ' + forbidden);
console.log('Revision302 patch contract PASS: targets actual mode-switch backing only.');
