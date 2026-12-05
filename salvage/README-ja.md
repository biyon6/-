# LotPrompt ソース救出メモ — Revision250/251


## Revision252 — Undo guard / 回帰再発防止（2026-12-05）

- 症状： 「直前の復元を取り消す」はボタンだけ表示されていて、実際の復元処理に到達しない／一度処理が走った後に再操作できなくなる。
- 直接原因： Editor の Undo 関数が `settingsBackupRestoreInProgress = true` で処理中フラグを立てる一方、`finally` で別名の `revision250UndoInProgress = false` を解除しようとしていた。実際のガードが解除されないため、次のクリックが先頭で終了する。
- 修正： Revision250のパッチ生成後にも生成済み `Editor.svelte` を検査し、不一致した解除名を正しいガードへ正規化する。パッチ251の回帰テストで、Editorと保管庫のUndo配線、処理中フラグの取得・解除一致、Undoの二重 `window.confirm` 禁止、Miniの `contentOnly` 経路、ローリングバックアップの暗黙上書き禁止を検査する。
- 既存仕様：復元確認は変更前に一度だけ表示。キャンセル時は `import_backup` を呼ばず、DB／表示内容を変更しない。「今すぐ更新」は明示操作時のみ書き込み、アプリ全体の終了時には全ウィンドウの最新状態を統合してバックアップ本体と履歴を保存する。Mini復元ではプロンプト等の中身のみ適用し、Mini／通常の配置・表示設定を取り込まない。
- 完了条件：既存 Revision203–249テスト、追加された Revision250/251/252テスト、フロントエンドビルド、Rustテスト、EXE作成、終了・再起動後の実GUI検証のすべてが必要。ソースパッチのコミットのみを「修正完了」や「実機確認済み」と扱わない。
- Revision249 のベースソースは2026-12-06にユーザーが公開作業リポジトリ `biyon6/-` のルートへアップロードした。ファイル名は `LotPrompt-v0.3.217-Revision249-CompleteSource.zip`、サイズは 51,658,854 bytes。元の private リリースは履歴上の出所として保持し、過去リリースを置き換えない。

## 含まれるファイル

- `patch-revision250-backup-restore-exit-snapshot.py`: 復元確認の一元化、Undo処理、Miniの内容のみ復元、終了時のバックアップ履歴保存などを加えるパッチスクリプト。
- `patch-revision251-manual-backup-merge.py`: 「今すぐ更新」で全ウィンドウの状態を集約する変更と、保管庫のボタン色セレクタ修正、追加の回帰検査を加えるパッチスクリプト。

## 元ソース

- 直前の完全ソース（Revision249）: https://github.com/biyon6/LotPromptR172/releases/download/v0.3.217/LotPrompt-v0.3.217-Revision249-CompleteSource.zip
- 前の再構築起点（Revision202）: https://github.com/biyon6/LotPromptR172/releases/tag/v0.3.172
- この救出ファイルのリポジトリ内保存先: https://github.com/biyon6/LotPromptR172/tree/main/salvage

## 適用について

Revision250のパッチはバージョン `0.3.217` の完全ソースを入力として想定しています。Revision250を適用したあと、Revision251を適用する構成です。パッチ適用後には依存関係の導入、フロントエンドの検査、Rustテスト、Windowsインストーラー作成が必要です。

## 未検証・注意事項

