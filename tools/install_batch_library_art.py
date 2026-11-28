#!/usr/bin/env python3
"""Add safe ordered multi-PKG installation and catalogue-style Library artwork."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def patch(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing patch anchor (" + label + ") in " + rel)
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

# Queue every valid package in a completed download, with a base game before
# its patch and add-on packages. PackageInstaller serializes requests itself.
patch("src/ui/StoreState.h",
"""    bool installPicker = false, installLoading = false, installScanRequest = false, installSubmitRequest = false;""",
"""    bool installPicker = false, installLoading = false, installScanRequest = false, installSubmitRequest = false;
    bool installAllRequest = false;""", "install all request")

patch("src/ui/StoreState.h",
"""                if (a == CONFIRM && !installLoading) installSubmitRequest = true;""",
"""                if (a == CONFIRM && !installLoading) installSubmitRequest = true;
                if (a == SEARCH && !installLoading) installAllRequest = true;""", "install all controller action")

patch("src/app/Application.cpp",
"""    if (ui.installSubmitRequest) {
        ui.installSubmitRequest = false;
        if (ui.installSelected >= 0 && ui.installSelected < int(ui.packages.size())) {
            if (ui.installJob == 0 && portalWorkerRunning())
                ui.installError = "The worker is running. Finish its downloads and stop it before updating.";
            else
                installer_->submit(ui.packages[ui.installSelected].path);
        }
    }""",
"""    if (ui.installSubmitRequest) {
        ui.installSubmitRequest = false;
        if (ui.installSelected >= 0 && ui.installSelected < int(ui.packages.size())) {
            if (ui.installJob == 0 && portalWorkerRunning())
                ui.installError = "The worker is running. Finish its downloads and stop it before updating.";
            else
                installer_->submit(ui.packages[ui.installSelected].path);
        }
    }
    if (ui.installAllRequest) {
        ui.installAllRequest = false;
        if (ui.installJob == 0 && portalWorkerRunning()) {
            ui.installError = "Stop the Download Worker before installing packages.";
        } else if (ui.packages.empty()) {
            ui.installError = "There are no verified PKG files to install.";
        } else {
            std::vector<InstallPackage> ordered = ui.packages;
            auto rank = [](const InstallPackage& p) {
                if (p.patch || p.contentType == 0x1b) return 1; // game update
                if (p.contentType == 0x1c) return 2;            // add-on / DLC
                return 0;                                      // base game first
            };
            std::stable_sort(ordered.begin(), ordered.end(), [&](const InstallPackage& a, const InstallPackage& b) {
                if (a.titleId != b.titleId) return a.titleId < b.titleId;
                return rank(a) < rank(b);
            });
            int submitted = 0;
            for (const auto& package : ordered) {
                if (package.state == InstallState::Complete ||
                    package.state == InstallState::Installing ||
                    package.state == InstallState::Registered ||
                    package.state == InstallState::Registering) continue;
                installer_->submit(package.path);
                ++submitted;
            }
            ui.installError = submitted
                ? "Queued " + std::to_string(submitted) + " verified packages. Base games are queued before updates and DLC."
                : "All packages are already installed or queued.";
        }
    }""", "ordered batch package submission")

# Show the batch action on the install picker.
patch("src/ui/StoreView.cpp",
"""    r_.textFit(tr("Choose a package. Install the base game before updates or DLC."), x, frame.y + 122.0f, kFontLabel,
               kMuted, width);""",
"""    r_.textFit(tr("Install a selected PKG, or queue every verified PKG in base → update → DLC order."), x, frame.y + 122.0f, kFontLabel,
               kMuted, width);""", "batch install guidance")

patch("src/ui/StoreView.cpp",
"""    dialogHints(frame, { { { Key::Cross }, tr("Install selected package") }, { { Key::Circle }, tr("Close") } });""",
"""    dialogHints(frame, { { { Key::Cross }, tr("Install selected") }, { { Key::Triangle }, tr("Install all") }, { { Key::Circle }, tr("Close") } });""", "install all hint")

# The Library uses the same catalogue cover cache as Discover whenever a
# matching title ID exists, and falls back to the installed app icon otherwise.
patch("src/ui/StoreView.cpp",
"""        const Rect art(card.x+12,card.y+12,card.w-24,178);
        const std::string cacheKey=app.kind=="PKG" ? (app.pkgPath.empty()?app.titleId:app.pkgPath) :
            (app.titleId.empty()?app.appPath:app.titleId);""",
"""        const Rect art(card.x+12,card.y+12,card.w-24,178);
        const Cover* catalogueCover=nullptr;
        if(!app.titleId.empty()) {
            for(const auto& game:s.games) {
                const GameText info=textOf(s,game);
                if(info.titleId==app.titleId) { catalogueCover=covers_.get(game,info.titleId,-1); break; }
            }
        }
        const std::string cacheKey=app.titleId.empty()?app.pkgPath:app.titleId;""", "catalogue cover lookup")

patch("src/ui/StoreView.cpp",
"""        if(found!=libraryIcons_.end()&&found->second.valid()) r_.imageCover(found->second,art);
        else {""",
"""        // Installed titles must use their own local sce_sys/icon0.png first.
        // A catalogue cover is only a fallback, never a replacement for the
        // icon shipped with the actual installed application.
        if(found!=libraryIcons_.end()&&found->second.valid()) r_.imageCover(found->second,art);
        else if(catalogueCover && catalogueCover->texture.valid()) r_.imageCover(catalogueCover->texture,art);
        else {""", "catalogue cover rendering")

# Match Discover's 6-column density, two rows per page, and page indicator.
patch("src/ui/StoreView.cpp",
"""    constexpr int columns=4, pageSize=8;""",
"""    constexpr int columns=6, pageSize=12;""", "six-column Library grid")

patch("src/ui/StoreView.cpp",
"""    const float gap=22.0f, cardW=(kContentW-gap*(columns-1))/columns, cardH=306.0f;""",
"""    const float gap=14.0f, cardW=(kContentW-gap*(columns-1))/columns, cardH=306.0f;""", "Discover-like card spacing")

patch("src/ui/StoreView.cpp",
"""    ui::hintsUntil(r_,kContentRight,kHintTop,
        {{{Key::Cross},"Performance options"},{{Key::L3},"Refresh"},{{Key::Triangle},"Uninstall"},
         {{Key::Square},"Export PKG"},{{Key::Circle},"Back"}},kKeySize);""",
"""    const int pages=count>0?(count+pageSize-1)/pageSize:1;
    const int page=count>0?s.librarySelected/pageSize+1:1;
    r_.text(std::string("Page ")+std::to_string(page)+" / "+std::to_string(pages),kSafeX,ui::baseline(r_,kHintCenter,kFontLabel),kFontLabel,kMuted);
    ui::hintsUntil(r_,kContentRight,kHintTop,
        {{{Key::Cross},"Performance options"},{{Key::L3},"Refresh"},{{Key::Triangle},"Uninstall"},
         {{Key::Square},"Export PKG"},{{Key::Circle},"Back"}},kKeySize);""", "Library page indicator")

print("Added ordered install-all queue and Discover-style Library covers/grid.")
