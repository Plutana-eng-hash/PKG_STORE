#!/usr/bin/env python3
"""Show live byte-based progress while the PS4 downloads a verified store update."""
from pathlib import Path
import re,sys
root=Path(sys.argv[1]).resolve()

def edit(rel,fn,label):
 p=root/rel;s=p.read_text(encoding="utf-8");n=fn(s)
 if n==s: raise SystemExit("No change made for "+label)
 p.write_text(n,encoding="utf-8",newline="\n");print("Applied",label)

def state(s):
 old='std::string updateVersion, updateAssetURL, updateChecksumURL, updateReleaseURL, updateStatus = "Not checked yet";'
 new=old+'\n    bool updateDownloading = false, updateInstalling = false;\n    int updateInstallPercent = 0;\n    uint64_t updateDownloadBytes = 0, updateDownloadTotal = 0;'
 if old not in s: raise SystemExit("Missing update state fields")
 return s.replace(old,new,1)

def header(s):
 s=s.replace('#include <string>','#include <string>\n#include <atomic>\n#include <mutex>\n#include <thread>',1)
 old='    uint64_t updateInstallVersion_ = 0, nextUpdateInstallPoll_ = 0;'
 new=old+'''
    std::thread updateDownloadThread_;
    std::atomic<uint64_t> updateDownloadBytes_{0}, updateDownloadTotal_{0};
    std::atomic<bool> updateDownloadDone_{false}, updateDownloadOk_{false};
    std::mutex updateDownloadMutex_;
    std::string updateDownloadError_, updateDownloadDigest_;'''
 if old not in s: raise SystemExit("Missing update tracking fields")
 return s.replace(old,new,1)

def app(s):
 if '#include <thread>' not in s:
  s=s.replace('#include "network_bypass.h"','#include "network_bypass.h"\n#include <thread>\n#include <atomic>\n#include <mutex>',1)
 # Replace the synchronous download handler with a background transfer and a
 # main-thread completion handler. The frame loop remains responsive throughout.
 start=s.find('    if (ui.updateDownloadRequest) {')
 end=s.find('    if (updateInstallQueued_ &&',start)
 if start<0 or end<0: raise SystemExit("Could not locate update download block")
 block=r'''
    if (ui.updateDownloadRequest) {
        ui.updateDownloadRequest = false;
        if (!ui.updateAvailable || ui.updateAssetURL.empty() || updateInstallQueued_ ||
            (updateDownloadThread_.joinable() && !updateDownloadDone_.load())) {
            ui.updateStatus = "An update is already downloading or installing.";
        } else {
            const std::string dir = data_ + "/downloads";
            if (mkdir(dir.c_str(), 0777) != 0 && errno != EEXIST) {
                ui.updateStatus = "Cannot create the temporary update folder.";
            } else {
                updatePkgPath_ = dir + "/PKG-Store-Update.pkg";
                std::string sums, expected;
                if (!portalSocketFetch(ui.updateChecksumURL, sums, 4096, "https://github.com/")) {
                    ui.updateStatus = "Could not fetch the update checksum.";
                } else {
                    const std::string filename = "PKG-Store-PS4.pkg";
                    const size_t nameAt = sums.find(filename);
                    if (nameAt != std::string::npos) {
                        size_t line = sums.rfind(static_cast<char>(10), nameAt);
                        line = line == std::string::npos ? 0 : line + 1;
                        size_t end = sums.find_first_of(" 	", line);
                        if (end != std::string::npos && end - line == 64) expected = sums.substr(line, 64);
                    }
                    if (expected.size() != 64) {
                        ui.updateStatus = "Release checksum does not contain PKG-Store-PS4.pkg.";
                    } else {
                        if (updateDownloadThread_.joinable()) updateDownloadThread_.join();
                        updateDownloadBytes_.store(0);
                        updateDownloadTotal_.store(0);
                        updateDownloadDone_.store(false);
                        updateDownloadOk_.store(false);
                        { std::lock_guard<std::mutex> lock(updateDownloadMutex_);
                          updateDownloadError_.clear(); updateDownloadDigest_.clear(); }
                        const std::string url = ui.updateAssetURL;
                        updateDownloadThread_ = std::thread([this, url, path=updatePkgPath_, expected]() {
                            int fd = -1;
                            br_sha256_context sha; br_sha256_init(&sha);
                            PortalStream stream;
                            stream.begin = [&](uint64_t start, uint64_t total) {
                                if (start != 0) return false;
                                updateDownloadTotal_.store(total);
                                fd = open(path.c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
                                return fd >= 0;
                            };
                            stream.write = [&](const unsigned char* bytes, size_t size) {
                                size_t done = 0;
                                while (done < size) {
                                    ssize_t n = write(fd, bytes + done, size - done);
                                    if (n < 0 && errno == EINTR) continue;
                                    if (n <= 0) return false;
                                    br_sha256_update(&sha, bytes + done, static_cast<size_t>(n));
                                    done += static_cast<size_t>(n);
                                    updateDownloadBytes_.fetch_add(static_cast<uint64_t>(n));
                                }
                                return true;
                            };
                            stream.stopped = [] { return false; };
                            std::string why;
                            bool ok = portalSocketDownload(url, stream, why);
                            if (fd >= 0) close(fd);
                            std::string digest;
                            if (ok) {
                                unsigned char raw[32]; char hexed[65];
                                static const char hex[] = "0123456789abcdef";
                                br_sha256_out(&sha, raw);
                                for (int i=0;i<32;++i) { hexed[i*2]=hex[raw[i]>>4]; hexed[i*2+1]=hex[raw[i]&15]; }
                                hexed[64]=0; digest=hexed;
                                ok = digest == expected;
                                if (!ok) why = "SHA-256 checksum mismatch";
                            }
                            if (!ok) unlink(path.c_str());
                            { std::lock_guard<std::mutex> lock(updateDownloadMutex_);
                              updateDownloadError_ = why; updateDownloadDigest_ = digest; }
                            updateDownloadOk_.store(ok);
                            updateDownloadDone_.store(true);
                        });
                        ui.updateDownloading = true;
                        ui.updateDownloadBytes = 0;
                        ui.updateDownloadTotal = 0;
                        ui.updateStatus = "Downloading update…";
                    }
                }
            }
        }
    }

    if (ui.updateInstallRequest) {
        ui.updateInstallRequest = false;
        if (ui.updatePkgReady && !updateInstallQueued_) {
            std::string why;
            InstallPackage pkg;
            if (!inspectPackage(updatePkgPath_, pkg, why)) {
                ui.installError = "Downloaded update PKG is invalid: " + why;
            } else if (!installer_->start()) {
                ui.installError = "PS4 installer service could not start.";
            } else {
                installer_->submit(updatePkgPath_);
                updateInstallQueued_ = true;
                nextUpdateInstallPoll_ = 0;
                ui.updateStatus = "Verified update sent to PS4 installer…";
            }
        }
    }

    if (ui.updateDownloading && updateDownloadThread_.joinable()) {
        ui.updateDownloadBytes = updateDownloadBytes_.load();
        ui.updateDownloadTotal = updateDownloadTotal_.load();
        if (updateDownloadDone_.load()) {
            updateDownloadThread_.join();
            ui.updateDownloading = false;
            if (!updateDownloadOk_.load()) {
                std::lock_guard<std::mutex> lock(updateDownloadMutex_);
                ui.updateStatus = "Update download failed: " + updateDownloadError_;
            } else {
                std::string why;
                InstallPackage pkg;
                if (!inspectPackage(updatePkgPath_, pkg, why)) {
                    ui.updateStatus = "Downloaded file is not a valid PS4 PKG: " + why;
                    unlink(updatePkgPath_.c_str());
                } else {
                    ui.updatePkgReady = true;
                    ui.updateStatus = "Download complete and SHA-256 verified. Open Downloads and select Install Store Update.";
                }
            }
        }
    }
'''
 s=s[:start]+block+s[end:]
 # Ensure the updater worker is joined before renderer/state teardown.
 destructor='Application::~Application()\n{'
 if destructor not in s: raise SystemExit("Missing Application destructor")
 s=s.replace(destructor, destructor+'\n    if (updateDownloadThread_.joinable()) updateDownloadThread_.join();',1)
 # Make sure no background thread outlives Application.
 return s

