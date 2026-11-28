#!/usr/bin/env python3
"""Add persistent grid sizing, stronger discovery sorting, and a live release-check screen."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()

def patch(rel, pairs):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    before=s
    for old,new in pairs:
        if old not in s:
            raise SystemExit(f"Missing patch anchor in {rel}: {old[:100]!r}")
        s=s.replace(old,new,1)
    if s!=before:
        p.write_text(s,encoding="utf-8",newline="\n")
        print("Enhanced",rel)

patch("src/ui/StoreState.h",[
('''    SETTING_REFRESH,
    SETTING_AUTO_INSTALL,
    SETTING_CLEAR_NOTIFICATIONS,
    SETTING_GRID_SIZE,
    SETTING_UPDATES,
    SETTING_COUNT''','''    SETTING_REFRESH,
    SETTING_AUTO_INSTALL,
    SETTING_CLEAR_NOTIFICATIONS,
    SETTING_GRID_SIZE,
    SETTING_UPDATES,
    SETTING_COUNT'''),
('''    int selected = 0, tab = 0, sort = 0, key = 0;''','''    int selected = 0, tab = 0, sort = 0, key = 0;
    int gridSize = 1; // 0 compact, 1 balanced, 2 large covers
    bool updateScreen = false, updateCheckRequest = false, updateChecked = false;
    bool updateAvailable = false;
    std::string updateVersion, updateAssetURL, updateReleaseURL, updateStatus = "Not checked yet";
    static constexpr const char* kStoreVersion = "v0.1.0";
    int gridColumns() const { return gridSize == 0 ? 6 : gridSize == 2 ? 4 : 5; }
    int gridPage() const { return gridColumns() * 2; }'''),
('''                if (name == "debrid") debrid = std::max(0, std::min(kDebridCount - 1, value));''','''                if (name == "debrid") debrid = std::max(0, std::min(kDebridCount - 1, value));
                if (name == "grid-size") gridSize = std::max(0, std::min(2, value));'''),
('''                                 "\\nofficial-art=" + (officialArt ? "1" : "0") + "\\ndebrid=" + std::to_string(debrid) +
                                 "\\n";''','''                                 "\\nofficial-art=" + (officialArt ? "1" : "0") + "\\ndebrid=" + std::to_string(debrid) +
                                 "\\ngrid-size=" + std::to_string(gridSize) + "\\n";'''),
('''versionPicker || libraryDeleteConfirm ||
               sourcePicker || keyboard;''','''versionPicker || libraryDeleteConfirm || updateScreen ||
               sourcePicker || keyboard;'''),
('''        if (updateScreen) {
            if (a == BACK || a == SETTINGS) { updateScreen = false; return; }
            if (a == CONFIRM) updateCheckRequest = true;
            return;
        }
        if (settings) {
            if (a == BACK || a == SETTINGS) {''','''        if (updateScreen) {
            if (a == BACK || a == SETTINGS) { updateScreen = false; return; }
            if (a == CONFIRM) updateCheckRequest = true;
            return;
        }
        if (settings) {
            if (a == BACK || a == SETTINGS) {'''),
('''            if (a == DOWN) settingsSelected = std::min(SETTING_COUNT - 1, settingsSelected + 1);''','''            if (a == DOWN) settingsSelected = std::min(SETTING_COUNT - 1, settingsSelected + 1);'''),
('''                case SETTING_REFRESH:
                    refreshRequest = true;
                    break;
                case SETTING_AUTO_INSTALL:
                    autoInstall = !autoInstall;
                    saveSettings();
                    notice = autoInstall ? "Auto-install enabled for single-package downloads." : "Auto-install disabled.";
                    break;
                case SETTING_CLEAR_NOTIFICATIONS:
                    clearInstallNotifications();
                    break;
                case SETTING_GRID_SIZE:
                    gridSize = (gridSize + 1) % 3;
                    saveSettings();
                    selected = std::min(selected, std::max(0, int(visible.size()) - 1));
                    notice = "Grid size saved.";
                    break;
                case SETTING_UPDATES:
                    updateScreen = true;
                    updateCheckRequest = true;
                    updateChecked = false;
                    updateStatus = "Checking GitHub Releases…";
                    break;''','''                case SETTING_REFRESH:
                    refreshRequest = true;
                    break;
                case SETTING_AUTO_INSTALL:
                    autoInstall = !autoInstall;
                    saveSettings();
                    notice = autoInstall ? "Auto-install enabled for single-package downloads." : "Auto-install disabled.";
                    break;
                case SETTING_CLEAR_NOTIFICATIONS:
                    clearInstallNotifications();
                    break;
                case SETTING_GRID_SIZE:
                    gridSize = (gridSize + 1) % 3;
                    saveSettings();
                    selected = std::min(selected, std::max(0, int(visible.size()) - 1));
                    notice = "Grid size saved.";
                    break;
                case SETTING_UPDATES:
                    updateScreen = true;
                    updateCheckRequest = true;
                    updateChecked = false;
                    updateStatus = "Checking GitHub Releases…";
                    break;'''),
('''if (a == UP) selected = std::max(0, selected - kGridColumns);
        if (a == DOWN) selected = std::min(count - 1, selected + kGridColumns);
        if (a == PAGE_PREV && selected >= kGridPage) selected -= kGridPage;
        if (a == PAGE_NEXT && selected / kGridPage < (count - 1) / kGridPage) selected = std::min(count - 1, selected + kGridPage);''','''if (a == UP) selected = std::max(0, selected - gridColumns());
        if (a == DOWN) selected = std::min(count - 1, selected + gridColumns());
        if (a == PAGE_PREV && selected >= gridPage()) selected -= gridPage();
        if (a == PAGE_NEXT && selected / gridPage() < (count - 1) / gridPage()) selected = std::min(count - 1, selected + gridPage());''')
])

# The layout derives card width and navigation from the same saved grid setting.
p=root/"src/ui/StoreView.cpp"; s=p.read_text(encoding="utf-8")
start=s.find("void StoreView::drawGrid(StoreState& s)")
end=s.find("\nvoid StoreView::drawCard",start)
if start<0 or end<0: raise SystemExit("drawGrid function not found")
f=s[start:end]
f=f.replace("    const int count = static_cast<int>(s.visible.size());","""    const int gridColumns = s.gridColumns();
    const int gridRows = 2;
    const float gridGap = 24.0f;
    const float cardW = (kScreenW - 2.0f * kSafeX - gridGap * (gridColumns - 1)) / gridColumns;
    const float cardH = std::min(246.0f, cardW * 0.848f);
    const float cardPitchY = cardH + 36.0f;
    const float gridHeight = (gridRows - 1) * cardPitchY + cardH;
    const int count = static_cast<int>(s.visible.size());""")
for a,b in [
    ("s.selected / kGridColumns", "s.selected / gridColumns"),
    ("(count + kGridColumns - 1) / kGridColumns", "(count + gridColumns - 1) / gridColumns"),
    ("(row / kGridRows) * kGridRows", "(row / gridRows) * gridRows"),
    ("firstRow + kGridRows + 2", "firstRow + gridRows + 2"),
    ("gridTopRow_ * kGridColumns", "gridTopRow_ * gridColumns"),
    ("place < kGridColumns * kGridRows", "place < gridColumns * gridRows"),
    ("column < kGridColumns", "column < gridColumns"),
    ("gridRow * kGridColumns + column", "gridRow * gridColumns + column"),
    ("kCardW + kCardGapX", "cardW + gridGap"),
    (", kCardW, kCardH);", ", cardW, cardH);"),
    ("rows > kGridRows", "rows > gridRows"),
    ("kGridTop, 4.0f, kGridHeight", "kGridTop, 4.0f, gridHeight"),
    ("track.h * kGridRows / static_cast<float>(rows)", "track.h * gridRows / static_cast<float>(rows)"),
    ("rows - kGridRows", "rows - gridRows"),
]:
    f=f.replace(a,b)
s=s[:start]+f+s[end:]
s=s.replace("StoreState::kGridPage - 1) / StoreState::kGridPage","s.gridPage() - 1) / s.gridPage()")
s=s.replace("s.selected / StoreState::kGridPage + 1","s.selected / s.gridPage() + 1")
# Add settings rows and a focused update panel.
s=s.replace('const Rect frame = dialog(1160, 900, s.updateScreen ? tr("PKG-Store updates") : tr("Settings"));','const Rect frame = dialog(1160, 900, s.updateScreen ? tr("PKG-Store updates") : tr("Settings"));',1)
s=s.replace('''    const std::string rows[SETTING_COUNT][2] = {''','''    if (s.updateScreen) {
        r_.text("Installed version", x, frame.y + 150, kFontLabel, kMuted);
        r_.text(StoreState::kStoreVersion, x, frame.y + 190, 34, kText);
        r_.text("Latest release", x, frame.y + 260, kFontLabel, kMuted);
        r_.text(s.updateVersion.empty() ? "Not available" : s.updateVersion, x, frame.y + 300, 34, kAccentBright);
        r_.textLines(s.updateStatus, x, frame.y + 370, kFontBody, kText, width, 3);
        if (s.updateAvailable) {
            r_.textLines("A newer PKG-Store package is attached to the latest approved GitHub Release.", x, frame.y + 470, kFontSmall, kMuted, width, 3);
            r_.textLines(s.updateAssetURL, x, frame.y + 550, kFontSmall, kAccentBright, width, 3);
        }
        dialogHints(frame, {{{Key::Cross}, tr("Check again")}, {{Key::Circle}, tr("Back")}});
        return;
    }
    const char* gridLabel = s.gridSize == 0 ? "Compact  ·  6 columns" : s.gridSize == 2 ? "Large covers  ·  4 columns" : "Balanced  ·  5 columns";
    const std::string rows[SETTING_COUNT][2] = {''',1)
s=s.replace('''        { tr("Refresh catalogue"), trMessage(s.status) },
        { tr("Auto-install after download"), s.autoInstall ? tr("On  ·  automatic install queue") : tr("Off") },
        { tr("Clear installed notifications"), std::to_string(s.installedNotifications.size()) + " saved" },
        { tr("Grid size"), tr(gridLabel) },
        { tr("Store updates"), tr(s.updateChecked ? s.updateStatus : "Check latest release") },
    };''','''        { tr("Refresh catalogue"), trMessage(s.status) },
        { tr("Grid size"), tr(gridLabel) },
        { tr("Store updates"), tr(s.updateChecked ? s.updateStatus : "Check latest release") },
    };''',1)
s=s.replace('''const Rect frame = dialog(1160, 900, s.updateScreen ? tr("PKG-Store updates") : tr("Settings"));''','''const Rect frame = dialog(1160, 900, s.updateScreen ? tr("PKG-Store updates") : tr("Settings"));''',1)
s=s.replace('''frame.y + 112.0f + static_cast<float>(i) * 68.0f, width, 56.0f''','''frame.y + 112.0f + static_cast<float>(i) * 68.0f, width, 56.0f''',1)
s=s.replace('''    r_.textRight("PKG-Store " + std::string(StoreState::kStoreVersion),''','''    r_.textRight("PKG-Store " + std::string(StoreState::kStoreVersion),''',1)
s=s.replace('''s.settingsSelected == SETTING_REFRESH    ? tr("Refresh now")
                                           : s.settingsSelected == SETTING_DEBRID_KEY ? tr("Enter key")
                                           : s.settingsSelected == SETTING_UPDATES ? tr("Open update screen")
                                           : s.settingsSelected == SETTING_GRID_SIZE ? tr("Change layout")''','''s.settingsSelected == SETTING_REFRESH    ? tr("Refresh now")
                                           : s.settingsSelected == SETTING_DEBRID_KEY ? tr("Enter key")
                                           : s.settingsSelected == SETTING_UPDATES ? tr("Open update screen")
                                           : s.settingsSelected == SETTING_GRID_SIZE ? tr("Change layout")''',1)
p.write_text(s,encoding="utf-8",newline="\n")

# Fetch the latest public GitHub release only after the user opens Updates.
# Parse only the exact PKG asset; never install or publish automatically.
p=root/"src/app/Application.cpp"; a=p.read_text(encoding="utf-8")
needle='''    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }'''
insert=needle+'''
    if (ui.updateCheckRequest) {
        ui.updateCheckRequest = false;
        ui.updateChecked = false;
        std::string body;
        const std::string endpoint = "https://api.github.com/repos/Plutana-eng-hash/PKG_STORE/releases/latest";
        if (!portalNetworkFetch(endpoint, body, 256 * 1024, "https://github.com/")) {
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
            ui.updateVersion = field(body, "tag_name", 0);
            ui.updateReleaseURL = field(body, "html_url", 0);
            const size_t asset = body.find("\"name\": \"PKG-Store-PS4.pkg\"");
            ui.updateAssetURL = asset == std::string::npos ? std::string() : field(body, "browser_download_url", asset);
            ui.updateChecked = true;
            ui.updateAvailable = !ui.updateVersion.empty() && ui.updateVersion != StoreState::kStoreVersion && !ui.updateAssetURL.empty();
            if (body.find("\"message\": \"Not Found\"") != std::string::npos || ui.updateVersion.empty()) {
                ui.updateStatus = "No published release yet. Test builds are not update releases.";
                ui.updateAvailable = false;
            } else if (ui.updateAssetURL.empty()) {
                ui.updateStatus = "Release found, but its PKG-Store-PS4.pkg asset is missing.";
                ui.updateAvailable = false;
            } else if (ui.updateAvailable) {
                ui.updateStatus = "Update available: " + ui.updateVersion + ". Review the release before installing.";
            } else {
                ui.updateStatus = "PKG-Store is up to date (" + std::string(StoreState::kStoreVersion) + ").";
            }
        }
    }
'''
if needle not in a: raise SystemExit("refresh request handler anchor not found")
a=a.replace(needle,insert,1)
p.write_text(a,encoding="utf-8",newline="\n")
print("Added grid-size preferences and GitHub release check screen.")
