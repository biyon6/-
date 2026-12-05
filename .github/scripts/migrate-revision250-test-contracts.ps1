param([Parameter(Mandatory = $true)][string]$SourcePath)
$ErrorActionPreference = "Stop"

function Read-Source([string]$RelativePath) {
    $path = Join-Path $SourcePath $RelativePath
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Required generated test missing: $RelativePath" }
    return [System.IO.File]::ReadAllText($path)
}
function Write-Source([string]$RelativePath, [string]$Content) {
    [System.IO.File]::WriteAllText((Join-Path $SourcePath $RelativePath), $Content, [System.Text.UTF8Encoding]::new($false))
}
function Replace-Once([string]$Content, [string]$Old, [string]$New, [string]$Label) {
    $oldCount = [System.Text.RegularExpressions.Regex]::Matches($Content, [System.Text.RegularExpressions.Regex]::Escape($Old)).Count
    $newCount = [System.Text.RegularExpressions.Regex]::Matches($Content, [System.Text.RegularExpressions.Regex]::Escape($New)).Count
    if ($oldCount -eq 0 -and $newCount -eq 1) {
        Write-Host "$Label already has the exact expected migrated form."
        return $Content
    }
    if ($oldCount -ne 1) { throw "$Label expected one old anchor or one already-migrated anchor; found old=$oldCount new=$newCount" }
    if ($newCount -ne 0) { throw "$Label has both old and migrated forms; refusing an ambiguous duplicate migration." }
    return $Content.Replace($Old, $New)
}
function Replace-LineContaining([string]$RelativePath, [string[]]$Needles, [string]$Replacement, [string]$Label) {
    $content = Read-Source $RelativePath
    $lines = $content -split "\r?\n"
    $indices = @()
    for ($i = 0; $i -lt $lines.Length; $i++) {
        $all = $true
        foreach ($needle in $Needles) { if (-not $lines[$i].Contains($needle)) { $all = $false; break } }
        if ($all) { $indices += $i }
    }
    $replacementCount = @($lines | Where-Object { $_ -ceq $Replacement }).Count
    if ($indices.Count -eq 0 -and $replacementCount -eq 1) {
        Write-Host "$Label already has the exact expected migrated assertion."
        return
    }
    if ($indices.Count -ne 1) { throw "$Label expected one old assertion or one exact migrated assertion; found old=$($indices.Count) new=$replacementCount" }
    if ($replacementCount -ne 0) { throw "$Label has both old and migrated assertions; refusing an ambiguous duplicate migration." }
    $lines[$indices[0]] = $Replacement
    Write-Source $RelativePath ($lines -join [Environment]::NewLine)
}

function Replace-AssertionContaining([string]$RelativePath, [string]$Needle, [string]$Replacement, [string]$Label) {
    $content = Read-Source $RelativePath
    $index = $content.IndexOf($Needle)
    if ($index -lt 0) {
        if ($content.Contains($Replacement)) {
            Write-Host "$Label already has the exact migrated assertion."
            return
        }
        throw "$Label could not locate its old assertion message."
    }
    if ($content.IndexOf($Needle, $index + $Needle.Length) -ge 0) { throw "$Label found more than one old assertion message." }
    $start = $content.LastIndexOf("assert.ok(", $index)
    $end = $content.IndexOf(");", $index)
    if ($start -lt 0 -or $end -lt $index) { throw "$Label could not find the full assertion boundaries." }
    $content = $content.Substring(0, $start) + $Replacement + $content.Substring($end + 2)
    Write-Source $RelativePath $content
}

# Revision235's close-time expectation is obsolete: individual windows now stage only internal UI state.
$relative = "scripts/check-revision235-slot-safe-versioned-recovery.mjs"
Replace-LineContaining $relative @('recovery.includes("await updateRecoveryBackup(true)")') 'assert.ok(recovery.includes("saveRecoveryUiStateForWindowClose(currentWindow.label)"), "individual close stages UI internally without rewriting the external recovery backup");' "Revision235 exit-only recovery contract"

