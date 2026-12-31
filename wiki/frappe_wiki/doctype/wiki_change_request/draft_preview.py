# Copyright (c) 2026, Neoffice and contributors
# For license information, please see license.txt

# //// Neoffice — added file (no upstream equivalent). A change request read in the real reader, before it is merged:
# //// /wiki-preview/<change request>/<route of the page>. Upstream added a preview page to the editor (d71d9473) and took
# //// it out the next day (a527a363), because it rebuilt the whole tree in the browser at each opening. Without one an
# //// author sees the changes side by side, never the page a client will get: its menu, its width, its films. Here the
# //// reader's own template is served, so the preview cannot drift from the page.
# //// Remove if upstream serves an unmerged change request in the reader.

"""The public reader, fed with the pages of a change request instead of the live ones.

Nothing is written and nothing is cached: the reader's caches are keyed by live page, and a draft's
text in one of them would be served to the public.
"""

import re
from functools import cached_property
from typing import Any
from urllib.parse import quote, unquote

import frappe
from frappe import _
from frappe.utils import format_datetime, pretty_date
from frappe.website.page_renderers.base_renderer import BaseRenderer

from wiki.frappe_wiki.doctype.wiki_change_request.wiki_change_request import (
	_is_outdated,
	merge_content_three_way,
	normalize_merge_text,
	resolve_field,
)
from wiki.frappe_wiki.doctype.wiki_document.wiki_document import (
	APP_ROUTE,
	WIKI_LINK_PATTERN,
	get_adjacent_documents,
	process_navbar_items,
	redirect_to_landing_page,
)
from wiki.frappe_wiki.doctype.wiki_revision.wiki_revision import (
	ITEM_FIELDS,
	changed_doc_keys,
	get_blob_content_and_hash,
	get_revision_item_map,
)
from wiki.permissions import can_read_space, get_private_documents
from wiki.wiki.markdown import render_markdown_with_toc

PREVIEW_ROUTE = "wiki-preview"

# A link to a page of this site, as an author types it: `/wiki/manuel/<page>#<heading>`.
SITE_LINK_PATTERN = re.compile(r'href="/([^"#?]+)([#?][^"]*)?"')


class DraftPreviewRenderer(BaseRenderer):
	def can_render(self) -> bool:
		return self.path == PREVIEW_ROUTE or self.path.startswith(PREVIEW_ROUTE + "/")

	def render(self):
		if frappe.session.user == "Guest":
			# The same answer for every address, so it does not tell which change requests exist.
			redirect_to_landing_page(
				f"/login?redirect-to={quote(frappe.request.full_path.rstrip('?'), safe='')}"
			)

		change_request, _separator, route = self.path.removeprefix(PREVIEW_ROUTE).strip("/").partition("/")
		preview = DraftPreview(change_request)
		asked_page = frappe.form_dict.get("page")
		if preview.change_request.status == "Merged":
			# The link was kept or sent before the merge: the page is live now.
			live_route = asked_page and frappe.db.get_value("Wiki Document", {"doc_key": asked_page}, "route")
			redirect_to_landing_page("/" + quote(route or live_route or preview.space.route))
		if not route:
			redirect_to_landing_page("/" + quote(preview.entry_route(asked_page)))

		context = preview.get_web_context(route)
		context["csrf_token"] = frappe.sessions.get_csrf_token()
		frappe.db.commit()  # nosemgrep

		# The template is a literal path owned by this app; only the context varies.
		html = frappe.render_template("templates/wiki/document.html", context)  # nosemgrep: frappe-ssti
		response = self.build_response(html)
		response.headers["Cache-Control"] = "no-store"
		response.headers["X-Robots-Tag"] = "noindex, nofollow"
		return response


def get_draft_navigation_data(route: str) -> dict:
	"""`get_page_data` for a page of a preview: what the reader's menu swaps into the page."""
	_prefix, change_request, page_route = [*route.split("/", 2), "", ""][:3]
	return DraftPreview(change_request).get_navigation_data(page_route)


def _page_not_found():
	frappe.throw(_("Page not found"), frappe.DoesNotExistError)


