#!/usr/bin/env python3
"""Remove the Favorites feature from the generated PS4 app, not just its tab."""
from pathlib import Path
import re, sys
root=Path(sys.argv[1]).resolve()

def edit(rel, fn, label):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    out=fn(s)
    if out==s: raise SystemExit("Favorites removal found no change for "+label)
    p.write_text(out,encoding="utf-8",newline="\n")
    print("Removed",label)

def state(s):
    # Remove the enum member from the four-tab layout and the persisted set.
    s=s.replace("TAB_LIBRARY = 3, TAB_FAVORITES = 4", "TAB_LIBRARY = 3")
    s=s.replace("    std::set<int> favorites;\n","")
    s=re.sub(r'\s*const std::string saved = readFile\(profileData \+ "/favorites.txt"\);.*?\n\s*\}', '', s, count=1, flags=re.S)
    s=re.sub(r'\s*const std::string saved = readFile\(data \+ "/favorites.txt"\);.*?\n\s*\}', '', s, count=1, flags=re.S)
    # Remove favorites-only filtering and helper methods.
    s=re.sub(r'\s*if \(tab == TAB_FAVORITES\) \{.*?\n\s*\}', '', s, count=1, flags=re.S)
    s=re.sub(r'\s*bool favoriteGroup\(const std::vector<int>& group\) const\s*\{.*?\n\s*\}', '', s, count=1, flags=re.S)
    s=re.sub(r'\s*// A game is a favorite as a whole, whichever of its entries was saved\.\s*void favorite\(\)\s*\{.*?\n\s*\}', '', s, count=1, flags=re.S)
    s=re.sub(r'\s*if \(a == FAVORITE && !keyboard\) \{\s*favorit(?:e|es)\(\);\s*return;\s*\}', '', s, count=1)
    s=re.sub(r'\s*if \(a == FAVORITE\) \{\s*separateListings = !separateListings;.*?\n\s*\}', '', s, count=1, flags=re.S)
    return s

def view(s):
    s=s.replace('    const bool favorite = grouped ? s.favoriteGroup(s.groups[index]) : s.favorites.count(game.id) != 0;','')
    s=s.replace('    const bool favorite = group ? s.favoriteGroup(*group) : s.favorites.count(game.id) != 0;','')
    s=re.sub(r'\s*if \(favorite\) \{.*?\n\s*\}', '', s, flags=re.S)
    s=re.sub(r'\s*if \(group && s.favoriteGroup\(\*group\)\) \{.*?\n\s*\}', '', s, flags=re.S)
    s=s.replace('{{Key::Square}, tr("Favorite")},','')
    s=s.replace('{{Key::Square}, favorite ? tr("Remove favorite") : tr("Favorite")},','')
    s=s.replace('s.tab == TAB_FAVORITES ? tr("Press SQUARE on a game to save it here.")','false ? tr("")')
    return s

edit("src/ui/StoreState.h",state,"favorite state, filtering, persistence, and actions")
edit("src/ui/StoreView.cpp",view,"favorite badges, hints, and prompts")
# Favorites are no longer persisted or read by the app.
p=root/"src/app/Application.cpp"
s=p.read_text(encoding="utf-8")
s=s.replace('    unlink((ui.profileData + "/favorites.txt").c_str());\n','')
p.write_text(s,encoding="utf-8",newline="\n")
print("Favorites feature removed from the PS4 UI and state.")
