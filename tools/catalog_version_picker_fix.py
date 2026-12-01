#!/usr/bin/env python3
"""Keep game-version confirmation ahead of tab-specific input handlers."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
path = root / "src/ui/StoreState.h"
source = path.read_text(encoding="utf-8")
start = source.find("    void action(Action a)")
if start < 0:
    raise SystemExit("StoreState::action was not found")
anchor = "        if (tab == TAB_DOWNLOADS) {"
at = source.find(anchor, start)
if at < 0:
    raise SystemExit("Could not find the Downloads input branch")

handler = """        // A focused version row must always open the version chooser before
        // any tab-specific handler can consume Cross. The chooser's own branch
        // above continues to own subsequent up/down/confirm input.
        if (detail && !dialogOpen() && a == CONFIRM &&
            detailFocus == DetailFocus::Version) {
            const auto* group = currentGroup();
            if (group && group->size() > 1) {
                versionChoice = std::clamp(variantSelected, 0, int(group->size()) - 1);
                versionPicker = true;
                return;
            }
        }
"""
if "focused version row must always open the version chooser" in source:
    raise SystemExit("Version chooser guard is already present")
source = source[:at] + handler + source[at:]
path.write_text(source, encoding="utf-8", newline="\n")
print("Added early game-version chooser handling.")
