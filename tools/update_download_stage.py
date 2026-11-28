#!/usr/bin/env python3
"""Expose the verified store updater PKG as an explicit Downloads action."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()

def patch(rel, old, new, label):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing anchor ("+label+") in "+rel)
    p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
    print("Applied",label)

patch("src/ui/StoreState.h",
"""    bool updateDownloading = false;""",
"""    bool updateDownloading = false, updatePkgReady = false, updateInstallRequest = false;""",
"update package ready state")

patch("src/ui/StoreState.h",
"""        if (tab == TAB_DOWNLOADS) {
            if (a == MANAGE) { workerMenu = true; menuChoice = 0; return; }
            const DownloadRow* job = jobs.empty() ? nullptr : &jobs[std::min(jobSelected, int(jobs.size()) - 1)];""",
"""        if (tab == TAB_DOWNLOADS) {
            if (a == MANAGE) { workerMenu = true; menuChoice = 0; return; }
            if (updatePkgReady && a == SEARCH) { updateInstallRequest = true; return; }
            const DownloadRow* job = jobs.empty() ? nullptr : &jobs[std::min(jobSelected, int(jobs.size()) - 1)];""",
"Downloads install update action")

patch("src/ui/StoreView.cpp",
"""    r_.text(std::string(tr("TRANSFER QUEUE")) + kDot + tr("UP TO 2 ACTIVE DOWNLOADS"), kSafeX, 262, kFontSmall,
            kAccentBright);

    const int count = static_cast<int>(s.jobs.size());""",
"""    r_.text(std::string(tr("TRANSFER QUEUE")) + kDot + tr("UP TO 2 ACTIVE DOWNLOADS"), kSafeX, 262, kFontSmall,
            kAccentBright);
    if (s.updatePkgReady) {
        const Rect updateRow(kSafeX, 278.0f, kContentW, 52.0f);
        ui::surface(r_, updateRow, kRowRadius, s.jobSelected == 0);
        r_.textFit("PKG-Store Update  ·  Downloaded and verified", updateRow.x + 24.0f,
                   updateRow.y + 34.0f, kFontLabel, kAccentBright, updateRow.w - 48.0f);
    }

    const int count = static_cast<int>(s.jobs.size());""",
"Downloads update file row")

patch("src/ui/StoreView.cpp",
"""    if (count) {
        const DownloadRow& job = s.jobs[s.jobSelected];""",
"""    if (s.updatePkgReady) hints.push_back({ { Key::Triangle }, tr("Install Store Update") });
    if (count) {
        const DownloadRow& job = s.jobs[s.jobSelected];""",
"Downloads install hint")

print("The verified updater PKG is now presented as a separate installable entry on Downloads.")
