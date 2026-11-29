#!/usr/bin/env python3
"""Add multi-select main-package and optional-extra download choices."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def rep(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing download-options patch anchor: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

rep("src/ui/StoreState.h",
"""    int sourceSelected = 0;
    bool sourcePicker = false, sourceLoading = false, downloadRequest = false, enqueueRequest = false;""",
"""    int sourceSelected = 0;
    std::set<int> sourceSelectedItems;
    int sourceMainIndex = 0;
    bool sourcePicker = false, sourceLoading = false, downloadRequest = false, enqueueRequest = false;""",
"selected download entries state")

rep("src/ui/StoreState.h",
"""            if (!sources.empty()) {
                if (a == UP) sourceSelected = std::max(0, sourceSelected - 1);
                if (a == DOWN) sourceSelected = std::min(int(sources.size()) - 1, sourceSelected + 1);
                if (a == CONFIRM) enqueueRequest = true;
            }
            return;""",
"""            if (!sources.empty()) {
                if (a == UP) sourceSelected = std::max(0, sourceSelected - 1);
                if (a == DOWN) sourceSelected = std::min(int(sources.size()) - 1, sourceSelected + 1);
                if (a == CONFIRM) {
                    const auto found = sourceSelectedItems.find(sourceSelected);
                    if (found == sourceSelectedItems.end()) {
                        sourceSelectedItems.insert(sourceSelected);
                        if (sourceMainIndex < 0) sourceMainIndex = sourceSelected;
                    } else {
                        sourceSelectedItems.erase(found);
                        if (sourceMainIndex == sourceSelected)
                            sourceMainIndex = sourceSelectedItems.empty() ? -1 : *sourceSelectedItems.begin();
                    }
                }
                if (a == FAVORITE) {
                    sourceSelectedItems.insert(sourceSelected);
                    sourceMainIndex = sourceSelected;
                }
                if (a == SEARCH) enqueueRequest = true;
            }
            return;""",
"multi-select controller actions")

rep("src/app/Application.cpp",
"""        ui.sources = found;
        ui.sourceLoading = false;
        ui.sourceError = sourceError;
        if (found.size() == 1 && sourceError.empty()) {
            ui.enqueueRequest = true; // nothing to choose from
        }""",
"""        ui.sources = found;
        ui.sourceLoading = false;
        ui.sourceError = sourceError;
        ui.sourceSelectedItems.clear();
        ui.sourceMainIndex = found.empty() ? -1 : 0;
        if (!found.empty()) ui.sourceSelectedItems.insert(0);
        if (found.size() == 1 && sourceError.empty()) {
            ui.enqueueRequest = true; // the only available package is selected
        }""",
"select main package by default")

rep("src/app/Application.cpp",
"""    if (ui.enqueueRequest) {
        ui.enqueueRequest = false;
        if (ui.sourceSelected >= 0 && ui.sourceSelected < int(ui.sources.size())) {
            downloads_->enqueue(ui.downloadGame, ui.sources[ui.sourceSelected], ui.notice);
            ui.sourcePicker = false;
        }
    }""",
"""    if (ui.enqueueRequest) {
        ui.enqueueRequest = false;
        if (!downloadsReady_) {
            ui.sourceError = "Download service is not ready. Wait a moment and press Download selected again.";
            ui.notice = ui.sourceError;
        } else if (ui.sourceSelectedItems.empty()) {
            ui.notice = "Select at least one package with Cross before downloading.";
        } else {
            int queued = 0;
            std::string lastError;
            std::set<int> accepted;
            std::vector<int> ordered;
            if (ui.sourceMainIndex >= 0 && ui.sourceSelectedItems.count(ui.sourceMainIndex))
                ordered.push_back(ui.sourceMainIndex);
            for (int index : ui.sourceSelectedItems)
                if (index != ui.sourceMainIndex) ordered.push_back(index);
            for (int index : ordered) {
                if (index < 0 || index >= int(ui.sources.size())) continue;
                std::string reason;
                if (downloads_->enqueue(ui.downloadGame, ui.sources[index], reason)) {
                    ++queued;
                    accepted.insert(index);
                } else if (lastError.empty()) {
                    lastError = reason;
                }
            }
            for (int index : accepted) ui.sourceSelectedItems.erase(index);
            if (accepted.count(ui.sourceMainIndex)) {
                ui.sourceMainIndex = ui.sourceSelectedItems.empty() ? -1 : *ui.sourceSelectedItems.begin();
            }
            if (queued > 0 && ui.sourceSelectedItems.empty()) {
                ui.notice = queued == 1 ? "1 selected package added to Downloads." :
                    std::to_string(queued) + " selected packages added to Downloads.";
                ui.sourcePicker = false;
                ui.sourceError.clear();
            } else if (queued > 0) {
                ui.notice = std::to_string(queued) + " added. Some selections need attention: " + lastError;
                ui.sourceError = lastError;
            } else {
                ui.sourceError = lastError.empty() ? "No selected packages could be queued." : lastError;
                ui.notice = ui.sourceError;
            }
        }
    }""",
"enqueue all selected packages")

rep("src/ui/StoreView.cpp",
"""    const Rect frame = dialog(1100, 660, tr("Choose a torrent"));
    const float x = frame.x + 56.0f;
    const float width = frame.w - 112.0f;
    r_.textFit(describe(s.downloadGame).title, x, frame.y + 124.0f, kFontBody, kAccentBright, width);
    {
        const int start = s.sourceSelected / 5 * 5;
        for (int i = start; i < std::min(start + 5, int(s.sources.size())); ++i) {
            option(box(x, frame.y + 164.0f + static_cast<float>(i - start) * 74.0f, width, 62.0f), s.sources[i].title,
                   kFontBody, i == s.sourceSelected);
        }
    }
    dialogHints(frame, { { { Key::Cross }, tr("Add to downloads") }, { { Key::Circle }, tr("Back") } });""",
"""    const Rect frame = dialog(1100, 660, tr("Choose main package and optional extras"));
    const float x = frame.x + 56.0f;
    const float width = frame.w - 112.0f;
    r_.textFit(describe(s.downloadGame).title, x, frame.y + 112.0f, kFontBody, kAccentBright, width);
    const std::string count = std::to_string(s.sourceSelectedItems.size()) + " selected";
    r_.text(count, x, frame.y + 146.0f, kFontSmall, kMuted);
    {
        const int start = s.sourceSelected / 5 * 5;
        for (int i = start; i < std::min(start + 5, int(s.sources.size())); ++i) {
            const bool checked = s.sourceSelectedItems.count(i) != 0;
            const std::string kind = i == s.sourceMainIndex ? "BASE GAME" : "OPTIONAL EXTRA";
            const std::string label = std::string(checked ? "[X] " : "[ ] ") + kind + "  " + s.sources[i].title;
            option(box(x, frame.y + 174.0f + static_cast<float>(i - start) * 74.0f, width, 62.0f), label,
                   kFontBody, i == s.sourceSelected);
        }
    }
    dialogHints(frame, { { { Key::Cross }, tr("Select / deselect") },
                         { { Key::Square }, tr("Set as base game") },
                         { { Key::Triangle }, tr("Download selected") },
                         { { Key::Circle }, tr("Back") } });""",
"render package multi-select picker")

print("Added multi-select package choices; first available entry is the default base game; Square assigns a different selected entry as the base game.")