# Restore/Undo commit native data, then emit one commit event. The external rolling recovery file
# is not rewritten by restore or Undo; only manual update or whole-application shutdown writes it.
$nativeCommitAssertion = 'assert.ok(library.indexOf("import_backup")>=0 && library.indexOf("backup-restore-committed")>library.indexOf("import_backup") && !library.includes("uiState:restoredUiState,force:true"), "native restore commits after import without overwriting the external rolling recovery backup");'
Replace-AssertionContaining "scripts/check-revision241-backup-restore-persistence.mjs" "rolling recovery JSON must be refreshed before commit notification" 'assert.ok(library.includes("backup-restore-committed") && !library.includes("uiState:restoredUiState,force:true"), "restore commit event does not overwrite the rolling recovery JSON");' "Revision241 exit-only backup policy"
Replace-AssertionContaining "scripts/check-revision241-backup-restore-persistence.mjs" "imported UI state must finish through the single committed restore event" 'assert.ok(editor.includes("backup-restore-committed") && !editor.includes("uiState:restoredUiState,force:true"), "imported UI state must finish through the single committed restore event without rewriting the rolling backup");' "Revision241 exit-only recovery contract"
Replace-AssertionContaining "scripts/check-revision242-safe-backup-restore.mjs" "recovery persistence must finish before the single restore commit notification" $nativeCommitAssertion "Revision242 exit-only recovery contract"

# Revision244
$relative = "scripts/check-revision244-durable-editor-state.mjs"
$t = Read-Source $relative
$t = Replace-Once $t "const libraryRestore=library.slice(library.indexOf('async function importBackup()'),library.indexOf('async function loadCompleted('));" 'const libraryRestore=library.slice(library.indexOf("async function importBackup(sourcePath:string)"),library.indexOf("async function undoLastBackupRestore"));' "Revision244 Library restore slice"
Write-Source $relative $t
Replace-LineContaining $relative @('assert.equal(libraryRestore.split("window.confirm")') 'assert.equal((libraryRestore.match(/window\.confirm/g)||[]).length,0);' "Revision244 duplicate confirm expectation"
Replace-LineContaining $relative @('libraryRestore.indexOf("try_begin_backup_restore")','window.confirm') 'assert.ok(libraryRestore.includes("try_begin_backup_restore") && libraryRestore.includes("import_backup"));' "Revision244 lock/import expectation"
Replace-LineContaining $relative @('libraryRestore.indexOf("await call<boolean>','update_recovery_backup','backup-restore-committed') 'assert.ok(libraryRestore.includes("backup-restore-committed") && !libraryRestore.includes("uiState:restoredUiState,force:true"));' "Revision244 rolling backup expectation"
Replace-LineContaining $relative @('assert.ok(editor.includes("await call<boolean>','update_recovery_backup','restoredUiState') 'assert.ok(!editor.includes("uiState:restoredUiState,force:true"));' "Revision244 Editor rolling backup expectation"

# Revision245
$relative = "scripts/check-revision245-complete-backup-restore.mjs"
$t = Read-Source $relative
$t = Replace-Once $t "const libraryRestore=library.slice(library.indexOf('async function importBackup()'),library.indexOf('async function loadCompleted('));" 'const libraryRestore=library.slice(library.indexOf("async function importBackup(sourcePath:string)"),library.indexOf("async function undoLastBackupRestore"));' "Revision245 Library restore slice"
$t = Replace-Once $t "const settingsStart=editor.indexOf('onImport={async()=>{');" 'const settingsStart=editor.indexOf("onImport={async(sourcePath:string)=>{");' "Revision245 Editor restore slice"
Write-Source $relative $t
Replace-LineContaining $relative @("libraryRestore.split('window.confirm')") 'assert.equal((libraryRestore.match(/window\.confirm/g)||[]).length,0,"Library callback must not show a second confirmation");' "Revision245 Library confirm count"
Replace-LineContaining $relative @("settingsRestore.split('window.confirm')") 'assert.equal((settingsRestore.match(/window\.confirm/g)||[]).length,0,"Editor callback must not show a second confirmation");' "Revision245 Editor confirm count"
Replace-LineContaining $relative @("libraryRestore.indexOf('window.confirm')") 'assert.ok(libraryRestore.indexOf("import_backup")>=0 && libraryRestore.indexOf("backup-restore-committed")>libraryRestore.indexOf("import_backup"),"Library commits only after native import");' "Revision245 Library commit order"
Replace-LineContaining $relative @("settingsRestore.indexOf('window.confirm')") 'assert.ok(settingsRestore.indexOf("import_backup")>=0 && settingsRestore.indexOf("backup-restore-committed")>settingsRestore.indexOf("import_backup"),"Editor commits only after native import");' "Revision245 Editor commit order"
Replace-LineContaining $relative @('libraryRestore.indexOf("update_recovery_backup")') 'assert.ok(!libraryRestore.includes("uiState:restoredUiState,force:true"),"Library restore leaves the rolling backup unchanged");' "Revision245 Library external backup"
Replace-LineContaining $relative @('settingsRestore.indexOf("update_recovery_backup")') 'assert.ok(!settingsRestore.includes("uiState:restoredUiState,force:true"),"Editor restore leaves the rolling backup unchanged");' "Revision245 Editor external backup"
Replace-LineContaining $relative @("listen<{uiState?:Record<string,string>|null}>") 'assert.ok(editor.includes("listen<{uiState?:Record<string,string>|null;contentOnly?:boolean}>(''backup-restore-committed''"));' "Revision245 content-only event"

