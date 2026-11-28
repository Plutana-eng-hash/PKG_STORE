#!/usr/bin/env python3
"""Remove Favorites completely from the generated PKG-Store PS4 app."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def write(rel, text):
    (root / rel).write_text(text, encoding="utf-8", newline="\n")

def remove_cpp_block(source, marker, label):
    start = source.find(marker)
    if start < 0:
        raise SystemExit("Could not find " + label)
    brace = source.find("{", start)
    if brace < 0:
        raise SystemExit("Missing block body for " + label)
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
        elif ch in ('"', "'"):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                if end < len(source) and source[end] == "\n": end += 1
                return source[:start] + source[end:]
        i += 1
    raise SystemExit("Unclosed block for " + label)

state = read("src/ui/StoreState.h")
state, n = re.subn(
    r"enum Tab \{\s*TAB_ALL\s*=\s*0,\s*(?:TAB_FAVORITES\s*=\s*1,\s*TAB_RECENT\s*=\s*2,\s*TAB_DOWNLOADS\s*=\s*3,\s*TAB_LIBRARY\s*=\s*4|TAB_RECENT\s*=\s*1,\s*TAB_DOWNLOADS\s*=\s*2,\s*TAB_LIBRARY\s*=\s*3,\s*TAB_FAVORITES\s*=\s*4)\s*\};",
    "enum Tab { TAB_ALL = 0, TAB_RECENT = 1, TAB_DOWNLOADS = 2, TAB_LIBRARY = 3 };",
    state, count=1)
if n != 1: raise SystemExit("Could not remove Favorites from the five-tab enum")
state = state.replace("    std::set<int> favorites;\n", "")
load_start = state.find('        const std::string saved = readFile(profileData + "/favorites.txt");')
if load_start < 0:
    load_start = state.find('        const std::string saved = readFile(data + "/favorites.txt");')
if load_start < 0: raise SystemExit("Could not find saved Favorites loader")
load_end = state.find("        filter();", load_start)
if load_end < 0: raise SystemExit("Could not find filter() after Favorites loader")
state = state[:load_start] + state[load_end:]
state = remove_cpp_block(state, "        if (tab == TAB_FAVORITES)", "Favorites-only catalogue filter")
state = remove_cpp_block(state, "    bool favoriteGroup(", "favorite group helper")
state = remove_cpp_block(state, "    // A game is a favorite as a whole", "favorite toggle and persistence")
state = remove_cpp_block(state, "        if (a == FAVORITE && !keyboard)", "catalogue Favorite button action")
state = state.replace("FAVORITE", "SQUARE_ACTION")
state = state.replace("constexpr int tabCount = 5;", "constexpr int tabCount = 4;")
# The upstream host regression test still exercised the removed Favorites API.
# Drop only those obsolete assertions so the remaining catalogue tests still run.
test_path = root / "tests/test_catalog.cpp"
if test_path.exists():
    test_source = test_path.read_text(encoding="utf-8")
    obsolete = """        g.favorites.clear();
        g.action(FAVORITE);
        assert(g.favorites.count(2));
        g.favorites.clear();
        g.favorites.insert(1);
        g.action(FAVORITE);
        assert(g.favorites.empty());