- GitHub Actions の候補実行はランナー割り当て前に失敗したため、Revision250/251パッチ適用後のフロントエンドビルド、Rustテスト、EXE生成、GUI動作は未検証です。
- Revision252のパッチ構文と静的回帰契約チェックは [Actions run 47533739826](https://github.com/biyon6/-/actions/runs/47533739826) で成功しています。ただし、この成功はパッチファイルの静的検査のみで、アプリ本体のビルド／Rustテスト／GUI確認の成功を意味しません。
- これは**修正パッチのソース救出**であり、Revision250/251を適用済みの完全ソースZIPやビルド済みEXEではありません。
- 復元前確認でキャンセルした場合にDB変更・復元イベントが一切起きないこと、Undoで実際に元へ戻ること、「今すぐ更新」で全入力ウィンドウのタブ内容が保存されること、アプリ全体の終了時に履歴が保存されること、Mini表示が崩れないことを実機で確認してから配布してください。
- 過去の回帰検査や失敗記録を削除・無効化せず、既存のRevision203–249検査もすべて通してください。

## 2026-12-06 — ソース配置確認・ビルド未完了の記録

- 公開作業リポジトリ `biyon6/-` のルートに `LotPromptR172-main.zip`（55,570,294 bytes）が存在することを確認した。併せて `salvage/patch-revision250-backup-restore-exit-snapshot.py` と `salvage/patch-revision251-manual-backup-merge.py` が存在する。
- ただし現行の `salvage-source-export.yml` が入力として要求するのは、`base/LotPrompt-v0.3.217-Revision249-CompleteSource.zip` という別のファイルである。ルート一覧にこの正確なパス／ファイル名のベース ZIP は存在しない。ルートの `LotPromptR172-main.zip` があることだけを、Revision249 の完全ソースを入力済み・パッチ適用済みと扱わない。
- `biyon6/2` に存在する `image-renamer-main-main.zip`（1,762,074 bytes）は別アーカイブとして扱い、LotPrompt のベースソースと混同しない。
- Revision250〜252の静的パッチ契約は [Actions run 47533739826](https://github.com/biyon6/-/actions/runs/47533739826) で成功したが、アプリ本体のビルド結果ではない。private `biyon6/LotPromptR172` のビルド run [47534159165](https://github.com/biyon6/LotPromptR172/actions/runs/47534159165) は再実行（attempt 2）後もジョブ開始ステップなしで失敗し、インストーラー／完成ソース ZIP は生成されていない。
- よってこの時点では、ユーザー報告の復元確認キャンセル、Undo、今すぐ更新、終了時バックアップ、Miniの内容のみ復元、保管庫ボタン色の実機修正を「完了」と扱わない。配布済み EXE が修正済みであるとも記載しない。
- 次の再開時は、正確な Revision249 ベースに Revision250→回帰契約移行→Revision251を適用し、生成された Editor の Undo ガード名が acquire/release で一致することを確認してから、Revision203〜252の全回帰テスト、frontend build、Rust tests、Windows installer/source ZIP、ZIP read-back、終了後の履歴保存、キャンセル時の無変更、Undo実動作、Mini表示保持を検証する。

### ソース ZIP 実体確認の追記（2026-12-06）

- [Actions run 47535310901](https://github.com/biyon6/-/actions/runs/47535310901) で入れ子のZIPまで検査した。ルートの `LotPromptR172-main.zip` 直下にはアプリのソースツリーがないが、内部に完全ソースZIPが含まれる。そのうち `LotPrompt-v0.3.142-BulkDragGhost-Revision172-CompleteSource.zip` は `package.json`、`src/lib/Editor.svelte`、`src/lib/Library.svelte`、`src/lib/SettingsPanel.svelte`、`src-tauri/src/lib.rs` を持つ完全ソースで、バージョンは `0.3.142`。救出ZIPにはさらに `0.3.88`（Revision108）と `0.3.95`（Revision115）の完全ソース、および Revision163/164 のスナップショットがある。
- 入れ子まで調べても、必要な `0.3.217`／Revision249 の完全ソースは見つからず、正確な `base/LotPrompt-v0.3.217-Revision249-CompleteSource.zip` も存在しない。検査結果は `ANY_ARCHIVE_CONTAINS_COMPLETE_VERSION_0_3_217_SOURCE=false`、`EXPECTED_REVISION249_BASE_PRESENT=false`。Revision172 以前のソースを Revision249 と偽って適用せず、バージョン番号だけを書き換えてビルドしない。
- したがって、必要な正確なRevision249ソースを取得して既存のパッチ列へ適用するまでは、アプリのEXEを完成済みとして配布しない。これは作業完了の記録ではなく、再発防止のためのソース検査結果である。


### 2026-12-06 — Revision249ソース受領・ビルド再開の記録

- ユーザーが `LotPrompt-v0.3.217-Revision249-CompleteSource.zip` を公開作業リポジトリ `biyon6/-` のルートにアップロード。GitHub Contents API でファイル存在、ファイル名、サイズ 51,658,854 bytes を確認した。
- Workflow [run 47535932206](https://github.com/biyon6/-/actions/runs/47535932206) は正確な v0.3.217 ベースを検出し、ZIP展開、Revision250パッチ構文検査、Revision250適用まで成功した。
- 同runは回帰契約移行時に `Revision244 rolling backup expectation expected one obsolete assertion line, found 0` で停止。原因は、元ソース側に新しい期待行が既に存在するケースを移行スクリプトが失敗扱いしていたこと。旧行がない場合は期待する新行が一意に存在するときだけスキップし、旧行と新行が混在・重複する場合やどちらも存在しない場合は引き続きエラーにする、検証付き冪等処理へ修正した。
- 防止策：回帰テスト移行はすでに修正済みの行を再変更しない。ただし想定外の形を成功扱いにしない。次の実行ではRevision251適用、全回帰チェック、フロントエンドビルド、Rustテスト、Windows NSIS EXE作成と公開後の資産読戻しまで通す。
- 未完了条件：上記チェックとEXE作成が成功するまでは配布物を完成済みと扱わない。CIが成功しても実機GUI確認済みとは記載しない。
