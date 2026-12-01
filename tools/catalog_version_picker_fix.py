#!/usr/bin/env python3
"""Make the focused version row open its chooser inside the detail handler."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
path = root / "src/ui/StoreState.h"
source = path.read_text(encoding="utf-8")

# Keep version selection in the detail-screen handler. This is the same path
# used by the normal controller flow and is intentionally independent of the
# Downloads tab and any global dialog-state predicates.
old_guard = """        // A focused version row must always open the version chooser before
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
source = source.replace(old_guard, "")

anchor = """        if (detail) {
            const std::vector<int>* group = currentGroup();
"""
replacement = """        if (detail) {
            const std::vector<int>* group = currentGroup();
            // Cross on the version row opens the chooser. The versionPicker
            // handler above owns subsequent up/down/confirm input.
            if (a == CONFIRM && detailFocus == DetailFocus::Version &&
                group && group->size() > 1) {
                versionChoice = std::clamp(variantSelected, 0, int(group->size()) - 1);
                versionPicker = true;
                return;
            }
"""
if anchor not in source:
    raise SystemExit("Could not find the game-detail action handler")
if "Cross on the version row opens the chooser" in source:
    raise SystemExit("Detail version chooser handler is already present")
source = source.replace(anchor, replacement, 1)
path.write_text(source, encoding="utf-8", newline="\n")
print("Moved version chooser handling into the game-detail action path.")
