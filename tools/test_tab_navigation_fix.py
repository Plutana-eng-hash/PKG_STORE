#!/usr/bin/env python3
"""Regression tests for the source transformation that fixes L1/R1 navigation."""
import unittest

from tab_navigation_fix import transform


class TabNavigationPatchTests(unittest.TestCase):
    def fixture(self, library=False):
        tabs = "enum Tab { TAB_ALL=0, TAB_FAVORITES=1, TAB_RECENT=2, TAB_DOWNLOADS=3"
        if library:
            tabs += ", TAB_LIBRARY=4"
        tabs += " };"
        return tabs + """
    void action(Action a) {
        if (dialogOpen()) return;
        if (tab == TAB_DOWNLOADS) {
            if (a == TAB_PREV || a == TAB_NEXT) {
                tab = a == TAB_NEXT ? TAB_ALL : TAB_RECENT;
                filter();
                return;
            }
            return;
        }
        if (a == TAB_PREV || a == TAB_NEXT) {
            tab = (tab + (a == TAB_NEXT ? 1 : 3)) % 4;
            selected = 0;
            filter();
            return;
        }
        if (tab == TAB_LIBRARY) {
            if (a == TAB_PREV || a == TAB_NEXT) tab = a == TAB_NEXT ? TAB_ALL : TAB_DOWNLOADS;
            return;
        }
    }
"""

    def test_unifies_three_handlers_and_runs_before_downloads(self):
        result = transform(self.fixture(library=True))
        self.assertEqual(result.count("if (a == TAB_PREV || a == TAB_NEXT)"), 1)
        self.assertIn("constexpr int tabCount = 5;", result)
        self.assertLess(result.index("if (a == TAB_PREV || a == TAB_NEXT)"),
                        result.index("if (tab == TAB_DOWNLOADS)"))
        self.assertIn("detail = false;", result)

    def test_four_tab_layout(self):
        result = transform(self.fixture(library=False))
        self.assertIn("constexpr int tabCount = 4;", result)
        self.assertEqual(result.count("if (a == TAB_PREV || a == TAB_NEXT)"), 1)

    def test_refuses_source_without_legacy_handlers(self):
        with self.assertRaises(SystemExit):
            transform("void action(Action a) { if (tab == TAB_DOWNLOADS) return; }")


if __name__ == "__main__":
    unittest.main()
