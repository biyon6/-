import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const patch = readFileSync('.github/scripts/patch-revision306-bulk-replace-window.py', 'utf8');
for (const token of [
  'OLD, NEW = "0.3.267", "0.3.268"',
  'startMarker: \'【女の服】\', endMarker: \'【女の\'',
  '<Icon name="trash" size={13}/>',
  '/* Revision306: bulk window identity and lime-yellow controls. */',
  'background: var(--accent-lime, #D7F83A);',
  'color: #000000;',
  '.bulk-replace-check input { accent-color: var(--accent-lime, #D7F83A); }',
  '.bulk-replace-window .bulk-replace-rules-heading .subtle-button.compact',
  '.bulk-operation-mode button.chosen',
  'Revision208 default end-marker assertion',
  'check-revision208-display-focus-interval-autoclose.mjs',
  'endMarker: \'【女の表情】\'',
  'endMarker: \'【女の\'',
  'check:revision306-bulk-replace-window-appearance',
  'REVISION306_BULK_REPLACE_WINDOW_APPEARANCE.md',
  'OLD.replace(".", r"\\\\.")',
]) {
  assert.ok(patch.includes(token), 'Revision306 patch contract includes ' + token);
}

const styleStart = patch.indexOf('style_addition = r"""');
const styleEnd = patch.indexOf('"""', styleStart + 'style_addition = r"""'.length);
assert.notEqual(styleStart, -1, 'patch has a dedicated CSS addition block');
assert.ok(styleEnd > styleStart, 'CSS addition block is closed');
const css = patch.slice(styleStart, styleEnd);
assert.doesNotMatch(css, /(?:^|[;{]\s*)(?:display|position|width|height|min-width|max-width|min-height|max-height|flex|grid-template-columns|gap|padding|margin|overflow|z-index|cursor|pointer-events|transition|transform|animation)\s*:/i,
  'Revision306 CSS block must not change layout or behavior');
const addButton = css.match(/\.bulk-replace-window \.bulk-replace-rules-heading \.subtle-button\.compact\s*\{([^}]*)\}/);
assert.ok(addButton, 'rule-add styling exists');
assert.doesNotMatch(addButton[1], /(?:^|[;{]\s*)(?:background|color)\s*:/,
  'rule-add button background/text are unchanged');
const chosen = css.match(/\.bulk-operation-mode button\.chosen\s*\{([^}]*)\}/);
assert.ok(chosen, 'selected operation tab styling exists');
assert.doesNotMatch(chosen[1], /(?:^|[;{]\s*)(?:background|color)\s*:/,
  'selected tab background/text are unchanged');

for (const forbidden of [
  'src-tauri/src/lib.rs',
  'applyBulkPromptIntervalReplacements',
  'function submit(',
  'setInterval(',
  'setTimeout(',
]) {
  assert.ok(!patch.includes(forbidden), 'Revision306 must not introduce behavior/perf changes: ' + forbidden);
}
console.log('Revision306 patch contract PASS: scoped UI-only change, exact default anchor, shared icon, accent rules, and synchronized version migration.');
