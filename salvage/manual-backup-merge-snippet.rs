// Revision251 native update_recovery_backup() merge block.
// Do not replace this with backup.ui_state = Some(ui_state): that saves only the
// SettingsPanel WebView and can omit other prompt windows/tab sets.
let mut complete_ui_state = staged_recovery_ui_state(
    &state.data_dir,
    &directory,
    &directory.join("LotPrompt-Recovery.json"),
)?;
merge_recovery_ui_state(&mut complete_ui_state, ui_state);
// Native per-slot prompt/tab state is authoritative; overlay it last so stale
// localStorage mirrors cannot overwrite the latest saved Positive/Negative/Trigger/LoRA.
merge_durable_private_editor_states(&state.data_dir, &mut complete_ui_state)?;
backup.ui_state = Some(complete_ui_state);
