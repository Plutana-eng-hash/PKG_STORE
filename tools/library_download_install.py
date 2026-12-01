#!/usr/bin/env python3
"""Add Library-to-Discover search, queued-PKG installation, and a bounded third download slot."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def patch(rel, old, new, label):
    path = root / rel
    source = path.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit("Missing Library/download patch anchor (" + label + ") in " + rel)
    path.write_text(source.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

# Library actions are explicit and context-sensitive:
# - Cross on a stored PKG opens the existing verified installer picker.
# - Cross on an installed title opens Game actions; the fourth item searches
#   Discover by title ID so the user can download an update or another region.
patch("src/ui/StoreState.h",
'''    bool libraryDeleteRequest = false, libraryDeletePkgRequest = false, libraryExportRequest = false;''',
'''    bool libraryDeleteRequest = false, libraryDeletePkgRequest = false, libraryExportRequest = false;
    bool libraryInstallRequest = false, libraryDownloadRequest = false;''',
"Library install and download request flags")

patch("src/ui/StoreState.h",
'''            if(a==CONFIRM && librarySelected>=0 && librarySelected<int(libraryApps.size()) && libraryApps[librarySelected].kind!="PKG") {
                libraryPerformanceMenu=true; libraryPerformanceChoice=0;
            }''',
'''            if(a==CONFIRM && librarySelected>=0 && librarySelected<int(libraryApps.size())) {
                if(libraryApps[librarySelected].kind=="PKG") libraryInstallRequest=true;
                else { libraryPerformanceMenu=true; libraryPerformanceChoice=0; }
            }''',
"Cross action for PKG install or installed-game actions")

patch("src/ui/StoreState.h",
'''            if(a==UP)libraryPerformanceChoice=(libraryPerformanceChoice+2)%3;
            if(a==DOWN)libraryPerformanceChoice=(libraryPerformanceChoice+1)%3;''',
'''            if(a==UP)libraryPerformanceChoice=(libraryPerformanceChoice+3)%4;
            if(a==DOWN)libraryPerformanceChoice=(libraryPerformanceChoice+1)%4;''',
"four-item Library action menu navigation")

patch("src/ui/StoreState.h",
'''                auto& app=libraryApps[librarySelected];
                if(libraryPerformanceChoice==0)app.fpsBoostPreference=!app.fpsBoostPreference;
                else if(libraryPerformanceChoice==1)app.vsyncPreference=!app.vsyncPreference;
                else app.lowLatencyPreference=!app.lowLatencyPreference;
                const std::string folder=data+"/performance";''',
'''                auto& app=libraryApps[librarySelected];
                if(libraryPerformanceChoice==3) {
                    libraryDownloadRequest=true;
                    libraryPerformanceMenu=false;
                    return;
                }
                if(libraryPerformanceChoice==0)app.fpsBoostPreference=!app.fpsBoostPreference;
                else if(libraryPerformanceChoice==1)app.vsyncPreference=!app.vsyncPreference;
                else app.lowLatencyPreference=!app.lowLatencyPreference;
                const std::string folder=data+"/performance";''',
"Library action menu catalogue search selection")

# The existing picker remains the single install path. A package must belong to
# a completed PKG-Store download so the normal path validation and package
# inspection still run before the PS4 BGFT installer receives it.
patch("src/app/Application.cpp",
'''    if(ui.libraryRefreshRequest){
        ui.libraryRefreshRequest=false;ui.scanInstalledApps();''',
'''    if(ui.libraryInstallRequest) {
        ui.libraryInstallRequest=false;
        if(ui.librarySelected>=0 && ui.librarySelected<int(ui.libraryApps.size())) {
            const auto app=ui.libraryApps[ui.librarySelected];
            bool matched=false;
            if(app.kind=="PKG" && !app.pkgPath.empty()) {
                for(const auto& job:ui.jobs) {
                    if(job.state!=DownloadState::Complete || job.outputDir.empty()) continue;
                    const std::string prefix=job.outputDir+"/";
                    if(app.pkgPath.size()>prefix.size() && app.pkgPath.compare(0,prefix.size(),prefix)==0) {
                        ui.installJob=job.id;
                        ui.installPath=job.outputDir;
                        ui.installSelected=0;
                        ui.installLoading=true;
                        ui.installError.clear();
                        ui.installPicker=true;
                        ui.installScanRequest=true;
                        ui.notice="Opening verified packages for "+app.title+".";
                        matched=true;
                        break;
                    }
                }
            }
            if(!matched) ui.notice="Install from Library is available for completed PKG-Store downloads. Download this title in Discover first, then install it here.";
        }
    }
    if(ui.libraryDownloadRequest) {
        ui.libraryDownloadRequest=false;
        if(ui.librarySelected>=0 && ui.librarySelected<int(ui.libraryApps.size())) {
            const auto app=ui.libraryApps[ui.librarySelected];
            if(app.kind!="PKG") {
                ui.query=app.titleId.empty()?app.title:app.titleId;
                ui.tab=TAB_ALL;
                ui.selected=0;
                ui.filter();
                ui.notice="Searching Discover for "+app.title+" ("+ui.query+").";
            }
        }
    }
    if(ui.libraryRefreshRequest){
        ui.libraryRefreshRequest=false;ui.scanInstalledApps();''',
"Library install and Discover search handlers")

patch("src/ui/StoreView.cpp",
'''        const Rect frame=dialog(1080,650,"Game performance preferences");''',
'''        const Rect frame=dialog(1080,650,"Game actions and performance");''',
"Library actions dialog title")

patch("src/ui/StoreView.cpp",
'''        const std::string names[3]={"FPS boost patch preference","VSync override preference","Low-latency patch preference"};
        const std::string values[3]={app.fpsBoostPreference?"Requested":"Default",app.vsyncPreference?"On (default)":"Off (requested)",app.lowLatencyPreference?"Requested":"Default"};
        for(int n=0;n<3;n++) {''',
'''        const std::string names[4]={"FPS boost patch preference","VSync override preference","Low-latency patch preference","Find / download this game"};
        const std::string values[4]={app.fpsBoostPreference?"Requested":"Default",app.vsyncPreference?"On (default)":"Off (requested)",app.lowLatencyPreference?"Requested":"Default","Search catalogue by title ID"};
        for(int n=0;n<4;n++) {''',
"Library menu search option")

patch("src/ui/StoreView.cpp",
'''        dialogHints(frame,{{{Key::Cross},"Toggle preference"},{{Key::Circle},"Close"}});''',
'''        dialogHints(frame,{{{Key::Cross},"Select / toggle"},{{Key::Circle},"Close"}});''',
"Library menu action hint")

patch("src/ui/StoreView.cpp",
'''        {{{Key::Cross},"Performance options"},{{Key::L3},"Refresh"},{{Key::Triangle},"Uninstall"},''',
'''        {{{Key::Cross},"Install / game actions"},{{Key::L3},"Refresh"},{{Key::Triangle},"Uninstall"},''',
"Library action hint")

# Allow three bounded torrent jobs at once instead of two. The PS4 engine,
# storage checks, per-job retries and queue persistence remain unchanged.
patch("src/download_manager.h",
'''    static const int MAX_PARALLEL_DOWNLOADS=2;''',
'''    static const int MAX_PARALLEL_DOWNLOADS=3;''',
"three concurrent download workers")

print("Library install/search actions and three-slot download scheduling applied.")
