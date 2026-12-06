# LotPrompt handoff / regression note — v0.3.224 Revision257

## Scope
Fix only the 保管庫 top-right 一括登録 background so it matches the adjacent 一括追加 button. Keep the click action, button sizing/position, text and border feedback, the adjacent 一括追加 and 前面固定 controls, editor-open behavior, startup pane title, and existing save/restore/selection/tab behavior unchanged.

## Cause
Revision256 used background #1e232b at rest but #272f3a during hover/focus/active. This difference made 一括登録 look brighter than its neighboring button. The Revision256 regression test treated the brighter hover fill as expected, so it did not catch the user's requirement for a consistent background.

## Fix
Revision257 appends a final override targeting both .set-panel-import and aria-label="保管庫で一括登録"; background/background-color remain #1e232b and background-image is disabled for rest, hover, focus, focus-visible, active and not-hover states. Existing foreground/border interaction feedback remains. No neighboring controls are repainted.

## Prevention
The generated complete-source package adds scripts/check-revision257-bulk-register-background.mjs and the npm command check:revision257-bulk-register-background. The test checks the final override, all supported states, the exact color, absence of #272f3a in the final override, and that adjacent controls are untouched. The generated changelog and cumulative Revision252/253/256 logs carry the root cause and prevention rule.

## Release gate
Run all inherited Revision203–257 regression checks, Svelte/Vite production build, Rust unit tests, Windows NSIS build, installer size/SHA-256 verification and release-asset read-back. CI checks do not replace a manual interactive GUI check; do not claim manual testing unless it is actually performed.

## CI test-contract correction
The first CI run stopped inside the new test before evaluating the CSS state rules: the stylesheet comment continued onto the next line, while the test required a same-line closing delimiter. This was a test marker mismatch, not an application CSS failure. The assertion now matches the exact comment prefix and then proceeds to verify all hover/focus/active backgrounds. The failed run was not published; a new build is triggered from the corrected test.

## Release asset read-back integrity
The first successful upload confirmed that the release asset name existed and recorded the staged EXE's local SHA-256, but did not download the public release asset to compare its bytes. The release gate is being strengthened to download the published EXE, compare exact byte size and SHA-256 with the staged build, and fail on any mismatch. Do not call a local hash alone a verified remote hash.

## Final validation — v0.3.224 / Revision257
- Successful GitHub Actions run: https://github.com/biyon6/-/actions/runs/47615096828
- Revision regression checks: 54 passed, including `check:revision257-bulk-register-background`.
- Svelte/Vite production build: passed; `svelte-check` reported 0 errors and 0 warnings.
- Rust unit tests: passed.
- Windows NSIS installer: passed.
- The workflow downloaded the published release EXE from GitHub Releases and compared its byte size and SHA-256 with the staged build. Both matched exactly.
- Published file: `Lot.Prompt_0.3.224_x64-setup.exe`
- Exact size of the local build and downloaded release: `54,061,434` bytes.
- SHA-256 of the local build and downloaded release: `cd979a4bde63cae70d904c6fa767f3fc9e68adacd3059b570f219a4d55bb78af`.
- Release page: https://github.com/biyon6/-/releases/tag/v0.3.224
- Initial CI failure cause and fix: the test expected a CSS comment to close on one line even though it spanned multiple lines. The test anchor was corrected and the cause was documented. No failed run's EXE was treated as the delivered build.
- Limitation: no manual mouse-interaction acceptance test was performed on a Windows desktop; the background consistency is covered by CSS-source regression tests and CI.
