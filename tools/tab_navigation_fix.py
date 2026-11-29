#!/usr/bin/env python3
"""Make L1/R1 tab navigation global, deterministic, and wrap-safe."""
from pathlib import Path
import re
import sys

HANDLER = re.compile(
    r"(?m)^[ \t]*if\s*\(\s*a\s*==\s*TAB_PREV\s*\|\|\s*a\s*==\s*TAB_NEXT\s*\)"
)


def _remove_handler(source: str, match: re.Match) -> str:
    """Remove one complete legacy if block, including nested braces."""
    start = match.start()
    brace = source.find("{", match.end())
    newline = source.find("\n", match.end())
    if brace < 0 or (newline >= 0 and newline < brace):
        end = newline + 1 if newline >= 0 else len(source)
        return source[:start] + source[end:]

    depth = 0
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = brace
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch in ('"', "'"):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                if end < len(source) and source[end] == "\n":
                    end += 1
                return source[:start] + source[end:]
        i += 1
    raise SystemExit("Unclosed legacy tab-navigation block; refusing to patch source")


def transform(source: str) -> str:
    """Replace every screen-local handler with one shared top-level handler."""
    matches = list(HANDLER.finditer(source))
    if len(matches) < 2:
        raise SystemExit(
            f"Expected at least two legacy tab handlers (Downloads + catalogue); found {len(matches)}"
        )
    for match in reversed(matches):
        source = _remove_handler(source, match)

    anchors = [
        m.start() for m in re.finditer(
            r"(?m)^[ \t]{8}if\s*\(\s*tab\s*==\s*TAB_(?:LIBRARY|DOWNLOADS)\s*\)",
            source,
        )
    ]
    if not anchors:
        raise SystemExit("Could not locate the first Library/Downloads screen branch")
    anchor = min(anchors)
    has_library = bool(re.search(r"\bTAB_LIBRARY\s*(?:=|,)", source))
    tab_count = 5 if has_library else 4

    handler = f"""        // Process shoulder buttons before any screen-specific branch can return.
        // L1/R1 always traverse the same tab order and wrap at both ends.
        if (a == TAB_PREV || a == TAB_NEXT) {{
            // Derive the wrap count from the final enum so later build patches\n            // that remove or add tabs cannot leave navigation out of sync.\n            constexpr int tabCount = static_cast<int>(TAB_LIBRARY) + 1;
            tab = (tab + (a == TAB_NEXT ? 1 : tabCount - 1)) % tabCount;
            selected = 0;
            jobSelected = 0;
            detail = false;
            if (tab <= TAB_RECENT) filter();
            return;
        }}
"""
    source = source[:anchor] + handler + source[anchor:]

    if len(HANDLER.findall(source)) != 1:
        raise SystemExit("Expected exactly one shared shoulder-button handler after patch")
    if source.index("if (a == TAB_PREV || a == TAB_NEXT)") > anchor + len(handler):
        raise SystemExit("Shared handler was not inserted before the screen-specific branches")
    return source


def debounce_shoulder_input(source: str) -> str:
    """Ignore transient L1/R1 release/re-press noise for 250 ms."""
    old = """    for (const Binding& binding : bindings) {
        if (pad_.pressed(binding.button)) {
            ui.action(binding.action);
        }
    }"""
    new = """    // A noisy controller connection can briefly report L1/R1 released and
    // pressed again. Suppress that duplicate edge so one physical press moves
    // exactly one tab. This does not affect d-pad repeat or face-button input.
    static uint64_t lastPrevAction = 0;
    static uint64_t lastNextAction = 0;
    const uint64_t inputNow = sceKernelGetProcessTime();
    for (const Binding& binding : bindings) {
        if (!pad_.pressed(binding.button)) continue;
        if (binding.action == TAB_PREV) {
            if (lastPrevAction && inputNow - lastPrevAction < 250000) continue;
            lastPrevAction = inputNow;
        } else if (binding.action == TAB_NEXT) {
            if (lastNextAction && inputNow - lastNextAction < 250000) continue;
            lastNextAction = inputNow;
        }
        ui.action(binding.action);
    }"""
    if "lastPrevAction" in source and "lastNextAction" in source:
        return source
    if old not in source:
        raise SystemExit("Could not locate controller binding loop; refusing to patch input handling")
    return source.replace(old, new, 1)


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    state_path = root / "src/ui/StoreState.h"
    state_path.write_text(transform(state_path.read_text(encoding="utf-8")),
                          encoding="utf-8", newline="\n")
    app_path = root / "src/app/Application.cpp"
    app_path.write_text(debounce_shoulder_input(app_path.read_text(encoding="utf-8")),
                        encoding="utf-8", newline="\n")
    print("Unified L1/R1 tab navigation and debounced duplicate shoulder-button edges.")


if __name__ == "__main__":
    main()
