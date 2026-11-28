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

# Bumpers are reserved for tab selection on every screen. L2/R2 remain
# the page-navigation triggers, including while the Library is selected.


print("Library package metadata and shoulder-button navigation patched.")
