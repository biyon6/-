/** Execute a backup action only after the explicit confirmation button was chosen. */
export async function executeConfirmedBackupAction({ action, confirmed, sourcePath, onRestore, onUndo }) {
  // Cancel returns before either mutating callback is invoked.
  if (confirmed !== true) return false;
  if (action === 'restore') {
    if (typeof sourcePath !== 'string' || !sourcePath.trim()) {
      throw new Error('復元元のバックアップファイルが選択されていません');
    }
    await onRestore(sourcePath);
    return true;
  }
  if (action === 'undo') {
    await onUndo();
    return true;
  }
  throw new Error('不明なバックアップ操作です');
}
