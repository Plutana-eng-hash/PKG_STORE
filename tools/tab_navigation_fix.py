#!/usr/bin/env python3
"""Make L1/R1 switch exactly one top-level tab per press on every screen."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
state_path = root / "src/ui/StoreState.h"
state = state_path.read_text(encoding="utf-8")

# Keep legacy screen-local handlers in place but make them unreachable: this
# shared handler is inserted before every screen branch and returns immediately.
# Removing nested C++ blocks with a text-only brace scanner is unsafe because
# braces can occur in comments and literals; early dispatch avoids that entirely.

action_start = state.find("void action(Action a)")
if action_start < 0:
    raise SystemExit("Could not locate StoreState::action")
# Do not delete legacy handlers by scanning raw C++ braces: nested comments,
# strings, and initializer blocks make that unsafe. The shared handler below
# is inserted before the screen branches, handles the action, and returns;
# therefore old Library/Downloads handlers are unreachable for bumper actions.

anchors = [
    (state.find("if (tab == TAB_LIBRARY)", action_start), "Library"),
    (state.find("if (tab == TAB_DOWNLOADS)", action_start), "Downloads"),
]
anchors = [(p, n) for p, n in anchors if p >= 0]
if not anchors:
    raise SystemExit("Could not locate Library or Downloads branch in action()")
anchor_pos, anchor_name = min(anchors)
tab_count = 4  # Discover, New Releases, Downloads, Library; Favorites is hidden
handler = f"""        // L1/R1 are handled once, before Library/Downloads/catalogue
        // branches, so every press advances exactly one tab in either direction.
        if (a == TAB_PREV || a == TAB_NEXT) {{
            constexpr int tabCount = {tab_count};
            tab = (tab + (a == TAB_NEXT ? 1 : tabCount - 1)) % tabCount;
            selected = 0;
            jobSelected = 0;
            librarySelected = 0;
            if (tab <= TAB_RECENT) filter();
            return;
        }}
"""
state = state[:anchor_pos] + handler + state[anchor_pos:]
if state.count("// L1/R1 are handled once, before Library/Downloads/catalogue") != 1:
    raise SystemExit("Expected exactly one shared shoulder handler")
state_path.write_text(state, encoding="utf-8", newline="\n")

# Some earlier feature patches reflow the binding array. Remove the old
# bindings by token, regardless of line wrapping or indentation.
app_path = root / "src/app/Application.cpp"
app = app_path.read_text(encoding="utf-8")
app, left_count = re.subn(r"\{\s*BtnL1\s*,\s*TAB_PREV\s*\}\s*,?", "", app)
app, right_count = re.subn(r"\{\s*BtnR1\s*,\s*TAB_NEXT\s*\}\s*,?", "", app)
if left_count < 1 or right_count < 1:
    raise SystemExit(f"Expected existing L1/R1 bindings, found L1={left_count}, R1={right_count}")
loop = re.compile(
    r"(for\s*\(const Binding& binding : bindings\)\s*\{\s*"
    r"if\s*\(pad_\.pressed\(binding\.button\)\)\s*\{\s*"
    r"ui\.action\(binding\.action\);\s*\}\s*\})"
)
match = loop.search(app)
if not match:
    raise SystemExit("Could not locate the controller action dispatch loop")
explicit = match.group(1) + """
    // One shoulder press produces one transition. If both are held together,
    // ignore the pair rather than switching twice in one frame.
    if (pad_.pressed(BtnL1) && !pad_.pressed(BtnR1)) ui.action(TAB_PREV);
    else if (pad_.pressed(BtnR1) && !pad_.pressed(BtnL1)) ui.action(TAB_NEXT);"""
app = app[:match.start()] + explicit + app[match.end():]
app_path.write_text(app, encoding="utf-8", newline="\n")
print(f"Fixed L1/R1: one shared four-tab handler before {anchor_name}; explicit mutually exclusive PS4 bindings.")
