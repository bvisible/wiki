# //// Neoffice — added file (no upstream equivalent): a guided tour is as wide as the text of its page.
"""A guided tour framed in a page of the manual takes the width of the text. Upstream caps every iframe at 720px, and the
tour, whose player holds a 16:9 film and its controls, was a small box in the middle of a wide page."""

import os
import re
import unittest

CSS = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public", "css", "neoffice-wiki.css")


def _rule(source, selector):
	found = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", source)
	return dict(re.findall(r"([a-z-]+):\s*([^;]+);", found.group(1))) if found else {}


class TestReaderTourWidth(unittest.TestCase):
	def setUp(self):
		with open(CSS, encoding="utf-8") as f:
			self.source = f.read()

	def test_the_tour_is_not_capped_below_the_text(self):
		tour = _rule(self.source, "#wiki-content .neo-tour iframe")
		self.assertEqual(tour.get("width"), "100%")
		self.assertEqual(tour.get("max-width"), "none")

	def test_the_tour_stops_where_the_text_stops(self):
		box = _rule(self.source, "#wiki-content .neo-tour > div:has(> iframe)")
		self.assertIn("var(--neo-text-width", box.get("max-width", ""))
		self.assertEqual(box.get("container-type"), "inline-size")

	def test_the_height_follows_the_film_and_leaves_room_on_a_phone(self):
		height = _rule(self.source, "#wiki-content .neo-tour iframe").get("height", "")
		self.assertIn("56.25cqw", height)
		self.assertIn("544px", height)
