# LotPrompt ソース救出メモ — Revision250/251


## Revision252 — Undo guard / 回帰再発防止（2026-12-05）

- 症状： 「直前の復元を取り消す」はボタンだけ表示されていて、実際の復元処理に到達しない／一度処理が走った後に再操作できなくなる。
- 直接原因： Editor の Undo 関数が `settingsBackupRestoreInProgress = true` で処理中フラグを立てる一方、`finally` で別名の `revision250UndoInProgress = false` を解除しようとしていた。実際のガードが解除されないため、次のクリックが先頭で終了する。
- 修正： Revision250のパッチ生成後にも生成済み `Editor.svelte` を検査し、不一致した解除名を正しいガードへ正規化する。パッチ251の回帰テストで、Editorと保管庫のUndo配線、処理中フラグの取得・解除一致、Undoの二重 `window.confirm` 禁止、Miniの `contentOnly` 経路、ローリングバックアップの暗黙上書き禁止を検査する。
- 既存仕様：復元確認は変更前に一度だけ表示。キャンセル時は `import_backup` を呼ばず、DB／表示内容を変更しない。「今すぐ更新」は明示操作時のみ書き込み、アプリ全体の終了時には全ウィンドウの最新状態を統合してバックアップ本体と履歴を保存する。Mini復元ではプロンプト等の中身のみ適用し、Mini／通常の配置・表示設定を取り込まない。
- 完了条件：既存 Revision203–249テスト、追加された Revision250/251/252テスト、フロントエンドビルド、Rustテスト、EXE作成、終了・再起動後の実GUI検証のすべてが必要。ソースパッチのコミットのみを「修正完了」や「実機確認済み」と扱わない。
- ベースソースは引き続き private `biyon6/LotPromptR172` の v0.3.217 / Revision249 完全ソース。`biyon6/-` はパッチ／ソース救出の作業先であり、元のリポジトリや過去リリースを置き換えない。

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
