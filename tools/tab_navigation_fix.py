#!/usr/bin/env python3
"""Unify left/right shoulder tab navigation on every PKG-Store screen."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
path = root / "src/ui/StoreState.h"
source = path.read_text(encoding="utf-8")

# Handle tab changes before screen-specific input. Previously Downloads had a
# separate branch with its own hard-coded tab transitions, so left navigation
# could diverge from the normal four-tab wraparound behavior.
old_download = """        if (tab == TAB_DOWNLOADS) {
            if (a == MANAGE) { workerMenu = true; menuChoice = 0; return; }"""
new_download = """        if (a == TAB_PREV || a == TAB_NEXT) {
            tab = (tab + (a == TAB_NEXT ? 1 : 3)) % 4;
            selected = 0;
            jobSelected = 0;
            filter();
            return;
        }
        if (tab == TAB_DOWNLOADS) {
            if (a == MANAGE) { workerMenu = true; menuChoice = 0; return; }"""
if old_download not in source:
    raise SystemExit("Missing Downloads input branch anchor")
source = source.replace(old_download, new_download, 1)

# Remove the Downloads-only special case; the shared handler above now covers it.
old_special = """            if (a == TAB_PREV || a == TAB_NEXT) {
                tab = a == TAB_NEXT ? TAB_ALL : TAB_RECENT;
                filter();
                return;
            }
"""
if old_special not in source:
    raise SystemExit("Missing Downloads-only tab navigation block")
source = source.replace(old_special, "", 1)

# Remove the old general handler so there is exactly one source of truth.
old_general = """        if (a == TAB_PREV || a == TAB_NEXT) {
            tab = (tab + (a == TAB_NEXT ? 1 : 3)) % 4;
            selected = 0;
            filter();
            return;
        }
"""
if old_general not in source:
    raise SystemExit("Missing general tab navigation block")
source = source.replace(old_general, "", 1)

if source.count("if (a == TAB_PREV || a == TAB_NEXT)") != 1:
    raise SystemExit("Tab navigation is not unified")
path.write_text(source, encoding="utf-8", newline="\n")
print("Unified L1/R1 tab navigation and fixed left navigation from Downloads.")
