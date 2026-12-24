import assert from 'node:assert/strict';
import fs from 'node:fs';
import {
  freePaneWorkspaceExtent,
  resizePaneFreeRectsAsGroup,
  resizePaneFreeRectsAsGroupSnapped,
  restorePaneFreeRectFromStorage,
} from '../src/lib/libraryLayout.ts';

const read = p => fs.readFileSync(new URL(p, import.meta.url), 'utf8');
const library = read('../src/lib/Library.svelte');
const css = read('../src/app.css');
const pkg = JSON.parse(read('../package.json'));

assert.equal(pkg.version, '0.3.245');
assert.deepEqual(freePaneWorkspaceExtent([
  {id:1,slot:'positive',x:-12,y:-8,width:30,height:30},
  {id:2,slot:'negative',x:145,y:121,width:25,height:20},
]), {width:170,height:141});
assert.deepEqual(restorePaneFreeRectFromStorage({x:-12,y:125,width:30,height:40}), {x:-12,y:125,width:30,height:40});

const rects = [
  {x:0,y:0,width:30,height:30},
  {x:0,y:50,width:20,height:30},
];
const blockers = [
  {paneId:10,rect:{x:38.7,y:0,width:20,height:30}},
  {paneId:11,rect:{x:100,y:50,width:10,height:30}},
];
const snapped = resizePaneFreeRectsAsGroupSnapped(
  rects,'right',8.2,0,blockers,Infinity,Infinity,0.5,0.5,1.0,0,null,
);
assert.ok(Math.abs(snapped.rects[0].width - 38.7) < 1e-9, 'group resize magnet must pull the first selected edge to its neighbor');
assert.ok(Math.abs(snapped.rects[1].width - 28.7) < 1e-9, 'the same magnetic delta must apply to every selected pane');
assert.equal(snapped.snap.x?.paneId, 10);
const constrainedOnly = resizePaneFreeRectsAsGroup(rects,'right',8.2,0,blockers);
assert.ok(Math.abs(constrainedOnly[0].width - 38.2) < 1e-9);
assert.ok(Math.abs(constrainedOnly[1].width - 28.2) < 1e-9);

assert.match(library,/freePaneScrollExtent = paneCountMode==='free' \? freePaneWorkspaceExtent\(libraryPanes\)/);
assert.match(library,/free-pane-scroll-extent/);
assert.match(library,/resizePaneFreeRectsAsGroupSnapped/);
assert.match(library,/edgeSnap=snappedGroup\.snap/);
assert.match(library,/8\/width\*100,8\/height\*100,drag\.edgeSnap\?\?null/);
assert.equal((library.match(/class="free-pane-scroll-extent"/g)||[]).length,2);
assert.match(css,/\.library-pane-grid\.free-pane-layout > \.free-pane-scroll-extent/);

console.log('Revision280: deterministic free-pane overflow extent and one shared magnetic resize snap passed.');
