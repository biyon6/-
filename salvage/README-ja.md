# LotPrompt ソース救出メモ — Revision250/251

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
- これは**修正パッチのソース救出**であり、Revision250/251を適用済みの完全ソースZIPやビルド済みEXEではありません。
- 復元前確認でキャンセルした場合にDB変更・復元イベントが一切起きないこと、Undoで実際に元へ戻ること、「今すぐ更新」で全入力ウィンドウのタブ内容が保存されること、アプリ全体の終了時に履歴が保存されること、Mini表示が崩れないことを実機で確認してから配布してください。
- 過去の回帰検査や失敗記録を削除・無効化せず、既存のRevision203–249検査もすべて通してください。
