"""Unit tests for 想想的 3–6 岁自然万物大百科 tooling."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_figures
import check_book
import fetch_media


class TestLicenseFilter(unittest.TestCase):
    def test_accepts_open_licenses(self):
        for lic in (
            "CC0",
            "Public domain",
            "PD-USGov-NASA",
            "CC BY 4.0",
            "CC BY-SA 3.0",
            "GFDL",
        ):
            self.assertTrue(fetch_media.is_open_license(lic), f"should accept {lic}")

    def test_rejects_restricted_licenses(self):
        for lic in (
            "Fair use",
            "CC BY-NC 4.0",
            "CC BY-ND 4.0",
            "All rights reserved",
            "",
        ):
            self.assertFalse(fetch_media.is_open_license(lic), f"should reject {lic}")

    def test_rejects_bad_photo_titles(self):
        self.assertFalse(fetch_media.is_good_photo_title("File:Range_map_of_lion.png"))
        self.assertFalse(fetch_media.is_good_photo_title("File:Vector_icon.svg"))
        self.assertTrue(
            fetch_media.is_good_photo_title("File:Giant_Panda_2004-03-2.jpg")
        )


class TestFigures(unittest.TestCase):
    def test_all_svgs_lint_clean_and_valid_xml(self):
        self.assertEqual(len(build_figures.BUILDERS), 19)
        for fn in build_figures.BUILDERS:
            canvas = fn()
            self.assertEqual(canvas.validate(), [], f"{canvas.fig_id} lint failed")
            svg = canvas.to_svg()
            self.assertIn("<svg", svg)
            self.assertNotIn("<script", svg.lower())
            self.assertNotIn("<foreignObject", svg)


class TestBookAndData(unittest.TestCase):
    def test_data_integrity(self):
        self.assertEqual(check_book.check_data(), [])

    def test_chapters_and_images(self):
        self.assertEqual(check_book.check_chapters(), [])

    def test_safety_redlines_present(self):
        entries = {
            e["id"]: e
            for e in json.loads(
                (ROOT / "data" / "entries.json").read_text(encoding="utf-8")
            )
        }
        self.assertEqual(len(entries), 240)
        self.assertIn("毒", entries["fly-agaric"]["safety"])
        self.assertIn("毒", entries["oleander"]["safety"])
        self.assertIn("毒", entries["narcissus"]["safety"])
        self.assertIn("太阳", entries["sun"]["safety"])
        self.assertIn("电梯", entries["earthquake"]["safety"])
        self.assertNotIn("能吃", entries["oleander"]["traits"])
        self.assertNotIn("能吃", entries["narcissus"]["traits"])
        self.assertNotIn("能吃", entries["fly-agaric"]["traits"])


if __name__ == "__main__":
    unittest.main()
