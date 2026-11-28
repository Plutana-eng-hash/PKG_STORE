#!/usr/bin/env python3
"""PS4 local-user profile, per-user preferences, and title-safe auto-install."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()

def edit(rel, pairs):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    for old,new,label in pairs:
        if old not in s:
            raise SystemExit(f"Missing profile/game patch anchor in {rel}: {label}")
        s=s.replace(old,new,1)
    p.write_text(s,encoding="utf-8",newline="\n")
    print("Patched",rel)

edit("src/ui/StoreState.h",[
("    std::string base, data;","    std::string base, data, profileData;\n    int profileId = 0;\n    std::string profileName = \"PS4 User\";","profile fields"),
("StoreState(std::string basePath, std::string dataPath) : base(std::move(basePath)), data(std::move(dataPath))","StoreState(std::string basePath, std::string dataPath, std::string userPath = {}, int localUserId = 0, std::string localUserName = {}) : base(std::move(basePath)), data(std::move(dataPath)), profileData(userPath.empty() ? data : std::move(userPath)), profileId(localUserId), profileName(localUserName.empty() ? \"PS4 User\" : std::move(localUserName))","profile constructor"),
("downloadBase = readFile(data + \"/download-location.txt\");","downloadBase = readFile(profileData + \"/download-location.txt\");","per-user download location"),
("const std::string saved = readFile(data + \"/favorites.txt\");","const std::string saved = readFile(profileData + \"/favorites.txt\");","per-user favorites"),
("const std::string history = readFile(data + \"/installed-notifications.txt\");","const std::string history = readFile(profileData + \"/installed-notifications.txt\");","per-user install history"),
("const std::string text = readFile(data + \"/settings.txt\");","const std::string text = readFile(profileData + \"/settings.txt\");","per-user settings"),
("const std::string keys = readFile(data + \"/debrid-keys.txt\");","const std::string keys = readFile(profileData + \"/debrid-keys.txt\");","per-user debrid keys"),
("writeFile(data + \"/debrid-keys.txt\", text)","writeFile(profileData + \"/debrid-keys.txt\", text)","save per-user debrid keys"),
("writeFile(data + \"/settings.txt\", text)","writeFile(profileData + \"/settings.txt\", text)","save per-user settings"),
("writeFile(data + \"/favorites.txt\", text)","writeFile(profileData + \"/favorites.txt\", text)","save per-user favorites"),
("writeFile(data + \"/installed-notifications.txt\", history)","writeFile(profileData + \"/installed-notifications.txt\", history)","save per-user install history"),
("bool autoInstall = false;","bool autoInstall = true;","enable auto-install by default")
])

edit("src/app/Application.cpp",[
("#include <orbis/SystemService.h>","#include <orbis/SystemService.h>\n#include <orbis/UserService.h>","User Service include"),
("    ui_ = std::make_unique<StoreState>(kAssets, data_);\n    downloads_ = std::make_unique<DownloadController>(data_, portalNetworkFetch);",
"""    pad_.init();
    const int32_t localUserId = pad_.userId();
    char localUserName[64] = {};
    if (localUserId > 0) sceUserServiceGetUserName(localUserId, localUserName, sizeof(localUserName));
    const std::string profileName = localUserName[0] ? std::string(localUserName) : std::string("PS4 User");
    const std::string profileRoot = data_ + "/users";
    const std::string profileData = profileRoot + "/" + std::to_string(std::max(0, localUserId));
    mkdir(profileRoot.c_str(), 0777);
    mkdir(profileData.c_str(), 0777);
    ui_ = std::make_unique<StoreState>(kAssets, data_, profileData, localUserId, profileName);
    downloads_ = std::make_unique<DownloadController>(data_, portalNetworkFetch);""","initialize local PS4 account before state"),
("    pad_.init();\n\n    installer_ = std::make_unique<PackageInstaller>(data_, ps4InstallBackend());","    installer_ = std::make_unique<PackageInstaller>(data_, ps4InstallBackend());","remove duplicate controller init"),
("writeFile(data_ + \"/download-location.txt\", ui.requestedDownloadBase + \"\\n\")","writeFile(ui.profileData + \"/download-location.txt\", ui.requestedDownloadBase + \"\\n\")","save per-user download destination")
])

edit("src/ui/StoreView.cpp",[
("""    r_.text("PKG-Store", kSafeX + 62.0f, ui::baseline(r_, centerY, 30), 30, kText);""",
"""    r_.text("PKG-Store", kSafeX + 62.0f, ui::baseline(r_, centerY, 30), 30, kText);
    const float profileX = 1600.0f;
    const Rect avatar(profileX, centerY - 24.0f, 48.0f, 48.0f);
    r_.roundedRect(avatar, 24.0f, kAccent);
    r_.roundedOutline(avatar, 24.0f, 2.0f, kAccentBright);
    std::string initials = s.profileName.empty() ? "P" : s.profileName.substr(0, 1);
    r_.textCentered(initials, avatar.x + avatar.w * 0.5f, ui::baseline(r_, centerY, 24), 24, kInk);
    r_.textFit(s.profileName, profileX + 62.0f, ui::baseline(r_, centerY, kFontLabel), kFontLabel, kText, 210.0f);
    r_.text("PS4 USER " + std::to_string(s.profileId), profileX + 62.0f,
            ui::baseline(r_, centerY + 22.0f, kFontSmall), kFontSmall, kMuted);""","show active PS4 profile"),
])

# Ensure automatic installs only use valid PS4 packages belonging to the exact
# title selected in the catalogue; never install an unrelated PKG in that folder.
edit("src/app/Application.h",[
("    std::string autoInstallTitle_;","    std::string autoInstallTitle_;\n    std::string autoInstallTitleId_;","remember target title ID")
])
edit("src/app/Application.cpp",[
("""                autoInstallTitle_ = job.title;
                autoInstallSubmitted_ = false;
                const std::string dir = validDownloadDir(data_, job.id, job.outputDir) ? job.outputDir : defaultDownloadDir(data_, job.id);
                installer_->scan(job.id, dir);""",
"""                autoInstallTitle_ = job.title;
                Game listing = ui.downloadListing(job);
                autoInstallTitleId_ = describe(listing).titleId;
                const auto knownTitle = ui.displayTitleIds.find(job.gameId);
                if (autoInstallTitleId_.empty() && knownTitle != ui.displayTitleIds.end())
                    autoInstallTitleId_ = knownTitle->second;
                autoInstallSubmitted_ = false;
                if (autoInstallTitleId_.empty()) {
                    ui.notice = "Auto-install paused: this catalogue entry has no verified PS4 title ID. Use the game's package options to review it.";
                    for (const auto& sibling : ui.jobs) if (sibling.gameId == job.gameId) autoInstallSeen_.insert(sibling.id);
                    autoInstallJob_ = 0;
                } else {
                    const std::string dir = validDownloadDir(data_, job.id, job.outputDir) ? job.outputDir : defaultDownloadDir(data_, job.id);
                    installer_->scan(job.id, dir);
                }""","bind auto-install to catalog title ID"),
("""        for (const auto& pkg : ui.packages) if (pkg.jobId == autoInstallJob_) {
            ++packageCount;
            if (pkg.state == InstallState::Complete) ++completeCount;
            else if (pkg.state == InstallState::Ready) ready.push_back(&pkg);
            else if (pkg.state == InstallState::Error || pkg.state == InstallState::Unavailable) failed = true;
        }""",
"""        int unrelatedPackages = 0;
        for (const auto& pkg : ui.packages) if (pkg.jobId == autoInstallJob_) {
            if (pkg.titleId != autoInstallTitleId_) { ++unrelatedPackages; continue; }
            ++packageCount;
            if (pkg.state == InstallState::Complete) ++completeCount;
            else if (pkg.state == InstallState::Ready) ready.push_back(&pkg);
            else if (pkg.state == InstallState::Error || pkg.state == InstallState::Unavailable) failed = true;
        }""","filter package scan by title ID"),
("""            } else if (!ui.installError.empty() || packageCount == 0) {
                ui.notice = "Auto-install could not scan this download: " + (ui.installError.empty() ? std::string("No installable PKG was found.") : ui.installError);
                autoInstallJob_ = 0;
            }""",
"""            } else if (!ui.installError.empty() || packageCount == 0) {
                ui.notice = unrelatedPackages
                    ? "Auto-install skipped packages for a different PS4 title ID. Check the game's package options."
                    : "Auto-install could not scan this download: " + (ui.installError.empty() ? std::string("No matching installable PKG was found.") : ui.installError);
                for (const auto& sibling : ui.jobs) if (sibling.gameId == autoInstallJob_) autoInstallSeen_.insert(sibling.id);
                autoInstallJob_ = 0;
                autoInstallTitleId_.clear();
            }""","explain title mismatch"),
("""                autoInstallTitle_.clear();
            } else if (failed)""",
"""                ui.installPicker = false;
                autoInstallTitle_.clear();
                autoInstallTitleId_.clear();
            } else if (failed)""","clear target after completion"),
("""            autoInstallTitle_.clear();
        }
    }""",
"""            ui.installPicker = false;
            autoInstallTitle_.clear();
            autoInstallTitleId_.clear();
        }
    }""","clear target after submitted completion")
])

print("Applied PS4 account profile, per-user settings, and title-safe multi-PKG auto-install.")
