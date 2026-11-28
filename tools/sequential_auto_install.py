#!/usr/bin/env python3
"""Serialize PS4 package installs and draw the same progress bar for installs."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def rep(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing sequential install patch anchor: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

rep("src/installer.h",
"""    std::vector<InstallPackage> requests;std::string busyPath;bool journalDirty=false;int journalError=0;""",
"""    std::vector<InstallPackage> requests;std::string busyPath;bool journalDirty=false;int journalError=0;""",
"install queue serialization state")

rep("src/installer.cpp",
"""void PackageInstaller::submit(const std::string&path){pthread_mutex_lock(&mutex);for(auto&p:view)if(p.path==path){if(p.state==InstallState::Registering||(p.taskId>=0&&p.state!=InstallState::Error&&p.state!=InstallState::Unavailable)){viewError="Already handed to the system installer. Check PS4 Notifications.";++version;break;}bool duplicate=busyPath==path||std::find_if(requests.begin(),requests.end(),[&](const InstallPackage&r){return r.path==path;})!=requests.end();if(!duplicate){requests.push_back(p);p.state=InstallState::Registering;p.note="Preparing system installation";++version;pthread_cond_signal(&changed);}break;}pthread_mutex_unlock(&mutex);}""",
"""void PackageInstaller::submit(const std::string&path){pthread_mutex_lock(&mutex);for(auto&p:view)if(p.path==path){if(p.state==InstallState::Registering||(p.taskId>=0&&p.state!=InstallState::Error&&p.state!=InstallState::Unavailable)){viewError="Already handed to the system installer. Check PS4 Notifications.";++version;break;}bool duplicate=busyPath==path||std::find_if(requests.begin(),requests.end(),[&](const InstallPackage&r){return r.path==path;})!=requests.end();if(!duplicate){if(p.state==InstallState::Error||p.state==InstallState::Unavailable){for(auto&t:tasks)if(t.path==path)t.state=InstallState::Error;requests.insert(requests.begin(),p);}else requests.push_back(p);p.state=InstallState::Registering;p.note="Queued for the installer";++version;pthread_cond_signal(&changed);}break;}pthread_mutex_unlock(&mutex);}""",
"retry failed package before remaining queued packages")

rep("src/installer.cpp",
"""    if(!requests.empty()){
        InstallPackage request=requests.front();""",
"""    bool anotherInstallActive = false;
    for (const auto& task : tasks) {
        // Unavailable means BGFT polling failed; it is not proof that a system
        // install is still running. Only positively active states reserve the slot.
        if (task.state == InstallState::Registered || task.state == InstallState::Installing)
            anotherInstallActive = true;
    }
    if(!requests.empty() && !anotherInstallActive){
        InstallPackage request=requests.front();""",
"start only one PS4 BGFT install at a time")

rep("src/installer.cpp",
"""            viewError=error.empty()?"Could not install this package":error;
            for(auto&v:view)if(v.path==path){v.state=InstallState::Error;v.note=viewError;}
            for(auto&t:tasks)if(t.path==path){t.state=InstallState::Error;t.note=viewError;}saveLocked();""",
"""            viewError=error.empty()?"Could not install this package":error;
            for(auto&v:view)if(v.path==path){v.state=InstallState::Error;v.note=viewError;}
            for(auto&t:tasks)if(t.path==path){t.state=InstallState::Error;t.note=viewError;}saveLocked();""",
"pause queued installs on failure")

rep("src/installer.cpp",
"""    pthread_mutex_lock(&mutex);if(journalDirty)saveLocked();if(!quitting&&!scanPending&&!removingWorker&&!checkWorkerPending&&requests.empty()){struct timespec until;clock_gettime(CLOCK_REALTIME,&until);until.tv_sec+=1;pthread_cond_timedwait(&changed,&mutex,&until);}pthread_mutex_unlock(&mutex);""",
"""    pthread_mutex_lock(&mutex);if(journalDirty)saveLocked();if(!quitting&&!scanPending&&!removingWorker&&!checkWorkerPending&&(requests.empty()||anotherInstallActive)){struct timespec until;clock_gettime(CLOCK_REALTIME,&until);until.tv_sec+=1;pthread_cond_timedwait(&changed,&mutex,&until);}pthread_mutex_unlock(&mutex);""",
"wait without spinning while install queue is blocked")

rep("src/ui/StoreView.cpp",
"""            r_.textFit(installStatusText(package), row.x + 26.0f, row.y + 94.0f, kFontSmall, kMuted, width - 52.0f);""",
"""            const float installFraction = package.percent >= 0 ?
                std::min(1.0f, static_cast<float>(package.percent) / 100.0f) : 0.0f;
            ui::progressBar(r_, box(row.x + 26.0f, row.y + 78.0f, width - 52.0f, 7.0f),
                            installFraction, package.state == InstallState::Error ? kError : kAccentBright);
            r_.textFit(installStatusText(package), row.x + 26.0f, row.y + 99.0f, kFontSmall, kMuted, width - 52.0f);""",
"shared progress bar for package installation")

print("Sequential install queue and shared download/install progress bar patches applied.")
