#!/usr/bin/env python3
"""PKG-Store preferences, adaptive discovery grid and GitHub release checker."""
from pathlib import Path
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
            r_.textLines("A newer PKG-Store package is attached to the latest approved GitHub Release.", x, frame.y + 470, kFontSmall, kMuted, width, 3);
            r_.textLines(s.updateAssetURL, x, frame.y + 550, kFontSmall, kAccentBright, width, 3);
        }
        dialogHints(frame, {{{Key::Cross}, tr(s.updateAvailable ? "Install update" : "Check for update")}, {{Key::Circle}, tr("Back")}});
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
needle="""    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }"""
if needle not in s: raise SystemExit("Missing catalogue refresh request handler")
insert=needle+"""
    if (ui.updateCheckRequest) {
        ui.updateCheckRequest = false;
        std::string body;
        const std::string endpoint = "https://api.github.com/repos/Plutana-eng-hash/PKG_STORE/releases?per_page=100";
        if (!portalNetworkFetch(endpoint, body, 1024 * 1024, "https://github.com/")) {
            ui.updateStatus = "Could not reach GitHub Releases. Check the PS4 network and try again.";
            ui.updateChecked = true;
            ui.updateAvailable = false;
        } else {
            auto field = [&](const std::string& source, const std::string& key, size_t from) -> std::string {
                const std::string token = std::string(1, '"') + key + '"';
                size_t p = source.find(token, from);
                if (p == std::string::npos) return {};
                p = source.find(':', p + token.size());
                if (p == std::string::npos) return {};
                p = source.find('"', p + 1);
                if (p == std::string::npos) return {};
                size_t e = source.find('"', p + 1);
                if (e == std::string::npos) return {};
                return source.substr(p + 1, e - p - 1);
            };
            // Walk releases until finding the exact raw PKG asset. This
            // avoids false "missing" reports when the newest release is a
            // draft/test release or has not had its package attached yet.
            ui.updateVersion.clear();
            ui.updateReleaseURL.clear();
            ui.updateAssetURL.clear();
            ui.updateChecksumURL.clear();
            size_t assetsAt = 0;
            while ((assetsAt = body.find("\\"assets\\"", assetsAt)) != std::string::npos) {
                const size_t arrayStart = body.find('[', assetsAt);
                const size_t arrayEnd = arrayStart == std::string::npos ? std::string::npos : body.find(']', arrayStart);
                if (arrayEnd == std::string::npos) break;
                const std::string assets = body.substr(arrayStart, arrayEnd - arrayStart + 1);
                size_t nameAt = 0;
                while ((nameAt = assets.find("\\"name\\"", nameAt)) != std::string::npos) {
                    if (field(assets, "name", nameAt) == "PKG-Store-PS4.pkg") {
                        const std::string url = field(assets, "browser_download_url", nameAt);
                        if (!url.empty()) {
                            const size_t tagAt = body.rfind("\\"tag_name\\"", assetsAt);
                            ui.updateVersion = field(body, "tag_name", tagAt == std::string::npos ? 0 : tagAt);
                            ui.updateReleaseURL = field(body, "html_url", tagAt == std::string::npos ? 0 : tagAt);
                            ui.updateAssetURL = url;
                            size_t checksumAt = 0;
                            while ((checksumAt = assets.find("\\"name\\"", checksumAt)) != std::string::npos) {
                                if (field(assets, "name", checksumAt) == "SHA256SUMS.txt") {
                                    ui.updateChecksumURL = field(assets, "browser_download_url", checksumAt);
                                    break;
                                }
                                checksumAt += 6;
                            }
                            break;
                        }
                    }
                    nameAt += 6;
                }
                if (!ui.updateAssetURL.empty()) break;
                assetsAt = arrayEnd + 1;
            }
            auto versionValue = [](const std::string& value) -> uint64_t {
                uint64_t result = 0, part = 0;
                bool digitSeen = false;
                for (char ch : value) {
                    if (ch >= '0' && ch <= '9') { part = std::min<uint64_t>(999, part * 10 + uint64_t(ch - '0')); digitSeen = true; }
                    else if (ch == '.' && digitSeen) { result = result * 1000 + part; part = 0; digitSeen = false; }
                    else if (ch == '-' || ch == '+') break;
                }
                return result * 1000 + part;
            };
            ui.updateChecked = true;
            ui.updateAvailable = !ui.updateVersion.empty() &&
                                  versionValue(ui.updateVersion) > versionValue(StoreState::kStoreVersion) &&
                                  !ui.updateAssetURL.empty() && !ui.updateChecksumURL.empty();
            if (body.find("\\"message\\": \\"Not Found\\"") != std::string::npos || ui.updateVersion.empty()) {
                ui.updateStatus = "No published release yet. Test builds are not update releases.";
                ui.updateAvailable = false;
            } else if (ui.updateAssetURL.empty() || ui.updateChecksumURL.empty()) {
                ui.updateStatus = "Release found, but its PKG or matching SHA256SUMS.txt asset is missing.";
                ui.updateAvailable = false;
            } else if (ui.updateAvailable) {
                ui.updateStatus = "Update available: " + ui.updateVersion + ". Review the release before installing.";
            } else {
                ui.updateStatus = "PKG-Store is up to date (" + std::string(StoreState::kStoreVersion) + ").";
            }
        }
    }
"""
p.write_text(s.replace(needle,insert,1),encoding="utf-8",newline="\n")
print("Added saved grid layouts and live GitHub release checking.")

# The release checker is informational only. Do not patch an unverified installer API.
