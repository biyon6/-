# LotPrompt source export status

The public working repository is `biyon6/-`.

## Confirmed baseline source

The exact v0.3.217 / Revision249 archive has been uploaded to the repository root:

`LotPrompt-v0.3.217-Revision249-CompleteSource.zip` (51,658,854 bytes)

This is the source baseline for the Revision250/251 patch chain. The source exporter accepts the root path and retains a fallback to `base/LotPrompt-v0.3.217-Revision249-CompleteSource.zip`.

## Current pipeline

Run **Actions → Salvage complete LotPrompt source Revision250-251** or push a change to its workflow/scripts/source archive. It applies Revision250, migrates the regression contracts, applies Revision251, validates the version and required source files, and creates/read-backs a complete source ZIP artifact. A dependent Windows job runs inherited Revision203–249 and new Revision250/251 checks, frontend production build, Rust tests, builds the NSIS installer, and publishes only the verified EXE as a release asset.

The source-only export does not prove the app build or GUI acceptance. The installer is considered ready only after the Windows build job, regression checks, and release-asset read-back succeed. CI success is not a manual interactive Windows GUI test.
