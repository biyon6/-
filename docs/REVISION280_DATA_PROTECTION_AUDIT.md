# Revision280 — Data protection and free-pane geometry audit

## Scope

This revision addresses the remaining free-pane failures reported after the verified Revision274–279 data-protection work.

### Priority 1 — startup safety
The Windows startup stack-overflow correction from Revision277 remains the baseline. Revision280 does not change the storage directory, migration transaction, startup lock identity, EXE identity, or manifest semantics. The new code is limited to Library geometry and therefore does not introduce a new storage write path.

### Priority 2 — free-pane position stability
Free-pane `x/y/width/height` are still stored as percentages of a 100%-sized containing block. The scrollable overflow extent is now derived deterministically from the persisted pane rectangles and rendered through a non-interactive absolute extent element. This keeps the coordinate system stable while allowing off-screen right/bottom panes to remain reachable after restart and during Compact/Default transitions.

Left/top reachability continues to use the existing `1%` strip clamp. No pane geometry is silently normalized back into the viewport.

### Unified group resize snap
The existing shared-delta group resize is retained. A second stage now resolves magnetic edge attraction once for the entire selection. The first valid/tightest snap candidate sets one shared delta; every selected pane receives that same delta and retains its own starting dimensions/opposite edge.

Single-pane resize behavior remains on the prior constraint path. The existing geometry-only `resizePaneFreeRectsAsGroup()` API remains as a compatibility wrapper.

## Data safety

No prompt body, SQLite record, recovery backup, WebView profile, settings structure, or migration manifest is copied, transformed, or deleted by Revision280. No new persistent cache is introduced. The free-pane overflow extent is derived from the existing in-memory pane geometry only.

## Regression prevention

The new test verifies:

- off-screen free-pane geometry is preserved without clamping it back into the viewport;
- the scroll extent is deterministic from persisted pane geometry;
- group magnetic snap selects one target but applies one delta to all selected panes;
- the old geometry-only group resize helper still behaves as before; and
- both Library views render the same scroll-extent anchor.

Existing Revision203–279 checks remain enabled. The new check is Revision280 and raises the active regression suite from 96 to 97 checks.

## Verification target

Windows CI must still pass the production frontend build, Rust tests, NSIS installer build, seeded legacy migration/restart smoke test, published installer SHA-256 read-back, the inherited 96 regression checks, and the new Revision280 geometry check.
