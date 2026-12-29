# Revision304 — retired storage comparison dead-code cleanup

Updated: 2026-12-30 JST

- Removed the unreferenced storage_relative_key helper left behind after retirement of old/new storage comparison.
- data_dir remains for non-Windows migration and is now explicitly cfg-gated to non-Windows.
- save_draft retains the legacy active_completed_id Tauri parameter name for compatibility; the payload is explicitly discarded.
- Removed unused mut from one test-only SQLite connection.
- SQLite schema/data, legacy backup compatibility, data paths, migration flow and Revision303 Library palette remain unchanged.
- CI will run all 120 inherited/new regression checks, source audit, frontend build, Rust tests, migration smoke tests and NSIS installer generation. Manual Windows GUI acceptance remains a separate requirement.
- Third-party lucide-svelte and Node tooling deprecation warnings are not claimed fixed by this cleanup.