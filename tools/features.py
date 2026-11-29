#!/usr/bin/env python3
"""PKG-Store preferences, adaptive discovery grid and GitHub release checker."""
from pathlib import Path
import os
import re
import sys
root=Path(sys.argv[1]).resolve()

def rep(rel, old, new, label):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing feature patch anchor: "+label)
    p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
    print("Applied",label)

# Persistent grid-size preference and update-check state.
rep("src/ui/StoreState.h",
"""    SETTING_REFRESH,
    SETTING_AUTO_INSTALL,
    SETTING_CLEAR_NOTIFICATIONS,
    SETTING_COUNT""",
"""    SETTING_REFRESH,
    SETTING_AUTO_INSTALL,
    SETTING_CLEAR_NOTIFICATIONS,
    SETTING_GRID_SIZE,
    SETTING_UPDATES,
    SETTING_COUNT""","settings enum")
rep("src/ui/StoreState.h",
"""    int selected = 0, tab = 0, sort = 0, key = 0;""",
"""    int selected = 0, tab = 0, sort = 0, key = 0;
    int gridSize = 1;
    bool updateScreen = false, updateCheckRequest = false, updateChecked = false, updateAvailable = false;
    std::string updateVersion, updateAssetURL, updateChecksumURL, updateReleaseURL, updateStatus = "Not checked yet";
    static constexpr const char* kStoreVersion = "v0.1.4";
    int gridColumns() const { return gridSize == 0 ? 6 : gridSize == 2 ? 4 : 5; }
    int gridPage() const { return gridColumns() * 2; }""","grid/update state")

version = os.environ.get("STORE_VERSION", "v0.1.4")
if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:[-.][A-Za-z0-9.-]+)?", version):
    raise SystemExit("STORE_VERSION must be vMAJOR.MINOR.PATCH")
