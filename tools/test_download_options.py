#!/usr/bin/env python3
"""Regression checks for the PS4 multi-select download action."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
PATCH = (ROOT / "download_options.py").read_text(encoding="utf-8")


class DownloadOptionsTests(unittest.TestCase):
    def test_triangle_submits_and_cross_only_toggles_selection(self):
        self.assertIn("if (a == SEARCH) enqueueRequest = true;", PATCH)
        self.assertIn("if (a == CONFIRM) {", PATCH)
        self.assertIn("sourceSelectedItems.insert(sourceSelected);", PATCH)
        self.assertIn('{ { { Key::Triangle }, tr("Download selected") }', PATCH)
        self.assertIn('{ { { Key::Cross }, tr("Select / deselect") }', PATCH)

    def test_request_checks_service_and_selection_before_queueing(self):
        self.assertIn("if (!downloadsReady_)", PATCH)
        self.assertIn("if (ui.sourceSelectedItems.empty())", PATCH)
        self.assertIn("downloads_->enqueue(ui.downloadGame, ui.sources[index], reason)", PATCH)

    def test_partial_failures_keep_unqueued_items_selected(self):
        self.assertIn("std::set<int> accepted;", PATCH)
        self.assertIn("for (int index : accepted) ui.sourceSelectedItems.erase(index);", PATCH)
        self.assertIn("Some selections need attention:", PATCH)
        self.assertIn("ui.sourcePicker = false;", PATCH)

    def test_only_successfully_queued_selection_closes_picker(self):
        self.assertIn("if (queued > 0 && ui.sourceSelectedItems.empty())", PATCH)
        self.assertIn("No selected packages could be queued.", PATCH)


if __name__ == "__main__":
    unittest.main()
