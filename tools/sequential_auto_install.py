#!/usr/bin/env python3
"""Add opt-in automatic sequential PKG installation and shared install progress."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def rep(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing sequential auto-install patch anchor: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

rep("src/ui/StoreState.h",
"""    SETTING_ARTWORK,
    SETTING_REFRESH,
    SETTING_COUNT""",
"""    SETTING_ARTWORK,
    SETTING_AUTO_INSTALL,
    SETTING_REFRESH,
    SETTING_COUNT""",
"add auto-install setting row")

rep("src/ui/StoreState.h",
"""    bool officialArt = true; // game tiles from orbispatches.com when it has the title
    bool refreshRequest = false, artworkChanged = false;""",
"""    bool officialArt = true; // game tiles from orbispatches.com when it has the title
    bool autoInstall = false; // install completed game downloads in a serial queue
    std::set<int> autoInstallSeen;
    bool refreshRequest = false, artworkChanged = false;""",
"add persisted auto-install state")

rep("src/ui/StoreState.h",
"""                if (name == "official-art") officialArt = value != 0;
                if (name == "debrid") debrid = std::max(0, std::min(kDebridCount - 1, value));""",
"""                if (name == "official-art") officialArt = value != 0;
                if (name == "auto-install") autoInstall = value != 0;
                if (name == "debrid") debrid = std::max(0, std::min(kDebridCount - 1, value));""",
"load auto-install setting")

rep("src/ui/StoreState.h",
"""        // "<service>=<key>" lines.
        const std::string keys = readFile(data + "/debrid-keys.txt");""",
"""        const std::string completedAutoJobs = readFile(data + "/auto-install-jobs.txt");
        for (size_t from = 0; from < completedAutoJobs.size();) {
            size_t end = completedAutoJobs.find('\\n', from);
            if (end == std::string::npos) end = completedAutoJobs.size();
            const int id = atoi(completedAutoJobs.c_str() + from);
            if (id > 0) autoInstallSeen.insert(id);
            from = end + 1;
        }
        // "<service>=<key>" lines.
        const std::string keys = readFile(data + "/debrid-keys.txt");""",
"load completed auto-install jobs")

rep("src/ui/StoreState.h",
"""    void saveSettings()
    {
        const auto table = sourceSnapshot();
        const auto* source = table->at(sourceFilter);
        const std::string text = "source-id=" + (source ? source->id : std::string()) + "\\nsort=" + std::to_string(sort) +
                                 "\\nofficial-art=" + (officialArt ? "1" : "0") + "\\ndebrid=" + std::to_string(debrid) +
                                 "\\n";""",
"""    void markAutoInstallDone(int job)
    {
        if (job <= 0 || !autoInstallSeen.insert(job).second) return;
        std::string saved;
        for (int id : autoInstallSeen) saved += std::to_string(id) + "\\n";
        if (!writeFile(data + "/auto-install-jobs.txt", saved)) {
            autoInstallSeen.erase(job);
            notice = "Could not save automatic-install history.";
        }
    }

    void saveSettings()
    {
        const auto table = sourceSnapshot();
        const auto* source = table->at(sourceFilter);
        const std::string text = "source-id=" + (source ? source->id : std::string()) + "\\nsort=" + std::to_string(sort) +
                                 "\\nofficial-art=" + (officialArt ? "1" : "0") + "\\nauto-install=" +
                                 (autoInstall ? "1" : "0") + "\\ndebrid=" + std::to_string(debrid) +
                                 "\\n";""",
"persist auto-install preference and completed jobs")

rep("src/ui/StoreState.h",
"""                case SETTING_ARTWORK:
                    officialArt = !officialArt;
                    artworkChanged = true;
                    saveSettings();
                    break;
                case SETTING_REFRESH:""",
"""                case SETTING_ARTWORK:
                    officialArt = !officialArt;
                    artworkChanged = true;
                    saveSettings();
                    break;
                case SETTING_AUTO_INSTALL:
                    autoInstall = !autoInstall;
                    saveSettings();
                    notice = autoInstall ? "Automatic sequential installation enabled." :
                                            "Automatic installation disabled.";
                    break;
                case SETTING_REFRESH:""",
"toggle auto-install setting")

rep("src/ui/StoreView.cpp",
"""        { tr("Official artwork"), s.officialArt ? tr("On  \\xC2\\xB7  official icons") : tr("Off  \\xC2\\xB7  source covers") },
        { tr("Refresh catalogue"), trMessage(s.status) },""",
"""        { tr("Official artwork"), s.officialArt ? tr("On  \\xC2\\xB7  official icons") : tr("Off  \\xC2\\xB7  source covers") },
        { tr("Auto-install after download"), s.autoInstall ? tr("On") : tr("Off") },
        { tr("Refresh catalogue"), trMessage(s.status) },""",
"show auto-install setting")

rep("src/ui/StoreView.cpp",
"""    dialogHints(frame, { { { Key::Cross }, s.settingsSelected == SETTING_ARTWORK      ? tr("Turn on / off")
                                           : s.settingsSelected == SETTING_REFRESH    ? tr("Refresh now")
                                           : s.settingsSelected == SETTING_DEBRID_KEY ? tr("Enter key")
                                                                                      : tr("Change") },""",
"""    dialogHints(frame, { { { Key::Cross }, s.settingsSelected == SETTING_ARTWORK ||
                                               s.settingsSelected == SETTING_AUTO_INSTALL ? tr("Turn on / off")
                                           : s.settingsSelected == SETTING_REFRESH    ? tr("Refresh now")
                                           : s.settingsSelected == SETTING_DEBRID_KEY ? tr("Enter key")
                                                                                      : tr("Change") },""",
"show auto-install setting hint")

rep("src/installer.h",
"""    std::vector<InstallPackage> requests;std::string busyPath;bool journalDirty=false;int journalError=0;""",
"""    std::vector<InstallPackage> requests;std::string busyPath;bool queueBlocked=false;bool journalDirty=false;int journalError=0;""",
"add install queue failure gate")

rep("src/installer.cpp",
"""void PackageInstaller::submit(const std::string&path){pthread_mutex_lock(&mutex);for(auto&p:view)if(p.path==path){if(p.state==InstallState::Registering||(p.taskId>=0&&p.state!=InstallState::Error&&p.state!=InstallState::Unavailable)){viewError="Already handed to the system installer. Check PS4 Notifications.";++version;break;}bool duplicate=busyPath==path||std::find_if(requests.begin(),requests.end(),[&](const InstallPackage&r){return r.path==path;})!=requests.end();if(!duplicate){requests.push_back(p);p.state=InstallState::Registering;p.note="Preparing system installation";++version;pthread_cond_signal(&changed);}break;}pthread_mutex_unlock(&mutex);}""",
"""void PackageInstaller::submit(const std::string&path){pthread_mutex_lock(&mutex);for(auto&p:view)if(p.path==path){if(p.state==InstallState::Registering||(p.taskId>=0&&p.state!=InstallState::Error&&p.state!=InstallState::Unavailable)){viewError="Already handed to the system installer. Check PS4 Notifications.";++version;break;}bool duplicate=busyPath==path||std::find_if(requests.begin(),requests.end(),[&](const InstallPackage&r){return r.path==path;})!=requests.end();if(!duplicate){if(p.state==InstallState::Error){queueBlocked=false;requests.insert(requests.begin(),p);}else requests.push_back(p);p.state=InstallState::Registering;p.note="Waiting for the previous package to finish";++version;pthread_cond_signal(&changed);}break;}pthread_mutex_unlock(&mutex);}""",
"queue retries ahead of waiting extras")

rep("src/installer.cpp",
"""    if(!requests.empty()){
        InstallPackage request=requests.front();""",
"""    bool anotherInstallActive = queueBlocked;
    for (const auto& task : tasks) {
        if (task.state == InstallState::Registered || task.state == InstallState::Installing ||
            task.state == InstallState::Unavailable) anotherInstallActive = true;
    }
    if(!requests.empty() && !anotherInstallActive){
        InstallPackage request=requests.front();""",
"only start next package after previous install completes")

rep("src/installer.cpp",
"""            viewError=error.empty()?"Could not install this package":error;
            for(auto&v:view)if(v.path==path){v.state=InstallState::Error;v.note=viewError;}
            for(auto&t:tasks)if(t.path==path){t.state=InstallState::Error;t.note=viewError;}saveLocked();""",
"""            viewError=error.empty()?"Could not install this package":error;
            queueBlocked=true;
            for(auto&v:view)if(v.path==path){v.state=InstallState::Error;v.note=viewError;}
            for(auto&t:tasks)if(t.path==path){t.state=InstallState::Error;t.note=viewError;}saveLocked();""",
"pause remaining install queue after failure")

rep("src/app/Application.h",
"""    uint64_t installVersion_ = 0;
};""",
"""    uint64_t installVersion_ = 0;
    int autoInstallJob_ = 0;
    bool autoInstallQueued_ = false;
};""",
"add automatic install orchestration state")

rep("src/app/Application.cpp",
"""    if (installerReady_) installer_->snapshot(installVersion_, ui.packages, ui.installLoading, ui.installError);

    std::vector<TorrentLink> found;""",
"""    if (installerReady_) installer_->snapshot(installVersion_, ui.packages, ui.installLoading, ui.installError);

    // Auto-install one completed download at a time. Packages are sorted so
    // the base application is installed before updates; the installer worker
    // serializes each BGFT task and pauses the remaining queue on an error.
    if (ui.autoInstall) {
        if (!installerReady_) installerReady_ = installer_->start();
        if (installerReady_ && autoInstallJob_ > 0 && !autoInstallQueued_ &&
            !ui.installLoading && ui.installJob == autoInstallJob_) {
            if (!ui.installError.empty() || ui.packages.empty()) {
                ui.notice = ui.installError.empty() ? "No valid PKG files were found in the completed download." :
                                                       "Auto-install could not scan this download: " + ui.installError;
                ui.markAutoInstallDone(autoInstallJob_);
                autoInstallJob_ = 0;
            } else {
                std::stable_sort(ui.packages.begin(), ui.packages.end(),
                    [](const InstallPackage& a, const InstallPackage& b) {
                        const auto priority = [](const InstallPackage& package) {
                            if (package.contentType == 0x1a) return 0; // base application
                            if (package.patch) return 1;               // game update
                            if (package.contentType == 0x1c) return 2; // add-on content
                            return 3;
                        };
                        const int left = priority(a), right = priority(b);
                        if (left != right) return left < right;
                        return a.name < b.name;
                    });
                for (const auto& package : ui.packages) installer_->submit(package.path);
                autoInstallQueued_ = true;
                ui.installSelected = 0;
                ui.installPicker = true;
                ui.notice = "Base game and selected extras added to the sequential install queue.";
            }
        }
        if (installerReady_ && autoInstallJob_ > 0 && autoInstallQueued_ &&
            ui.installJob == autoInstallJob_ && !ui.packages.empty()) {
            const bool allInstalled = std::all_of(ui.packages.begin(), ui.packages.end(),
                [](const InstallPackage& package) { return package.state == InstallState::Complete; });
            if (allInstalled) {
                ui.markAutoInstallDone(autoInstallJob_);
                ui.notice = "All packages for this game installed successfully.";
                ui.installPicker = false;
                autoInstallJob_ = 0;
                autoInstallQueued_ = false;
            }
        }
        if (installerReady_ && autoInstallJob_ == 0 && !ui.installPicker) {
            const auto next = std::find_if(ui.jobs.begin(), ui.jobs.end(), [&](const DownloadRow& job) {
                return job.state == DownloadState::Complete && !job.removed &&
                       !isDiagnosticTorrent(job.url) && !ui.autoInstallSeen.count(job.id);
            });
            if (next != ui.jobs.end()) {
                autoInstallJob_ = next->id;
                autoInstallQueued_ = false;
                ui.installJob = next->id;
                ui.installPath = validDownloadDir(data_, next->id, next->outputDir) ?
                                 next->outputDir : defaultDownloadDir(data_, next->id);
                ui.installError.clear();
                ui.packages.clear();
                ui.installLoading = true;
                installer_->scan(ui.installJob, ui.installPath);
            }
        }
    }

    std::vector<TorrentLink> found;""",
"automatically scan and queue completed downloads")

rep("src/ui/StoreView.cpp",
"""            r_.textFit(installStatusText(package), row.x + 26.0f, row.y + 94.0f, kFontSmall, kMuted, width - 52.0f);""",
"""            const float installFraction = package.percent >= 0 ?
                std::min(1.0f, static_cast<float>(package.percent) / 100.0f) : 0.0f;
            ui::progressBar(r_, box(row.x + 26.0f, row.y + 78.0f, width - 52.0f, 7.0f),
                            installFraction, package.state == InstallState::Error ? kError : kAccentBright);
            r_.textFit(installStatusText(package), row.x + 26.0f, row.y + 99.0f, kFontSmall, kMuted, width - 52.0f);""",
"show install progress using the shared progress bar")

print("Automatic sequential installation and install progress patches applied.")
