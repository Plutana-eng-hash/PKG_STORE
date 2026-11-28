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
"""    bool updateDownloading = false, updateInstalling = false;
    int updateInstallPercent = 0;""",
"""    bool updateDownloading = false, updateInstalling = false, updatePkgReady = false, updateInstallRequest = false;
    int updateInstallPercent = 0;""",
"update package ready state")

patch("src/ui/StoreState.h",
"""            if (a == CONFIRM) {
                if (updateAvailable) updateDownloadRequest = true;
                else updateCheckRequest = true;
            }""",
"""            if (a == CONFIRM) {
                if (updatePkgReady) updateInstallRequest = true;
                else if (updateAvailable) updateDownloadRequest = true;
                else updateCheckRequest = true;
            }""",
"same update popup changes from download to install")

p=root/"src/ui/StoreView.cpp"
view=p.read_text(encoding="utf-8")
oldHint='{{Key::Cross}, tr(s.updateAvailable ? "Install update" : "Check for update")}'
newHint='{{Key::Cross}, tr(s.updateInstalling ? "Installing update…" : s.updatePkgReady ? "Install update" : s.updateAvailable ? "Download update" : "Check for update")}'
newHint='{{Key::Cross}, tr(s.updatePkgReady ? "Install update" : s.updateAvailable ? "Download update" : "Check for update")}'
if oldHint not in view: raise SystemExit("Missing update popup action hint")
view=view.replace(oldHint,newHint,1)
oldStatus='r_.textLines(s.updateStatus, x, frame.y + 370, kFontBody, kText, width, 3);'
newStatus=oldStatus+'''
        if (s.updatePkgReady && !s.updateInstalling) {
            r_.textLines("Update downloaded and verified. Press X to install it now.", x,
                         frame.y + 445, kFontSmall, kAccentBright, width, 2);
        }'''
if oldStatus not in view: raise SystemExit("Missing update popup status")
view=view.replace(oldStatus,newStatus,1)
p.write_text(view,encoding="utf-8",newline="\n")
print("Applied same-popup Download → Install action")

print("The update popup now changes its Cross action from Download update to Install update after checksum verification.")
