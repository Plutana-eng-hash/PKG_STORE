#!/usr/bin/env python3
"""Add verified, streamed GitHub-release updates to the PS4 store."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def rep(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing auto-update patch anchor: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

rep("src/ui/StoreState.h",
"""    bool updateScreen = false, updateCheckRequest = false, updateChecked = false, updateAvailable = false;""",
"""    bool updateScreen = false, updateCheckRequest = false, updateChecked = false, updateAvailable = false;
    bool updateDownloadRequest = false;""", "update download request")

rep("src/ui/StoreState.h",
"""            if (a == CONFIRM) updateCheckRequest = true;""",
"""            if (a == CONFIRM) {
                if (updateAvailable) updateDownloadRequest = true;
                else updateCheckRequest = true;
            }""", "update screen download action")

rep("src/ui/StoreView.cpp",
"""        dialogHints(frame, {{{Key::Cross}, tr("Check for update")}, {{Key::Circle}, tr("Back")}});""",
"""        dialogHints(frame, {{{Key::Cross}, tr(s.updateAvailable ? "Download and install" : "Check for update")}, {{Key::Circle}, tr("Back")}});""",
"update screen action label")

rep("src/app/Application.h",
"""    uint64_t installVersion_ = 0;""",
"""    uint64_t installVersion_ = 0;
    int updateTaskId_ = -1;
    std::string updatePackagePath_;
    uint64_t nextUpdatePoll_ = 0;""", "update install tracking")

p = root / "src/app/Application.cpp"
s = p.read_text(encoding="utf-8")
if '#include "network_bypass.h"' not in s:
    anchor = '#include "network_ps4.h"'
    if anchor not in s:
        raise SystemExit("Missing network include anchor")
    s = s.replace(anchor, anchor + '\n#include "network_bypass.h"\n#include <bearssl.h>', 1)

anchor = """    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }"""
insert = anchor + r"""

    // Stream the release package to disk (never buffer an 80+ MB PKG in RAM),
    // verify SHA-256, then hand it to the PS4 BGFT installer.
    if (ui.updateDownloadRequest) {
        ui.updateDownloadRequest = false;
        if (!ui.updateAvailable || ui.updateAssetURL.empty() || updateTaskId_ >= 0) {
            ui.updateStatus = updateTaskId_ >= 0 ? "An update is already installing." : "Check for an available release first.";
        } else {
            const std::string sumsURL = "https://github.com/Plutana-eng-hash/PKG_STORE/releases/latest/download/SHA256SUMS.txt";
            std::string sums, expected;
            if (!portalNetworkFetch(sumsURL, sums, 4096, "https://github.com/")) {
                ui.updateStatus = "Could not download the update checksum file.";
            } else {
                const std::string name = "PKG-Store-PS4.pkg";
                size_t at = sums.find(name);
                if (at != std::string::npos) {
                    size_t line = sums.rfind('\\n', at);
                    line = line == std::string::npos ? 0 : line + 1;
                    size_t end = sums.find_first_of(" \t", line);
                    if (end != std::string::npos && end - line == 64) expected = sums.substr(line, 64);
                }
                if (expected.size() != 64) {
                    ui.updateStatus = "The release checksum file does not list PKG-Store-PS4.pkg.";
                } else {
                    const std::string dir = data_ + "/updates";
                    mkdir(dir.c_str(), 0777);
                    const std::string part = dir + "/PKG-Store-PS4.pkg.part";
                    const std::string finalPath = dir + "/PKG-Store-PS4.pkg";
                    int fd = -1;
                    br_sha256_context hash;
                    br_sha256_init(&hash);
                    PortalStream stream;
                    stream.begin = [&](uint64_t start, uint64_t) {
                        if (start != 0) return false;
                        fd = open(part.c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
                        return fd >= 0;
                    };
                    stream.write = [&](const unsigned char* bytes, size_t size) {
                        size_t done = 0;
                        while (done < size) {
                            ssize_t n = write(fd, bytes + done, size - done);
                            if (n < 0 && errno == EINTR) continue;
                            if (n <= 0) return false;
                            done += static_cast<size_t>(n);
                        }
                        br_sha256_update(&hash, bytes, size);
                        return true;
                    };
                    stream.stopped = [] { return false; };
                    std::string why;
                    ui.updateStatus = "Downloading and verifying update package…";
                    bool downloaded = portalSocketDownload(ui.updateAssetURL, stream, why);
                    if (fd >= 0) close(fd);
                    if (!downloaded) {
                        ui.updateStatus = "Update download failed: " + why;
                        unlink(part.c_str());
                    } else {
                        unsigned char digest[32];
                        char actual[65];
                        static const char hex[] = "0123456789abcdef";
                        br_sha256_out(&hash, digest);
                        for (int i = 0; i < 32; ++i) {
                            actual[i * 2] = hex[digest[i] >> 4];
                            actual[i * 2 + 1] = hex[digest[i] & 15];
                        }
                        actual[64] = 0;
                        if (expected != actual) {
                            ui.updateStatus = "Checksum verification failed. The package was not installed.";
                            unlink(part.c_str());
                        } else if (rename(part.c_str(), finalPath.c_str()) != 0) {
                            ui.updateStatus = "Could not move the verified update into place.";
                            unlink(part.c_str());
                        } else {
                            InstallPackage package;
                            if (!inspectPackage(finalPath, package, why)) {
                                ui.updateStatus = "Downloaded file is not a valid PS4 package: " + why;
                            } else {
                                InstallBackend backend = ps4InstallBackend();
                                int task = -1;
                                if (!backend.registerTask || !backend.registerTask(package, task, why) || task < 0 ||
                                    !backend.startTask || !backend.startTask(task, why)) {
                                    ui.updateStatus = "PS4 installer could not start the update: " + why;
                                } else {
                                    updateTaskId_ = task;
                                    updatePackagePath_ = finalPath;
                                    nextUpdatePoll_ = 0;
                                    ui.updateStatus = "Update handed to the PS4 installer. Keep the store open until it finishes.";
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (updateTaskId_ >= 0 && sceKernelGetProcessTime() >= nextUpdatePoll_) {
        nextUpdatePoll_ = sceKernelGetProcessTime() + 2000000;
        InstallBackend backend = ps4InstallBackend();
        int percent = -1;
        bool complete = false;
        std::string error;
        if (backend.pollTask && backend.pollTask(updateTaskId_, percent, complete, error)) {
            if (complete) {
                if (unlink(updatePackagePath_.c_str()) == 0 || errno == ENOENT)
                    ui.updateStatus = "Update installed. The temporary PKG has been deleted. Close and reopen PKG-Store.";
                else
                    ui.updateStatus = "Update installed, but the temporary PKG could not be deleted.";
                updateTaskId_ = -1;
                updatePackagePath_.clear();
            } else {
                ui.updateStatus = percent >= 0 ? "Installing update… " + std::to_string(percent) + "%" : "Installing update…";
            }
        } else if (!error.empty()) {
            ui.updateStatus = "Installer status unavailable; the PKG was kept: " + error;
            updateTaskId_ = -1;
        }
    }
"""
if anchor not in s:
    raise SystemExit("Missing update request insertion anchor")
s = s.replace(anchor, insert, 1)
p.write_text(s, encoding="utf-8", newline="\n")
