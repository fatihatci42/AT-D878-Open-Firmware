import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STUDIO_DIR = PROJECT_ROOT / "desktop" / "at_d878_studio"
sys.path.insert(0, str(STUDIO_DIR))

from PySide6.QtWidgets import QApplication, QPushButton, QWidget

from main import ATD878Studio


class StudioUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = ATD878Studio()

    def tearDown(self):
        self.window.deleteLater()
        self.app.processEvents()

    def test_navigation_keeps_all_pages_available(self):
        self.assertEqual(self.window.pages.count(), 11)
        self.assertEqual(self.window.conn_indicator.text(), "Telsiz bağlı değil")

        for index, button in enumerate(self.window.nav_buttons):
            button.click()
            self.assertEqual(self.window.pages.currentIndex(), index)
            self.assertEqual(
                self.window.page_title_label.text(),
                self.window.page_metadata[index][0],
            )

    def test_unrecognized_firmware_is_not_labeled_stock(self):
        unknown = self.window._identify_firmware(
            SimpleNamespace(filepath="radio.bin", detected_model="D878UVII")
        )
        candidate = self.window._identify_firmware(
            SimpleNamespace(filepath="radio_OPEN.bin", detected_model="D878UVII")
        )

        self.assertEqual(unknown["type"], "unknown")
        self.assertIn("doğrulanmadı", unknown["detail"])
        self.assertEqual(candidate["type"], "open-candidate")

    def test_window_layout_fits_minimum_supported_size(self):
        self.window.resize(960, 640)
        self.window.show()
        self.app.processEvents()

        self.assertTrue(self.window.isVisible())
        self.assertEqual(self.window.size().width(), 960)
        self.assertGreater(self.window.pages.width(), 0)
        self.assertGreater(self.window.pages.height(), 0)
        self.assertGreater(self.window.page_scroll.viewport().width(), 0)
        header = self.window.findChild(QWidget, "header")
        for button in header.findChildren(QPushButton):
            position = button.mapTo(header, button.rect().topLeft())
            self.assertGreaterEqual(position.x(), 0)
            self.assertLessEqual(position.x() + button.width(), header.width())


if __name__ == "__main__":
    unittest.main()
