#!/usr/bin/env python3
"""Guard the updater's GoldHEN handoff contract."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parent
UPDATER = (ROOT / "auto_update.py").read_text(encoding="utf-8")
FEATURES = (ROOT / "features.py").read_text(encoding="utf-8")


class GoldHenUpdaterTests(unittest.TestCase):
    def test_verified_pkg_is_saved_to_goldhen_hdd_source(self):
        self.assertIn('const std::string packageDirectory = "/data/pkg";', UPDATER)
        self.assertIn('"/PKG-Store-PS4.pkg"', UPDATER)
        self.assertIn("portalSocketDownload(ui.updateAssetURL, stream, why)", UPDATER)
        self.assertIn("expected != actual", UPDATER)
        self.assertIn("magic[0] != 0x7f", UPDATER)

    def test_updater_does_not_attempt_to_install_automatically(self):
        self.assertNotIn("installer_->submit", UPDATER)
        self.assertNotIn("InstallState::Complete", UPDATER)
        self.assertIn("GoldHEN > Debug Settings > Package Installer", UPDATER)
        self.assertIn("Package Source ", UPDATER)

    def test_ui_describes_goldhen_download_action(self):
        self.assertIn("Download to GoldHEN", FEATURES)
        self.assertIn("/data/pkg", FEATURES)


if __name__ == "__main__":
    unittest.main()
