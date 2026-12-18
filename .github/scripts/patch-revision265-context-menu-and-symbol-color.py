#!/usr/bin/env python3
"""Verified loader for the Revision265 patch source payload; applies its reviewed accessibility correction."""
from pathlib import Path
import base64
import gzip
import hashlib
import sys

payload_path = Path(__file__).with_name("revision265-patch.py.gz.b64")
source_bytes = gzip.decompress(base64.b64decode(payload_path.read_text(encoding="ascii"), validate=True))
expected_sha256 = "e35dc06d7fdb472b427064d57715c3ae730c126d8d022eee4d3220b7056d0925"
actual_sha256 = hashlib.sha256(source_bytes).hexdigest()
if actual_sha256 != expected_sha256:
    raise RuntimeError(f"Revision265 patch payload SHA-256 mismatch: {actual_sha256}")
source = source_bytes.decode("utf-8")
namespace = {"__name__": "__main__", "__file__": str(Path(__file__).resolve())}
exec(compile(source, str(Path(__file__).resolve()), "exec"), namespace)

# The first Windows CI build exposed two accessibility warnings under --fail-on-warnings:
# a focusable dialog needs an explicit tabindex, and a slider role needs a numeric current value.
# Apply this small guarded correction to the generated source; never suppress the compiler gate.
root = Path(sys.argv[1]).resolve()
settings_path = root / "src/lib/SettingsPanel.svelte"
settings = settings_path.read_text(encoding="utf-8")
dialog_old = 'role="dialog" aria-label="プロンプト記号色を選択"'
dialog_new = 'role="dialog" tabindex="-1" aria-label="プロンプト記号色を選択"'
if settings.count(dialog_old) != 1:
    raise RuntimeError(f"Revision265 dialog accessibility anchor count: {settings.count(dialog_old)}")
settings = settings.replace(dialog_old, dialog_new, 1)
slider_old = 'role="slider" tabindex="0" aria-label="色相と彩度を選択" aria-valuetext={symbolColorDraft}'
slider_new = 'role="slider" tabindex="0" aria-label="色相と彩度を選択" aria-valuemin={0} aria-valuemax={359} aria-valuenow={Math.round(symbolColorHue)} aria-valuetext={symbolColorDraft}'
if settings.count(slider_old) != 1:
    raise RuntimeError(f"Revision265 slider accessibility anchor count: {settings.count(slider_old)}")
settings = settings.replace(slider_old, slider_new, 1)
settings_path.write_text(settings, encoding="utf-8", newline="\n")

# Keep the regression contract pinned to both accessibility properties so neither warning returns.
test_path = root / "scripts/check-revision265-pane-context-menu-and-symbol-color.mjs"
test = test_path.read_text(encoding="utf-8")
test_old = 'assert.match(settingsPanel, /role="slider" tabindex="0" aria-label="色相と彩度を選択"/);'
test_new = test_old + '\nassert.match(settingsPanel, /role="dialog" tabindex="-1" aria-label="プロンプト記号色を選択"/);\nassert.ok(settingsPanel.includes(\'aria-valuemin={0} aria-valuemax={359} aria-valuenow={Math.round(symbolColorHue)}\'));'
if test.count(test_old) != 1:
    raise RuntimeError(f"Revision265 a11y test anchor count: {test.count(test_old)}")
test = test.replace(test_old, test_new, 1)
test_path.write_text(test, encoding="utf-8", newline="\n")

# Add durable history inside the generated source, not only in this loader.
log_path = root / "docs/REVISION265-REGRESSION-LOG.md"
log = log_path.read_text(encoding="utf-8")
if "Svelte a11y CI correction" not in log:
    log += """
## Svelte a11y CI correction — caught before publication

- First Windows CI attempt: all 63 regression checks passed, then svelte-check with fail-on-warnings stopped the frontend build with exactly two warnings: the color picker dialog lacked an explicit tabindex, and the hue/saturation wheel used role=slider without aria-valuenow.
- No installer was published from the failed run. The generated-source patch now gives the dialog tabindex="-1" and the wheel numeric aria-valuemin, aria-valuemax, and aria-valuenow attributes.
- The Revision265 regression test now requires those attributes as well, so later changes cannot reintroduce the warnings silently. The compiler remains configured to fail on warnings.
"""
    log_path.write_text(log, encoding="utf-8", newline="\n")
print("Revision265 post-patch accessibility guard applied.")
