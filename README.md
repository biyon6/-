# LotPrompt

公開作業リポジトリ。修正対象のベースは `LotPrompt-v0.3.217-Revision249-CompleteSource.zip` です。

## 主なファイル

- `LotPrompt-v0.3.217-Revision249-CompleteSource.zip` — 修正前の完全ソース。
- `.github/scripts/patch-revision250-backup-restore-exit-snapshot.py` — 復元確認、Undo、終了時バックアップ、ミニモード復元の修正。
- `.github/scripts/patch-revision251-manual-backup-merge.py` — 手動更新時の全ウィンドウ状態統合と保管庫ボタン配色の修正。
- `.github/scripts/migrate-revision250-test-contracts.ps1` — 旧版から引き継いだ回帰テストの期待値を、安全に移行する処理。
- `.github/workflows/build-release.yml` — パッチ適用、回帰テスト、フロントエンド/Rust検証、Windows EXE作成と公開。

## 実行

GitHub の **Actions → Build and publish LotPrompt v0.3.218 (Revision250-251)** から手動実行できます。成功するまで修正版EXEが作成済みとは扱いません。CIの成功は実機GUI確認済みを意味しません。

## 対象修正

復元前確認のキャンセル動作、復元Undo、明示的な「今すぐ更新」、アプリ全体終了時のバックアップ保存、ミニモードの表示状態保持、保管庫ボタンの暗色スタイル。