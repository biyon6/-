# LotPrompt source export status

The public working repository is `biyon6/-`.

## Available here

- Revision250 patch: `salvage/patch-revision250-backup-restore-exit-snapshot.py`
- Revision251 patch: `salvage/patch-revision251-manual-backup-merge.py`
- Revision250 regression-contract migration: `.github/scripts/migrate-revision250-test-contracts.ps1`
- Backup/restore snippets and salvage notes: `salvage/`

## Required baseline source

The exact baseline required by Revision250/251 is the v0.3.217 / Revision249 complete source archive:

`LotPrompt-v0.3.217-Revision249-CompleteSource.zip` (51,658,854 bytes)

It is currently a release asset in the **private** repository `biyon6/LotPromptR172`:
https://github.com/biyon6/LotPromptR172/releases/tag/v0.3.217

A public repository's Actions `GITHUB_TOKEN` cannot download an asset from that private repository, which caused the previous export run to stop at the release-download step. The public runner itself works.

To run the export from this public repository, place the exact archive at:

`base/LotPrompt-v0.3.217-Revision249-CompleteSource.zip`

Then run **Actions → Salvage complete LotPrompt source Revision250-251 → Run workflow**.

The workflow applies Revision250, migrates the regression contracts, applies Revision251, validates the version and required source files, creates a single ZIP, expands it for read-back verification, and uploads it as a workflow artifact.

This workflow exports source only. It does not claim a successful app build or GUI regression test.
