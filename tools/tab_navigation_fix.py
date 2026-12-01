#!/usr/bin/env python3
"""Make L1/R1 switch exactly one top-level tab per press on every screen."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
state_path = root / "src/ui/StoreState.h"
state = state_path.read_text(encoding="utf-8")

# Remove every older screen-local shoulder handler, including the compact
# no-whitespace Library handler inserted by brand.py. Parse braces instead
# of assuming a fixed number of lines in each handler.
action_start = state.find("void action(Action a)")
if action_start < 0:
    raise SystemExit("Could not locate StoreState::action")
pattern = re.compile(r"if\s*\(\s*a\s*==\s*TAB_PREV\s*\|\|\s*a\s*==\s*TAB_NEXT\s*\)")
matches = list(pattern.finditer(state, action_start))
for match in reversed(matches):
    pos = match.end()
    while pos < len(state) and state[pos].isspace():
        pos += 1
    if pos < len(state) and state[pos] == "{":
        depth = 0
        end = pos
        while end < len(state):
            if state[end] == "{":
                depth += 1
            elif state[end] == "}":
                depth -= 1
                if depth == 0:
                    end += 1
                    break
            end += 1
        if depth != 0:
            raise SystemExit("Unbalanced braces in an existing shoulder handler")
    else:
        end = state.find("\n", pos)
        if end < 0:
            end = len(state)
    # Remove the complete line/block and its indentation.
    start = state.rfind("\n", 0, match.start()) + 1
    if state[start:match.start()].strip():
        start = match.start()
    while end < len(state) and state[end] in " \t":
        end += 1
    if end < len(state) and state[end] == "\n":
        end += 1
    state = state[:start] + state[end:]

# Place the one shared handler before the first screen-specific branch. This
# is important: Library and Downloads both return early from their own paths.
action_start = state.find("void action(Action a)")
anchors = [
    (state.find("if (tab == TAB_LIBRARY)", action_start), "Library"),
    (state.find("if (tab == TAB_DOWNLOADS)", action_start), "Downloads"),
]
anchors = [(p, n) for p, n in anchors if p >= 0]
if not anchors:
    raise SystemExit("Could not locate Library or Downloads branch in action()")
anchor_pos, anchor_name = min(anchors)
tab_count = 5 if "TAB_LIBRARY" in state else 4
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
if len(list(pattern.finditer(state, action_start))) != 1:
    raise SystemExit("Expected exactly one shared shoulder handler")
state_path.write_text(state, encoding="utf-8", newline="\n")

# Keep the physical PS4 L1/R1 bindings explicit and mutually exclusive.
app_path = root / "src/app/Application.cpp"
app = app_path.read_text(encoding="utf-8")
old = """        { BtnCircle, BACK },    { BtnTriangle, SEARCH }, { BtnSquare, FAVORITE }, { BtnL1, TAB_PREV },
        { BtnL3, MANAGE }, { BtnR1, TAB_NEXT },    { BtnTouchpad, SORT },   { BtnL2, PAGE_PREV },    { BtnR2, PAGE_NEXT },
"""
new = """        { BtnCircle, BACK },    { BtnTriangle, SEARCH }, { BtnSquare, FAVORITE },
        { BtnL3, MANAGE }, { BtnTouchpad, SORT }, { BtnL2, PAGE_PREV }, { BtnR2, PAGE_NEXT },
"""
if old not in app:
    raise SystemExit("Could not find the existing L1/R1 controller bindings")
app = app.replace(old, new, 1)
needle = """    for (const Binding& binding : bindings) {
        if (pad_.pressed(binding.button)) {
            ui.action(binding.action);
        }
    }
"""
explicit = needle + """    // Never dispatch both directions in the same frame if both shoulders
    // are pressed together; one physical press maps to one tab transition.
    if (pad_.pressed(BtnL1) && !pad_.pressed(BtnR1)) ui.action(TAB_PREV);
    else if (pad_.pressed(BtnR1) && !pad_.pressed(BtnL1)) ui.action(TAB_NEXT);
"""
if needle not in app:
    raise SystemExit("Could not locate the controller action dispatch loop")
app = app.replace(needle, explicit, 1)
app_path.write_text(app, encoding="utf-8", newline="\n")
print(f"Fixed L1/R1: one shared {tab_count}-tab handler before {anchor_name}; explicit mutually exclusive PS4 bindings.")
