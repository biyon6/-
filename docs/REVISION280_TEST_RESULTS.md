# Revision280 — test results

Local source-contract verification completed against the exact Revision250–279 complete-source artifact before the patch was published to the build branch.

Passed:

- Revision280 free-pane overflow extent and shared magnetic group-snap contract.
- Existing Revision277 free-pane geometry contract after the Revision280 source edits, apart from its expected package-version assertion, which is migrated by the build's existing regression-version contract step from 0.3.244 to 0.3.245.

The Windows GUI/NSIS/migration smoke remains a required CI verification because this Linux environment cannot execute the native Windows application.
