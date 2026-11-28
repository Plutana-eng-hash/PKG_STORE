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

p=root/"src/ui/StoreView.cpp"
view=p.read_text(encoding="utf-8")
a=view.find("void StoreView::drawDownloads(StoreState& s)")
b=view.find("\\nvoid StoreView::",a+10)
if a<0: raise SystemExit("Missing drawDownloads function")
fn=view[a:b if b>=0 else len(view)]
needle='    r_.text(tr("Downloads"), kSafeX, 224, 46, kText);'
if needle not in fn: raise SystemExit("Missing Downloads title")
fn=fn.replace(needle,needle+"""
    if (s.updatePkgReady) {
        const Rect updateRow(kSafeX, 278.0f, kContentW, 52.0f);
        ui::surface(r_, updateRow, kRowRadius, true);
        r_.textFit("PKG-Store Update  ·  Downloaded and verified", updateRow.x + 24.0f,
                   updateRow.y + 34.0f, kFontLabel, kAccentBright, updateRow.w - 48.0f);
    }""",1)
needle2="    std::vector<Hint> hints;"
if needle2 not in fn: raise SystemExit("Missing Downloads hints")
fn=fn.replace(needle2,'    std::vector<Hint> hints;\\n    if (s.updatePkgReady) hints.push_back({ { Key::Triangle }, tr("Install Store Update") });',1)
view=view[:a]+fn+view[(b if b>=0 else len(view)):]
p.write_text(view,encoding="utf-8",newline="\\n")
print("Applied Downloads update file row and install hint")

print("The verified updater PKG is now presented as a separate installable entry on Downloads.")
