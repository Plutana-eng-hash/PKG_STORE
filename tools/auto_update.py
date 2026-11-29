#!/usr/bin/env python3
"""Download a verified PS4 update into GoldHEN's internal PKG folder."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()


def replace_once(rel, old, new, label):
    path = root / rel
    source = path.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit("Missing GoldHEN updater patch anchor: " + label)
    path.write_text(source.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)


replace_once(
    "src/ui/StoreState.h",
    "    bool updateScreen = false, updateCheckRequest = false, updateChecked = false, updateAvailable = false;",
    "    bool updateScreen = false, updateCheckRequest = false, updateDownloadRequest = false, updateChecked = false, updateAvailable = false;",
    "GoldHEN update download request state",
)

replace_once(
    "src/ui/StoreState.h",
    "            if (a == CONFIRM) updateCheckRequest = true;",
    """            if (a == CONFIRM) {
                if (updateAvailable) updateDownloadRequest = true;
                else updateCheckRequest = true;
            }""",
    "download update when a release is available",
)

app = root / "src/app/Application.cpp"
source = app.read_text(encoding="utf-8")
network_include = '#include "network_ps4.h"'
if network_include not in source:
    raise SystemExit("Missing PS4 network include")
if '#include "network_bypass.h"' not in source:
    source = source.replace(network_include, network_include + '\n#include "network_bypass.h"\n#include <bearssl.h>', 1)

refresh = """    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }"""
if refresh not in source:
    raise SystemExit("Missing catalogue refresh handler")

block = r"""
    // Save a verified update in GoldHEN's HDD package source. GoldHEN's
    // Package Installer scans /data/pkg (not /data/GoldHEN/packages).
    if (ui.updateDownloadRequest) {
        ui.updateDownloadRequest = false;
        if (!ui.updateAvailable || ui.updateAssetURL.empty()) {
            ui.updateStatus = "Check for an update first.";
        } else {
            const std::string packageDirectory = "/data/pkg";
            if (mkdir(packageDirectory.c_str(), 0777) != 0 && errno != EEXIST) {
                ui.updateStatus = "Cannot create GoldHEN's /data/pkg folder (errno " + std::to_string(errno) + ").";
            } else {
                struct stat directoryInfo;
                if (stat(packageDirectory.c_str(), &directoryInfo) != 0 || !S_ISDIR(directoryInfo.st_mode)) {
                    ui.updateStatus = "GoldHEN's /data/pkg path is not a writable directory.";
                } else {
                    const std::string packagePath = packageDirectory + "/PKG-Store-PS4.pkg";
                    std::string checksumText, expected;
                    if (!portalSocketFetch(ui.updateChecksumURL, checksumText, 4096, "https://github.com/")) {
                        ui.updateStatus = "Could not download the release checksum. Check the PS4 connection.";
                    } else {
                        const std::string filename = "PKG-Store-PS4.pkg";
                        const size_t nameAt = checksumText.find(filename);
                        if (nameAt != std::string::npos) {
                            size_t lineStart = checksumText.rfind('\n', nameAt);
                            lineStart = lineStart == std::string::npos ? 0 : lineStart + 1;
                            const size_t hashEnd = checksumText.find_first_of(" \t", lineStart);
                            if (hashEnd != std::string::npos && hashEnd - lineStart == 64)
                                expected = checksumText.substr(lineStart, 64);
                        }
                        if (expected.size() != 64) {
                            ui.updateStatus = "The release checksum file is missing the PKG-Store-PS4.pkg entry.";
                        } else {
                            int fd = -1;
                            br_sha256_context sha;
                            br_sha256_init(&sha);
                            PortalStream stream;
                            stream.begin = [&](uint64_t start, uint64_t) {
                                if (start != 0) return false;
                                fd = open(packagePath.c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0666);
                                return fd >= 0;
                            };
                            stream.write = [&](const unsigned char* bytes, size_t size) {
                                size_t done = 0;
                                while (done < size) {
                                    const ssize_t written = write(fd, bytes + done, size - done);
                                    if (written < 0 && errno == EINTR) continue;
                                    if (written <= 0) return false;
                                    br_sha256_update(&sha, bytes + done, static_cast<size_t>(written));
                                    done += static_cast<size_t>(written);
                                }
                                return true;
                            };
                            stream.stopped = [] { return false; };
                            std::string why;
                            ui.updateStatus = "Downloading update into GoldHEN's /data/pkg folder…";
                            const bool downloaded = portalSocketDownload(ui.updateAssetURL, stream, why);
                            if (fd >= 0) close(fd);
                            if (!downloaded) {
                                unlink(packagePath.c_str());
                                ui.updateStatus = "Update download failed: " + why;
                            } else {
                                unsigned char digest[32];
                                char actual[65];
                                static const char hex[] = "0123456789abcdef";
                                br_sha256_out(&sha, digest);
                                for (int i = 0; i < 32; ++i) {
                                    actual[i * 2] = hex[digest[i] >> 4];
                                    actual[i * 2 + 1] = hex[digest[i] & 15];
                                }
                                actual[64] = 0;
                                if (expected != actual) {
                                    unlink(packagePath.c_str());
                                    ui.updateStatus = "Checksum mismatch. The incomplete or altered PKG was deleted.";
                                } else {
                                    unsigned char magic[4] = {};
                                    const int verifyFd = open(packagePath.c_str(), O_RDONLY);
                                    const ssize_t magicBytes = verifyFd >= 0 ? read(verifyFd, magic, sizeof magic) : -1;
                                    if (verifyFd >= 0) close(verifyFd);
                                    if (magicBytes != 4 || magic[0] != 0x7f || magic[1] != 'C' ||
                                        magic[2] != 'N' || magic[3] != 'T') {
                                        unlink(packagePath.c_str());
                                        ui.updateStatus = "Downloaded file is not a valid PS4 PKG. It was deleted.";
                                    } else {
                                        ui.updateStatus =
                                            "Verified update saved to /data/pkg/PKG-Store-PS4.pkg. "
                                            "Open GoldHEN > Debug Settings > Package Installer, set Package Source "
                                            "to HDD or All, then select PKG-Store-PS4.pkg. Delete the PKG after "
                                            "installation to free storage.";
                                        ui.notice = "Update ready in GoldHEN Package Installer.";
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
"""
source = source.replace(refresh, refresh + block, 1)
app.write_text(source, encoding="utf-8", newline="\n")
print("Updater now verifies the raw PS4 PKG and saves it to /data/pkg for GoldHEN Package Installer; it no longer attempts in-app installation.")
