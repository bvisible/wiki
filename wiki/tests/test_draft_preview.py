# Copyright (c) 2026, Neoffice and contributors
# See license.txt

# //// Neoffice — added file (no upstream equivalent). The tests of draft_preview.py.

from urllib.parse import unquote

import frappe
from frappe.core.doctype.user_permission.test_user_permission import create_user
from frappe.website.serve import get_response
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from wiki.frappe_wiki.doctype.wiki_change_request.draft_preview import DraftPreview
from wiki.frappe_wiki.doctype.wiki_change_request.wiki_change_request import (
	approve_change_request,
	create_change_request,
	create_cr_page,
	delete_cr_page,
	merge_change_request,
	submit_change_request,
	update_cr_page,
)
from wiki.frappe_wiki.doctype.wiki_document.wiki_document import get_page_data, get_rendered_content
from wiki.tests import WikiTestCase
from wiki.tests.factory import WikiFixtureMixin, make_document


class TestDraftPreview(WikiFixtureMixin, WikiTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		# The master switch of public reading is off by default: the comparison with the public page needs it.
		frappe.db.set_single_value("Wiki Settings", "enable_public_wiki", 1)
		# Its pages are not tracked one by one: the space takes them along, those a merge adds included.
		self.space = self.wiki.space(space_name="Preview Manual", public_read=1, enable_feedback_collection=1)
		self.folder = make_document(self.space.root_group, title="Workshop", is_group=1, sort_order=0)
		self.invoice = make_document(
			self.folder.name, title="Invoice a repair", content="The live text.", sort_order=0
		)
		self.tyres = make_document(
			self.folder.name, title="Tyre storage", content="Tyres, live.", sort_order=1
		)
		self.draft = create_change_request(self.space.name, "New screens")

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	# --- what is asked, and by whom -------------------------------------------------------------------------------

	def _open(self, path: str, user: str = "Administrator"):
		"""The address as a browser gets it, through Frappe's own route resolution."""
		frappe.set_user(user)
		path, _separator, query = path.partition("?")
		environ = EnvironBuilder(
			path="/" + path.lstrip("/"), query_string=query, base_url=frappe.utils.get_url()
		)
		frappe.local.request = Request(environ.get_environ())
		frappe.local.form_dict = frappe._dict(frappe.local.request.args.to_dict())
		frappe.flags.redirect_location = None
		try:
			return get_response(path)
		finally:
			frappe.set_user("Administrator")

	def _preview(self, route: str = "") -> str:
		return f"wiki-preview/{self.draft.name}" + (f"/{route}" if route else "")

	def _html(self, route: str, user: str = "Administrator") -> str:
		response = self._open(self._preview(route), user)
		self.assertEqual(response.status_code, 200)
		return response.get_data(as_text=True)

	def _new_page(self, title: str = "Take in a car", content: str = "Brand new text.", **fields) -> dict:
		doc_key = create_cr_page(self.draft.name, self.folder.doc_key, title, content=content, **fields)
		return DraftPreview(self.draft.name).items[doc_key]

	# --- the page --------------------------------------------------------------------------------------------------

	def test_a_changed_page_shows_the_drafts_text_in_the_readers_own_page(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "## Pay\n\nThe drafted text."})

		html = self._html(self.invoice.route)

		self.assertIn("The drafted text.", html)
		self.assertNotIn("The live text.", html)
		# The reader's template: its article, its menu, its table of contents.
		self.assertIn("neo-wiki-article", html)
		self.assertIn(f'href="/{self._preview(self.tyres.route)}"', html)
		self.assertIn('data-toc-link="pay"', html)

	def test_a_new_page_is_shown_and_stands_in_the_menu(self):
		page = self._new_page()

		html = self._html(page["route"])

		self.assertIn("Brand new text.", html)
		self.assertIn(f'href="/{self._preview(page["route"])}"', html)
		self.assertEqual(self._open(page["route"], "Guest").status_code, 404)

	def test_a_page_the_draft_leaves_alone_shows_its_live_text(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})

		self.assertIn("Tyres, live.", self._html(self.tyres.route))

	def test_a_page_removed_by_the_draft_is_gone_from_the_preview(self):
		delete_cr_page(self.draft.name, self.tyres.doc_key)

		self.assertNotIn("Tyre storage", self._html(self.invoice.route))
		self.assertEqual(self._open(self._preview(self.tyres.route)).status_code, 404)

	def test_an_unpublished_page_opens_but_is_not_in_the_menu(self):
		page = self._new_page(title="Kept aside", is_published=0)

		html = self._html(page["route"])

		self.assertIn("This page stays unpublished after the merge.", html)
		self.assertNotIn(f'href="/{self._preview(page["route"])}"', html)

	def test_the_live_page_moved_on_since_the_draft_started(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"title": "Invoice a job"})
		self.tyres.reload()
		self.tyres.content = "Tyres, corrected this morning."
		self.tyres.save()
		later = make_document(self.folder.name, title="Added this morning", sort_order=9)
		frappe.db.commit()  # nosemgrep: frappe-manual-commit

		self.assertIn("Tyres, corrected this morning.", self._html(self.tyres.route))
		self.assertIn(f'href="/{self._preview(later.route)}"', self._html(self.invoice.route))
		self.assertIn("Invoice a job", self._html(self.invoice.route))

	def test_text_changed_on_both_sides_reads_as_it_will_once_merged(self):
		text = "First paragraph.\n\nMiddle.\n\nLast paragraph."
		self.invoice.reload()
		self.invoice.content = text
		self.invoice.save()
		frappe.db.commit()  # nosemgrep: frappe-manual-commit
		self.draft = create_change_request(self.space.name, "Both sides")
		update_cr_page(
			self.draft.name, self.invoice.doc_key, {"content": text.replace("First", "Drafted first")}
		)
		self.invoice.reload()
		self.invoice.content = text.replace("Last", "Corrected last")
		self.invoice.save()
		frappe.db.commit()  # nosemgrep: frappe-manual-commit

		html = self._html(self.invoice.route)

		self.assertIn("Drafted first paragraph.", html)
		self.assertIn("Corrected last paragraph.", html)

	# --- links and navigation ---------------------------------------------------------------------------------------

	def test_links_between_pages_stay_in_the_preview(self):
		page = self._new_page()
		update_cr_page(
			self.draft.name,
			self.invoice.doc_key,
			{
				"content": f"[typed](/{page['route']}#start) [picked](wiki:{page['doc_key']}) "
				"[outside](https://example.org/a) [desk](/app/item)"
			},
		)

		html = DraftPreview(self.draft.name).get_navigation_data(self.invoice.route)["rendered_content"]

		self.assertIn(f'href="/{self._preview(page["route"])}#start"', html)
		self.assertEqual(html.count(f'href="/{self._preview(page["route"])}'), 2)
		self.assertIn('href="https://example.org/a"', html)
		self.assertIn('href="/app/item"', html)

	def test_the_menu_loads_the_next_page_without_a_reload(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})

		data = get_page_data(self._preview(self.invoice.route))

		self.assertIn("The drafted text.", data["rendered_content"])
		self.assertEqual(data["next_doc"]["route"], self._preview(self.tyres.route))
		self.assertEqual(data["folder_name"], "Workshop")
		live = get_page_data(self.invoice.route)
		self.assertIn("The live text.", live["rendered_content"])
		self.assertEqual(set(data), set(live))

	def test_the_button_opens_the_page_it_stands_on(self):
		update_cr_page(self.draft.name, self.tyres.doc_key, {"content": "Tyres, drafted."})

		def target(query=""):
			response = self._open(self._preview() + query)
			self.assertEqual(response.status_code, 302)
			return unquote(response.headers["Location"])

		self.assertTrue(target().endswith("/" + self._preview(self.tyres.route)))
		self.assertTrue(
			target(f"?page={self.invoice.doc_key}").endswith("/" + self._preview(self.invoice.route))
		)
		# A group has no page of its own: its first page answers.
		self.assertTrue(
			target(f"?page={self.folder.doc_key}").endswith("/" + self._preview(self.invoice.route))
		)

	def test_the_preview_opens_on_the_chapter_the_draft_changes_most(self):
		sales = make_document(self.space.root_group, title="Sales", is_group=1, sort_order=-1)
		customer = make_document(sales.name, title="Create a customer", content="Live.", sort_order=0)
		frappe.db.commit()  # nosemgrep: frappe-manual-commit
		self.draft = create_change_request(self.space.name, "The workshop, and one film")
		update_cr_page(self.draft.name, customer.doc_key, {"content": "One film replaced."})

		self.assertEqual(DraftPreview(self.draft.name).entry_route(), self._preview(customer.route))
		update_cr_page(self.draft.name, self.tyres.doc_key, {"content": "Tyres, drafted."})
		self.assertEqual(DraftPreview(self.draft.name).entry_route(), self._preview(customer.route))
		self._new_page()
		self.assertEqual(DraftPreview(self.draft.name).entry_route(), self._preview(self.tyres.route))

	def test_a_dot_marks_the_drafts_pages_and_the_folders_that_hold_them(self):
		quiet = make_document(self.space.root_group, title="Untouched", is_group=1, sort_order=5)
		make_document(quiet.name, title="Left alone", sort_order=0)
		frappe.db.commit()  # nosemgrep: frappe-manual-commit
		self.draft = create_change_request(self.space.name, "Dots")
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})
		page = self._new_page()

		preview = DraftPreview(self.draft.name)
		marks = {
			node["title"]: node["changed"] for group in preview.tree for node in (group, *group["children"])
		}
		html = self._html(self.invoice.route)

		self.assertEqual(
			marks,
			{
				"Workshop": "inside",
				"Invoice a repair": "self",
				"Tyre storage": None,
				page["title"]: "self",
				"Untouched": None,
				"Left alone": None,
			},
		)
		self.assertEqual(html.count('data-neo-changed="self"'), 2)
		self.assertEqual(html.count('data-neo-changed="inside"'), 1)
		self.assertIn("marks the pages of this draft: 2", html)
		self.assertNotIn("data-neo-changed", self._open(self.invoice.route).get_data(as_text=True))

	def test_an_old_preview_link_leads_to_the_live_page_once_merged(self):
		page = self._new_page()
		submit_change_request(self.draft.name)
		approve_change_request(self.draft.name)
		merge_change_request(self.draft.name)

		response = self._open(self._preview(page["route"]))

		self.assertEqual(response.status_code, 302)
		self.assertTrue(unquote(response.headers["Location"]).endswith("/" + page["route"]))
		self.assertNotIn("wiki-preview", response.headers["Location"])

	# --- nothing leaks into the public reader ------------------------------------------------------------------------

	def test_the_public_page_and_its_caches_keep_the_live_text(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})
		frappe.cache().delete_value("wiki_rendered_content")

		self._html(self.invoice.route)

		self.assertIn("The live text.", get_rendered_content(self.invoice.name, "The live text.")[0])
		public = self._open(self.invoice.route, "Guest")
		self.assertEqual(public.status_code, 200)
		self.assertIn("The live text.", public.get_data(as_text=True))

	def test_a_preview_writes_nothing(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})
		tables = ("Wiki Content Blob", "Wiki Revision", "Wiki Revision Item", "Wiki Document")
		before = [frappe.db.count(table) for table in tables]

		self._html(self.invoice.route)

		self.assertEqual([frappe.db.count(table) for table in tables], before)

	def test_a_preview_is_neither_indexed_nor_kept(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})
		frappe.db.set_single_value("Website Settings", "enable_view_tracking", 1)

		response = self._open(self._preview(self.invoice.route))
		html = response.get_data(as_text=True)

		self.assertEqual(response.headers["Cache-Control"], "no-store")
		self.assertIn("noindex", response.headers["X-Robots-Tag"])
		self.assertIn('content="noindex"', html)
		self.assertNotIn('rel="canonical"', html)
		self.assertNotIn("og_image", html)
		self.assertNotIn("window.wikiLogView = ", html)

	# --- who may open it ---------------------------------------------------------------------------------------------

	def test_a_visitor_is_sent_to_the_login_whatever_the_address(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})

		for path in (self._preview(self.invoice.route), "wiki-preview/no-such-draft"):
			response = self._open(path, "Guest")
			self.assertEqual(response.status_code, 302)
			self.assertIn("/login?redirect-to=", response.headers["Location"])
		frappe.set_user("Guest")
		with self.assertRaises(frappe.DoesNotExistError):
			get_page_data(self._preview(self.invoice.route))

	def test_a_portal_customer_gets_a_missing_page(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})
		submit_change_request(self.draft.name)
		customer = create_user("preview-customer@example.com", "Customer")

		self.assertEqual(customer.user_type, "Website User")
		response = self._open(self._preview(self.invoice.route), customer.name)

		self.assertIn(response.status_code, (403, 404))
		self.assertNotIn("The drafted text.", response.get_data(as_text=True))
		frappe.set_user(customer.name)
		with self.assertRaises(frappe.DoesNotExistError):
			get_page_data(self._preview(self.invoice.route))

	def test_another_author_opens_it_once_it_is_sent_for_review(self):
		update_cr_page(self.draft.name, self.invoice.doc_key, {"content": "The drafted text."})
		author = create_user("preview-author@example.com", "Wiki User")

		refused = self._open(self._preview(self.invoice.route), author.name)
		self.assertIn(refused.status_code, (403, 404))
		submit_change_request(self.draft.name)

		self.assertIn("The drafted text.", self._html(self.invoice.route, author.name))

	def test_the_address_of_a_missing_page_is_a_404_for_a_reviewer_too(self):
		self.assertEqual(self._open(self._preview("no/such/page")).status_code, 404)
		self.assertEqual(self._open("wiki-preview/no-such-draft").status_code, 404)
