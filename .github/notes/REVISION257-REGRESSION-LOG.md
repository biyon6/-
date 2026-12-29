# LotPrompt handoff / regression log — current through v0.3.240 Revision273

> **現行機能の基準仕様:** [LOT-PROMPT-CURRENT-FUNCTIONAL-BASELINE-v0.3.240.md](https://github.com/biyon6/-/blob/main/.github/notes/LOT-PROMPT-CURRENT-FUNCTIONAL-BASELINE-v0.3.240.md) を先に確認すること。Revision260で確定した保管庫ツールバーの通常時／ホバー時配色、ウィンドウと内容スロットの分離、保存・復旧・Undo/Redoの境界、既存機能を壊さないための回帰チェックをまとめた現行基準である。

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

## Revision258 correction: actual target and dead-code audit

- **Corrected root cause:** the button being changed is not under `.app-shell`. The actual `保管庫・一括登録` control is `button.set-panel-import` in `src/lib/Editor.svelte`, within `.editor-shell`. Several earlier CSS rules were scoped to `.app-shell`, and the prior regression test checked only for selector text, not whether that selector matched the real component. This is why a patch could report success without fixing the visible control.
- **CSS cleanup:** Revision258 removes the old/duplicate `.set-panel-import` and stale bulk-import aria-label selector arms, preserving selectors for unrelated controls. It then leaves exactly two global rules for `button.set-panel-import`. The background and background-color stay `#1e232b` in rest, hover, focus, focus-visible and active states. Hover text and border feedback remain.
- **Existing-function preservation:** the Library `一括追加` and `入力ウィンドウを開く` click handlers are explicitly checked and not rewritten. The bulk import handler, autosave, tabs, backup/restore, cross-pane selection and multi-slot routing are not changed.
- **Dead-code audit:** `src/lib/miniControllerRouting.js` was confirmed absent from the static runtime import graph and had no runtime reference. Its helper only handled the original first window pair; the active `miniControllerPartnerWindow` in Editor.svelte supports the current multi-slot routing. Only that unused file was removed.
- **New regression guard:** `check:revision258-toolbar-target-and-dead-code` connects actual markup to the CSS rules and checks neighboring actions, states, removal of duplicate selector rules and removal of the unused helper. It no longer treats a standalone CSS string as proof that a fix reaches the user-visible element.
- **Build gate:** all Revision203–258 checks, frontend production build, Rust tests, Windows NSIS build, and downloaded release EXE size/SHA-256 comparison must pass before delivery.

## Final validation — v0.3.225 / Revision258
- Successful build/release workflow: https://github.com/biyon6/-/actions/runs/47622823535
- Version: Lot.Prompt v0.3.225 (Revision250–258).
- Regression checks: 55 passed, including the DOM-aware Revision258 test. The old toolbar-related checks now validate the actual Editor button while retaining their original backup/restore, field-color, neighboring-button and startup-title checks.
- Svelte/Vite production build: passed; `svelte-check` reported 0 errors and 0 warnings.
- Rust unit tests and Windows NSIS installer build: passed.
- Release EXE downloaded from GitHub Releases and compared with the locally staged build. Byte size and SHA-256 match exactly.
- EXE: `Lot.Prompt_0.3.225_x64-setup.exe`; size `54,056,089` bytes.
- SHA-256: `32f866eaf9c67ef80d37c56ff69ce637cc1e4624d40f6d1e490677dad658e705`.
- Release page: https://github.com/biyon6/-/releases/tag/v0.3.225
- CI failure corrected before final release: six inherited checks were tied to obsolete CSS selectors or required historic duplicate override blocks. The tests now check the actual `button.set-panel-import` markup/global CSS contract, with non-toolbar feature checks preserved. The correction and prevention are documented in Revision258's generated changelog and regression log.
- Dead-code audit: removed unreferenced `src/lib/miniControllerRouting.js`; retained the live multi-slot `miniControllerPartnerWindow` implementation and verified there are no runtime references to the deleted helper.
- Limitation: no manual desktop mouse-interaction acceptance test was performed; the corrected selector, all-state background, preserved handlers, regression suite, and release bytes were validated by CI.



## Revision259 correction — identify the Library toolbar button, not the Editor-side button

- **Actual request target:** `src/lib/Library.svelte` control `button.batch-import-trigger`, accessible label `一括追加`. It is ordered immediately after `button.bulk-replace-trigger` (the Library's bulk-process control when shown) and immediately before `button.editor-open` (open input window).
- **Why the prior attempt did not change the reported button:** Revisions 257–258 targeted `src/lib/Editor.svelte`'s separate `button.set-panel-import` (`保管庫で一括登録`). That is a different UI control. Checking the Editor button and its CSS was insufficient to prove the user's Library toolbar button had changed. This is the specific repeated targeting mistake; do not treat those controls as interchangeable.
- **Fix:** Revision259 adds a scoped `src/app.css` override for only `.app-shell.library-shell .library-controls .secondary-actions > button.batch-import-trigger`. Its background/background-color remain `#1e232b` for rest, hover, focus, focus-visible and active states. Existing interaction feedback is retained through text and border changes; box-shadow/filter/opacity/transform are neutralized so the button cannot look brighter or move on hover.
- **Existing behavior preserved:** The target's `onclick={()=>bulkImportOpen=true}` action and accessible name remain; the adjacent bulk-process and input-window-open handlers are checked unchanged. The distinct Editor-side `set-panel-import` control is left as a separate control.
- **Regression guard:** `check:revision259-library-batch-import-button.mjs` checks the actual Library markup and control order, unique matching buttons, click handlers, the exact final selector and all background states, Editor control preservation, and the dead-code contract. This replaces checking a selector string in isolation with checks tied to the actual user-visible control.
- **Dead-code audit / preservation:** The previously confirmed unreferenced `src/lib/miniControllerRouting.js` remains removed and runtime references remain absent. The obsolete `namePinned` path remains absent. The active `isSourceAutosaveEnabled` / `scheduleSourcePartAutosave` source-part autosave routines are deliberately kept; do not confuse them with the removed UI.
## Final validation — v0.3.226 / Revision259

- Successful build/release workflow: https://github.com/biyon6/-/actions/runs/47627497426
- Regression checks: 56 checks passed, including `check:revision259-library-batch-import-button`. The gate requires at least 56 inherited Revision203–259 checks and explicitly requires Revision250 through Revision259 checks.
- Svelte/Vite production build: passed; `svelte-check` reported 0 errors and 0 warnings.
- Rust unit tests: passed, 34 passed and 0 failed.
- Windows NSIS installer build: passed.
- The workflow downloaded the published GitHub Release EXE and verified that byte size and SHA-256 match the staged installer exactly.
- EXE: `Lot.Prompt_0.3.226_x64-setup.exe`; size `54,059,127` bytes.
- SHA-256: `c0c8800af308ea64a876da5ea16c62a43ae52d8a486c81cf7db90dd9f6a9d14a`.
- Release page: https://github.com/biyon6/-/releases/tag/v0.3.226
- The Revision259 correction specifically targets Library.svelte's `.batch-import-trigger`, not the separate Editor `.set-panel-import` control; its real DOM placement and neighboring handlers are regression-tested.
- Dead-code check: the unreferenced `miniControllerRouting.js` helper remains removed, the `namePinned` path remains absent, and active source-part autosave routines are retained.
- Limitation: no manual desktop mouse-interaction acceptance test was performed. The exact source selector, markup/order, preserved actions, regression suite, production build, Rust tests, installer and remote asset integrity were verified by CI.

## Revision260 CI repair history — prior failed attempts and prevention

- **Previously delivered v0.3.226 still had the visual bug:** Revision259 finally targeted the correct Library `.batch-import-trigger`, but set the fill to `#1e232b` even at rest. The adjacent bulk-process and input-window-expand buttons are transparent at rest and use `#272e38` for hover/focus. Fixing the selector alone did not fix the visual state; Revision260 matches the complete idle/interaction palette.
- **Failed run 47629142710 — wrong patch ordering:** Revision260 tried to read `SOURCE-PATCH-MANIFEST.txt` before the release workflow generated it. Removed that read from the patch script; the workflow remains the single place that generates the manifest after all patches and hashes are known.
- **Failed run 47629243679 — test selector ambiguity:** the new test searched for `:hover`, which also matched the negative pseudo-class `:not(:hover)`. Tightened it to identify the exact `button.batch-import-trigger:hover` selector.
- **Failed run 47629397716 — inherited test required the wrong appearance:** the Revision259 regression test still asserted `#1e232b` for every state. Revision260 now migrates that test contract to require transparent idle and `#272e38` on interaction, while preserving the original element-order, accessible-name and click-handler assertions. The failure was not accepted as a successful release.
- **Prevention rule:** a UI styling fix is not complete until (1) actual DOM target and neighbor order are verified, (2) rest/hover/focus/focus-visible/active appearances are asserted, (3) all inherited tests are updated without removing behavior checks, (4) production build and native tests pass, and (5) the published installer is re-downloaded and its size/SHA-256 compared with the staged build.
- **Existing functionality boundary:** neighboring bulk-process and window-expand handlers are kept unchanged; the separate Editor-side `set-panel-import` action is not conflated with the Library toolbar; unused `miniControllerRouting.js` and legacy `namePinned` remain absent; active multi-slot routing and source-part autosave remain.
## Final validation — v0.3.227 / Revision260

- Successful GitHub Actions workflow: https://github.com/biyon6/-/actions/runs/47629560305
- Regression checks: **57 passed**, including the migrated Revision259 compatibility contract and new Revision260 palette contract.
- Svelte/Vite production build: passed; `svelte-check` reported 0 errors and 0 warnings.
- Rust unit tests: passed, 34 passed and 0 failed.
- Windows NSIS installer: built successfully.
- Published installer was downloaded back from GitHub Releases and its exact byte size and SHA-256 matched the staged installer.
- EXE: `Lot.Prompt_0.3.227_x64-setup.exe`; size `54,065,776` bytes.
- SHA-256: `82492e52bfea95dbba8baf82c7d1bc5027a6e1f3c0b9d2ddb9bf777a534e4143`.
- Release page: https://github.com/biyon6/-/releases/tag/v0.3.227
- Final download: https://github.com/biyon6/-/releases/download/v0.3.227/Lot.Prompt_0.3.227_x64-setup.exe
- Correct behavior: the actual Library toolbar `.batch-import-trigger` is transparent at rest and uses `#272e38` only in hover/focus/focus-visible/active states, matching the adjacent controls. Its click handler, its accessible name, both neighboring actions and the separate Editor-side control remain intact.
- Dead-code audit: unused `miniControllerRouting.js` and legacy `namePinned` remain absent; live multi-slot routing and source-part autosave remain.
- The three earlier unsuccessful Revision260 runs and their exact causes are documented above. They were corrected before this passing build and none of their outputs was delivered.
- Limitation: no manual desktop mouse-interaction acceptance test was performed. The target markup/order, background state contract, neighboring handlers, full regression suite, production/native tests and public release binary integrity were verified by CI.

## Revision261 — physical window 2 / logical content slot 20 and Trigger overwrite (2026-12-17)

- **Two symptoms, one route/persistence failure:** after switching a real physical window (Input Window 2, native label such as `editor-right`) to logical content slot `editor-20`, the app rejected the slot when it was used as a content label. Display-slot persistence/hydration failed; the wait-for-persist guard then blocked display switching, part insertion, mini mode and close-all. Trigger selection snapshots were also not refreshed, so Library's replace event could carry a Trigger tab ID from the preceding content slot.
- **Cause in the original source:** `is_prompt_editor_window_label` correctly enumerated native Tauri window labels but was also used for `content_window_label` in `set_prompt_window_content`, `normalize_routed_prompt_input_target`, `get_editor_private_state` and `save_editor_private_state`. Logical slots above 9 are not native OS windows and must be validated separately.
- **Fix:** Revision261 adds `is_prompt_content_slot_label` to accept the existing physical labels plus canonical `editor-10` through `editor-9999` IDs. Physical validation for native window APIs is unchanged. Only content mapping, routed insertion selection, and content-keyed private-state load/save use the wider validator. The browser/mock backend has the same distinction.
- **Trigger overwrite correction:** if a replace event's Trigger tab ID does not exist in the currently displayed slot, the handler now targets that slot's active Trigger tab and rebuilds before/after state from its current text. It uses the incoming prompt as the replacement, preserves overwrite-save target metadata and Undo, and does not create a new tab from the stale ID. Ordinary insertion and intentional tab creation remain unchanged.
- **Regression coverage:** add Rust tests for physical-vs-content IDs, supported/rejected slot names, routed Trigger target preservation and Positive R routing. Add `check:revision261-window-content-slot-routing` to assert the Rust/native/mock boundaries, active-slot fallback and Library overwrite payload; require all 58 Revision203–261 checks, Svelte/Vite build, Rust tests, NSIS build and public EXE size/SHA-256 readback.
- **Failed attempts / containment:** the temporary investigation steps had a regex-escaping failure and two overly broad/truncated diagnostics. These steps did not modify app code or publish an installer. The temporary diagnostic script/workflow step is removed from Revision261; the committed change is the focused patch plus tests. No README changes.
- **Dead-code audit:** do not remove current multi-slot mapping, the content-label-to-physical-window map, per-slot private-state saves, selection snapshot publication or `handlePromptAdded` fallback. Those are live parts of the route; the bug was using the wrong validator at their boundary.

## Final validation — v0.3.228 / Revision261

- Successful workflow: https://github.com/biyon6/-/actions/runs/49948408759
- Regression suite: **58 checks passed**, including check:revision261-window-content-slot-routing.
- Frontend production build: passed; svelte-check reported **0 errors and 0 warnings**.
- Rust unit tests: **38 passed, 0 failed**.
- Windows NSIS installer: built and published successfully.
- Published EXE was downloaded from GitHub Releases and its exact byte size and SHA-256 compared with the staged installer; both matched.
- EXE: Lot.Prompt_0.3.228_x64-setup.exe; size **54,062,561 bytes**.
- SHA-256: aaf89351b38b3dfd1d9e54157160404b9185e21ea58033098ad30586028c7b10.
- Release page: https://github.com/biyon6/-/releases/tag/v0.3.228
- Download: https://github.com/biyon6/-/releases/download/v0.3.228/Lot.Prompt_0.3.228_x64-setup.exe
- Cause/fix/prevention details are in .github/notes/REVISION257-REGRESSION-LOG.md and the current baseline .github/notes/LOT-PROMPT-CURRENT-FUNCTIONAL-BASELINE-v0.3.228.md.
- No README changes. Automated checks and build passed; no manual mouse interaction on a Windows desktop was performed.

## Revision262 CI repair history and final validation — v0.3.229

- **Run 49977253716 — close-flag test anchor:** the patch script's guard omitted the semicolon after `await call('set_editor_open_on_start', ...)`; the real source included it. Corrected the exact anchor in both the safe patch precondition and the MJS regression contract.
- **Run 49977342214 — wrong close-function scope:** the patch expected two recovery staging calls inside `closeEditorWindow`, but the additional input window has its own `closeAdditionalEditorWindow` function. Changed the guard to inspect the normal and additional close functions separately and added the same separate-boundary assertion to the regression test.
- **Run 49977452146 — script variable mismatch:** the patch loaded `Editor.svelte` into variable `s` but a newly added scope check referenced `editor`. Corrected the code to consistently inspect `s`.
- **Containment:** all three runs stopped during source patch application before the complete source ZIP/build stage. No app-source changes were made by those failed jobs and no installer from them was published. The successful run uses the final patch script and the new regression test; these were validation-script failures, not application test passes.
- **Successful workflow:** https://github.com/biyon6/-/actions/runs/49977637764
- **Regression checks:** 59 passed, including `check:revision262-titlebar-cursor-and-editor-reopen`.
- **Svelte/Vite:** production build successful; `svelte-check` 0 errors and 0 warnings.
- **Rust:** 42 passed, 0 failed.
- **Installer:** `Lot.Prompt_0.3.229_x64-setup.exe`, 54,051,268 bytes; SHA-256 `7387702e6eb1f05cc144d233e9248ad11707d05a814873b8ae6db55b628aec57`.
- **Public release:** https://github.com/biyon6/-/releases/tag/v0.3.229 ; direct download https://github.com/biyon6/-/releases/download/v0.3.229/Lot.Prompt_0.3.229_x64-setup.exe
- The published installer was downloaded from Releases and its byte size/SHA-256 exactly matched the staged EXE. No README changes. No manual Windows desktop pointer test was performed.



## Revision263 final validation — v0.3.230

- **症状・修正:** 選択行が消えたフォーカスアウトで一覧が折りたたまれる問題を、独立した展開状態で修正。順序Undo/Redoは選択一覧にスコープを限定。既存パーツ上書き保存をSQLiteトランザクションと保護付きUndo/Redo履歴へ接続。検索結果カテゴリを検索中のペインソート設定へ接続。
- **回帰チェック調整:** ローカルでRevision207の古い展開CSSの期待値を発見し、Revision207/223の両方を新しい展開フラグと従来のfocus/pointer条件を検査する形に移行。これにより、一覧を展開状態で保持しながら、既存ドラッグ・フォーカス検査も残した。
- **成功したCI:** https://github.com/biyon6/-/actions/runs/50240670394
- **Regression:** Revision203〜263、合計60件成功。Revision263の順序履歴モジュール、カテゴリソート3方式×昇降順、native/mockの上書きUndo/Redo契約を含む。
- **Frontend:** Svelte/Vite本番ビルド成功、svelte-check 0 errors / 0 warnings。
- **Rust:** 44 tests passed, 0 failed。Rustコンパイル警告はあったがCIのRustテストと後続ビルドは成功。
- **Installer/release verification:** NSISビルド成功。公開後に取得した `Lot.Prompt_0.3.230_x64-setup.exe` は **54,061,632 bytes**、SHA-256 `770827e7807c5878c50b80c8d1baed8f22f94874eb28991b42ebbec91629a8b2`。GitHub Releases上のサイズとダイジェスト、およびCIの再ダウンロード照合が一致。
- **Release:** https://github.com/biyon6/-/releases/tag/v0.3.230
- **Manual GUI limitation:** Windowsデスクトップ上での実操作は未実施。自動テスト・本番ビルド・Rustテスト・公開EXE検査済み。READMEは変更しない。


## Revision264 — final validation, first CI guard failure, and correction (v0.3.231)

- Cause 1 — search scroll: the general refresh logic correctly used item identity to restore scrolling after ordinary content updates, but the same anchor rule is wrong after the search list itself is re-sorted. Revision264 clears only the part-list identity anchor during search sort mode/direction changes and reapplies the captured numeric scrollTop/scrollLeft.
- Cause 2 — false interval success: unchangedCount alone did not mean all configured interval operations matched. The native and browser/mock result models now report intervalSkippedPartIds separately; each new copy also reports the source IDs in createdPartSourceIds order. Missing intervals remain pink and block automatic close even when other text replacements changed each prompt. Copy & Replace is unchecked only after returned new part IDs confirm that copy creation succeeded.
- Local validation attempt: first full local revision check exposed Revision210's stale test contract, which asserted the old unchanged-only highlight expression. Updated that test contract to require both unchanged and interval-skipped highlighting; the existing selection/scroll/highlight checks remain. Next full local suite: **62/62 checks passed**.
- Local patch application attempt: applying the initial version to a temporary source copy hit an exact-anchor mismatch in the native result constructor; this was a temporary copy only and neither public repository source nor any release asset changed. The constructor anchor was revised to match the actual source and a clean extracted copy accepted the patch.
- CI run 50254399992: stopped before native/frontend build when the Revision264 patch precondition used two backslashes for the newline in the copy-selection source anchor, so Python searched for a literal backslash+n instead of the two source lines. The condition was changed to use one escaped newline in the Python string. The failed run did not reach packaging or publish an installer.
- Dead-code check: replaced a no-op copy-selection anchor replacement with a direct unique-count precondition. Removed no live runtime path; existing restorePaneScrollPosition, paging, target selection, pink-frame rendering, and success-only closing remain active.
- Successful CI: https://github.com/biyon6/-/actions/runs/50254559024 — Revision203–264 checks all passed, **62 total**; Svelte/Vite production build passed with svelte-check 0 errors and 0 warnings; Rust tests **44 passed / 0 failed**; NSIS and publish/read-back steps succeeded.
- Published installer read-back: Lot.Prompt_0.3.231_x64-setup.exe, **54,061,191 bytes**, SHA-256 38d5dda60a196c5518d31cd9986a335bb552fc56329de85491bdbb1c81131b40. The bytes downloaded from the public release matched the staged installer.
- Release: https://github.com/biyon6/-/releases/tag/v0.3.231
- Manual UI test limitation: Windows desktop interactive acceptance has not been performed in this environment. Automated source contracts, regression suite, production build, Rust tests, installer and release-asset verification have passed. README unchanged.


---

## Revision265 / v0.3.232 — context menu and prompt symbol color

### Changes and protected behavior
- Suppress native context menus only inside the two Library pane roots. Editable input/select elements, contenteditable elements, explicitly allowed elements, and the existing custom part context menu retain their previous handling.
- Add the global optional `promptSymbolColor` setting. The button is next to the right of LoRA font size in the existing options grid. HSV hue/saturation circle + brightness slider update the sample and active editor overlays in real time; Apply persists, Cancel reverts the draft, and Standard Color resets the value to null.
- The original textarea stays responsible for editing, caret, IME, selection, insertion and scrolling. Issue highlights / inserted-part markers remain active. LoRA uses a passive overlay and retains the original textarea event bindings.
- The setting is validated as `#RRGGBB` through a narrow Rust command and the equivalent browser mock command. Generic settings saves preserve the current color so another window's stale settings snapshot cannot overwrite it.

### Test/build/release results
- Final run: https://github.com/biyon6/-/actions/runs/50263476885 — **63/63 Revision203–265 regression checks passed**.
- Svelte/Vite production build passed: **0 errors, 0 warnings**. Rust unit tests: **46 passed, 0 failed**. Windows NSIS packaging succeeded.
- Release: https://github.com/biyon6/-/releases/tag/v0.3.232
- Published installer: `Lot.Prompt_0.3.232_x64-setup.exe`; **54,067,752 bytes**; SHA-256 `6d223e3f2999c81f0386a811bc617c3b2b73e573fcac8a27cf3cee9c127cfe98`. GitHub download read-back size and hash matched the staged installer byte for byte.

### Failed attempts captured to avoid repeating the cycle
1. First local patch stopped before changing source because the source anchor used a string pane ID while the actual handler takes `paneId:number`. Corrected the anchor to the actual signature rather than loosening the patch precondition.
2. First full Windows CI reached all 63 source checks, then stopped before packaging because `svelte-check --fail-on-warnings` found two accessibility warnings: the new dialog was missing an explicit `tabindex`, and the hue/saturation wheel used `role="slider"` without `aria-valuenow`. Fixed dialog focusability and added numeric `aria-valuemin`, `aria-valuemax`, and reactive `aria-valuenow`; made these attributes part of the regression contract.
3. The following CI run stopped at the added test itself because its regex escaped parentheses incorrectly. Application markup had the required attributes; corrected the test to use a literal `includes(...)` assertion, preserving the coverage instead of removing the assertion.
4. Final CI ran the same regression suite, warning-gated Svelte/Vite build, Rust tests, NSIS builder and GitHub release download/hash verification successfully. Neither failed CI attempt published a new installer.
5. Local `npm ci` hit the container's 45-second command limit and local Cargo is not installed; do not represent those as successful local compiles. Windows CI performed the actual production build and Rust run.
6. Manual interactive Windows GUI acceptance was not performed. README remains unchanged.

### Regression-prevention rules confirmed
- Do not suppress compiler warnings to force a build green. Fix the source and require a test assertion for every warning-triggering property.
- Keep input elements and custom part context menus explicitly outside native-contextmenu suppression.
- Keep color preview transient; write only on Apply / Standard Color. Protect the setting against stale whole-settings snapshots from other windows.
- After any change to overlays, rerun the full Regression203–265 suite plus Svelte warning gate, Rust tests, NSIS build and published-file hash verification.


---

## Revision266 / v0.3.233 — input context menu and LoRA text visibility

### Request scope
- Replace the native Windows/WebView right-click menu in Positive, Negative, Trigger and LoRA text input fields with a black-background, white-text Lot Prompt menu.
- Restore visible LoRA ordinary text without removing the configurable symbol-color overlay.
- Preserve all existing input, selection, paste, keyboard, tab, autosave, Undo/Redo, window-slot and Library behavior. Do not touch README or unrelated UI.

### Root cause and focused changes
- LoRA uses a real textarea for input/caret/selection and an overlay for colored punctuation/symbols. The generic auxiliary textarea selector sets `background:#191e25 !important`; the symbol-color-active LoRA selector had `background:transparent` without `!important`. CSS cascade therefore kept the textarea opaque and covered the overlay text. Changed only the active LoRA textarea background to `transparent !important`, leaving its transparent glyph color and the overlay's ordinary/symbol coloring intact.
- Shared `PromptField.svelte` now accepts an optional `onContextMenu` callback. For the three PromptField textareas and the dedicated LoRA textarea, `contextmenu` calls `preventDefault` and forwards the event to the Editor-owned menu. The actual textarea remains responsible for typing, IME, caret, selection, scroll and insertion highlights.
- The custom menu uses #080a0d background, white text, lime hover/focus, disabled states and bounded viewport positioning. It exposes Undo, Redo, Cut, Copy, Paste, Delete and Select All. Undo/Redo routes through the existing `PromptHistoryStack`; text replacements use the captured real textarea and its input event handlers instead of a second editing model.
- The open menu captures field, tab, textarea and selection offsets. If a tab/target changes while a clipboard operation is pending, the command stops instead of applying it to the wrong field. Escape/outside-pointer dismiss the menu. Existing per-tab context menus keep their own class and handlers.
- Product version is bumped to 0.3.233. Existing version assertions in old revision tests used both plain and escaped literals; the patch updates both forms so their checks continue validating the current app rather than incorrectly expecting the prior version.

### Failed attempts / fixes that must not be repeated
1. First local full-suite run after the version bump: **15 checks failed**, all because some older scripts still had escaped literals such as `0\\.3\\.232` while Cargo/Tauri/UI version strings had correctly been bumped. These were stale test expectations—not failures in tab or input behavior. Updated those existing assertions as well; no app behavior was weakened or removed.
2. The focused Revision266 test verifies context-menu wiring, all seven actions, existing input/change/selection handlers, target-tab guard, black/white styling, overlay CSS precedence and v0.3.233 version sync. It passes after the version-assertion correction.
3. The separate source redundancy audit passes. A broader `scripts/check-source.mjs` attempt reports a large set of pre-existing omissions/obsolete contracts in the Revision249 source ZIP (for example .gitignore/.gitattributes and historical CI result files); that audit is not treated as a valid pass and is not used to weaken or suppress runtime/build checks. The dedicated source redundancy audit remains an explicit gate.

### Local validation before Windows CI (completed and independently repeated)
- PASS: all **64/64** scripts matching Revision203–266, run against the patched source archive; after the final source artifact was created, the same 64 scripts were re-run against that exact extracted source and again passed **64/64**.
- PASS: `check:revision266-input-context-menu-lora-text-color`.
- PASS: `check:source-redundancy`.
- PASS: run 72 complete — Windows regression suite 64/64, source redundancy/dead-code audit, Svelte/Vite production build, Rust tests, NSIS package, installer artifact, and public release asset size/SHA-256 read-back. Public release EXE SHA-256 `098d554c57ec5d8ed4b4da54963c2ca04af26ea1d0740dc2a699547d6ab45528`, size `54061889` bytes.


### Revision266 CI follow-up — first source-export attempt blocked by malformed patch payload
- Failed run: https://github.com/biyon6/-/actions/runs/50335533003 (run 70). The Windows job was skipped because the source-export job stopped while decoding the Revision266 compressed patch payload: Python raised `binascii.Error: Incorrect padding`. This was a packaging/transfer defect in the patch runner, not an application regression. No installer was produced or published by this run.
- Cause: a long embedded Base64 string was truncated during transfer. Repeatedly retyping the monolithic string is error-prone.
- Fix: split the compressed payload into four repository files; reconstruct only after reading all pieces, verify SHA-256 of the concatenated Base64 and decompressed source before executing. The four pieces have individually verified Git blob hashes, and the loader refuses to run if the full-payload or source hash differs.
- Follow-up run: https://github.com/biyon6/-/actions/runs/50341771645 (run 72) completed **successfully**. Source generation, Revision203–266 regression checks 64/64, source redundancy/dead-code audit, Svelte/Vite production build, Rust tests, NSIS packaging, artifact save, and public release asset read-back all passed. Published EXE size `54061889` bytes; SHA-256 `098d554c57ec5d8ed4b4da54963c2ca04af26ea1d0740dc2a699547d6ab45528`.
- Prevention: keep patch payloads segmented and hash-guarded. Do not mark a revision finished or publish an installer based only on export-source / frontend success; require the complete Windows job and published EXE size/SHA-256 read-back.
- Negative selection-drift report: the user subsequently observed the display had corrected itself and was no longer reproducing; it may be limited to initial load. Do not alter Negative selection overlay/selection synchronization speculatively. Retain the observed symptom and fresh-launch acceptance check; implement an application rendering change only if it can be reproduced.


### Final Windows acceptance — completed
- Run 72 / https://github.com/biyon6/-/actions/runs/50341771645 finished with overall conclusion **success**. Both jobs were successful; Windows build job had 16/16 successful steps and no failures.
- All 64 Revision203–266 regression checks passed. The explicit source redundancy / dead-code audit passed. Svelte/Vite production build passed, Rust tests passed, NSIS build and staging passed.
- Release: https://github.com/biyon6/-/releases/tag/v0.3.233
- Published EXE: `Lot.Prompt_0.3.233_x64-setup.exe`; 54,061,889 bytes; SHA-256 `098d554c57ec5d8ed4b4da54963c2ca04af26ea1d0740dc2a699547d6ab45528`. CI downloaded the published EXE and confirmed exact byte count and hash. Independently downloaded Actions artifact was extracted locally; `file` identifies the EXE as a Windows PE32 GUI/Nullsoft NSIS self-extracting installer and its SHA-256 matches the published digest.
- Full source artifact `LotPrompt-v0.3.233-Revision250-266-CompleteSource` (artifact ID `17247221041`) was downloaded, extracted and checked; Revision266-specific test, source redundancy audit and all 64 inherited/current regression checks passed against that exact source.
- Manual interactive desktop GUI acceptance is not performed in this environment. The Negative selection rendering was not modified because the user reported it stopped recurring; the possible first-load-only observation and reproduction procedure remain recorded.


---

## Revision267 / v0.3.234 — all-parts bulk replacement and free-pane group resize

### All-parts bulk replacement
- Cause: `openBulkReplaceDialog()` insisted that every explicitly selected part have a non-null category. The synthetic “すべてのパーツ” hierarchy can include uncategorized records with `categoryId=null`, so valid selected IDs were rejected before the window opened.
- Fix: keep the full explicit `selectedPartIds` as the target set; validate each part exists; reject stale non-empty category IDs; allow `null` category IDs; use a valid selected category or a safe existing fallback only to initialize the dialog.
- Regression boundary: never turn an explicit-ID selection into a whole-category operation, never silently drop uncategorized IDs, never ignore an unknown selected part or a stale non-empty category ID.

### Free-pane group resize
- Cause: the free-layout pointer drag model retained only one pane ID and one initial rectangle, so no shared group resize path existed.
- Fix: Ctrl/Meta+click on a free-layout titlebar toggles that pane's transient selection. Dragging the resize grip of a selected pane constrains a common final width/height against each target's blockers and applies the most restrictive safe shared dimensions to the selected unlocked panes. This uses a shared final size, not a shared delta, so panes with different starting heights can be aligned.
- Protect existing behavior: ordinary titlebar drag, header controls, single-pane resizing, move/swap behavior, fixed layout, lock handling, close/add/reset, and existing geometry persistence remain separate and covered by old checks.
- Memory: selected state stores pane IDs only; pointer snapshots keep only geometry; pane close and mode reset clear state; the existing pending Promise map is still cleaned on settle/unmount. No persistent group state or prompt-data cache was added.

### Failed verification and corrections
1. Initial local full suite after version bump reported 4 failures out of 67. Cause was historical tests containing double-escaped JavaScript regex version expectations still pinned to 0.3.233. Corrected these version assertions instead of deleting or weakening tests; the full same suite then passed 67/67.
2. Windows CI run 75 failed during source patching because the clean Revision249→266 workflow does not create `SOURCE-PATCH-MANIFEST.txt` until after all patchers have run. The Revision267 patch expected it earlier. No Windows build or installer was made in that run.
3. Guarded correction: the Revision267 loader writes a minimal manifest seed only when the file is absent, allowing the patcher to update the expected version/revision text. The workflow's existing later step replaces that temporary seed with the complete SHA-256 manifest for all patches. Existing full source archives with a manifest keep their guarded update path.
4. The generated revision log now correctly describes the shared constrained final width/height rather than a common delta.
5. Clean-baseline simulation using the exact embedded payload after the seed correction passed all three new Revision267 checks, the source redundancy audit and the full **67/67** Revision203–267 suite. The actual exported source ZIP was also downloaded and independently checked with 67/67 PASS.

### Revision267 CI status
- Final run: https://github.com/biyon6/-/actions/runs/51088946595 (run 77), overall conclusion **success**. Source-export job succeeded; Windows build job succeeded **16/16 steps** with no failed step.
- PASS: Revision203〜267 regression checks **67/67**; source redundancy/dead-code audit; Svelte/Vite production build; Rust unit tests; Windows NSIS installer generation; installer staging and artifact upload; GitHub Releases publication and published-file read-back.
- Public release: https://github.com/biyon6/-/releases/tag/v0.3.234
- Public installer `Lot.Prompt_0.3.234_x64-setup.exe`: **54,064,696 bytes**, SHA-256 `af20a1fb1b6ee75e2349c1b3d7d69d8f604481c3302f749fbd9790f7e9087bd6`. CI downloaded the released EXE and confirmed the size and SHA-256 matched the staged build. Separately downloaded Actions artifact was extracted locally; the actual EXE was identified as a Windows PE32 GUI / Nullsoft NSIS installer and its size/hash matched the public release asset.
- Full-source artifact `LotPrompt-v0.3.234-Revision250-267-CompleteSource` (artifact ID `17559203085`) was downloaded/extracted and independently passed Revision203〜267 all 67 checks, the three Revision267-specific checks, and source redundancy audit.
- Manual interactive Windows GUI acceptance was not performed in this environment. Automated build, regression, Rust, packaging and public-asset verification are complete. README unchanged.


## Revision268 — ペインの個別辺リサイズ／配置・サイズ変更Undo/Redo（v0.3.235）

### 原因
- Revision267ではグループ選択したペインへ共通の最終幅・最終高さを設定していた。これは同じドラッグ量を各ペインへ適用する処理ではない。
- 元々異なる高さ・幅のペイン、特に下側に別ペインを持つ横並び構成で最終寸法が統一され、下側のペインとの位置関係・空き領域・境界位置が崩れた。
- 問題は配置を保存したことやユーザーの操作ではなく、グループリサイズの計算モデルが個別矩形の差を破棄していたこと。

### 修正
- グループリサイズは各ペインの開始時矩形を基準に、ドラッグした辺に対応する同じポインター移動量（delta）を個別適用する。最終幅・最終高さを共通化しないため、異なる高さ・幅を維持する。
- ドラッグしていない反対側の辺を固定し、隣接ペインとの衝突・制約も各ペインごとに評価する。横並び3ペインのうち左2つだけ高さが違う構成などでも、下側のペインとの配置を壊さない。
- 古い共通最終寸法ヘルパー `commonPaneResizeTarget` を削除し、新しい差分処理 `resizePaneFreeRectsByDelta` を使う。
- 自由配置での移動・交換・単一／グループリサイズ、固定レイアウトのスプリッターによるサイズ変更を履歴対象にした。1回のジェスチャーにつきUndo履歴は1件で、ドラッグ中のpointermoveごとに履歴を作成しない。キャンセル時は操作前の矩形へ戻す。
- Ctrl+Z／Ctrl+Yはペインの幾何履歴と従来の保管庫操作履歴を一つの操作順序で扱う。非同期の保管庫Undo/Redo結果が戻った時点で最新履歴が変わっていれば、別操作の履歴エントリーを誤って消さない。
- Undo履歴は最大100件の幾何情報スナップショットに制限。プロンプト本文、DOM参照、追加の内容キャッシュ、永続的な第二履歴を持たない。グループ選択は一時的なペインIDのみで管理し、モード変更／リセット／閉じるなどのライフサイクルで消去する。

### 維持・再発防止
- 単一ペインの通常リサイズ、通常ドラッグ、固定／自由レイアウト、ロック状態、ペイン交換、既存の保存経路と保管庫Undo/Redoを維持する。
- 新しい `check:revision268-pane-layout-undo-redo` は個別矩形の差分、反対辺の固定、サイズ不一致の維持、Undo/Redoを検査する。`check:revision267-free-pane-group-resize` も、異なる開始寸法と差分適用を検証する互換テストへ更新。Revision267の「同一最終寸法」を正解とする検査は残さない。
- Revision203〜268の回帰チェック **68/68 PASS**。ソース重複／不要コード監査 PASS、Svelte/Vite本番ビルド PASS、Rustテスト PASS、NSISインストーラー生成 PASS、公開ファイルのサイズ・SHA-256再照合 PASS。
- 最初のWindows CIでは `{ kind: 'backend' }` の型推論が `string` に広がる2件のSvelte型エラーが発生した。履歴追加時に `kind: 'backend' as const` として型を明示し、クリーンソースから再実行。最終run **51103644141** は全工程成功。この最初の失敗と修正も履歴から削除せず記録する。

### 最終リリース／検証
- CI: https://github.com/biyon6/-/actions/runs/51103644141
- Release: https://github.com/biyon6/-/releases/tag/v0.3.235
- Installer: `Lot.Prompt_0.3.235_x64-setup.exe`
- サイズ: 54,067,309 bytes
- SHA-256: `62a40e583d53855fdfb99e1cf67e023d36ff005e6b7c76e74a266ad19d19c670`
- 手動GUI受け入れ操作はこの環境では未実施。実機では、開始高さの異なる複数ペインのリサイズ、下側ペインの非移動、Undo／Redo、キャンセル時の復元を確認すること。自動テストの成功を実機GUI確認済みとは扱わない。


## Revision269 — 入力ウィンドウの暗色検索パネル／Mini前面表示ピン切替（v0.3.236）

### ユーザー報告と原因
- 入力ウィンドウでCtrl+F4（ユーザー設定の検索ショートカット）を押すと、WebView/Windows標準の検索UIが出て、LotPromptの配色・配置と一致しなかった。既存のEditor key handlerがブラウザー標準Ctrl+Fと設定済みの検索ショートカットの双方を消費していなかった。
- Mini中はウィンドウを常に最前面へ固定する処理があり、Miniだけ通常表示へ戻すための操作がなかった。通常ウィンドウ用の保存済み前面表示設定をそのまま書き換えると、Mini終了後にユーザー設定まで変わってしまう。
- 初回のRevision269 export CIは、手作業で登録した圧縮ソースpayloadの内容がローカル生成物と異なり、SHA-256検証で停止。バイナリを含む長い文字列を手入力転記したことが原因。未検証のソース／EXEは公開していない。
- 次のWindows CIでは、検索パネルのfocus snapshotにある lastActiveField: typeof lastActivePromptTabField がSvelte型検査で "positive" に狭く推論され、ほかの入力欄タイプを代入できない型エラーとなった。回帰テストは通過してもコンパイラーが失敗した実例として記録する。

### 修正内容
- 標準Ctrl+Fと設定済み検索ショートカットをEditor WebView内で捕捉し、preventDefault と stopPropagation でネイティブ検索UIを抑止する。OS全体のグローバルキー登録は追加しない。
- LotPromptのチャコール／ライム配色で検索語入力、件数表示、前／次、閉じる操作を持つ専用パネルを追加。表示されているPositive／Negative／Trigger／LoRA欄をオンデマンド走査し、検索語をリテラル・大文字小文字無視で一致させる。Enter／Shift+Enter、F3／Shift+F3、Escapeに対応する。
- 検索は1件ずつ見つけ、該当欄の選択とスクロールを移動。全一致位置リストは保持せず、件数は必要時に再計算する。閉じると元のフォーカス／キャレット／スクロールを戻し、検索操作が通常の挿入先選択を恒久的に変更しない。
- Miniタイトルバーに、最小化ボタンの直前（左側）のピンボタンを追加。Miniの現在のTauriウィンドウで setAlwaysOnTop を切り替え、アイコン・アクセッシブルラベル・ツールチップを更新する。Miniの切替では save_always_on_top を呼ばず、通常ウィンドウの保存済みpin設定を変更しない。Mini終了時は元の通常モード設定を復帰する。
- Svelte型エラーは名前付きunion PromptLastActiveField を追加し、実状態とフォーカススナップショットの両方に使うことで解決。検索パネルがPositive以外の欄から開かれてもフォーカス状態の型を保つ。新しい専用テストにもこの型契約を加えた。

### メモリ・不要処理
- src/lib/promptFind.ts は現在表示中の4入力欄を検索要求ごとに走査する。検索テキストや全一致配列をlocalStorage/sessionStorage、永続履歴、追加Map/WeakMapに保存しない。
- 検索パネルのフォーカス復元スナップショットは一時状態のみで、閉じる時に破棄。新しいグローバルkeydownリスナーは作らず、既存Editor key handlerへ統合。Mini pinはbooleanのみで独立の本文キャッシュを持たない。
- 旧来の保存済み通常pin状態は維持し、Mini runtime pin状態と混在させない。

### 回帰防止
- check:revision269-editor-find-mini-pin: 検索ショートカットの抑止、暗色スタイル、literal/case-insensitive検索、一致index、Miniピンの配置・クリック動作・通常pin設定との非連動、focus snapshot型を検査。
- check:revision269-memory-audit: 全一致キャッシュやストレージ保存の不在、既存keydown listener 1個、検索状態の破棄、Miniランタイム状態を確認。
- コンパイラーエラーが出た場合、既存テストが通過していても配布工程を続けない。Svelte/Viteの --fail-on-warnings ゲートを保持し、型修正後に全回帰・本番ビルドを再実行する。
- バイナリ／圧縮payloadは手作業で転記しない。ローカル生成物を正確にアップロードし、SHA-256をloaderと照合してからクリーンソース適用・CIへ進む。

### 検証結果・最終公開
- Revision203〜269の回帰チェック 70/70 PASS。
- source redundancy/dead-code audit PASS。
- Svelte/Vite production build PASS、Rust unit tests PASS。
- Windows NSIS installer generation PASS、artifact upload PASS、GitHub Release publish and read-back size/SHA-256 check PASS。
- 最終CI: https://github.com/biyon6/-/actions/runs/51470382617（全工程成功）。
- Release: https://github.com/biyon6/-/releases/tag/v0.3.236
- EXE: Lot.Prompt_0.3.236_x64-setup.exe
- サイズ: 54,069,640 bytes
- SHA-256: a977f43d2788f00b00fc3ad6c0835ae058c06b6f3bf92fa04e27f11c9cd4cae0
- 手動GUI受け入れ確認は未実施。自動検証だけで実際のWindows操作を済ませたとは扱わない。実機ではCtrl+F4で暗色パネルが表示されること、前／次とEscape、Mini pinを切り替えて前後関係が変わること、通常モードへ戻した際に以前のpin設定が保持されることを確認する。


## Revision270 — 検索の従来動作復元／IME・検索位置・Miniタイトルバー修正（v0.3.237、2026-12-24）

### 根本原因
- Revision269の検索パネルでは、検索一致を選択中の1件として表示するのみで、ほかの入力位置にある同じ語を強調していなかった。ユーザー依頼は「検索のデザイン変更」であり、元の検索ハイライト／対象の見分け方を変えるべきではなかった。
- 検索語入力イベントの途中で対象textareaへフォーカスを移してから検索欄へ戻していた。このフォーカス往復が日本語IMEの合成入力を分断し、「はい」から変換して「high」と入力すると「はhigh」になる問題を引き起こした。
- 検索パネルをfixed配置したことでタイトルバーのドラッグ判定領域と被り、検索入力の範囲選択がウィンドウ移動へ吸われた。また入力欄・閉じるボタンのレイアウトが重なって操作を妨げた。
- Miniタイトルバーは20px、ボタンは16pxで押しづらく、Miniウィンドウはネイティブ側で境界リサイズが有効になっていなかった。

### 修正
- `PromptField` の既存テキストオーバーレイ機構へ検索ハイライトを追加。表示中のPositive／Negative／Trigger／LoRA欄それぞれで全一致範囲を淡いライム色にし、現在一致を別スタイルで強調する。検索対象と欄別件数を検索パネル内に表示。
- 検索パネルはPositiveのタブ／操作ボタン群の下へ移動。fixedの浮動パネルをやめて通常レイアウトに置き、タイトルバーのドラッグ領域とは重ならないようにした。入力欄と前後／閉じるボタンを別領域へ分離。
- 検索語は入力欄に直接バインド。検索更新・前後移動ではプロンプトtextareaへフォーカスを奪わず、IME変換中は`isComposing` とキーコード229を尊重する。
- Miniタイトルバーを20pxから30pxへ（1.5倍）、操作ボタンを16pxから24pxへ拡大。MiniのリサイズをWebViewとTauriネイティブ側の両方で有効化し、Mini最小高さを72pxにする。Miniのピン切替は既存どおり通常ウィンドウの保存済み前面表示設定と分離。
- `findPromptRanges` は正規表現メタ文字をエスケープし、大文字小文字を無視して文字列一致位置を返す。範囲配列は検索パネルが開いている間の表示中入力欄だけに保持し、閉じる際に消去。本文の複製、localStorage/sessionStorage、永続キャッシュ、新しいグローバルkeydownリスナーは増やさない。スクロール位置計算の一時DOMミラーは生成後に必ず破棄する。

### 回帰防止／失敗履歴
- `check:revision270-search-behavior-ime-highlights-layout-mini-resize` は全一致ハイライト、現在一致、リテラル一致（`a.b`）、大小文字無視、IMEフォーカス不変、検索パネル配置、入力／閉じるボタンの分離、Miniタイトルバーとボタン寸法、リサイズ、クローズ時の状態クリアを検査する。
- `check:revision270-memory-audit` は追加キャッシュ／永続ストレージ／二重keydownリスナーがないこと、検索終了時の一時状態の消去を検査する。
- 初回ローカル検証では現行版数へ更新されていない古いテストがCargo.lockの旧バージョン表記を固定して失敗した。該当テストを削除せず、版数依存の期待値だけ現行版に追従させて全件を再実行した。
- 回帰テストが通っていてもコンパイル失敗がある場合は公開しない。テストの弱体化／削除で済ませず、Svelte/Vite、Rust、NSIS、公開EXEの読み戻しハッシュ照合まで通してから配布する。

### 最終検証結果
- Revision203～270回帰チェック：72/72 PASS。
- Source redundancy／dead-code audit：PASS。
- Svelte/Vite production build：PASS。
- Rust unit tests：PASS。
- Windows NSIS installer build：PASS。
- GitHub Releaseから取得した公開EXEのサイズとSHA-256はActions成果物から展開したEXEと一致。
- CI: https://github.com/biyon6/-/actions/runs/51479741807
- Release: https://github.com/biyon6/-/releases/tag/v0.3.237
- Installer: `Lot.Prompt_0.3.237_x64-setup.exe`
- Size: 54,074,702 bytes
- SHA-256: `afbbe4b45a6e263ac8a073d08403e3c63e756e5a6dc3d3b7bf5bc95ba9c4855a`
- 手動Windows GUI確認は未実施。対象PC上でIME変換、全一致ハイライト、検索入力のドラッグ選択、閉じるボタン、Mini境界リサイズとピン切替を実操作で確認すること。自動検証を手動GUI確認済みと扱わない。


## Revision271 — Miniボタン追従／タイトルバー検索／保管庫モード切替スクロール保持（v0.3.238、2026-12-24）

### 症状と原因
- Miniの4主操作ボタンが37px固定のため、ウィンドウだけ拡大してもクリック領域が大きくならない。
- 検索パネルが入力欄の本文レイアウト内に置かれて表示高さを削り、対象／件数表示の追加行も不要な領域を使っていた。
- 保管庫モード変更でDOMを組み直す際に発生する一時的な先頭スクロールイベントが、復元前のスクロールスナップショットを上書きしていた。

### 修正内容
- Miniの主操作ボタンを可変4列にしてウィンドウ拡大時にボタンと内部表示も拡大。最大寸法を設け、既存のMiniピン／リサイズ機能は維持。
- 検索バーをタイトルバー内のウィンドウ表示部と内容スロット切替の間に移動し、検索入力は no-drag／テキスト選択可に設定。対象／件数の追加行と不要CSSを削除。全一致ハイライト、現在一致、IME動作、前後検索は維持。
- モード変更からスクロール復元完了まで `paneScrollRestoring` ガードを使用。一時的な `scrollTop=0` を保存せず、行アンカーを復元してから復元後の状態を保存する。新規の永続状態や重いキャッシュは追加しない。

### 回帰防止・失敗履歴
- `check:revision271-titlebar-search-responsive-mini` と `check:revision271-library-mode-scroll-guard` を新設。
- Version依存のテスト文字列だけ更新し、過去の回帰チェックは削除せず維持。
- ローカル74/74 PASS、source redundancy/dead-code audit PASS、CIの全74回帰テスト／Svelte/Vite build PASS。
- CIのRust unit tests、Windows NSIS installer build、Release公開と読み戻しサイズ／SHA-256検証：すべてPASS。

### 最終検証・公開
- CI: https://github.com/biyon6/-/actions/runs/51495335140
- Release: https://github.com/biyon6/-/releases/tag/v0.3.238
- EXE: `Lot.Prompt_0.3.238_x64-setup.exe`
- Size: 54,072,201 bytes
- SHA-256: `bf37b0f241e619ff9d149712f51af862280f3a4f93aaf48a2df0d3a23736267a`
- Download: https://github.com/biyon6/-/releases/download/v0.3.238/Lot.Prompt_0.3.238_x64-setup.exe
- 手動Windows GUI受け入れ試験は未実施。実機でMiniのボタン追従、検索欄のテキスト選択・IME、モード切替後の位置保持を確認する。


## Revision272 — Miniサイズ永続化／Ctrl+Fトグル／ペイン重なり・表示領域外配置（v0.3.239、2026-12-24）

### 症状・原因
- Miniで変更した幅・高さが起動時／モード切替時に既定値へ戻る。位置は管理されても寸法が既存の保存形式から落ちていた。
- 検索バーのコンテナ全体がno-dragで、周辺の広い余白からタイトルバーをドラッグできない。
- Ctrl+Fは検索が開いているときに閉じず、検索欄のフォーカスを取り直すだけだった。
- 独立したstacking contextがないため、下側ペインのカテゴリソートメニュー等が上のペインを突き抜ける。
- 自由配置のx/yがウィンドウ内にクランプされ、表示領域外へペインを退避できなかった。

### 修正・既存機能維持
- Mini width/height/x/yを既存の設定レコードで保存し、起動とモード切替で復元。離脱前に同期保存してタイマー待ちのロストを防ぐ。
- no-dragを実際の検索入力／操作ボタンだけに限定。空き領域はドラッグ可能とし、Ctrl+F再押下で検索バーを閉じる。検索のIME安全性、全一致ハイライト、前後移動を保持。
- 自由配置ペインを `isolation:isolate` で区切り、上下ペインの前後関係と選択／ドラッグ状態を保つ。
- 位置制約を変更して一部を表示領域外に置けるようにする。左／上に1%アクセス可能範囲を残し、右／下はスクロールで再アクセス可能。既存レイアウト保存形式を再利用し、新規の永続ストアを作らない。

### 回帰防止／失敗履歴
- 専用テスト4件：Miniジオメトリ永続化、Ctrl+Fトグル／検索欄限定no-drag、ペインstacking context、表示領域外free-pane座標。
- 既存Revision203～271の回帰テストは保持し、計78件で実行する。
- 初回のCIで圧縮payload SHAが不一致となったため適用が停止した。原因はbase64内容の一括手動転記。チャンク単位でGit blob SHAを照合し、CIで連結後の全体長・SHAを照合してから適用する方式に変更。
- ローカル78/78 PASS、ソース監査PASS。CIでも78/78 PASS、ソース監査／フロントエンド本番ビルド／Rustテスト／NSIS生成／公開EXE照合がすべてPASS。

### 最終検証・公開
- CI: https://github.com/biyon6/-/actions/runs/51565358169
- Release: https://github.com/biyon6/-/releases/tag/v0.3.239
- Installer: `Lot.Prompt_0.3.239_x64-setup.exe`
- Size: 54,072,181 bytes
- SHA-256: `dba5c0d35ffbc91acf9adfe57bd747e92fea6612e1bdb7990230e366cf1e9c84`
- Download: https://github.com/biyon6/-/releases/download/v0.3.239/Lot.Prompt_0.3.239_x64-setup.exe
- GUI手動確認は未実施。実機でMiniサイズ保持、Ctrl+F再押下、検索入力と隣接余白のドラッグ可否、IME、重なり順、画面外ペインの復帰を確認する。


---

## Final validation — v0.3.240 / Revision273

### Scope
- Hide free-pane viewport scrollbar visuals without disabling viewport scroll or reserving scrollbar gutter width.
- Add new free-layout panes at a centered fixed 30% × 30% rectangle without dividing/resizing existing panes.
- Add Ctrl+W rescue: close the Ctrl/Meta-click-selected pane group, or the active pane when no group is selected. Protect the last pane and keep typing/dialog shortcuts intact.
- Persist Mini topmost on/off separately from normal always-on-top, and restore it on startup and Mini/normal mode switches.
- Suppress native WebView context menus only on blank whitespace in the Positive/Negative/Trigger tab-control areas and the Library mode-control strip. Keep actual tab custom menus, buttons and editable-input menus.

### Root causes and corrections
- The Library viewport reserved horizontal space for the scrollbar. Hide only the scrollbar visuals and reserved gutter; leave overflow scrolling enabled.
- Existing free-pane add behavior coupled new-pane creation to the current split/sizing geometry. Add a fixed centered rectangle for the new pane, leaving all existing rectangles untouched. Route Ctrl+W through the existing pane-close path and protect the last remaining pane.
- Mini topmost state was not isolated from normal-window state and startup forced pinning. Add a dedicated per-physical-window Mini map that initializes all nine window-label keys to boolean values and persists Mini toggles independently.
- Blank-space context-menu suppression must not block the existing tab context menus or input editing context menus. Scope it to the tab-control whitespace and Library control area; add ARIA roles/labels to event-handling groups, and enforce zero Svelte warnings.
- Initial CI failures: (1) generated source patch expected a baseline-version marker before the workflow had generated it, so the workflow seeds the 0.3.239 marker before applying Revision273; (2) two strict TypeScript errors from partial Mini topmost maps, corrected by complete nine-key maps; (3) four accessibility warnings, corrected by ARIA group roles/labels; (4) the memory audit asserted the old partial map shape, updated to assert the new full map. Regression checks were preserved and strengthened; no warning gate was removed.

### Regression prevention and resource use
- New dedicated checks: hidden Library scrollbar, centered pane creation/Ctrl+W, Mini topmost persistence, blank-tab context-menu scoping, memory lifecycle audit, and complete Mini pin map + ARIA contract.
- All inherited checks retained. Run all checks from Revision203 through Revision273 before packaging.
- Reuse existing pane layout and settings storage; no new permanent layout store, prompt-body cache, global event listener, polling loop, or per-pointermove persistence is added.
- Do not declare release complete based on a local build hash alone: re-download the uploaded Release EXE and compare exact byte size and SHA-256.

### Final CI and release
- CI: https://github.com/biyon6/-/actions/runs/51590880181 — success
- Revision203–273 regression tests: **84/84 PASS**
- Source redundancy/dead-code audit: PASS
- Svelte/Vite production build, strict checks: PASS with zero Svelte warnings
- Rust tests: PASS
- Windows NSIS installer: PASS
- Release read-back of public EXE and exact size/hash comparison: PASS
- Release: https://github.com/biyon6/-/releases/tag/v0.3.240
- EXE: `Lot.Prompt_0.3.240_x64-setup.exe`
- Size: 54,077,549 bytes
- SHA-256: `eead389765191ca49e5b55b44730f3dac98e86c8b25aba9885ccb2e037f3129a`
- Direct download: https://github.com/biyon6/-/releases/download/v0.3.240/Lot.Prompt_0.3.240_x64-setup.exe
- Manual Windows interactive GUI acceptance test: not performed.


## Revision299 — wrap-edge insertion indicator / neutral dark-gray palette (2026-12-29)

- Root cause: Revision298 canonicalized equivalent after-previous / before-next targets for storage and passed that same canonicalized target to the visual bar. The logical slot was correct, but the bar no longer reflected the actual side of the card under the pointer.
- Fix: introduced findPartReorderPointerTargetFromPointer, returning logicalHit and raw pointer-side indicatorHit separately. Library.svelte persists the logical target into the existing reorder fields and uses reorderIndicatorPartId / reorderIndicatorPosition for display only. The existing single indicator state and pseudo-element remain; the drop handler still uses/re-resolves logical fields.
- Correctness/performance: reuse the eligible row list for canonicalization instead of allocating a second Set and filtered array on every pointermove. No timer, polling loop, cache, data deletion, or new background watcher added.
- Theme: darkest root background #212121; layered surface values #292929, #303030, #383838; borders #484848, #3b3b3b; foreground hierarchy #eeeeee, #c2c2c2, #9e9e9e. Existing magenta (#F0128B, #FF3C9D, #351527, #FF83BF) and lime (#D7F83A, #E3FF59, #293018) accent values preserved.
- Changed test contracts only where the intended palette or synchronized release version actually changed; no checks removed. Revision203–299: 115/115 automated checks passed; source redundancy/dead-code audit passed.
- Build limitation at local stage: no node_modules; npm run build stopped at svelte-check: not found, and npm ci did not complete. Do not mark frontend production build, Rust tests, Windows installer build, or published EXE verification complete until the Windows CI release workflow passes. Manual Windows GUI acceptance and target-PC memory before/after measurements are also still outstanding.
- Regression prevention: a dedicated test fixes the expected difference between visual edge and logical slot at the 3/4 wrap boundary and asserts identical move output. Existing search ordering, stored sort direction, multi-part drag, and Undo/Redo contracts remain in the retained suite.


---

## Revision300 — 保管庫の枠・作業面を #212121 に統一（2026-12-30）

### 不具合・原因
前回の全体配色調整で CSS の基調変数 `--bg` は `#212121` になったが、保管庫の実表示を担う `.panel`、ペイン、カテゴリ一覧、パーツ一覧などに `#1a1a1a`／`#1b1b1b`／`#1c1c1c` が残っていた。そのため保管庫の枠や大きな作業領域に `#212121` がほとんど使われず、入力ウィンドウとデザインが一致して見えなかった。

### 修正
- `.app-shell.library-shell` に限定した最終 CSS 上書きを追加し、保管庫ウィンドウ外周、主要作業面、ペインの面・枠、カテゴリ閲覧面、検索結果面を `#212121` に統一。
- 枠線は `#3b3b3b`、浮かせるカードは `#292929`、ホバー面は `#303030` とし、階層と操作可能箇所の視認性を維持。
- 入力ウィンドウの既存配色、選択／ドロップ中の意味色、ライム／マゼンタの正確な色値は変更しない。
- DOM、イベント、並び順、検索、ドラッグ＆ドロップの論理先、保存データ、ペイン配置、キャッシュ解放、IPC は変更しない。

### 影響範囲・再発防止
CSS の保管庫スコープのみ。入力ウィンドウ CSS にはセレクターを適用しない。Revision300 の自動回帰テストで保管庫スコープ、#212121／枠線／階層別グレー、入力ウィンドウ色、ブランド色、バージョン同期を検証する。後続の配色変更でも、グローバル変数だけでなく保管庫のハードコードされた主要サーフェスを確認する。

### 検証・未解決事項
ローカルソースにパッチを適用し、Revision300 の回帰チェックは PASS。配布可否は Windows CI の全回帰・ビルド・NSIS インストーラー生成・公開ファイル再取得による SHA-256 検証で判定する。実画面での手動 GUI 受け入れと利用者 PC のメモリ／CPU 実測は実施していないため、実施済みとは報告しない。この変更は見た目の調整であり、メモリ／CPU 改善を主張しない。

## Revision301 scope correction — Library titlebar and mode-row backdrop

Revision300's palette override was broader than the user's request and recolored internal Library workspace/pane surfaces. Revision301 supersedes that scope: only the top-level Library titlebar (.app-shell.library-shell > .topbar) and the background row behind the Default/Compact controls (.app-shell.library-shell > .library-controls) receive #212121. The mode-switch surface and active/hover tab fills, panes, cards, results, and input-window styles remain on their existing rules. The Revision301 contract check rejects pane/card selectors and the source test requires exactly two target overrides.

## Revision302 — actual Default/Compact backing correction (verified)

- Cause: Revision301 changed the entire .library-controls row, whose background was already inherited from the #212121 shell. The visible mode-switch backing remained #1c1c1c, so the user correctly reported no visible change.
- Fix: set .app-shell.library-shell .library-controls .mode-switch to #212121 !important. Keep the active button fill #383838, hover fill #2c2c2c, and all child button behavior unchanged.
- Explicitly unchanged: pane/category/result/card backgrounds, input-window palette, search/sorting/selection/drag/drop/layout, persistence, IPC, and memory/cache lifecycle.
- Verification: 118/118 Revision203–302 tests passed locally and in CI. Source redundancy/dead-code audit, Svelte/Vite production build, lazy-chunk checks, Rust tests, Windows NSIS packaging, legacy migration/stale-lock/restart smoke test, and release asset SHA-256 read-back all passed.
- Release: https://github.com/biyon6/-/releases/tag/v0.3.264
- Installer: https://github.com/biyon6/-/releases/download/v0.3.264/Lot.Prompt_0.3.264_x64-setup.exe
- Size: 54,142,148 bytes. SHA-256: 10397501698339ebf5d67a7c3c492b166990309a9507e30663f93ce03db3d96e
- CI run: https://github.com/biyon6/-/actions/runs/52566828301
- Manual desktop GUI acceptance remains unperformed. No memory/CPU improvement is claimed for this CSS-only change.


---

## Revision303 — Library palette alignment to Editor window theme (v0.3.265)

- User's two screenshots specify: URL1 = Library window, URL2 = input window. Apply the input window's neutral dark-surface hierarchy to the Library, but retain Library-specific structure and controls; do not copy the Positive/Negative/Trigger/LoRA editor layout.
- Revision301/302 only changed titlebar and Default/Compact backing and did not change the main content surfaces. The previous "unchanged" report was valid.
- Revision303 palette: frame/category panel/section headers #212121; results/list/search surfaces #1f1f1f; regular controls and ordinary category tiles #272727; separators #303030; outlines #3a3a3a; ordinary tile hover #333333 with muted lime border. Existing toolbar-icon lime hover, selected category/part, multi-selected pane header, favorite pink and all accents remain intact.
- CSS selectors are restricted to .app-shell.library-shell. No geometry, spacing, display, overflow, pointer, interaction, IPC, storage or input-window declarations are changed.
- Regression selector boundaries prevent the Revision300/301/302 tests from accidentally testing later revisions' CSS. Revision303 has its own contract check.
- Windows CI succeeded: 119/119 regression checks, source redundancy/dead-code audit, Svelte/Vite production build, lazy chunks, Rust tests (71 passed), Windows NSIS installer, legacy migration/repeat-startup/old-data-retention smoke tests and release asset byte read-back.
- Local rerun of all 119 checks on the generated source ZIP: 119/119 passed. The source ZIP passed archive integrity validation.
- Release: https://github.com/biyon6/-/releases/tag/v0.3.265
- Installer: https://github.com/biyon6/-/releases/download/v0.3.265/Lot.Prompt_0.3.265_x64-setup.exe
- Size 54,140,389 bytes. SHA-256 e2f32eac994ff210fe32cabf08a07a16759cccf04ca0faf298f7023f1e02dcca. Downloaded PE artifact's local SHA-256 and size match the published asset.
- Build warnings inspected: retired helper storage_relative_key, non-Windows data_dir fallback flagged on Windows, intentionally ignored legacy Tauri argument active_completed_id, unnecessary test mut, and third-party/tool deprecations. Revision304 addresses the first four without changing IPC/data contracts; lucide-svelte and Node tooling deprecations remain.
- Manual palette acceptance on the user's Windows desktop remains unperformed. CI startup smoke does not validate screenshot-level color rendering. No memory/CPU improvement is claimed for the palette-only change.

## Revision304 — retired storage-comparison dead-code cleanup (v0.3.266)

- Remove the unreferenced storage_relative_key helper left after retirement of old/new storage comparison.
- Keep data_dir because non-Windows storage_ensure_migrated depends on it; scope it with cfg(not(windows)) to avoid a Windows-target unused warning without removing non-Windows support.
- Keep the legacy Tauri save_draft active_completed_id parameter name for old callers; bind it to an underscore variable to show its value is intentionally ignored.
- Remove unnecessary mut from one in-memory SQLite test connection.
- Dedicated regression test and all metadata version bump to v0.3.266; no SQLite schema/data, migration, IPC key name, Revision303 CSS or Library behavior change.
- Windows CI run: https://github.com/biyon6/-/actions/runs/52591202338 (running/pending at note update). Do not treat v0.3.266 as complete until 120 regression tests, audit/build/Rust/migration smoke/NSIS/release SHA-256 verification pass.
- Third-party lucide-svelte@0.468.0 deprecation and Node punycode/Buffer()/url.parse() warnings remain unaddressed and must be reported.
