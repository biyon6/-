# Revision274-276 — データ保護・保存先移行・実行ファイル名

## 変更目的
- 入力ウィンドウのタブ列右側の空白だけでWebView標準コンテキストメニューを抑止し、タブ本体・入力欄・操作ボタンの既存操作を保持。
- %LOCALAPPDATA%\PromptStudio から %LOCALAPPDATA%\LotPrompt_userdata へユーザーデータを安全に移行。翻訳関連5フォルダーは移行対象外。
- Windowsの実行ファイルをLotPrompt.exeへ変更し、Tauri identifier jp.promptstudio とCargo package名 prompt-studio を維持。
- 旧／現保存先の比較結果を記録し、未解決差分がある場合の旧保存先削除を禁止。

## 根本原因
### Revision274
既存の右クリック抑止は.tab-control-group内部だけだった。画面上の「タブ右側空白」の一部は外側の.field-headingに属しており、標準WebViewのcontextmenuイベントがそこで発生していた。タブボタンへ広域抑止を追加するとタブ固有メニューを壊すため、外側見出しで非インタラクティブ領域のみを抑止する方式を採用。

### Revision275
EXE名、Cargo package、Tauri identifierは別責務。識別子の変更は保存先やWebView/単一インスタンスへ不要な波及を起こすため、mainBinaryNameだけを変更。NSIS更新時に旧EXEが残ると二重起動や誤起動の余地があるため、PREINSTALLで稼働確認後に旧ファイルを削除。

### Revision276
保存データはSQLite、設定、復旧ファイル、WebView永続状態に分散している。保存先文字列だけの変更では旧側への読み書きやWebViewプロファイルの取り残しが起きるため、起動前にステージングへコピーし、各ファイルをサイズ＋SHA-256で検証、SQLite/JSONも検証した上で同一親内のatomic renameで切り替える。

## データ保全方針
- 旧保存先は移行時に削除しない。
- 失敗時は現保存先へ切り替えない。ステージングだけを破棄し、旧データを保持。
- 翻訳関連5フォルダーは既知の除外対象として明示し、通常差分と分離。
- 移行マニフェストに移行時点の旧／新SHA-256を記録。
- 比較では「現側更新」「旧側更新」「両側変更」「現側欠落」「旧側の新規ファイル」等を分類。旧側更新・未解決差分・SQLite/JSON/WebView検査失敗は削除不可。
- 旧保存先の削除操作はUIの状態だけを信用せず、実行直前に比較を再実行して安全条件を再確認。
- WebViewはLotPrompt_userdata/webviewを使用。起動後、一時localStorageキーの書込・読出・削除によるプローブを行い、結果をマニフェストへ記録。

## 回帰防止
- Revision203〜273の既存84件を維持。Revision274〜276の5件を追加。
- ファイル内容を大きなバッファへ保持せずストリーミングSHA-256。WebViewプローブのキーも直後に削除。
- 不要な新規グローバルイベントリスナーや本文キャッシュを追加しない。
- 翻訳コード自体は削除せず、「移行しないデータ」の境界だけ変更。
- 変更原因、誤修正を避けた理由、再発条件、検証結果をこのメモへ固定。

## リリース受入条件
- 全回帰チェック、source redundancy/dead-code audit、Svelte/Vite production build、Rust tests、Windows NSIS、インストール後process image、新保存先smoke、公開EXEサイズ/SHA-256 read-backをすべて成功させる。
- Windows実機GUI受入操作を実施していない場合、自動検証成功を手動確認済みとは扱わない。
