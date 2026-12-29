import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const patch = readFileSync('.github/scripts/patch-revision303-library-palette.py', 'utf8');
for (const token of [
  'OLD, NEW = "0.3.264", "0.3.265"',
  'Revision303: align Library neutral surfaces to the input-window palette only.',
  '--library-frame: #212121;',
  '--library-content: #1f1f1f;',
  '--library-control: #272727;',
  '--library-divider: #303030;',
  '--library-border: #3a3a3a;',
  '.app-shell.library-shell .library-target-pane',
  '.app-shell.library-shell .pane-results',
  '.app-shell.library-shell .pane-part-list',
  '.app-shell.library-shell .category-tile-wrap:not(.selected)',
  'check:revision303-library-palette',
  'REVISION303_LIBRARY_PALETTE_ALIGNMENT.md',
]) assert.ok(patch.includes(token), 'Revision303 patch contract includes ' + token);
for (const forbidden of [
  '.app-shell.library-shell .editor-shell',
  '.app-shell.library-shell .field-body',
  '.app-shell.library-shell .pane-part-list .part-row.selected',
  '.app-shell.library-shell .category-tile-wrap.selected',
]) assert.ok(!patch.includes(forbidden), 'Revision303 must preserve this UI/state: ' + forbidden);
console.log('Revision303 patch contract PASS: Library-only palette scope and app-version migration are present.');
