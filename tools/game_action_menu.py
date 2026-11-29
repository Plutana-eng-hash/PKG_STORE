#!/usr/bin/env python3
"""Add a real controller-driven action menu to every catalogue game tile."""
from pathlib import Path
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
enum class GameMenuAction { Start, Details, Versions, Favorite, DeleteDownload, Close };""",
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
        gameMenuActions.push_back(GameMenuAction::Details);
        const auto* group = currentGroup();
        if (group && group->size() > 1) gameMenuActions.push_back(GameMenuAction::Versions);
        gameMenuActions.push_back(GameMenuAction::Favorite);
        if (matchingDownload(*current()) >= 0) gameMenuActions.push_back(GameMenuAction::DeleteDownload);
        gameMenuActions.push_back(GameMenuAction::Close);
        gameActionChoice = 0;
        gameActionMenu = true;
    }

    const char* gameMenuLabel(GameMenuAction action)
    {
        switch (action) {
            case GameMenuAction::Start:
                return matchingDownload(*current()) >= 0 ? "Open downloads" : "Start / download";
            case GameMenuAction::Details: return "View game details";
            case GameMenuAction::Versions: return "Choose game version";
            case GameMenuAction::Favorite:
                return currentGroup() && favoriteGroup(*currentGroup()) ? "Remove from favorites" : "Add to favorites";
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
                    case GameMenuAction::Details:
                        openGameDetails(false);
                        break;
                    case GameMenuAction::Versions:
                        openGameDetails(true);
                        break;
                    case GameMenuAction::Favorite:
                        favorite();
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
    source = replace_once(
        source,
        """        // Open the selected game before any tab-specific input branches can consume Cross.
        if (a == CONFIRM && !dialogOpen() && tab != TAB_DOWNLOADS && tab != TAB_LIBRARY &&
            !detail && current()) {
            detail = true;
            variantSelected = 0;
            versionConfirmed = false;
            const auto* group = currentGroup();
            detailFocus = group && group->size() > 1 ? DetailFocus::Version : DetailFocus::Download;
            if (const auto* game = current()) setGameMedia(game->id, 0, "");
            return;
        }""",
        """        // X opens the game's action sheet; details/downloads are explicit menu actions.
        if (a == CONFIRM && !dialogOpen() && tab != TAB_DOWNLOADS && tab != TAB_LIBRARY &&
            !detail && current()) {
            openGameActionMenu();
            return;
        }""",
        "replace direct detail launch with game action menu",
    )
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
        "        if (s.sourcePicker) drawSourcePicker(s);",
        """        if (s.gameActionMenu && s.current()) {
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
        if (s.sourcePicker) drawSourcePicker(s);""",
        "render game action menu",
    )
    source = replace_once(
        source,
        "{ { { Key::Cross }, tr(\\"Details\\") },",
        "{ { { Key::Cross }, tr(\\"Game options\\") },",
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
