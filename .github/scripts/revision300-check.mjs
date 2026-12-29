import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const css = readFileSync('src/app.css', 'utf8');
const source = readFileSync('.github/scripts/patch-revision300-library-frame-palette.py', 'utf8');
for (const color of ['#212121', '#3b3b3b', '#292929', '#303030']) assert.ok(source.includes(color), `Revision300 contract is missing ${color}`);
assert.ok(source.includes('check:revision300-library-frame-palette'));
assert.ok(css.includes('#212121'), 'current CSS base color exists');
console.log('Revision300 patch contract PASS');
