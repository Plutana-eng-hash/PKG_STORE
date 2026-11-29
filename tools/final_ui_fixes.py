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

# A grouped game must always open the version chooser when the user confirms
# while the selected version is not yet eligible for download. This protects
# the picker from focus changes introduced by other screen/navigation patches.
replace(
    "src/ui/StoreState.h",
    """            if (a == CONFIRM) {
                switch (detailFocus) {
                    case DetailFocus::Version:""",
    """            if (a == CONFIRM && several && !downloadReady) {
                versionChoice = std::clamp(variantSelected, 0, static_cast<int>(group->size()) - 1);
                versionPicker = true;
                return;
            }
            if (a == CONFIRM) {
                switch (detailFocus) {
                    case DetailFocus::Version:""",
    "always open version picker for unconfirmed multi-version games"
)

# Entering Library performs a real scan instead of presenting an empty,
# never-populated list until the user discovers the L3 refresh shortcut.
replace(
    "src/ui/StoreState.h",
    """            if (tab <= TAB_RECENT) filter();
            return;""",
    """            if (tab <= TAB_RECENT) filter();
            if (tab == TAB_LIBRARY) scanInstalledApps();
            return;""",
    "scan Library automatically when opened"
)

# PS4 app metadata can live in more than one appmeta mount. Resolve the actual
# icon0.png for each title, rather than using a shared title-ID cache key.
replace(
    "src/ui/StoreState.h",
    """                app.kind="APP"; app.appPath=path; app.iconPath="/user/appmeta/"+id+"/icon0.png";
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

# Library artwork cache keys must be unique to the app path; title IDs can
# collide between installed applications and package-file entries.
replace(
    "src/ui/StoreView.cpp",
    """        const std::string cacheKey=app.titleId.empty()?app.pkgPath:app.titleId;""",
    """        const std::string cacheKey=app.kind=="PKG" ? app.pkgPath : app.appPath;""",
    "use per-install icon cache keys"
)

# Avoid claiming a scan is empty when no app roots are readable: preserve the
# explicit root/error diagnostics and show an actionable message.
replace(
    "src/ui/StoreView.cpp",
    """        r_.textCentered("L3 rescans installed apps and PKG files in internal / USB storage.", kScreenW * 0.5f, 592, kFontBody, kMuted);""",
    """        r_.textCentered("L3 rescans installed apps and PKG files in internal / USB storage.", kScreenW * 0.5f, 592, kFontBody, kMuted);
        r_.textCentered(s.libraryScanStatus, kScreenW * 0.5f, 620, 17, kAccentBright);""",
    "show Library scan diagnostics in empty state"
)

print("Version picker and automatic Library scan/icon resolution fixes applied.")
