# //// Neoffice — added file (no upstream equivalent)
"""The checkbox « public_read » and the Guest row of a space say the same thing, whichever of the two was changed.

The app's Access panel writes the rows and does not know the checkbox. The checkbox won every time: a manager who took the
Guest role out read that it was saved, and the space stayed on the open internet.
"""

import frappe
from frappe.tests import IntegrationTestCase

from wiki.api.wiki_space import update_space_roles
from wiki.permissions import can_read_space
from wiki.tests.factory import WikiFixtureMixin

READ_GUEST = {"role": "Guest", "permission_level": "Read"}
READ_STAFF = {"role": "Wiki User", "permission_level": "Read"}


class TestPublicAccessRow(WikiFixtureMixin, IntegrationTestCase):
	def setUp(self):
		super().setUp()
		before = frappe.db.get_single_value("Wiki Settings", "enable_public_wiki")
		self.addCleanup(frappe.db.set_single_value, "Wiki Settings", "enable_public_wiki", before)
		frappe.db.set_single_value("Wiki Settings", "enable_public_wiki", 1)

	def access(self, space):
		space = frappe.get_doc("Wiki Space", space.name)
		row = any(role.role == "Guest" for role in space.roles)
		return space.public_read, row, can_read_space(space.name, "Guest")

	def test_taking_the_guest_row_out_closes_the_space(self):
		space = self.wiki.space(public_read=1)
		self.assertEqual(self.access(space), (1, True, True))
		left = update_space_roles(space.name, [READ_STAFF])
		self.assertEqual([row["role"] for row in left], ["Wiki User"])
		self.assertEqual(self.access(space), (0, False, False))

	def test_adding_the_guest_row_opens_the_space(self):
		space = self.wiki.space()
		self.assertEqual(self.access(space), (0, False, False))
		update_space_roles(space.name, [READ_STAFF, READ_GUEST])
		self.assertEqual(self.access(space), (1, True, True))

	def test_the_checkbox_still_decides_when_it_is_what_changed(self):
		space = frappe.get_doc("Wiki Space", self.wiki.space(public_read=1).name)
		space.public_read = 0
		space.save()
		self.assertEqual(self.access(space), (0, False, False))
		space.reload()
		space.public_read = 1
		space.save()
		self.assertEqual(self.access(space), (1, True, True))

	def test_changing_another_role_leaves_visitors_as_they_were(self):
		space = self.wiki.space(public_read=1)
		update_space_roles(space.name, [READ_GUEST, READ_STAFF])
		self.assertEqual(self.access(space), (1, True, True))