# Revision247
$relative = "scripts/check-revision247-restore-and-popout-safety.mjs"
$t = Read-Source $relative
$t = Replace-Once $t "const libraryStart=library.indexOf('  async function importBackup() {');" 'const libraryStart=library.indexOf("  async function importBackup(sourcePath:string) {");' "Revision247 Library start"
$t = Replace-Once $t "const libraryEnd=library.indexOf('\n  async function loadCompleted(',libraryStart);" 'const libraryEnd=library.indexOf("\n  async function undoLastBackupRestore",libraryStart);' "Revision247 Library end"
$t = Replace-Once $t "const editorStart=editor.indexOf('onImport={async()=>{');" 'const editorStart=editor.indexOf("onImport={async(sourcePath:string)=>{");' "Revision247 Editor start"
Write-Source $relative $t
Replace-LineContaining $relative @('source.match(/window\.confirm') 'assert.equal((source.match(/window\.confirm/g)||[]).length,0,name+" must not duplicate the SettingsPanel confirmation");' "Revision247 callback confirmation count"
Replace-LineContaining $relative @("source.indexOf('window.confirm')") 'assert.ok(source.indexOf("import_backup")>=0 && source.indexOf("backup-restore-committed")>source.indexOf("import_backup"),name+" must commit only after native import");' "Revision247 import order"
Replace-LineContaining $relative @("source.indexOf('import_backup')","update_recovery_backup") 'assert.ok(!source.includes("uiState:restoredUiState,force:true"),name+" must not overwrite the rolling backup during restore");' "Revision247 external backup policy"
Replace-AssertionContaining $relative "must force-refresh the recovery snapshot" 'assert.ok(!source.includes("uiState:restoredUiState,force:true"), name+" must not overwrite the rolling recovery backup during restore");' "Revision247 exit-only restore contract"
Replace-LineContaining $relative @("panel.includes('onclick={onImport}')") 'assert.ok(panel.includes("beginBackupRestoreConfirmation()") && panel.includes("confirmBackupRestoreAction()") && !panel.includes("window.confirm"),"SettingsPanel owns one explicit pre-mutation confirmation");' "Revision247 confirmation UI"
Replace-LineContaining $relative @("listen<{uiState?:Record<string,string>|null}>") 'assert.ok(editor.includes("listen<{uiState?:Record<string,string>|null;contentOnly?:boolean}>(''backup-restore-committed''"));' "Revision247 content-only payload"

