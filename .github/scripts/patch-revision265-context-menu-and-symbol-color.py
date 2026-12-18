#!/usr/bin/env python3
"""Revision265: suppress native pane context menus and add live-preview prompt symbol color."""
from pathlib import Path
import json, re, sys, tomllib

root = Path(sys.argv[1]).resolve()
OLD, NEW = "0.3.231", "0.3.232"

def read(rel):
    path = root / rel
    if not path.is_file(): raise RuntimeError(f"Required file missing: {rel}")
    return path.read_text(encoding="utf-8")

def write(rel, content):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")

def once(source, old, new, label):
    count = source.count(old)
    if count != 1: raise RuntimeError(f"{label}: expected one anchor, found {count}")
    return source.replace(old, new, 1)

# Pure color normalization / Unicode-aware symbol segmentation. UTF-16 offsets are not
# used by this helper, so its codepoint iteration cannot disturb caret/selection indices.
write("src/lib/promptSymbolColor.ts", '''export type PromptSymbolSegment = { text: string; symbol: boolean };

const promptSymbolPattern = /^[\\p{P}\\p{S}]$/u;

export function normalizePromptSymbolColor(value: unknown): string | null {
  if (typeof value !== 'string') return null;
  const candidate = value.trim();
  return /^#[0-9a-f]{6}$/i.test(candidate) ? candidate.toUpperCase() : null;
}

export function segmentPromptSymbols(text: string): PromptSymbolSegment[] {
  const segments: PromptSymbolSegment[] = [];
  for (const character of text) {
    const symbol = promptSymbolPattern.test(character);
    const previous = segments[segments.length - 1];
    if (previous && previous.symbol === symbol) previous.text += character;
    else segments.push({ text: character, symbol });
  }
  return segments;
}

export function hexToHsv(hexValue: string): { hue: number; saturation: number; value: number } {
  const hex = normalizePromptSymbolColor(hexValue) ?? '#F4D35E';
  const red = parseInt(hex.slice(1, 3), 16) / 255;
  const green = parseInt(hex.slice(3, 5), 16) / 255;
  const blue = parseInt(hex.slice(5, 7), 16) / 255;
  const maximum = Math.max(red, green, blue);
  const minimum = Math.min(red, green, blue);
  const delta = maximum - minimum;
  let hue = 0;
  if (delta !== 0) {
    if (maximum === red) hue = 60 * (((green - blue) / delta) % 6);
    else if (maximum === green) hue = 60 * ((blue - red) / delta + 2);
    else hue = 60 * ((red - green) / delta + 4);
  }
  if (hue < 0) hue += 360;
  return { hue, saturation: maximum === 0 ? 0 : delta / maximum, value: maximum };
}

export function hsvToHex(hueValue: number, saturationValue: number, brightnessValue: number): string {
  const hue = ((Number.isFinite(hueValue) ? hueValue : 0) % 360 + 360) % 360;
  const saturation = Math.min(1, Math.max(0, Number.isFinite(saturationValue) ? saturationValue : 0));
  const brightness = Math.min(1, Math.max(0, Number.isFinite(brightnessValue) ? brightnessValue : 1));
  const chroma = brightness * saturation;
  const section = hue / 60;
  const secondary = chroma * (1 - Math.abs(section % 2 - 1));
  let red = 0, green = 0, blue = 0;
  if (section < 1) [red, green, blue] = [chroma, secondary, 0];
  else if (section < 2) [red, green, blue] = [secondary, chroma, 0];
  else if (section < 3) [red, green, blue] = [0, chroma, secondary];
  else if (section < 4) [red, green, blue] = [0, secondary, chroma];
  else if (section < 5) [red, green, blue] = [secondary, 0, chroma];
  else [red, green, blue] = [chroma, 0, secondary];
  const offset = brightness - chroma;
  return '#' + [red, green, blue].map(channel => Math.round((channel + offset) * 255).toString(16).padStart(2, '0')).join('').toUpperCase();
}
''')

# Keep browser/Windows native context menus away from pane background and category tiles,
# while preserving normal edit/paste context menus in search and other text-entry controls.
p = "src/lib/Library.svelte"; s = read(p)
s = once(s,
    "  function handleLibraryPanePointerDownCapture(event:PointerEvent,paneId:number){",
    "  function suppressNativePaneContextMenu(event:MouseEvent){\n    const target=event.target;\n    if(target instanceof Element&&target.closest('input,textarea,select,[contenteditable=\"true\"],[data-allow-native-context-menu=\"true\"]'))return;\n    event.preventDefault();\n  }\n  function handleLibraryPanePointerDownCapture(event:PointerEvent,paneId:number){",
    "pane native-context-menu suppression helper")
old="onpointerdowncapture={(event)=>handleLibraryPanePointerDownCapture(event,pane.id)} data-pane-id={pane.id}"
new="onpointerdowncapture={(event)=>handleLibraryPanePointerDownCapture(event,pane.id)} oncontextmenu={suppressNativePaneContextMenu} data-pane-id={pane.id}"
if s.count(old) != 2: raise RuntimeError(f"Library pane roots: expected two exact main/completed pane roots, found {s.count(old)}")
s=s.replace(old,new)
write(p,s)

# PromptField symbol overlay. The actual textarea still owns editing, selection, caret and scroll.
p = "src/lib/PromptField.svelte"; s=read(p)
s=once(s,