class DraftPreview:
	"""A space as it will read once a change request is merged."""

	def __init__(self, change_request: str):
		if not change_request or not frappe.db.exists("Wiki Change Request", change_request):
			_page_not_found()
		self.change_request = frappe.get_doc("Wiki Change Request", change_request)
		# A refusal reads like a missing page, as in the reader: it does not confirm that the draft exists.
		if frappe.session.user == "Guest" or not self.change_request.has_permission("read"):
			_page_not_found()

		self.space = frappe.get_cached_doc("Wiki Space", self.change_request.wiki_space)
		self.root_key = frappe.get_cached_value("Wiki Document", self.space.root_group, "doc_key")
		self.prefix = f"{PREVIEW_ROUTE}/{self.change_request.name}/"

	@cached_property
	def base_items(self) -> dict[str, dict[str, Any]]:
		return get_revision_item_map(self.change_request.base_revision)

	@cached_property
	def draft_items(self) -> dict[str, dict[str, Any]]:
		return get_revision_item_map(self.change_request.head_revision)

	@cached_property
	def live_items(self) -> dict[str, dict[str, Any]]:
		"""The space as it is published now. The change request may have started from an older one."""
		if not _is_outdated(self.change_request):
			return self.base_items
		return get_revision_item_map(self.space.main_revision)

	@cached_property
	def changed_keys(self) -> set[str]:
		return changed_doc_keys(self.base_items, self.draft_items)

	@cached_property
	def items(self) -> dict[str, dict[str, Any]]:
		"""The live pages with the change request's changes over them, by doc_key."""
		items = dict(self.live_items)
		for key in self.changed_keys:
			base, live, draft = (
				side.get(key) for side in (self.base_items, self.live_items, self.draft_items)
			)
			if base and live and draft:
				draft = {
					**draft,
					**{
						field: resolve_field(base.get(field), live.get(field), draft.get(field))
						for field in ITEM_FIELDS
						if field != "content_blob"
					},
				}
			if draft:
				items[key] = draft
			else:
				items.pop(key, None)
		return {key: item for key, item in items.items() if not item.get("is_deleted")}

	@cached_property
	def pages_by_route(self) -> dict[str, dict[str, Any]]:
		pages = [
			item
			for item in self.items.values()
			if item.get("route") and not item.get("is_group") and not item.get("is_external_link")
		]
		# Of two pages at one address, the reader serves the published one.
		return {
			page["route"]: page for page in sorted(pages, key=lambda page: bool(page.get("is_published")))
		}

	@cached_property
	def tree(self) -> list[dict[str, Any]]:
		"""The menu a client will see: published pages only, in their order, without empty groups."""
		private = get_private_documents()
		hidden = (
			set(frappe.get_all("Wiki Document", filters={"name": ("in", private)}, pluck="doc_key"))
			if private
			else set()
		)
		by_parent: dict[str, list[dict[str, Any]]] = {}
		for item in self.items.values():
			by_parent.setdefault(item.get("parent_key"), []).append(item)

		def children(parent_key: str | None) -> list[dict[str, Any]]:
			nodes = []
			siblings = by_parent.get(parent_key, [])
			for item in sorted(siblings, key=lambda i: (i.get("order_index") or 0, i.get("title") or "")):
				if item["doc_key"] in hidden:
					continue
				inside = children(item["doc_key"]) if item.get("is_group") else []
				node = {
					"name": item["doc_key"],
					"title": item.get("title"),
					"is_group": item.get("is_group"),
					"route": self.prefix + (item.get("route") or ""),
					"is_external_link": item.get("is_external_link"),
					"external_url": item.get("external_url"),
					"children": inside,
					"changed": self._mark(item, inside),
				}
				if node["children"] or (item.get("is_published") and not item.get("is_group")):
					nodes.append(node)
			return nodes

		return children(self.root_key)

	def _mark(self, item: dict[str, Any], inside: list[dict[str, Any]]) -> str | None:
		"""The dot of the menu: « self » on what the draft changes, « inside » on a folder that holds such a page."""
		if item["doc_key"] in self.changed_keys and not item.get("is_external_link"):
			return "self"
		return "inside" if any(node["changed"] for node in inside) else None

	def _changed_pages(self, nodes: list[dict[str, Any] | None]) -> list[dict[str, Any]]:
		return [page for page in _pages_in_order(nodes) if page["changed"]]

	def entry_route(self, doc_key: str | None = None) -> str:
		"""Where the preview opens: the page asked for, a group's first page, else the first changed page of the
		chapter the draft changes most. One film replaced in an earlier chapter opened a draft of ten pages on
		that film's page, and its reader looked for the draft (2026-12-31)."""
		if doc_key:
			item = self.items.get(doc_key)
			if not item:
				_page_not_found()
			if item.get("route") in self.pages_by_route and not item.get("is_group"):
				return self.prefix + item["route"]

		group = _find_node(self.tree, doc_key) if doc_key else None
		chapter = max(self.tree, key=lambda node: len(self._changed_pages([node])), default=None)
		pages = (
			list(_pages_in_order([group]))
			or self._changed_pages([chapter])
			or list(_pages_in_order(self.tree))
		)
		if not pages:
			_page_not_found()
		return pages[0]["route"]

	def get_navigation_data(self, route: str) -> dict:
		"""The same keys as `WikiDocument.get_navigation_data`."""
		page = self.pages_by_route.get(route)
		if not page:
			_page_not_found()

		content = self._content(page)
		rendered_content, toc_headings = render_markdown_with_toc(content)
		if not frappe.db.get_single_value("Wiki Settings", "enable_table_of_contents"):
			toc_headings = []
		adjacent = get_adjacent_documents(self.tree, self.prefix + route)
		parent = self.items.get(page.get("parent_key"))
		return {
			"title": page["title"],
			"route": self.prefix + route,
			"rendered_content": self._point_links_at_the_draft(rendered_content),
			"toc_headings": toc_headings,
			"raw_markdown": content,
			"prev_doc": adjacent["prev"],
			"next_doc": adjacent["next"],
			"edit_link": "",
			"folder_name": parent["title"] if parent and parent["doc_key"] != self.root_key else None,
			"last_updated": pretty_date(page.get("modified")),
			"last_updated_on": format_datetime(page.get("modified")),
			"disable_indexing": 1,
		}

	def get_web_context(self, route: str) -> dict:
		"""The same keys as `WikiDocument.get_web_context`, as a client sees the page: no pencil, no statistics."""
		data = self.get_navigation_data(route)
		page = self.pages_by_route[route]
		space = self.space
		return {
			**data,
			"doc": frappe._dict(name=page["doc_key"], title=data["title"], route=data["route"]),
			"metatags": {"title": f"{_('Preview')} · {data['title']} | {space.space_name}"},
			"head_html": frappe.get_cached_value("Wiki Settings", "Wiki Settings", "head_html"),
			"canonical_url": None,
			"breadcrumbs": None,
			"hide_chrome": False,
			"can_edit": False,
			"show_ai_actions": can_read_space(space.name, "Guest"),
			"wiki_space": space,
			"wiki_spaces_for_switcher": frappe.get_cached_doc(
				"Wiki Document", space.root_group
			).get_switcher_spaces(space.name),
			"navbar_items": process_navbar_items(space.navbar_items) if space.navbar_items else [],
			"favicon": space.favicon,
			"nested_tree": self.tree,
			"expanded_nodes": self._ancestors(page),
			"enable_view_tracking": False,
			"telemetry": {"enabled": False},
			"draft_preview": {
				"title": self.change_request.title,
				"url": f"/{APP_ROUTE}/spaces/{space.name}/change-requests/{self.change_request.name}",
				"unpublished_route": None if page.get("is_published") else data["route"],
				"changed_pages": len(self._changed_pages(self.tree)),
			},
		}

	def _content(self, page: dict[str, Any]) -> str:
		"""The page's text once merged. Text the two sides changed differently is shown as the draft has it."""
		key = page["doc_key"]
		content = get_blob_content_and_hash(page.get("content_blob"))[0]
		base, live = self.base_items.get(key), self.live_items.get(key)
		if key not in self.changed_keys or not base or not live:
			return content
		if live.get("content_blob") in (base.get("content_blob"), page.get("content_blob")):
			return content

		base_content, live_content = (
			get_blob_content_and_hash(s.get("content_blob"))[0] for s in (base, live)
		)
		merged, conflict = merge_content_three_way(
			normalize_merge_text(base_content),
			normalize_merge_text(live_content),
			normalize_merge_text(content),
		)
		return content if conflict else merged

	def _ancestors(self, page: dict[str, Any]) -> set[str]:
		ancestors: set[str] = set()
		parent = self.items.get(page.get("parent_key"))
		while parent and parent["doc_key"] not in ancestors:
			ancestors.add(parent["doc_key"])
			parent = self.items.get(parent.get("parent_key"))
		return ancestors

	def _point_links_at_the_draft(self, html: str) -> str:
		"""A link to a page of the space opens that page in the preview: a new page has no live address yet."""

		def internal(match):
			doc_key, attrs, label = match.groups()
			page = self.items.get(doc_key) or {}
			if not page.get("is_published") or page.get("route") not in self.pages_by_route:
				return label
			return f'<a href="/{quote(self.prefix + page["route"])}"{attrs}>{label}</a>'

		def typed(match):
			route = unquote(match.group(1))
			if route not in self.pages_by_route:
				return match.group(0)
			return f'href="/{quote(self.prefix + route)}{match.group(2) or ""}"'

		return SITE_LINK_PATTERN.sub(typed, WIKI_LINK_PATTERN.sub(internal, html))


def _pages_in_order(nodes: list[dict[str, Any] | None]):
	for node in nodes:
		if not node:
			continue
		if node["is_group"]:
			yield from _pages_in_order(node["children"])
		elif not node["is_external_link"]:
			yield node


def _find_node(nodes: list[dict[str, Any]], doc_key: str) -> dict[str, Any] | None:
	for node in nodes:
		found = node if node["name"] == doc_key else _find_node(node["children"], doc_key)
		if found:
			return found
	return None
