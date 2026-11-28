#!/usr/bin/env python3
"""Make Library discovery tolerate PS4 app mount aliases and metadata-only entries."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
p = root / "src/ui/StoreState.h"
s = p.read_text(encoding="utf-8")
start = s.find("    void scanInstalledApps() {")
end = s.find("\n    // One source writes the title ID", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate Library scanner in StoreState.h")

replacement = r'''    std::string libraryScanStatus = "Not scanned";
    void scanInstalledApps() {
        libraryApps.clear();
#ifndef PORTAL_HOST
        // /user/app is the normal PS4 mount. Some firmware/storage layouts
        // expose the same install tree through the underlying system_data path.
        const char* roots[] = {
            "/user/app", "/system_data/priv/mnt/app",
            "/mnt/ext0/user/app", "/system_data/priv/mnt/ext0/user/app",
            "/mnt/ext1/user/app", "/system_data/priv/mnt/ext1/user/app",
            "/user/appmeta"
        };
        std::set<std::string> seen;
        unsigned opened = 0, directories = 0, metadata = 0;
        int lastError = 0;
        for (const char* root : roots) {
            DIR* d = opendir(root);
            if (!d) { lastError = errno; continue; }
            ++opened;
            while (auto* ent = readdir(d)) {
                const std::string folder = ent->d_name;
                if (folder == "." || folder == "..") continue;
                const std::string path = std::string(root) + "/" + folder;
                struct stat st = {};
                if (stat(path.c_str(), &st) != 0 || !S_ISDIR(st.st_mode)) continue;
                ++directories;

                std::string sfo = readFile(path + "/sce_sys/param.sfo");
                if (sfo.empty()) sfo = readFile(path + "/param.sfo");
                std::string id = sfoText(sfo, "TITLE_ID");
                if (id.empty() && folder.size() == 9 &&
                    folder.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") == std::string::npos)
                    id = folder;
                if (id.size() != 9 ||
                    id.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") != std::string::npos)
                    continue;
                if (!seen.insert(id).second) continue;
                ++metadata;

                if (sfo.empty()) sfo = readFile("/user/app/" + id + "/sce_sys/param.sfo");
                if (sfo.empty()) sfo = readFile("/user/appmeta/" + id + "/param.sfo");
                LibraryApp app;
                app.titleId = id;
                app.title = sfoText(sfo, "TITLE");
                app.version = sfoText(sfo, "APP_VER");
                app.category = sfoText(sfo, "CATEGORY");
                if (app.title.empty()) app.title = id;
                app.appPath = std::string(root) == "/user/appmeta" ? "/user/app/" + id : path;
                app.iconPath = "/user/appmeta/" + id + "/icon0.png";
                if (access(app.iconPath.c_str(), R_OK) != 0)
                    app.iconPath = app.appPath + "/sce_sys/icon0.png";
                libraryApps.push_back(std::move(app));
            }
            closedir(d);
        }
        std::sort(libraryApps.begin(), libraryApps.end(),
                  [](const LibraryApp& a, const LibraryApp& b) { return lower(a.title) < lower(b.title); });
        libraryScanStatus = "Scanned " + std::to_string(opened) + "/" +
            std::to_string(sizeof(roots)/sizeof(roots[0])) + " app folders; " +
            std::to_string(directories) + " directories; " +
            std::to_string(metadata) + " title records";
        if (!opened) libraryScanStatus += " (last filesystem error " + std::to_string(lastError) + ")";
#else
        libraryScanStatus = "Library scanning is disabled in host builds";
#endif
        librarySelected = std::max(0, std::min(librarySelected, int(libraryApps.size()) - 1));
    }
'''
s = s[:start] + replacement + s[end:]
# expose scan diagnostics in the empty-state view instead of hiding filesystem failures
s = s.replace('r_.textCentered("Press L3 to rescan the PS4 application folders.", kScreenW * 0.5f, 592, kFontBody, kMuted);',
              'r_.textCentered("Press L3 to rescan the PS4 application folders.", kScreenW * 0.5f, 578, kFontBody, kMuted);\n        r_.textCentered(s.libraryScanStatus, kScreenW * 0.5f, 620, 17, kAccentBright);')
p.write_text(s, encoding="utf-8", newline="\n")
print("Updated PS4 Library discovery and scan diagnostics")
