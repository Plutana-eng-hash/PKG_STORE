#!/usr/bin/env python3
"""Patch the PS4 app with a ZIP-based, verified release updater.

The release ZIP is deliberately created with ZIP method 0 (stored), so the
console can extract the already-compressed PS4 PKG without bundling a second
DEFLATE implementation. The archive format is still a normal ZIP file.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def rep(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing ZIP updater patch anchor: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

rep("src/ui/StoreState.h",
"""    bool updateDownloadRequest = false;""",
"""    bool updateDownloadRequest = false;""", "update download request")

rep("src/ui/StoreState.h",
"""            if (a == CONFIRM) {
                if (updateAvailable) updateDownloadRequest = true;
                else updateCheckRequest = true;
            }""",
"""            if (a == CONFIRM) {
                if (updateAvailable) updateDownloadRequest = true;
                else updateCheckRequest = true;
            }""", "update screen action")

rep("src/app/Application.h",
"""    uint64_t installVersion_ = 0;""",
"""    uint64_t installVersion_ = 0;
    std::string updateZipPath_, updatePkgPath_;
    bool updateInstallQueued_ = false;
    uint64_t updateInstallVersion_ = 0, nextUpdateInstallPoll_ = 0;""", "ZIP update tracking")

p = root / "src/app/Application.cpp"
s = p.read_text(encoding="utf-8")
anchor = '#include "network_ps4.h"'
if anchor not in s:
    raise SystemExit("Missing PS4 network include")
if '#include "network_bypass.h"' not in s:
    s = s.replace(anchor, anchor + '\n#include "network_bypass.h"\n#include <bearssl.h>\n#include <cstdio>\n#include <vector>', 1)

needle = """    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }"""
block = r"""
    // Download a normal ZIP release bundle, extract its STORE-only PKG entry,
    // verify SHA-256 and ZIP CRC, then submit the extracted PKG to the existing
    // PackageInstaller. No archive or package is kept after the task completes.
    if (ui.updateDownloadRequest) {
        ui.updateDownloadRequest = false;
        if (!ui.updateAvailable || ui.updateAssetURL.empty() || updateInstallQueued_) {
            ui.updateStatus = updateInstallQueued_ ? "An update is already installing." : "Check for an update first.";
        } else {
            const std::string dir = data_ + "/updates";
            if (mkdir(dir.c_str(), 0777) != 0 && errno != EEXIST) {
                ui.updateStatus = "Cannot create the temporary update folder.";
            } else {
                updateZipPath_ = dir + "/PKG-Store-PS4.zip";
                updatePkgPath_ = dir + "/PKG-Store-PS4.pkg";
                const std::string sumsURL = "https://github.com/Plutana-eng-hash/PKG_STORE/releases/latest/download/SHA256SUMS.txt";
                std::string sums, expected;
                if (!portalSocketFetch(sumsURL, sums, 4096, "https://github.com/")) {
                    ui.updateStatus = "Could not fetch the update checksum.";
                } else {
                    const std::string filename = "PKG-Store-PS4.pkg";
                    const size_t nameAt = sums.find(filename);
                    if (nameAt != std::string::npos) {
                        size_t line = sums.rfind('
', nameAt);
                        line = line == std::string::npos ? 0 : line + 1;
                        size_t end = sums.find_first_of(" 	", line);
                        if (end != std::string::npos && end - line == 64) expected = sums.substr(line, 64);
                    }
                    if (expected.size() != 64) {
                        ui.updateStatus = "Release checksum does not contain the expected PKG.";
                    } else {
                        int zipFd = -1;
                        PortalStream stream;
                        stream.begin = [&](uint64_t start, uint64_t) {
                            if (start != 0) return false;
                            zipFd = open(updateZipPath_.c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
                            return zipFd >= 0;
                        };
                        stream.write = [&](const unsigned char* bytes, size_t size) {
                            size_t done = 0;
                            while (done < size) {
                                ssize_t n = write(zipFd, bytes + done, size - done);
                                if (n < 0 && errno == EINTR) continue;
                                if (n <= 0) return false;
                                done += static_cast<size_t>(n);
                            }
                            return true;
                        };
                        stream.stopped = [] { return false; };
                        std::string why;
                        ui.updateStatus = "Downloading update ZIP…";
                        const bool downloaded = portalSocketDownload(ui.updateAssetURL, stream, why);
                        if (zipFd >= 0) close(zipFd);
                        if (!downloaded) {
                            ui.updateStatus = "ZIP download failed: " + why;
                            unlink(updateZipPath_.c_str());
                        } else {
                            int in = open(updateZipPath_.c_str(), O_RDONLY);
                            int out = -1;
                            bool extracted = false;
                            br_sha256_context sha;
                            br_sha256_init(&sha);
                            uint32_t crc = 0xffffffffu;
                            auto le16 = [](const unsigned char* p) -> uint16_t { return uint16_t(p[0]) | (uint16_t(p[1]) << 8); };
                            auto le32 = [](const unsigned char* p) -> uint32_t { return uint32_t(p[0]) | (uint32_t(p[1]) << 8) | (uint32_t(p[2]) << 16) | (uint32_t(p[3]) << 24); };
                            auto crcUpdate = [](uint32_t value, const unsigned char* data, size_t size) {
                                for (size_t i = 0; i < size; ++i) {
                                    value ^= data[i];
                                    for (int bit = 0; bit < 8; ++bit) value = (value >> 1) ^ (0xedb88320u & (0u - (value & 1u)));
                                }
                                return value;
                            };
                            struct stat zipStat {};
                            bool zipOK = in >= 0 && fstat(in, &zipStat) == 0 && zipStat.st_size >= 30;
                            uint64_t pos = 0;
                            while (zipOK && pos + 30 <= static_cast<uint64_t>(zipStat.st_size)) {
                                unsigned char h[30];
                                if (pread(in, h, sizeof h, static_cast<off_t>(pos)) != static_cast<ssize_t>(sizeof h)) { zipOK = false; break; }
                                if (le32(h) != 0x04034b50u) break; // central directory
                                const uint16_t flags = le16(h + 6), method = le16(h + 8), nameLen = le16(h + 26), extraLen = le16(h + 28);
                                const uint32_t expectedCrc = le32(h + 14), compressed = le32(h + 18), plain = le32(h + 22);
                                if ((flags & 0x0009u) || method != 0 || compressed != plain || pos + 30u + nameLen + extraLen + compressed > static_cast<uint64_t>(zipStat.st_size)) { zipOK = false; break; }
                                char name[256] = {};
                                if (!nameLen || nameLen >= sizeof name || pread(in, name, nameLen, static_cast<off_t>(pos + 30)) != nameLen) { zipOK = false; break; }
                                const uint64_t dataAt = pos + 30u + nameLen + extraLen;
                                if (std::string(name, nameLen) == "PKG-Store-PS4.pkg") {
                                    out = open(updatePkgPath_.c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
                                    if (out < 0) { zipOK = false; break; }
                                    unsigned char buf[128 * 1024];
                                    uint64_t done = 0;
                                    while (done < plain) {
                                        size_t want = static_cast<size_t>(std::min<uint64_t>(sizeof buf, plain - done));
                                        ssize_t n = pread(in, buf, want, static_cast<off_t>(dataAt + done));
                                        if (n <= 0) { zipOK = false; break; }
                                        size_t written = 0;
                                        while (written < static_cast<size_t>(n)) {
                                            ssize_t w = write(out, buf + written, static_cast<size_t>(n) - written);
                                            if (w < 0 && errno == EINTR) continue;
                                            if (w <= 0) { zipOK = false; break; }
                                            written += static_cast<size_t>(w);
                                        }
                                        if (!zipOK) break;
                                        br_sha256_update(&sha, buf, static_cast<size_t>(n));
                                        crc = crcUpdate(crc, buf, static_cast<size_t>(n));
                                        done += static_cast<uint64_t>(n);
                                    }
                                    extracted = zipOK && done == plain && ((crc ^ 0xffffffffu) == expectedCrc);
                                    break;
                                }
                                pos = dataAt + compressed;
                            }
                            if (out >= 0) close(out);
                            if (in >= 0) close(in);
                            if (extracted) {
                                unsigned char digest[32]; char actual[65];
                                static const char hex[] = "0123456789abcdef";
                                br_sha256_out(&sha, digest);
                                for (int i = 0; i < 32; ++i) { actual[i * 2] = hex[digest[i] >> 4]; actual[i * 2 + 1] = hex[digest[i] & 15]; }
                                actual[64] = 0;
                                if (expected != actual) {
                                    ui.updateStatus = "PKG checksum failed; update was not installed.";
                                    extracted = false;
                                }
                            } else {
                                ui.updateStatus = "ZIP is invalid or does not contain a supported stored PKG entry.";
                            }
                            unlink(updateZipPath_.c_str());
                            if (extracted) {
                                InstallPackage pkg;
                                if (!inspectPackage(updatePkgPath_, pkg, why)) {
                                    ui.updateStatus = "Extracted file is not a valid PS4 PKG: " + why;
                                    unlink(updatePkgPath_.c_str());
                                } else if (!installer_->start()) {
                                    ui.updateStatus = "PS4 installer service could not start.";
                                    unlink(updatePkgPath_.c_str());
                                } else {
                                    installer_->submit(updatePkgPath_);
                                    updateInstallQueued_ = true;
                                    nextUpdateInstallPoll_ = 0;
                                    ui.updateStatus = "Verified update extracted. Handed to the PS4 installer…";
                                }
                            } else {
                                unlink(updatePkgPath_.c_str());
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
                    ui.updateStatus = "Update installed. Temporary ZIP and PKG deleted; reopen PKG-Store.";
                    updateInstallQueued_ = false;
                    updatePkgPath_.clear();
                    updateZipPath_.clear();
                } else if (task.state == InstallState::Error || task.state == InstallState::Unavailable) {
                    unlink(updatePkgPath_.c_str());
                    ui.updateStatus = "Update installation failed: " + task.note + ". Temporary files deleted.";
                    updateInstallQueued_ = false;
                    updatePkgPath_.clear();
                    updateZipPath_.clear();
                } else {
                    ui.updateStatus = installStatusText(task);
                }
                break;
            }
        }
    }
"""
if needle not in s:
    raise SystemExit("Missing refresh request handler for ZIP updater")
s = s.replace(needle, needle + block, 1)
p.write_text(s, encoding="utf-8", newline="\n")
