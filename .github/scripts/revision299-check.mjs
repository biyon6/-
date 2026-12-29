import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { findPartReorderPointerTargetFromPointer, findNearestPartReorderHitFromPointer } from '../src/lib/partReorderDrop.ts';

const read = path => readFileSync(path, 'utf8').replace(/\r\n?/g, '\n');
const cards = [
  { partId: '1', categoryId: 'cat', left: 0, right: 100, top: 0, bottom: 50 },
  { partId: '2', categoryId: 'cat', left: 103, right: 203, top: 0, bottom: 50 },
  { partId: '3', categoryId: 'cat', left: 206, right: 306, top: 0, bottom: 50 },
  { partId: '4', categoryId: 'cat', left: 0, right: 100, top: 53, bottom: 103 },
  { partId: '5', categoryId: 'cat', left: 103, right: 203, top: 53, bottom: 103 },
  { partId: '6', categoryId: 'cat', left: 206, right: 306, top: 53, bottom: 103 },
];
const after3 = findPartReorderPointerTargetFromPointer(309, 25, cards, ['5'], 16);
const before4 = findPartReorderPointerTargetFromPointer(-3, 70, cards, ['5'], 16);
assert.deepEqual(after3, {
  logicalHit: { partId: '4', position: 'before' },
  indicatorHit: { partId: '3', position: 'after' },
}, 'hovering the right edge of card 3 keeps the bar at card 3 while preserving the before-4 logical slot');
assert.deepEqual(before4, {
  logicalHit: { partId: '4', position: 'before' },
  indicatorHit: { partId: '4', position: 'before' },
}, 'hovering the left edge of card 4 shows the bar on card 4');
assert.deepEqual(after3.logicalHit, before4.logicalHit, 'both visual edges commit to the exact same logical slot');
assert.deepEqual(findNearestPartReorderHitFromPointer(309, 25, cards, ['5'], 16), after3.logicalHit,
  'legacy logical-target helper remains backward-compatible');
function reorder(ids, movingIds, targetId, position) {
  const moving = new Set(movingIds);
  const group = ids.filter(id => moving.has(id));
  const rest = ids.filter(id => !moving.has(id));
  const at = rest.indexOf(targetId);
  assert.notEqual(at, -1);
  rest.splice(at + (position === 'after' ? 1 : 0), 0, ...group);
  return rest;
}
const ids = ['1', '2', '3', '4', '5', '6'];
assert.deepEqual(reorder(ids, ['5'], after3.logicalHit.partId, after3.logicalHit.position),
  reorder(ids, ['5'], before4.logicalHit.partId, before4.logicalHit.position),
  'marker-only edge changes cannot change the committed movement result');

const library = read('src/lib/Library.svelte');
const helper = read('src/lib/partReorderDrop.ts');
const css = read('src/app.css');
const pkg = JSON.parse(read('package.json'));
const lock = JSON.parse(read('package-lock.json'));
const tauri = JSON.parse(read('src-tauri/tauri.conf.json'));
const cargo = read('src-tauri/Cargo.toml');
const cargoLock = read('src-tauri/Cargo.lock');
const editor = read('src/lib/Editor.svelte');
assert.match(helper, /logicalHit:\s*canonicalizePartReorderHitFromEligible\(indicatorHit/);
assert.match(library, /reorderPosition:logicalTarget\.position,reorderStoragePosition:storagePosition/);
assert.match(library, /reorderIndicatorPartId:indicatorTarget\.partId,reorderIndicatorPosition:indicatorTarget\.position/);
assert.match(library, /partId:target\.reorderIndicatorPartId\?\?target\.reorderPartId,position:target\.reorderIndicatorPosition\?\?target\.reorderPosition/);
assert.match(library, /const movingIds=target\.reorderReverseMovingIds\?\[\.\.\.drag\.ids\]\.reverse\(\):drag\.ids/);
assert.match(css, /\.pane-part-list \.part-row\.reorder-drop-before::before,[\s\S]*?\.pane-part-list \.part-row\.reorder-drop-after::before/);
assert.match(css, /--bg:\s*#212121;/i);
assert.match(css, /--surface:\s*#292929;/i);
assert.match(css, /--surface-2:\s*#303030;/i);
assert.match(css, /--surface-3:\s*#383838;/i);
assert.match(css, /--border:\s*#484848;/i);
assert.match(css, /--border-soft:\s*#3b3b3b;/i);
for (const value of ['#D7F83A', '#E3FF59', '#293018', '#F0128B', '#FF3C9D', '#351527', '#FF83BF']) {
  assert.ok(css.includes(value), `required accent value remains unchanged: ${value}`);
}
assert.equal(pkg.version, '0.3.261');
assert.equal(lock.version, pkg.version);
assert.equal(lock.packages[''].version, pkg.version);
assert.equal(tauri.version, pkg.version);
assert.match(cargo, new RegExp(`version = "${pkg.version.replaceAll('.', '\\.')}"`));
assert.match(cargoLock, new RegExp(`name = "prompt-studio"\\s+version = "${pkg.version.replaceAll('.', '\\.')}"`));
assert.match(editor, new RegExp(`<span class="version-tag"[^>]*>${pkg.version.replaceAll('.', '\\.')}<\\/span>`));
assert.equal(pkg.scripts['check:revision299-drag-indicator-palette'],
  'node --disable-warning=ExperimentalWarning --experimental-strip-types scripts/check-revision299-drag-indicator-palette.mjs');
console.log('Revision299 PASS: wrap-edge visual indicator is separated from logical reorder target; movement mapping, dark-gray palette, accent colors and version contracts verified.');
