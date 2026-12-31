# Copyright (c) 2026, Neoffice and contributors
# For license information, please see license.txt

# //// Neoffice — added file (no upstream equivalent). The editor finds a page by the words of its TEXT. Our editor did
# //// (4e95c05b, April 2026) until the 3.0.0 merge took the box away: upstream's own searches, the tree's and the
# //// palette's, read titles and addresses only, so whoever looked for a sentence of the manual had to open the public
# //// page. Contract `editor-text-search` of NEOFFICE_FORK_MARKERS.md: the CI turns red if a merge drops it.
# //// Remove if upstream searches the text from its editor.

import re
import unicodedata

import frappe

from wiki.frappe_wiki.doctype.wiki_document.wiki_sqlite_search import WikiSQLiteSearch
from wiki.telemetry import capture

RESULT_LIMIT = 20
MIN_QUERY_LENGTH = 2
EXCERPT_LENGTH = 180


@frappe.whitelist()
def search_text(query: str, space: str | None = None) -> list[dict]:
	"""Pages whose text holds the words of `query`, best first, with the sentence around them.

	`space` is the name of a Wiki Space; without it, every space is searched. The published pages come from the reader's
	own index, with its ranking. The unpublished ones are not in it: they are read from the database, after the others.
	`frappe.get_list` decides what the caller may read, as it does for the list of pages.
	"""
	query = (query or "").strip()
	if len(query) < MIN_QUERY_LENGTH:
		return []

	search = WikiSQLiteSearch()
	indexed = search.index_exists()
	excerpts = _indexed_excerpts(search, query, space) if indexed else {}
	by_name = (
		{page.name: page for page in _pages(space, {"name": ("in", list(excerpts))})} if excerpts else {}
	)
	results = [{**by_name[name], "excerpt": excerpt} for name, excerpt in excerpts.items() if name in by_name]

	words = search._meaningful(query)
	if words and len(results) < RESULT_LIMIT:
		# The database compares without accents, as the index does.
		conditions = [["Wiki Document", "content", "like", f"%{word}%"] for word in words]
		if indexed:
			conditions.append(["Wiki Document", "is_published", "=", 0])
		for page in _pages(space, conditions, content=True):
			content = page.pop("content")
			if page.name not in by_name:
				results.append({**page, "excerpt": excerpt_around(search._get_reader_text(content), words)})

	results = results[:RESULT_LIMIT]
	capture("search_performed", interval="1d", surface="app", hits=bool(results))
	return results


def _indexed_excerpts(search: WikiSQLiteSearch, query: str, space: str | None) -> dict[str, str]:
	filters = {}
	if space:
		# The index knows a space by its root group.
		filters["space"] = frappe.db.get_value("Wiki Space", space, "root_group")
		if not filters["space"]:
			return {}
	return {hit["name"]: hit["content"] for hit in search.search(query, filters=filters)["results"]}


def _pages(space: str | None, conditions, content: bool = False) -> list[dict]:
	filters = [["Wiki Document", "is_group", "=", 0], ["Wiki Document", "is_external_link", "=", 0]]
	if isinstance(conditions, dict):
		conditions = [["Wiki Document", field, *condition] for field, condition in conditions.items()]
	filters += conditions
	filters.append(
		["Wiki Document", "wiki_space", "=", space] if space else ["Wiki Document", "wiki_space", "is", "set"]
	)
	return frappe.get_list(
		"Wiki Document",
		filters=filters,
		fields=[
			"name",
			"title",
			"route",
			"is_published",
			"wiki_space",
			*(["content"] if content else []),
		],
		order_by="modified desc",
		limit=RESULT_LIMIT if content else 0,
	)


def excerpt_around(text: str, words: list[str]) -> str:
	"""The part of `text` where the first word stands, every word marked, as the index's own excerpts are."""
	folded = "".join(_plain_letter(letter) for letter in text)
	pattern = "|".join(re.escape(word) for word in sorted(words, key=len, reverse=True))
	first = re.search(pattern, folded)
	if not first:
		return text[:EXCERPT_LENGTH]

	start = max(0, first.start() - EXCERPT_LENGTH // 3)
	if start:
		start = text.find(" ", start, first.start()) + 1 or first.start()
	end = start + EXCERPT_LENGTH
	excerpt, position = "", start
	for match in re.finditer(pattern, folded[:end]):
		if match.start() < position:
			continue
		excerpt += f"{text[position : match.start()]}<mark>{text[match.start() : match.end()]}</mark>"
		position = match.end()
	excerpt += text[position:end]
	return f"{'...' if start else ''}{excerpt}{'...' if end < len(text) else ''}"


def _plain_letter(letter: str) -> str:
	"""One letter for one letter, so that a place in the folded text is the same place in the text."""
	return (unicodedata.normalize("NFD", letter)[0].lower() or letter)[0]
