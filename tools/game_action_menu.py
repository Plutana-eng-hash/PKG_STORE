#!/usr/bin/env python3
"""Add a real controller-driven action menu to every catalogue game tile."""
from pathlib import Path
import re
import sys


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one anchor for {label}, found {count}")
    return source.replace(old, new, 1)


def transform_state(source: str) -> str:
    source = replace_once(
        source,
        "enum class DetailFocus { Version, Download, Media };",
        """enum class DetailFocus { Version, Download, Media };
enum class GameMenuAction { Start, Install, Details, Versions, Performance, Refresh, DeleteDownload, Close };""",
        "game menu action enum",
    )
    source = replace_once(
        source,
        "bool detail = false, keyboard = false, dirty = true;",
        """bool detail = false, keyboard = false, dirty = true;
    bool gameActionMenu = false;
    int gameActionChoice = 0;
    std::vector<GameMenuAction> gameMenuActions;""",
        "game menu state",
    )
    source = replace_once(
        source,
        "return workerStarting || confirmWorkerRemoval || removeMenu || workerMenu || settings ||",
        "return gameActionMenu || workerStarting || confirmWorkerRemoval || removeMenu || workerMenu || settings ||",
        "dialog routing",
    )
    # Insert a shared opener and labels next to the existing favorite operation.
    anchor = """    void action(Action a)
    {
        if (workerStarting || startWorker) return;
        dirty = true;
        notice.clear();"""
    addition = """    void openGameActionMenu()
    {
        gameMenuActions.clear();
        if (!current()) return;
        gameMenuActions.push_back(GameMenuAction::Start);
        const int queued = matchingDownload(*current());
        if (queued >= 0 && queued < static_cast<int>(jobs.size()) &&
            jobs[queued].state == DownloadState::Complete)
            gameMenuActions.push_back(GameMenuAction::Install);
        gameMenuActions.push_back(GameMenuAction::Details);
        const auto* group = currentGroup();
        if (group && group->size() > 1) gameMenuActions.push_back(GameMenuAction::Versions);
        if (installedAppForCurrent() >= 0) gameMenuActions.push_back(GameMenuAction::Performance);
        gameMenuActions.push_back(GameMenuAction::Refresh);
        if (matchingDownload(*current()) >= 0) gameMenuActions.push_back(GameMenuAction::DeleteDownload);
        gameMenuActions.push_back(GameMenuAction::Close);
        gameActionChoice = 0;
        gameActionMenu = true;
    }

    int installedAppForCurrent()
    {
        const Game* game = current();
        if (!game) return -1;
        std::string titleId;
        const auto display = displayTitleIds.find(game->id);
        if (display != displayTitleIds.end()) titleId = display->second;
        if (titleId.empty()) {
            const auto known = titleIds.find(game->id);
            if (known != titleIds.end()) titleId = known->second;
        }
        if (titleId.empty()) return -1;
        for (size_t i = 0; i < libraryApps.size(); ++i) {
            if (libraryApps[i].kind != "PKG" && libraryApps[i].titleId == titleId)
                return static_cast<int>(i);
        }
        return -1;
    }

    const char* gameMenuLabel(GameMenuAction action)
    {
        switch (action) {
            case GameMenuAction::Start:
                return matchingDownload(*current()) >= 0 ? "Open downloads" : "Start / download";
            case GameMenuAction::Install: return "Install downloaded packages";
            case GameMenuAction::Details: return "View game details";
            case GameMenuAction::Versions: return "Choose game version";
            case GameMenuAction::Performance: return "Performance preferences";
            case GameMenuAction::Refresh: return "Refresh game catalogue";
            case GameMenuAction::DeleteDownload: return "Delete downloaded files…";
            case GameMenuAction::Close: return "Close menu";
        }
        return "";
    }

    void openGameDetails(bool chooseVersion)
    {
        detail = true;
        variantSelected = 0;
        versionConfirmed = false;
        const auto* group = currentGroup();
        detailFocus = group && group->size() > 1 ? DetailFocus::Version : DetailFocus::Download;
        if (const auto* game = current()) setGameMedia(game->id, 0, "");
        if (chooseVersion && group && group->size() > 1) {
            versionChoice = 0;
            versionPicker = true;
        }
    }

    void action(Action a)
    {
        if (workerStarting || startWorker) return;
        dirty = true;
        notice.clear();
        if (gameActionMenu) {
            if (a == BACK) { gameActionMenu = false; return; }
            if (a == UP) gameActionChoice = std::max(0, gameActionChoice - 1);
            if (a == DOWN) gameActionChoice = std::min(static_cast<int>(gameMenuActions.size()) - 1, gameActionChoice + 1);
            if (a == CONFIRM && !gameMenuActions.empty()) {
                const GameMenuAction choice = gameMenuActions[gameActionChoice];
                gameActionMenu = false;
                switch (choice) {
                    case GameMenuAction::Start: {
                        const int queued = current() ? matchingDownload(*current()) : -1;
                        if (queued >= 0) {
                            tab = TAB_DOWNLOADS;
                            detail = false;
                            jobSelected = queued;
                            dirty = true;
                        } else if (!canDownloadVersion()) {
                            openGameDetails(false);
                        } else {
                            beginDownload();
                        }
                        break;
                    }
                    case GameMenuAction::Install: {
                        const int index = current() ? matchingDownload(*current()) : -1;
                        if (index >= 0 && index < static_cast<int>(jobs.size()) &&
                            jobs[index].state == DownloadState::Complete) {
                            const auto& job = jobs[index];
                            installJob = job.id;
                            installPath = validDownloadDir(data, installJob, job.outputDir) ? job.outputDir
                                                                                              : defaultDownloadDir(data, installJob);
                            installSelected = 0;
                            packages.clear();
                            installPicker = installLoading = installScanRequest = true;
                            installError.clear();
                        }
                        break;
                    }
                    case GameMenuAction::Details:
                        openGameDetails(false);
                        break;
                    case GameMenuAction::Versions:
                        openGameDetails(true);
                        break;
                    case GameMenuAction::Performance: {
                        const int app = installedAppForCurrent();
                        if (app >= 0) {
                            tab = TAB_LIBRARY;
                            librarySelected = app;
                            libraryPerformanceChoice = 0;
                            libraryPerformanceMenu = true;
                            detail = false;
                        }
                        break;
                    }
                    case GameMenuAction::Refresh:
                        refreshRequest = true;
                        notice = "Refreshing the catalogue.";
                        break;
                    case GameMenuAction::DeleteDownload: {
                        const int index = current() ? matchingDownload(*current()) : -1;
                        if (index >= 0 && index < static_cast<int>(jobs.size())) {
                            cancelJob = jobs[index].id;
                            removeMenu = true;
                            menuChoice = 1;
                        }
                        break;
                    }
                    case GameMenuAction::Close:
                        break;
                }
            }
            return;
        }"""
    source = replace_once(source, anchor, addition, "action menu controller handler")
    # Intercept the original direct-detail shortcut before it executes. Keep the
    # legacy block unreachable as a safe fallback for source variants.
    direct = re.search(
        r"(?m)^[ \t]*if\s*\(\s*a\s*==\s*CONFIRM\s*&&\s*!dialogOpen\(\)\s*&&\s*tab\s*!=\s*TAB_DOWNLOADS",
        source,
    )
    if not direct:
        raise SystemExit("Could not locate the catalogue X shortcut to route into the game action menu")
    trigger = """        // X opens the game's action sheet; details/downloads are explicit menu actions.
        if (a == CONFIRM && !dialogOpen() && tab != TAB_DOWNLOADS && tab != TAB_LIBRARY &&
            !detail && current()) {
            openGameActionMenu();
            return;
        }
"""
    source = source[:direct.start()] + trigger + source[direct.start():]
    return source


