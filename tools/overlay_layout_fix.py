#!/usr/bin/env python3
"""Make PKG-Store modal overlays mutually exclusive and keep notices out of dialogs."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
path = root / "src/ui/StoreView.cpp"
s = path.read_text()

old_open = """    const unsigned open = (s.workerStarting ? 1024u : s.confirmWorkerRemoval ? 512u : s.workerMenu || s.removeMenu ? 256u : 0u) | (s.sourcePicker ? 1u : 0u) | (s.keyboard ? 2u : 0u) | (s.installPicker ? 4u : 0u) |
                          (s.settings ? 8u : 0u) | (s.downloadLocationPicker ? 16u : 0u) |
                          (s.sourceFilterPicker ? 32u : 0u) | (s.sortPicker ? 64u : 0u) | (s.debridPicker ? 128u : 0u) |
                          (s.trailerOpen ? 2048u : 0u) | (s.screenshotOpen ? 4096u : 0u) | (s.versionPicker ? 8192u : 0u);"""
new_open = """    const unsigned open = (s.workerStarting ? 1024u : s.confirmWorkerRemoval ? 512u : s.workerMenu || s.removeMenu ? 256u : 0u) |
                          (s.sourcePicker ? 1u : 0u) | (s.keyboard ? 2u : 0u) | (s.installPicker ? 4u : 0u) |
                          (s.settings ? 8u : 0u) | (s.downloadLocationPicker ? 16u : 0u) |
                          (s.sourceFilterPicker ? 32u : 0u) | (s.sortPicker ? 64u : 0u) | (s.debridPicker ? 128u : 0u) |
                          (s.trailerOpen ? 2048u : 0u) | (s.screenshotOpen ? 4096u : 0u) |
                          (s.versionPicker ? 8192u : 0u) | (s.libraryDeleteConfirm ? 16384u : 0u);"""
if old_open in s:
    s = s.replace(old_open, new_open, 1)
else:
    # Earlier build patches may reflow or extend this expression. Replace the
    # complete initializer rather than depending on exact whitespace.
    s, count = re.subn(r"    const unsigned open = .*?;", lambda _: new_open, s, count=1, flags=re.S)
    if count != 1:
        raise SystemExit("could not locate modal bitmask initializer")

# Anchor to the modal drawing block, not a comment or a specific formatting style.
shown_at = s.index("const float shown = dialog_.update(dt);")
open_at = s.index("if (open)", shown_at)
match = re.search(r"if\\s*\\(s\\.workerStarting\\)\\s*\\{", s[open_at:])
if not match:
    raise SystemExit("could not locate worker modal branch inside the open-dialog block")
start = open_at + match.start()
end_marker = "r_.popOpacity();"
end = s.index(end_marker, start)

new_block = """        // Draw exactly one modal surface at a time. Input state can briefly have
        // multiple flags set while screens transition; this priority prevents
        // stacked panels, duplicate scrims, and controls drawing over each other.
        if (s.libraryDeleteConfirm) {
            const Rect frame = dialog(900, 390, "Uninstall this application?");
            const auto& app=s.libraryApps[std::min(s.librarySelected,std::max(0,int(s.libraryApps.size())-1))];
            r_.textFit(app.title+"  ·  "+app.titleId,frame.x+56,frame.y+150,kFontBody,kText,frame.w-112);
            r_.textFit("Uses the PS4 application manager. Saved data is not included.",frame.x+56,frame.y+205,kFontSmall,kMuted,frame.w-112);
            option(box(frame.x+56,frame.y+250,frame.w-112,54),"Keep installed",kFontBody,s.menuChoice==0);
            option(box(frame.x+56,frame.y+312,frame.w-112,54),"Uninstall app",kFontBody,s.menuChoice==1);
            dialogHints(frame, {{{Key::Cross},tr("Select")},{{Key::Circle},tr("Back")}});
        } else if (s.workerStarting) {
            const Rect frame = dialog(1000, 340, "Starting download worker");
            spinner(frame.x + 74, frame.y + 147, 12);
            r_.textFit("Please wait while the store saves your queue and checks the worker.",
                       frame.x + 108, frame.y + 155, kFontBody, kDim, frame.w - 164);
        } else if (s.confirmWorkerRemoval) {
            const bool uninstall = s.confirmedWorkerAction == WorkerAction::Uninstall;
            const Rect frame = dialog(1000, 500, uninstall ? "Uninstall download worker?" :
                                      s.confirmedWorkerAction == WorkerAction::Reinstall ?
                                      "Reinstall download worker?" : "Replace download worker?");
            r_.textFit(uninstall ? "Downloads can continue in the open store. Your files and queue are kept." :
                       "The current worker will be removed. You can then install the included build.",
                       frame.x + 56, frame.y + 145, kFontBody, kDim, frame.w - 112);
            option(box(frame.x + 56, frame.y + 195, frame.w - 112, 58), tr("Cancel"), kFontBody, s.menuChoice == 0);
            option(box(frame.x + 56, frame.y + 265, frame.w - 112, 58), uninstall ? "Uninstall worker" : tr("Continue"), kFontBody, s.menuChoice == 1);
            dialogHints(frame, {{{Key::Cross}, tr("Select")}, {{Key::Circle}, tr("Back")}});
        } else if (s.workerMenu || s.removeMenu) {
            const char* remove[] = {"Remove and keep files", "Remove and delete files", "Cancel"};
            const int count = s.workerMenu ? static_cast<int>(s.workerActions.size()) : 3;
            const Rect frame = dialog(1000, 240 + 70 * count, s.workerMenu ? "Background downloads" : "Remove download");
            if (s.workerMenu && s.workerActions.size() == 1) {
                const char* status = s.workerRemovalBusy ? "Updating worker…" :
                                     s.workerInstall == WorkerInstallState::Installing ? "Worker installation is in progress…" :
                                     s.workerInstall == WorkerInstallState::Unknown ? "Could not determine whether the worker is installed." :
                                     "Checking worker installation…";
                const bool busy = s.workerRemovalBusy || s.workerInstall == WorkerInstallState::Installing ||
                                  s.workerInstall == WorkerInstallState::Unchecked;
                if (busy) spinner(frame.x + 68, frame.y + 120, 9);
                r_.textFit(status, frame.x + (busy ? 92 : 56), frame.y + 126, kFontLabel, kDim, frame.w - 148);
            } else if (s.workerMenu && s.workerInstall == WorkerInstallState::Installed) {
                r_.textFit("Worker installed. Build verification unavailable.",
                           frame.x + 56, frame.y + 126, kFontLabel, kDim, frame.w - 112);
            }
            for (int i = 0; i < count; ++i)
                option(box(frame.x + 56, frame.y + 150 + i * 70, frame.w - 112, 58),
                       tr(s.workerMenu ? workerActionLabel(s.workerActions[i]) : remove[i]), kFontBody, i == s.menuChoice);
            dialogHints(frame, {{{Key::Cross}, tr("Select")}, {{Key::Circle}, tr("Back")}});
        } else if (s.trailerOpen) {
            drawTrailer(s, trailerStatus, trailerProgress);
        } else if (s.screenshotOpen) {
            drawScreenshot(s);
        } else if (s.versionPicker) {
            drawVersionPicker(s);
        } else if (s.installPicker) {
            drawInstallPicker(s);
        } else if (s.keyboard) {
            drawKeyboard(s);
        } else if (s.sourcePicker) {
            drawSourcePicker(s);
        } else if (s.downloadLocationPicker) {
            drawLocationPicker(s);
        } else if (s.sourceFilterPicker) {
            drawSourceFilterPicker(s);
        } else if (s.sortPicker) {
            drawSortPicker(s);
        } else if (s.debridPicker) {
            drawDebridPicker(s);
        } else if (s.settings) {
            drawSettings(s);
        }
"""
s = s[:start] + new_block + s[end:]

old_notice = "    drawNotice(s);\n    s.dirty = false;"
new_notice = "    // A toast is a separate overlay; suppress it while a modal owns the screen.\n    if (!open) drawNotice(s);\n    s.dirty = false;"
if old_notice not in s:
    raise SystemExit("notice anchor not found")
s = s.replace(old_notice, new_notice, 1)

path.write_text(s)
print("Fixed modal priority and toast/modal overlap in src/ui/StoreView.cpp")
