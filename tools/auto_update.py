#!/usr/bin/env python3
"""Patch the PS4 app with a direct, checksum-verified PKG release updater."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def rep(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing direct-PKG updater patch anchor: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

rep("src/ui/StoreState.h",
"""    bool updateScreen = false, updateCheckRequest = false, updateChecked = false, updateAvailable = false;""",
"""    bool updateScreen = false, updateCheckRequest = true, updateDownloadRequest = false, updateChecked = false, updateAvailable = false;""", "update download request state")

rep("src/ui/StoreState.h",
"""            if (a == CONFIRM) updateCheckRequest = true;""",
"""            if (a == CONFIRM) {
                if (updateAvailable) updateDownloadRequest = true;
                else updateCheckRequest = true;
            }""", "update screen install action")

rep("src/app/Application.h",
"""    uint64_t installVersion_ = 0;""",
"""    uint64_t installVersion_ = 0;
    std::string updatePkgPath_;
    bool updateInstallQueued_ = false;
    uint64_t updateInstallVersion_ = 0, nextUpdateInstallPoll_ = 0;""", "direct PKG update tracking")

p = root / "src/app/Application.cpp"
s = p.read_text(encoding="utf-8")
anchor = '#include "network_ps4.h"'
if anchor not in s:
    raise SystemExit("Missing PS4 network include")
if '#include "network_bypass.h"' not in s:
    s = s.replace(anchor, anchor + '\n#include "network_bypass.h"\n#include <bearssl.h>\n#include <vector>', 1)

needle = """    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }"""
block = r"""
    // Download the raw .pkg release asset directly, verify its SHA-256,
    // inspect the PS4 package, then hand it to the existing installer.
    if (ui.updateDownloadRequest) {
        ui.updateDownloadRequest = false;
        if (!ui.updateAvailable || ui.updateAssetURL.empty() || updateInstallQueued_) {
            ui.updateStatus = updateInstallQueued_ ? "An update is already installing." : "Check for an update first.";
        } else {
            const std::string dir = data_ + "/updates";
            if (mkdir(dir.c_str(), 0777) != 0 && errno != EEXIST) {
                ui.updateStatus = "Cannot create the temporary update folder.";
            } else {
                updatePkgPath_ = dir + "/PKG-Store-PS4.pkg";
                const std::string sumsURL = ui.updateChecksumURL;
                std::string sums, expected;
                if (!portalSocketFetch(sumsURL, sums, 4096, "https://github.com/")) {
                    ui.updateStatus = "Could not fetch the update checksum.";
                } else {
                    const std::string filename = "PKG-Store-PS4.pkg";
                    const size_t nameAt = sums.find(filename);
                    if (nameAt != std::string::npos) {
                        size_t line = sums.rfind('\n', nameAt);
                        line = line == std::string::npos ? 0 : line + 1;
                        size_t end = sums.find_first_of(" 	", line);
                        if (end != std::string::npos && end - line == 64) expected = sums.substr(line, 64);
                    }
                    if (expected.size() != 64) {
                        ui.updateStatus = "Release checksum does not contain PKG-Store-PS4.pkg.";
                    } else {
                        int fd = -1;
                        br_sha256_context sha;
                        br_sha256_init(&sha);
                        PortalStream stream;
                        stream.begin = [&](uint64_t start, uint64_t) {
                            if (start != 0) return false;
                            fd = open(updatePkgPath_.c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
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
                            }
                            return true;
                        };
                        stream.stopped = [] { return false; };
                        std::string why;
                        ui.updateStatus = "Downloading PS4 PKG update…";
                        const bool downloaded = portalSocketDownload(ui.updateAssetURL, stream, why);
                        if (fd >= 0) close(fd);
                        if (!downloaded) {
                            ui.updateStatus = "PKG download failed: " + why;
                            unlink(updatePkgPath_.c_str());
                        } else {
                            unsigned char digest[32]; char actual[65];
                            static const char hex[] = "0123456789abcdef";
                            br_sha256_out(&sha, digest);
                            for (int i = 0; i < 32; ++i) {
                                actual[i * 2] = hex[digest[i] >> 4];
                                actual[i * 2 + 1] = hex[digest[i] & 15];
                            }
                            actual[64] = 0;
                            if (expected != actual) {
                                ui.updateStatus = "PKG checksum failed; update was not installed.";
                                unlink(updatePkgPath_.c_str());
                            } else {
                                InstallPackage pkg;
                                if (!inspectPackage(updatePkgPath_, pkg, why)) {
                                    ui.updateStatus = "Downloaded file is not a valid PS4 PKG: " + why;
                                    unlink(updatePkgPath_.c_str());
                                } else if (!installer_->start()) {
                                    ui.updateStatus = "PS4 installer service could not start.";
                                    unlink(updatePkgPath_.c_str());
                                } else {
                                    installer_->submit(updatePkgPath_);
                                    updateInstallQueued_ = true;
                                    ui.updateInstalling = true;
                                    ui.updateInstallPercent = 0;
                                    nextUpdateInstallPoll_ = 0;
                                    ui.updateStatus = "Update queued. Waiting for the PS4 installer…";
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (updateInstallQueued_ && sceKernelGetProcessTime() >= nextUpdateInstallPoll_) {
        nextUpdateInstallPoll_ = sceKernelGetProcessTime() + 1000000;
        std::vector<InstallPackage> tasks;
        bool loading = false;
        std::string error;
        if (installer_->snapshot(updateInstallVersion_, tasks, loading, error)) {
            for (const auto& task : tasks) {
                if (task.path != updatePkgPath_) continue;
                if (task.state == InstallState::Complete) {
                    unlink(updatePkgPath_.c_str());
                    ui.updatePkgReady = false;
                    ui.updateInstalling = false;
                    ui.updateInstallPercent = 100;
                    ui.updateStatus = "Update installed successfully. Reopen PKG-Store.";
                    updateInstallQueued_ = false;
                    updatePkgPath_.clear();
                } else if (task.state == InstallState::Error || task.state == InstallState::Unavailable) {
                    ui.updateInstalling = false;
                    ui.updateStatus = "Update installation failed: " + task.note + ". The verified PKG was kept so you can retry.";
                    updateInstallQueued_ = false;
                } else {
                    ui.updateInstalling = true;
                    ui.updateInstallPercent = std::max(0, std::min(100, task.percent));
                    ui.updateStatus = installStatusText(task);
                }
                break;
            }
        }
    }
"""
if needle not in s:
    raise SystemExit("Missing refresh request handler for direct-PKG updater")
s = s.replace(needle, needle + block, 1)
p.write_text(s, encoding="utf-8", newline="\n")
