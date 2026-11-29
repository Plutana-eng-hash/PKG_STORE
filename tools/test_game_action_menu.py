#!/usr/bin/env python3
"""Regression tests for the PS4 game action-sheet source patch."""
import unittest
from pathlib import Path
from game_action_menu import transform_state, transform_view


class GameActionMenuTests(unittest.TestCase):
    def state_fixture(self):
        return """enum class DetailFocus { Version, Download, Media };
bool detail = false, keyboard = false, dirty = true;
bool dialogOpen() const
{
    return workerStarting || confirmWorkerRemoval || removeMenu || workerMenu || settings ||
           sourcePicker || keyboard;
}
    void action(Action a)
    {
        if (workerStarting || startWorker) return;
        dirty = true;
        notice.clear();
        // Open the selected game before any tab-specific input branches can consume Cross.
        if (a == CONFIRM && !dialogOpen() && tab != TAB_DOWNLOADS && tab != TAB_LIBRARY &&
            !detail && current()) {
            detail = true;
            variantSelected = 0;
            versionConfirmed = false;
            const auto* group = currentGroup();
            detailFocus = group && group->size() > 1 ? DetailFocus::Version : DetailFocus::Download;
            if (const auto* game = current()) setGameMedia(game->id, 0, "");
            return;
        }
}
"""

    def view_fixture(self):
        return """const unsigned open = (s.workerStarting ? 1024u : s.confirmWorkerRemoval ? 512u : s.workerMenu || s.removeMenu ? 256u : 0u);
        } else if (s.trailerOpen) {
            drawTrailer(s, trailerStatus, trailerProgress);
                   { { { Key::Cross }, tr("Details") },
"""

    def test_x_opens_menu_not_detail_page(self):
        result = transform_state(self.state_fixture())
        self.assertIn("GameMenuAction::Start", result)
        self.assertIn("GameMenuAction::Install", result)
        self.assertIn("GameMenuAction::Details", result)
        self.assertIn("GameMenuAction::Versions", result)
        self.assertIn("GameMenuAction::Performance", result)
        self.assertIn("GameMenuAction::Refresh", result)
        self.assertIn("GameMenuAction::DeleteDownload", result)
        self.assertIn("openGameActionMenu();", result)
        legacy = result.index("detail = true;", result.index("// Open the selected game"))
        self.assertLess(result.index("openGameActionMenu();"), legacy)

    def test_dialog_routing_and_view_controls(self):
        result = transform_state(self.state_fixture())
        self.assertIn("return gameActionMenu || workerStarting", result)
        view = transform_view(self.view_fixture())
        self.assertIn("s.gameActionMenu ? 32768u", view)
        self.assertIn("GAME OPTIONS", view)
        self.assertIn("220.0f + count * 54.0f", view)
        self.assertIn("i) * 46.0f", view)
        self.assertIn("} else if (s.trailerOpen) {", view)
        self.assertEqual(view.count("drawTrailer(s, trailerStatus, trailerProgress);"), 1)
        self.assertNotIn("        }\n        } else if (s.trailerOpen)", view)
        self.assertIn("Game options", view)

    def test_build_patch_does_not_duplicate_store_state_closer(self):
        patch = Path(__file__).with_name("remove_favorites.py").read_text(encoding="utf-8")
        self.assertIn('if state_lines[previous].strip() != "};":', patch)

    def test_missing_anchor_fails_closed(self):
        with self.assertRaises(SystemExit):
            transform_state("struct Empty {};")

if __name__ == "__main__":
    unittest.main()
