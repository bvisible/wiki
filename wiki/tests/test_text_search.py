# //// Neoffice — added file (no upstream equivalent)
"""The editor finds a page by the words of its text (wiki/api/text_search.py), and shows nobody more than they may read."""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from wiki.api.text_search import excerpt_around, search_text
from wiki.frappe_wiki.doctype.wiki_document.wiki_sqlite_search import WikiSQLiteSearch
from wiki.tests.factory import WikiFixtureMixin

AUTHOR = "essais+wiki-text-author@neoemail.ch"
CUSTOMER = "essais+wiki-text-customer@neoemail.ch"


def make_user(email: str, role: str) -> str:
	if not frappe.db.exists("User", email):
		user = frappe.new_doc("User")
		user.update({"email": email, "first_name": "Camille", "send_welcome_email": 0})
		user.append("roles", {"role": role})
		user.insert(ignore_permissions=True)
		frappe.clear_cache(user=email)
	return email


class TestTextSearch(WikiFixtureMixin, IntegrationTestCase):
	def setUp(self):
		super().setUp()
		self.addCleanup(frappe.set_user, "Administrator")
		self.space = self.wiki.space(
			space_name="Sales manual",
			pages=[
				{"title": "Refunds", "content": "Une note de crédit s'établit depuis la facture zanzibar."},
				{"title": "Next year", "content": "Le tarif zanzibar change en janvier.", "is_published": 0},
				{"title": "Contacts", "content": "Rien de tel ici."},
			],
		)
		self.other = self.wiki.space(
			space_name="Hidden manual",
			roles=[("System Manager", "Read")],
			pages=[{"title": "Margins", "content": "La marge zanzibar reste interne."}],
		)

	def titles(self, query, space=None):
		# Without an index, as on a site whose index is not built yet: every page is read from the database.
		with patch.object(WikiSQLiteSearch, "index_exists", return_value=False):
			return sorted(page["title"] for page in search_text(query, space))

	def test_an_author_finds_live_pages_and_drafts_by_their_text(self):
		frappe.set_user(make_user(AUTHOR, "Wiki User"))
		self.assertEqual(self.titles("zanzibar", self.space.name), ["Next year", "Refunds"])

	def test_the_words_are_found_whatever_the_accents_and_the_order(self):
		frappe.set_user(make_user(AUTHOR, "Wiki User"))
		self.assertEqual(self.titles("credit note", self.space.name), ["Refunds"])

	def test_an_author_finds_nothing_of_a_space_closed_to_them(self):
		frappe.set_user(make_user(AUTHOR, "Wiki User"))
		self.assertEqual(self.titles("zanzibar", self.other.name), [])
		self.assertNotIn("Margins", self.titles("zanzibar"))

	def test_a_page_of_the_index_is_listed_only_to_who_may_read_it(self):
		pages = frappe.get_all(
			"Wiki Document",
			filters={
				"wiki_space": ("in", [self.space.name, self.other.name]),
				"is_group": 0,
				"is_published": 1,
			},
			pluck="name",
		)
		self.assertEqual(len(pages), 3)
		hits = [{"name": name, "content": "<mark>zanzibar</mark>"} for name in pages]
		frappe.set_user(make_user(AUTHOR, "Wiki User"))
		with (
			patch.object(WikiSQLiteSearch, "index_exists", return_value=True),
			patch.object(WikiSQLiteSearch, "search", return_value={"results": hits}),
		):
			found = search_text("zanzibar")
		# The two live pages of the open space from the index, its draft from the database, nothing of the closed one.
		self.assertEqual(sorted(page["title"] for page in found), ["Contacts", "Next year", "Refunds"])
		self.assertEqual(found[-1]["title"], "Next year")
		self.assertEqual(found[0]["excerpt"], "<mark>zanzibar</mark>")

	def test_a_customer_of_the_portal_is_refused(self):
		frappe.set_user(make_user(CUSTOMER, "Customer"))
		with self.assertRaises(frappe.PermissionError):
			self.titles("zanzibar")

	def test_a_visitor_without_an_account_is_refused(self):
		self.assertNotIn(search_text, frappe.guest_methods)

	def test_one_letter_is_not_searched(self):
		self.assertEqual(search_text("z"), [])


class TestExcerpt(IntegrationTestCase):
	def test_the_excerpt_starts_near_the_word_and_marks_it(self):
		text = (
			"Le garage prépare la facture. " * 10
			+ "Une note de Crédit revient au client. "
			+ "Et la suite. " * 30
		)
		excerpt = excerpt_around(text, ["credit"])
		self.assertIn("note de <mark>Crédit</mark> revient", excerpt)
		self.assertTrue(excerpt.startswith("...") and excerpt.endswith("..."))
		self.assertLess(len(excerpt), 220)

	def test_a_short_text_is_given_whole(self):
		self.assertEqual(excerpt_around("Crédit seul", ["credit"]), "<mark>Crédit</mark> seul")
