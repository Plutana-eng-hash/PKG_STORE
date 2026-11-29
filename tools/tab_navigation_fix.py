#!/usr/bin/env python3
"""Normalize L1/R1 handling so one press moves exactly one visible tab."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
path = root / "src/ui/StoreState.h"
source = path.read_text(encoding="utf-8")

def matching_brace(text, opening):
    depth = 0
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = opening
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if line_comment:
            if ch == "\n": line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif quote:
            if escaped: escaped = False
            elif ch == "\\": escaped = True
            elif ch == quote: quote = None
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0: return i
        i += 1
    raise SystemExit("Unclosed C++ block while removing old bumper handlers")

# Remove every complete old handler (including nested if-blocks), not just
# its first few lines. This prevents a second screen-specific action firing.
pattern = re.compile(r"(?m)^[ \t]*if\s*\(\s*a\s*==\s*TAB_PREV\s*\|\|\s*a\s*==\s*TAB_NEXT\s*\)\s*\{")
for match in reversed(list(pattern.finditer(source))):
    opening = source.find("{", match.start(), match.end())
    closing = matching_brace(source, opening)
    end = closing + 1
    if end < len(source) and source[end] == "\n": end += 1
    source = source[:match.start()] + source[end:]

enum = re.search(r"enum\s+Tab\s*\{([^}]*)\}", source, re.S)
if not enum:
    raise SystemExit("Could not find top-level Tab enum")
tabs = re.findall(r"\b(TAB_[A-Z0-9_]+)\s*(?:=\s*\d+)?", enum.group(1))
tabs = [name for name in tabs if name not in ("TAB_FAVORITES", "TAB_COUNT")]
tab_count = len(tabs)
if tab_count not in (4, 5):
    raise SystemExit(f"Unexpected top-level tab count: {tabs}")

anchor = "        if (tab == TAB_LIBRARY) {"
if anchor not in source:
    anchor = "        if (tab == TAB_DOWNLOADS) {"
if anchor not in source:
    raise SystemExit("Could not locate top-level tab dispatch")

handler = "\n".join([
    "        // Consume each shoulder event exactly once, before screen-specific input.",
    "        if (a == TAB_PREV || a == TAB_NEXT) {",
    f"            constexpr int tabCount = {tab_count};",
    "            const int direction = (a == TAB_NEXT) ? 1 : -1;",
    "            tab = (tab + direction + tabCount) % tabCount;",
    "            selected = 0;",
    "            jobSelected = 0;",
    "            if (tab <= TAB_RECENT) filter();",
    "            if (tab == TAB_LIBRARY) scanInstalledApps();",
    "            return;",
    "        }",
]) + "\n"
source = source.replace(anchor, handler + anchor, 1)
if source.count("if (a == TAB_PREV || a == TAB_NEXT)") != 1:
    raise SystemExit("Expected exactly one shared L1/R1 handler")
path.write_text(source, encoding="utf-8", newline="\n")
print(f"Installed one shared L1/R1 handler for {tab_count} source tabs.")
