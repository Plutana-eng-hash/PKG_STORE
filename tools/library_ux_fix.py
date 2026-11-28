#!/usr/bin/env python3
"""Improve PS4 Library package metadata and context-sensitive shoulder navigation."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def replace(path, old, new, label):
    p = root / path
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit(f"Missing Library UX patch anchor ({label}) in {path}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

# PKG files have a real title ID in their signed package content ID. Use the
# same validator as the installer instead of treating every file as anonymous.
replace("src/ui/StoreState.h",
'''            LibraryApp item; item.title=name; item.category="Installable PKG";
            item.kind="PKG"; item.pkgPath=path; item.appPath=path;
            item.size=static_cast<uint64_t>(st.st_size); out.push_back(std::move(item));''',
'''            LibraryApp item; item.title=name; item.category="Installable PKG";
            item.kind="PKG"; item.pkgPath=path; item.appPath=path;
            item.size=static_cast<uint64_t>(st.st_size);
            InstallPackage metadata; std::string packageError;
            if(inspectPackage(path, metadata, packageError)) {
                item.titleId=metadata.titleId;
                const std::string stem=name.size()>4?name.substr(0,name.size()-4):name;
                item.title=stem;
                if(item.titleId.size()==9 && stem.find(item.titleId)!=std::string::npos)
                    item.title=stem;
                item.category=metadata.patch?"PS4 game update":
                    metadata.contentType==0x1c?"PS4 add-on / DLC":"PS4 game package";
            }
            out.push_back(std::move(item));''',
"read verified PKG title IDs and package type")

# L1/R1 mean previous/next Library page while browsing the Library. On all
# other tabs they retain their original previous/next-tab behavior.
replace("src/app/Application.cpp",
'''        if (pad_.pressed(binding.button)) {
            ui.action(binding.action);
        }''',
'''        if (pad_.pressed(binding.button)) {
            Action action = binding.action;
            if (ui.tab == TAB_LIBRARY && binding.button == BtnL1) action = PAGE_PREV;
            if (ui.tab == TAB_LIBRARY && binding.button == BtnR1) action = PAGE_NEXT;
            ui.action(action);
        }''',
"make L1/R1 navigate Library pages")

print("Library package metadata and shoulder-button navigation patched.")