p = root / "src/ui/StoreState.h"
s = p.read_text(encoding="utf-8")
s = s.replace('static constexpr const char* kStoreVersion = "v0.1.4";',
              'static constexpr const char* kStoreVersion = "' + version + '";', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("Embedded store version", version)
rep("src/ui/StoreState.h",
"""                if (name == "auto-install") autoInstall = value != 0;""",
"""                if (name == "auto-install") autoInstall = value != 0;
                if (name == "grid-size") gridSize = std::max(0, std::min(2, value));""","load grid preference")
rep("src/ui/StoreState.h",
"""                                 "\\nauto-install=" + (autoInstall ? "1" : "0") + "\\n";""",
"""                                 "\\nauto-install=" + (autoInstall ? "1" : "0") + "\\ngrid-size=" + std::to_string(gridSize) + "\\n";""","save grid preference")
rep("src/ui/StoreState.h",
"""versionPicker || libraryDeleteConfirm ||
               sourcePicker || keyboard;""",
"""versionPicker || libraryDeleteConfirm || updateScreen ||
               sourcePicker || keyboard;""","update screen dialog state")
rep("src/ui/StoreState.h",
"""        if (settings) {
            if (a == BACK || a == SETTINGS) {""",
"""        if (updateScreen) {
            if (a == BACK || a == SETTINGS) { updateScreen = false; return; }
            if (a == CONFIRM) updateCheckRequest = true;
            return;
        }
        if (settings) {
            if (a == BACK || a == SETTINGS) {""","update screen controls")
rep("src/ui/StoreState.h",
"""                case SETTING_CLEAR_NOTIFICATIONS:
                    clearInstallNotifications();
                    break;""",
"""                case SETTING_CLEAR_NOTIFICATIONS:
                    clearInstallNotifications();
                    break;
                case SETTING_GRID_SIZE:
                    gridSize = (gridSize + 1) % 3;
                    saveSettings();
                    notice = "Grid size saved.";
                    break;
                case SETTING_UPDATES:
                    updateScreen = true;
                    updateCheckRequest = true;
                    updateChecked = false;
                    updateStatus = "Checking GitHub Releases…";
                    break;""","settings actions")
rep("src/ui/StoreState.h",
"""if (a == UP) selected = std::max(0, selected - kGridColumns);
        if (a == DOWN) selected = std::min(count - 1, selected + kGridColumns);
        if (a == PAGE_PREV && selected >= kGridPage) selected -= kGridPage;
        if (a == PAGE_NEXT && selected / kGridPage < (count - 1) / kGridPage) selected = std::min(count - 1, selected + kGridPage);""",
"""if (a == UP) selected = std::max(0, selected - gridColumns());
        if (a == DOWN) selected = std::min(count - 1, selected + gridColumns());
        if (a == PAGE_PREV && selected >= gridPage()) selected -= gridPage();
        if (a == PAGE_NEXT && selected / gridPage() < (count - 1) / gridPage()) selected = std::min(count - 1, selected + gridPage());""","grid navigation")
rep("src/ui/StoreState.h",
"""        dirty = true;
        notice.clear();""",
"""        dirty = true;
        notice.clear();
        // Handle adaptive page jumps before any screen-specific input branches.
        // The selected grid size is 10/12/8, so never use the legacy 12-item jump.
        if (!dialogOpen() && tab != TAB_DOWNLOADS && tab != TAB_LIBRARY &&
            (a == PAGE_PREV || a == PAGE_NEXT)) {
            const int count = static_cast<int>(visible.size());
            if (count > 0) {
                if (a == PAGE_PREV && selected >= gridPage()) selected -= gridPage();
                if (a == PAGE_NEXT && selected / gridPage() < (count - 1) / gridPage())
                    selected = std::min(count - 1, selected + gridPage());
            }
            return;
        }
        // Open the selected game before any tab-specific branch can consume Cross.
        if (a == CONFIRM && !dialogOpen() && tab != TAB_DOWNLOADS && tab != TAB_LIBRARY &&
            !detail && current()) {
            detail = true;
            variantSelected = 0;
            versionConfirmed = false;
            const auto* group = currentGroup();
            detailFocus = group && group->size() > 1 ? DetailFocus::Version : DetailFocus::Download;
            if (const auto* game = current()) setGameMedia(game->id, 0, "");
            return;
        }""","early adaptive page navigation")


# Use the selected column count and calculate matching cover geometry.
p=root/"src/ui/StoreView.cpp"
s=p.read_text(encoding="utf-8")
a=s.find("void StoreView::drawGrid(StoreState& s)")
b=s.find("\nvoid StoreView::drawCard",a)
if a<0 or b<0: raise SystemExit("Missing drawGrid function")
f=s[a:b]
f=f.replace("    const int count = static_cast<int>(s.visible.size());","""    const int gridColumns = s.gridColumns();
    const int gridRows = 2;
    const float gridGap = 24.0f;
    const float cardW = (kScreenW - 2.0f * kSafeX - gridGap * (gridColumns - 1)) / gridColumns;
    const float cardH = std::min(246.0f, cardW * 0.848f);
    const float cardPitchY = cardH + 36.0f;
    const float gridHeight = (gridRows - 1) * cardPitchY + cardH;
    const int count = static_cast<int>(s.visible.size());""")
pairs=[
("s.selected / kGridColumns","s.selected / gridColumns"),
("(count + kGridColumns - 1) / kGridColumns","(count + gridColumns - 1) / gridColumns"),
("(row / kGridRows) * kGridRows","(row / gridRows) * gridRows"),
("firstRow + kGridRows + 2","firstRow + gridRows + 2"),
("gridTopRow_ * kGridColumns","gridTopRow_ * gridColumns"),
("place < kGridColumns * kGridRows","place < gridColumns * gridRows"),
("column < kGridColumns","column < gridColumns"),
("gridRow * kGridColumns + column","gridRow * gridColumns + column"),
("kCardW + kCardGapX","cardW + gridGap"),
(", kCardW, kCardH);",", cardW, cardH);"),
("rows > kGridRows","rows > gridRows"),
("kGridTop, 4.0f, kGridHeight","kGridTop, 4.0f, gridHeight"),
("track.h * kGridRows / static_cast<float>(rows)","track.h * gridRows / static_cast<float>(rows)"),
("rows - kGridRows","rows - gridRows")]
for old,new in pairs: f=f.replace(old,new)
f=f.replace("const auto turn = [windowStart](int index)", "const auto turn = [windowStart, gridColumns, gridRows](int index)")
p.write_text(s[:a]+f+s[b:],encoding="utf-8",newline="\n")
s=p.read_text(encoding="utf-8")
s=s.replace("StoreState::kGridPage - 1) / StoreState::kGridPage","s.gridPage() - 1) / s.gridPage()")
s=s.replace("s.selected / StoreState::kGridPage + 1","s.selected / s.gridPage() + 1")
# Update screen and the two additional settings rows.
rep("src/ui/StoreView.cpp",
"""const Rect frame = dialog(1160, 900, tr("Settings"));""",
"""const Rect frame = dialog(1160, 900, s.updateScreen ? tr("PKG-Store updates") : tr("Settings"));""","settings/update panel title")
rep("src/ui/StoreView.cpp",
"""    const std::string rows[SETTING_COUNT][2] = {""",
"""    if (s.updateScreen) {
        r_.text("Installed version", x, frame.y + 150, kFontLabel, kMuted);
        r_.text(StoreState::kStoreVersion, x, frame.y + 190, 34, kText);
        r_.text("Latest release", x, frame.y + 260, kFontLabel, kMuted);
        r_.text(s.updateVersion.empty() ? "Not available" : s.updateVersion, x, frame.y + 300, 34, kAccentBright);
        r_.textLines(s.updateStatus, x, frame.y + 370, kFontBody, kText, width, 3);
        if (s.updateAvailable) {
            r_.textLines("The verified package will be saved to /data/pkg for GoldHEN Package Installer.", x, frame.y + 470, kFontSmall, kMuted, width, 3);
            r_.textLines(s.updateAssetURL, x, frame.y + 550, kFontSmall, kAccentBright, width, 3);
        }
        dialogHints(frame, {{{Key::Cross}, tr(s.updateAvailable ? "Download to GoldHEN" : "Check for update")}, {{Key::Circle}, tr("Back")}});
        return;
    }
    const char* gridLabel = s.gridSize == 0 ? "Compact · 6 columns" : s.gridSize == 2 ? "Large covers · 4 columns" : "Balanced · 5 columns";
    const std::string rows[SETTING_COUNT][2] = {""","update screen content")
rep("src/ui/StoreView.cpp",
"""        { tr("Clear installed notifications"), std::to_string(s.installedNotifications.size()) + " saved" },
    };""",
"""        { tr("Clear installed notifications"), std::to_string(s.installedNotifications.size()) + " saved" },
        { tr("Grid size"), tr(gridLabel) },
        { tr("Check for updates"), tr(s.updateChecked ? s.updateStatus : "Press to check GitHub Releases") },
    };""","settings rows")
rep("src/ui/StoreView.cpp",
"""frame.y + 112.0f + static_cast<float>(i) * 72.0f, width, 60.0f""",
"""frame.y + 112.0f + static_cast<float>(i) * 68.0f, width, 56.0f""","settings row spacing")
rep("src/ui/StoreView.cpp",
"""s.settingsSelected == SETTING_CLEAR_NOTIFICATIONS ? tr("Clear history")""",
"""s.settingsSelected == SETTING_CLEAR_NOTIFICATIONS ? tr("Clear history")
                                           : s.settingsSelected == SETTING_UPDATES ? tr("Check for updates")
                                           : s.settingsSelected == SETTING_GRID_SIZE ? tr("Change layout")""","settings hints")

# Check GitHub Releases using the app's existing PS4 HTTPS helper. This does not
# download or install a package, and does not publish releases.
p=root/"src/app/Application.cpp"; s=p.read_text(encoding="utf-8")
anchor = '#include "network_ps4.h"'
if anchor not in s:
    raise SystemExit("Missing PS4 network include")
needle="""    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }"""
if needle not in s: raise SystemExit("Missing catalogue refresh request handler")
if '#include "../json_lite.h"' not in s:
    s = s.replace(anchor, anchor + '\n#include "../json_lite.h"', 1)

needle = """    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }"""
if needle not in s:
    raise SystemExit("Missing catalogue refresh request handler")
insert = needle + r"""
    if (ui.updateCheckRequest) {
        ui.updateCheckRequest = false;
        std::string body;
        const std::string endpoint = "https://api.github.com/repos/Plutana-eng-hash/PKG_STORE/releases?per_page=100";
        if (!portalNetworkFetch(endpoint, body, 1024 * 1024, "https://github.com/")) {
            ui.updateStatus = "GitHub could not be reached. Check the PS4 connection and retry.";
            ui.updateChecked = true;
            ui.updateAvailable = false;
        } else {
            const json::Value releases = json::parse(body);
            if (!releases.isArray()) {
                ui.updateStatus = "GitHub returned an invalid release response. Retry in a moment.";
                ui.updateChecked = true;
                ui.updateAvailable = false;
            } else {
                auto versionValue = [](const std::string& value) -> uint64_t {
                    uint64_t result = 0, part = 0;
                    bool digitSeen = false;
                    for (char ch : value) {
                        if (ch >= '0' && ch <= '9') {
                            part = std::min<uint64_t>(999, part * 10 + uint64_t(ch - '0'));
                            digitSeen = true;
                        } else if (ch == '.' && digitSeen) {
                            result = result * 1000 + part;
                            part = 0;
                            digitSeen = false;
                        } else if (ch == '-' || ch == '+') break;
                    }
                    return result * 1000 + part;
                };
                uint64_t bestVersion = 0;
                ui.updateVersion.clear();
                ui.updateReleaseURL.clear();
                ui.updateAssetURL.clear();
                ui.updateChecksumURL.clear();
                for (const auto& release : releases.items) {
                    if (release["draft"].truthy() || release["prerelease"].truthy()) continue;
                    const std::string tag = release["tag_name"].str();
                    const uint64_t numericVersion = versionValue(tag);
                    if (tag.empty() || numericVersion < bestVersion) continue;
                    const auto& assets = release["assets"];
                    if (!assets.isArray()) continue;
                    std::string pkgURL, checksumURL;
                    for (const auto& asset : assets.items) {
                        const std::string name = asset["name"].str();
                        const std::string url = asset["browser_download_url"].str();
                        if (name == "PKG-Store-PS4.pkg") pkgURL = url;
                        else if (name == "SHA256SUMS.txt") checksumURL = url;
                    }
                    if (pkgURL.empty() || checksumURL.empty() || numericVersion < bestVersion) continue;
                    bestVersion = numericVersion;
                    ui.updateVersion = tag;
                    ui.updateReleaseURL = release["html_url"].str();
                    ui.updateAssetURL = pkgURL;
                    ui.updateChecksumURL = checksumURL;
                }
                ui.updateChecked = true;
                ui.updateAvailable = !ui.updateVersion.empty() &&
                    bestVersion > versionValue(StoreState::kStoreVersion);
                if (ui.updateVersion.empty()) {
                    ui.updateStatus = "No published release has both the PS4 PKG and matching checksum file.";
                    ui.updateAvailable = false;
                } else if (ui.updateAvailable) {
                    ui.updateStatus = "Update available: " + ui.updateVersion + ". Press X to download and verify it.";
                } else {
                    ui.updateStatus = "No newer release. Installed version " + std::string(StoreState::kStoreVersion) + " is ahead of latest tag " + ui.updateVersion + ".";
                }
            }
        }
    }
"""

p.write_text(s.replace(needle,insert,1),encoding="utf-8",newline="\n")
print("Added saved grid layouts and live GitHub release checking.")

# The release checker is informational only. Do not patch an unverified installer API.