"""
    if obsolete not in test_source:
        raise SystemExit("Could not locate obsolete Favorites-only regression assertions")
    test_path.write_text(test_source.replace(obsolete, "", 1), encoding="utf-8", newline="\n")

# Close the StoreState struct by editing the exact line before the namespace.
# Do not search for an arbitrary preceding brace: nested methods and comments
# can contain braces and make rfind() target the wrong location.
state_lines = state.splitlines()
namespace_line = next((i for i, line in enumerate(state_lines)
                       if line.strip() == "} // namespace ns"), -1)
if namespace_line < 0:
    raise SystemExit("StoreState namespace terminator is missing")
struct_line = namespace_line - 1
while struct_line >= 0 and not state_lines[struct_line].strip():
    struct_line -= 1
if struct_line < 0:
    raise SystemExit("StoreState closing brace is missing")
closing = state_lines[struct_line].strip()
if closing == "}":
    state_lines[struct_line] = state_lines[struct_line].rstrip() + ";"
elif closing != "};":
    raise SystemExit("Unexpected StoreState ending before namespace: " + closing)
state = "\n".join(state_lines) + "\n"

# Verify lexical brace balance after all Favorites blocks are removed. This catches
# accidental removal of a surrounding method/struct brace before the compiler runs.
def brace_depth(source):
    depth = 0
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = 0
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if line_comment:
            if ch == "\\n": line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/": block_comment = False; i += 1
        elif quote:
            if escaped: escaped = False
            elif ch == "\\\\": escaped = True
            elif ch == quote: quote = None
        elif ch == "/" and nxt == "/": line_comment = True; i += 1
        elif ch == "/" and nxt == "*": block_comment = True; i += 1
        elif ch in ('"', "'"): quote = ch
        elif ch == "{": depth += 1
        elif ch == "}": depth -= 1
        i += 1
    return depth

balance = brace_depth(state)
if balance != 0:
    raise SystemExit("StoreState brace balance after Favorites removal is " + str(balance) + ", expected 0")
if state_lines[struct_line].strip() != "};":
    raise SystemExit("StoreState struct terminator is missing after Favorites removal")

write("src/ui/StoreState.h", state)

view = read("src/ui/StoreView.cpp")
view = view.replace(
    'const char* const kTabs[] = { "Discover", "Saved", "New releases", "Downloads", "Library" };',
    'const char* const kTabs[] = { "Discover", "New releases", "Downloads", "Library" };')
view = view.replace(
    'const char* const kCollections[] = { "DISCOVER", "SAVED", "NEW RELEASES", "DOWNLOADS", "LIBRARY" };',
    'const char* const kCollections[] = { "DISCOVER", "NEW RELEASES", "DOWNLOADS", "LIBRARY" };')
view = view.replace("    for (int i = 0; i < 5; ++i) {", "    for (int i = 0; i < 4; ++i) {")
view = view.replace("kTabFirstX + 4.0f * kTabPitch + kTabWidth + 22.0f",
                    "kTabFirstX + 3.0f * kTabPitch + kTabWidth + 22.0f")
view = view.replace(
    """    if (group && s.favoriteGroup(*group)) {
        ui::chip(r_, chipX, 282, tr("Favorite"), kInk, kAccentBright);
    }
""", "")
view = view.replace(
    "    const bool favorite = grouped ? s.favoriteGroup(s.groups[index]) : s.favorites.count(game.id) != 0;\n", "")
view = view.replace(
    "    const bool favorite = group ? s.favoriteGroup(*group) : s.favorites.count(game.id) != 0;\n", "")
view = view.replace(
    """    if (favorite) {
        ui::chip(r_, chipX, chipY, tr("Favorite"), kInk, kAccentBright);
    }
""", "")
view = view.replace('                     { { Key::Square }, tr("Favorite") },\n', "")
view = view.replace('        {{Key::Square}, favorite ? tr("Remove favorite") : tr("Favorite")},\n', "")
view = view.replace(
    """        r_.textCentered(s.tab == TAB_FAVORITES ? tr("Press SQUARE on a game to save it here.")
                                               : tr("Press TRIANGLE to change your search, or CIRCLE to reset."),
                        kScreenW * 0.5f, 612, kFontBody, kMuted);""",
    """        r_.textCentered(tr("Press TRIANGLE to change your search, or CIRCLE to reset."),
                        kScreenW * 0.5f, 612, kFontBody, kMuted);""")
view = view.replace("TAB_FAVORITES", "TAB_RECENT")
view = re.sub(r'^.*Key::Square.*tr\("Favorite"\).*\n', '', view, flags=re.M)
while "if (favorite)" in view:
    view = remove_cpp_block(view, "    if (favorite)", "favorite badge or hint")
write("src/ui/StoreView.cpp", view)

app = read("src/app/Application.cpp")
app = app.replace("FAVORITE", "SQUARE_ACTION")
app = app.replace('    unlink((ui.profileData + "/favorites.txt").c_str());\n', "")
write("src/app/Application.cpp", app)

for rel in ("src/ui/StoreState.h", "src/ui/StoreView.cpp", "src/app/Application.cpp"):
    text = read(rel)
    remaining = [line.strip() for line in text.splitlines() if re.search(r"favorite|TAB_FAVORITES|favorites\.txt", line, re.I)]
    if remaining:
        raise SystemExit("Favorites reference remains in " + rel + ": " + " || ".join(remaining[:12]))
view = read("src/ui/StoreView.cpp")
if '"Discover", "Saved"' in view or '"DISCOVER", "SAVED"' in view:
    raise SystemExit("The old Saved/Favorites tab label remains")
if "constexpr int tabCount = 4;" not in read("src/ui/StoreState.h"):
    raise SystemExit("Four-tab navigation validation failed")
print("Favorites removed from UI, state, persistence, and actions; four tabs remain.")