def view(s):
 needle='        r_.textLines(s.updateStatus, x, frame.y + 370, kFontBody, kText, width, 3);'
 insert=needle+'''
        if (s.updateDownloading || s.updateInstalling) {
            // One shared track is used for both phases so the bar never jumps
            // or disappears between the download and PS4 installation stages.
            const float ratio = s.updateInstalling
                ? std::min(1.0f, std::max(0.0f, static_cast<float>(s.updateInstallPercent) / 100.0f))
                : (s.updateDownloadTotal
                    ? std::min(1.0f, static_cast<float>(s.updateDownloadBytes) / static_cast<float>(s.updateDownloadTotal))
                    : 0.0f);
            const Rect track(x, frame.y + 610.0f, width, 22.0f);
            r_.roundedRect(track, 11.0f, Color::hex(0x252b45));
            if (ratio > 0.0f) r_.roundedRect(Rect(track.x, track.y, track.w * ratio, track.h), 11.0f, kAccentBright);
            const std::string pct = s.updateInstalling
                ? std::to_string(static_cast<int>(ratio * 100.0f)) + "%"
                : (s.updateDownloadTotal ? std::to_string(static_cast<int>(ratio * 100.0f)) + "%" : "Connecting…");
            if (s.updateInstalling) {
                r_.text("INSTALLING UPDATE   " + pct, x, frame.y + 655.0f, kFontSmall, kText);
            } else {
                const auto mb = [](uint64_t n) { return std::to_string(n / (1024 * 1024)) + " MB"; };
                r_.text("DOWNLOADING UPDATE   " + pct + "   " + mb(s.updateDownloadBytes) + " / " +
                        (s.updateDownloadTotal ? mb(s.updateDownloadTotal) : std::string("calculating size")),
                        x, frame.y + 655.0f, kFontSmall, kText);
            }
        }'''
 if needle not in s: raise SystemExit("Missing update status render anchor")
 return s.replace(needle,insert,1)

edit("src/ui/StoreState.h",state,"update progress state")
edit("src/app/Application.h",header,"background updater thread state")
edit("src/app/Application.cpp",app,"non-blocking update download with byte progress")
edit("src/ui/StoreView.cpp",view,"live update progress bar and byte counters")
print("Update downloader now reports real transferred bytes while the PS4 UI stays responsive.")
