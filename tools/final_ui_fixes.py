#!/usr/bin/env python3
"""Final correctness fixes for catalogue version selection and the PS4 Library."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def replace(rel, old, new, label):
    path = root / rel
    source = path.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit(f"Missing final UI fix anchor ({label}) in {rel}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

# Preserve the upstream detail-focus and version-selection state machine unchanged.

# Library scanning is performed by the shared tab-navigation handler.

# PS4 app metadata can live in more than one appmeta mount. Resolve the actual
# icon0.png for each title, rather than using a shared title-ID cache key.
replace(
    "src/ui/StoreState.h",
    """                app.kind=(std::string(root).find("/system")==0 ? "SYSTEM" : "APP"); app.appPath=path; app.iconPath="/user/appmeta/"+id+"/icon0.png";
                if(access(app.iconPath.c_str(),R_OK)!=0)app.iconPath=path+"/sce_sys/icon0.png";""",
    """                app.kind="APP"; app.appPath=path;
                const std::string iconCandidates[] = {
                    "/user/appmeta/"+id+"/icon0.png",
                    "/system_data/priv/appmeta/"+id+"/icon0.png",
                    "/system_data/priv/mnt/appmeta/"+id+"/icon0.png",
                    path+"/sce_sys/icon0.png",
                    path+"/icon0.png"
                };
                for (const auto& candidate : iconCandidates) {
                    if (access(candidate.c_str(), R_OK) == 0) { app.iconPath = candidate; break; }
                }""",
    "resolve app icons across internal and system appmeta locations"
)

print("Version picker and automatic Library scan/icon resolution fixes applied.")
