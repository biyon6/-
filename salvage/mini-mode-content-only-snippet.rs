// Revision250 native import_backup() settings rule.
// A Mini-origin restore imports content/database only; never import its source's
// settings or layout map into the currently installed Mini/regular windows.
let current_settings = read_settings(&state.data_dir);
let mut restored_settings = if content_only {
    current_settings.clone()
} else {
    b.settings.clone()
};
if !content_only {
    restored_settings.recovery_backup_directory = current_settings.recovery_backup_directory;
    restored_settings.editor_mini_mode = current_settings.editor_mini_mode;
}
write_settings(&state.data_dir, &restored_settings)?;