# Revision249
$relative = "scripts/check-revision249-backup-flush-and-undo.mjs"
Replace-LineContaining $relative @("finalSnapshotWritten = await updateRecoveryBackup(true)") 'assert.ok(recovery.includes("saveRecoveryUiStateForWindowClose(currentWindow.label)"), "per-window close stages internal UI state");' "Revision249 per-window staging contract"
Replace-LineContaining $relative @("if (finalSnapshotWritten !== true)") 'assert.ok(!recovery.includes("updateRecoveryBackup(true)"), "per-window close must not rewrite the external rolling backup");' "Revision249 external backup isolation"
Replace-LineContaining $relative @("Final recovery backup failed; the window remains open") 'assert.ok(recovery.includes("Could not stage UI state for whole-app shutdown backup"), "window-close staging errors are logged without an unrelated restore confirmation");' "Revision249 close staging error handling"
Replace-LineContaining $relative @("if (closeWithoutBackup)") 'assert.ok(recovery.includes("if (allowCloseAfterUiStage)"));' "Revision249 staged close guard"
Replace-LineContaining $relative @("let allowCloseWithoutBackup = false;") 'assert.ok(recovery.includes("let allowCloseAfterUiStage = false;"));' "Revision249 staged-close state"
Replace-LineContaining $relative @("if (allowCloseWithoutBackup)") 'assert.ok(recovery.includes("if (allowCloseAfterUiStage)"), "the window closes only after internal UI state staging is allowed");' "Revision249 allow-close guard"
Replace-LineContaining $relative @("allowCloseWithoutBackup = true;") 'assert.ok(recovery.includes("allowCloseAfterUiStage = true;"));' "Revision249 close dispatch guard"
Replace-LineContaining $relative @("undo commits once") 'assert.ok(editor.includes("await emit(''backup-restore-committed'', { uiState: restoredUiState, contentOnly })"),"Undo commits once with physical Mini routing");' "Revision249 Undo commit event"
Replace-LineContaining $relative @("undo flushes recovery before commit") 'assert.ok(!editor.includes("call<boolean>(''update_recovery_backup'', { uiState: restoredUiState, force: true })"),"Undo must not overwrite the rolling recovery file");' "Revision249 Undo external backup"
Replace-LineContaining $relative @("panel.includes('onclick={onUndoRestore}')") 'assert.ok(panel.includes("onclick={beginUndoRestoreConfirmation}"));' "Revision249 Undo modal binding"
Replace-LineContaining $relative @("Undo control is intentionally located only beside SettingsPanel import") 'assert.ok(library.includes("onUndoRestore={undoLastBackupRestore}") && library.includes("async function undoLastBackupRestore()"),"Library Undo must be visible and wired to its handler; its label is rendered by the shared SettingsPanel");' "Revision249 Library Undo wiring"
$t = Read-Source $relative
$t = Replace-Once $t "const libraryRestore=library.slice(library.indexOf('async function importBackup()'),library.indexOf('async function loadCompleted('));" 'const libraryRestore=library.slice(library.indexOf("async function importBackup(sourcePath:string)"),library.indexOf("async function undoLastBackupRestore"));' "Revision249 Library restore slice"
$t = Replace-Once $t "const editorImportStart=editor.indexOf('onImport={async()=>{');" 'const editorImportStart=editor.indexOf("onImport={async(sourcePath:string)=>{");' "Revision249 Editor restore slice"
$undoStart = $t.IndexOf("const undoBlocks=[")
if ($undoStart -lt 0) { throw "Revision249 Undo block could not be located." }
$undoEnd = $t.IndexOf("];", $undoStart)
if ($undoEnd -lt $undoStart) { throw "Revision249 Undo block terminator could not be located." }
$undoLength = $undoEnd + 2 - $undoStart
$undoBlock = $t.Substring($undoStart, $undoLength)
$oldUndoAnchor = "onImport={async()=>{"
$newUndoAnchor = "onImport={async(sourcePath:string)=>{"
if ($undoBlock.Contains($oldUndoAnchor)) {
    $undoBlock = $undoBlock.Replace($oldUndoAnchor, $newUndoAnchor)
} elseif (-not $undoBlock.Contains($newUndoAnchor)) {
    throw "Revision249 Undo slice anchor is neither old nor migrated inside its own block."
}
$t = $t.Substring(0, $undoStart) + $undoBlock + $t.Substring($undoEnd + 2)
Write-Source $relative $t
Replace-LineContaining $relative @("source.match(/window\.confirm","must have exactly one pre-import confirmation") 'assert.equal((source.match(/window\.confirm/g)||[]).length,0,name+" callback must not duplicate the custom modal confirmation");' "Revision249 callback modal count"
Replace-LineContaining $relative @("source.indexOf('window.confirm')","confirmation must precede import") 'assert.ok(source.indexOf("import_backup")>=0 && source.indexOf("backup-restore-committed")>source.indexOf("import_backup"),name+" commits only after native import");' "Revision249 callback commit order"
Replace-LineContaining $relative @("source.match(/window\.confirm","undo handler") 'assert.equal((source.match(/window\.confirm/g)||[]).length,0,"Undo callback must not show a second confirmation");' "Revision249 Undo modal count"
Replace-LineContaining $relative @("source.indexOf('window.confirm')","undo confirms before mutation") 'assert.ok(source.indexOf("import_backup")>=0 && source.indexOf("backup-restore-committed")>source.indexOf("import_backup"),"Undo commits after native import");' "Revision249 Undo order"
Replace-AssertionContaining $relative "mini-mode Editor windows must not import the backup" 'assert.ok(editor.includes("currentSettings?.editorMiniMode?.[physicalWindowLabel]===true"), "Mini mode is determined by the physical window, not the logical displayed slot");' "Revision249 physical Mini-mode routing"
Replace-AssertionContaining $relative "mini windows preserve their presentation state while native per-slot prompt content is restored" 'assert.ok(editor.includes("payload.contentOnly!==true&&!isMiniModeWindow") && editor.includes("currentSettings?.editorMiniMode?.[physicalWindowLabel]===true"), "mini windows preserve their presentation state while native per-slot prompt content is restored");' "Revision249 Mini event guard"

Write-Host "Revision250 inherited tests migrated: pre-import custom modal, native import before commit, Undo without rolling-file overwrite, exit-only recovery, and physical Mini-mode isolation."
