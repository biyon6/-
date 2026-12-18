#!/usr/bin/env python3
"""Revision266 patch runner; verifies the segmented source payload before applying."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

root = Path(__file__).resolve().parent
parts = [root / f"revision266-payload-{i}.b64" for i in range(4)]
encoded = "".join(p.read_text(encoding="ascii").strip() for p in parts)
expected_payload_sha256 = "5fc17c5336386855a07df3302128fbe844545a673e9bff82df6a07eabebe3b4c"
actual_payload_sha256 = hashlib.sha256(encoded.encode("ascii")).hexdigest()
if actual_payload_sha256 != expected_payload_sha256:
    raise RuntimeError(
        f"Revision266 concatenated payload SHA-256 mismatch: {actual_payload_sha256}"
    )
source_bytes = gzip.decompress(base64.b64decode(encoded, validate=True))
expected_source_sha256 = "2ac762d4afc28797887f12a4933acc812c978af23eaf1bb04485ce15c0364098"
actual_source_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_source_sha256 != expected_source_sha256:
    raise RuntimeError(
        f"Revision266 decompressed source SHA-256 mismatch: {actual_source_sha256}"
    )
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source_bytes.decode("utf-8"), str(Path(__file__).resolve()), "exec"), namespace)

# Preserve the user's report that the Negative selection drift stopped reproducing.
# Document and test the observation without changing the editor's selection/rendering path.
app_root = Path(sys.argv[1]).resolve()
log_path = app_root / "docs/REVISION266-REGRESSION-LOG.md"
log = log_path.read_text(encoding="utf-8")
marker = "## Negative selection display — observation only"
if marker not in log:
    log += """
\n
## Negative selection display — observation only

- User reported that Negative's selection highlight/text temporarily appeared offset and doubled, then said it stopped recurring and may have been limited to the first load.
- Do not change the Negative textarea, selection mirror, scroll-sync, or overlay positioning while the issue is not reproducible. A speculative CSS/rendering fix risks introducing a persistent regression.
- Acceptance check for future reports: start a fresh app process, open an input window, click Negative before switching tabs, select a short phrase and inspect the highlight/text; then repeat after switching tabs and reopening the window. Record whether the mismatch appears only on first load. Only implement a rendering change if the mismatch reproduces.
"""
    log_path.write_text(log, encoding="utf-8", newline="\n")
test_path = app_root / "scripts/check-revision266-input-context-menu-lora-text-color.mjs"
test = test_path.read_text(encoding="utf-8")
log_assert = "assert.match(log, /Negative selection display — observation only/);"
anchor = "assert.match(log, /LoRA.*background/s);"
if log_assert not in test:
    if test.count(anchor) != 1:
        raise RuntimeError("Revision266 test anchor for the Negative observation note was not unique")
    test = test.replace(anchor, anchor + "\n" + log_assert, 1)
    test_path.write_text(test, encoding="utf-8", newline="\n")
