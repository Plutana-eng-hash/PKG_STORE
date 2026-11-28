#!/usr/bin/env python3
"""Unify left/right shoulder tab navigation on every PKG-Store screen."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
path = root / "src/ui/StoreState.h"
source = path.read_text(encoding="utf-8")

# brand.py adds a fifth Library tab before this patch runs. Strip all
# screen-specific tab handlers (Library, Downloads, and catalogue) so L1/R1
# cannot behave differently depending on which screen currently has focus.
block = re.compile(
    r"(?m)^\s*if\s*\(a\s*==\s*TAB_PREV\s*\|\|\s*a\s*==\s*TAB_NEXT\)\s*\{[^\n]*(?:\n[^\n]*){0,5}?\n\s*\}\n"
)
source, blocks_removed = block.subn("", source)
single = re.compile(r"(?m)^\s*if\s*\(a\s*==\s*TAB_PREV\s*\|\|\s*a\s*==\s*TAB_NEXT\)[^\n]*\n")
source, singles_removed = single.subn("", source)
if blocks_removed + singles_removed < 2:
    raise SystemExit("Could not find the existing per-screen tab navigation handlers")

anchor = "        if (tab == TAB_LIBRARY) {" if "if (tab == TAB_LIBRARY)" in source else "        if (tab == TAB_DOWNLOADS) {"
if anchor not in source:
    raise SystemExit("Could not locate the first catalogue/Downloads screen branch")

tab_count = 5 if "TAB_LIBRARY" in source else 4
handler = f"""        // One shared shoulder-button path keeps tab order and wraparound
        // identical on Discover, Saved, New releases, Downloads, and Library.
        if (a == TAB_PREV || a == TAB_NEXT) {{
            constexpr int tabCount = {tab_count};
            tab = (tab + (a == TAB_NEXT ? 1 : tabCount - 1)) % tabCount;
            selected = 0;
            jobSelected = 0;
            if (tab <= TAB_RECENT) filter();
            return;
        }}
"""
source = source.replace(anchor, handler + anchor, 1)

if source.count("if (a == TAB_PREV || a == TAB_NEXT)") != 1:
    raise SystemExit("Tab navigation is not unified")
path.write_text(source, encoding="utf-8", newline="\n")
print(f"Unified L1/R1 navigation across {tab_count} tabs; left/right wraparound is consistent.")
