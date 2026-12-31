# Copyright (c) 2026, Neoffice and contributors
# See license.txt

# //// Neoffice — added file (no upstream equivalent). The rules of neoffice-wiki.css aim at upstream's markup: when upstream renames
# //// a class, the rule stays, matches nothing, and what it did is gone without a conflict nor an error. The titles of the menu
# //// were cut again for seven weeks that way (3.5.0 merge, 2026-11-13 to 2026-12-31).

import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
STYLESHEET = APP / "public" / "css" / "neoffice-wiki.css"

# Written by the authors in the text of a page, never by a template: the sizes and sides of an image, a guided tour.
WRITTEN_IN_PAGES = ("img-", "neo-tour")
# Built from a number in includes/mobile_header.html ("is-level-" + item.level).
BUILT = {"is-level-3": "is-level-", "is-level-4": "is-level-"}


def names_aimed_at(css: str) -> set[str]:
	"""Every class, id and data attribute the selectors of a stylesheet name."""
	css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
	names = set()
	for selector in re.findall(r"([^{};]+)\{", css):
		if selector.strip().startswith("@"):
			continue
		names |= set(re.findall(r"\[(data-[\w-]+)", selector))
		names |= set(re.findall(r"[.#](-?[A-Za-z_][\w-]*)", re.sub(r"\[[^\]]*\]", "", selector)))
	return names


def markup() -> str:
	folders = ("templates", "wiki", "frappe_wiki", "www", "public/js")
	files = (path for folder in folders for path in (APP / folder).rglob("*") if path.is_file())
	return "\n".join(
		path.read_text(encoding="utf-8") for path in files if path.suffix in {".html", ".js", ".py"}
	)


class TestNeofficeStylesheet(unittest.TestCase):
	def test_every_rule_of_ours_still_has_something_to_draw(self):
		drawn = markup()
		lost = sorted(
			name
			for name in names_aimed_at(STYLESHEET.read_text(encoding="utf-8"))
			if not name.startswith(WRITTEN_IN_PAGES) and BUILT.get(name, name) not in drawn
		)
		self.assertEqual(lost, [], "neoffice-wiki.css aims at names no template draws any more")

	def test_a_renamed_class_is_seen(self):
		css = "/* .old-note { } */ @media (min-width: 1px) { .gone-row[data-gone] > #gone-id { height: 1.5rem } }"
		self.assertEqual(names_aimed_at(css), {"gone-row", "data-gone", "gone-id"})