def transform_view(source: str) -> str:
    source = replace_once(
        source,
        "const unsigned open = (s.workerStarting ? 1024u",
        "const unsigned open = (s.gameActionMenu ? 16384u : 0u) | (s.workerStarting ? 1024u",
        "game action dialog animation state",
    )
    source = replace_once(
        source,
        "        } else if (s.trailerOpen) {",
        """        } else if (s.gameActionMenu && s.current()) {
            const int count = static_cast<int>(s.gameMenuActions.size());
            const Rect frame = dialog(1040, 260.0f + count * 68.0f, "GAME OPTIONS");
            const float x = frame.x + 56.0f;
            const float width = frame.w - 112.0f;
            r_.textFit(textOf(s, *s.current()).title, x, frame.y + 124.0f, kFontBody, kAccentBright, width);
            for (int i = 0; i < count; ++i) {
                const auto action = s.gameMenuActions[i];
                const char* label = s.gameMenuLabel(action);
                option(box(x, frame.y + 158.0f + static_cast<float>(i) * 62.0f, width, 54.0f),
                       tr(label), kFontBody, i == s.gameActionChoice);
            }
            dialogHints(frame, {{{Key::Cross}, tr("Select")}, {{Key::Circle}, tr("Back")}});
        }
        } else if (s.trailerOpen) {
            drawTrailer(s, trailerStatus, trailerProgress);
        }""",
        "render game action menu",
    )
    source = replace_once(
        source,
        '{ { { Key::Cross }, tr("Details") },',
        '{ { { Key::Cross }, tr("Game options") },',
        "catalogue X hint",
    )
    return source


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    state = root / "src/ui/StoreState.h"
    view = root / "src/ui/StoreView.cpp"
    state.write_text(transform_state(state.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    view.write_text(transform_view(view.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    print("Added controller-driven game options, start/download, details, versions, favorites, and safe download deletion.")


if __name__ == "__main__":
    main()
