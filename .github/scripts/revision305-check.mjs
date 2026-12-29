import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const patch = readFileSync('.github/scripts/patch-revision305-library-palette-correction.py', 'utf8');
for (const token of [
  'OLD, NEW = "0.3.266", "0.3.267"',
  'Revision305: match Library surfaces to the actual input-window palette.',
  '--library-frame: #151515;',
  '--library-content: #1f1f1f;',
  '--library-control: #272727;',
  '--library-divider: #303030;',
  '--library-border: #3a3a3a;',
  '.app-shell.library-shell > .topbar',
  '.app-shell.library-shell .pane-results',
  '.app-shell.library-shell .pane-part-list',
  '.app-shell.library-shell .category-tile-wrap:not(.selected)',
  String.raw`OLD.replace(".", r"\\.")`,
  'check:revision305-library-palette-correction',
  'REVISION305_LIBRARY_PALETTE_CORRECTION.md',
]) assert.ok(patch.includes(token), 'Revision305 patch contract includes ' + token);
for (const forbidden of [
  '.app-shell.library-shell .editor-shell',
  '.app-shell.library-shell .field-body',
  '.app-shell.library-shell .pane-part-list .part-row.selected',
  '.app-shell.library-shell .category-tile-wrap.selected',
]) assert.ok(!patch.includes(forbidden), 'Revision305 must preserve this UI/state: ' + forbidden);
console.log('Revision305 patch contract PASS: input-window color sources, Library-only selectors and app-version migration are present.');
