from collections import defaultdict
from collections.abc import Iterable

import frappe
from frappe.utils import cint, cstr

from ravi_products.shop.catalog import UNSET_ORDER
from ravi_products.shop.utils import first_free, slugify

GROUP_FIELDS = ["name", "item_group_name", "parent_item_group", "ravi_display_order"]
ANCHOR_PREFIX = "category-"


class CategoryTree:
	"""The ERPNext Item Group tree as the website shows it: only the groups that hold a listed product,
	directly or in a group below them, at any depth, siblings in their Website Display Order.

	Built from one Item Group query, whatever the number of groups. `holding` is the set of groups the
	listed products are filed under, so a product appears once, under its own Item Group.
	"""

	def __init__(self, holding: Iterable[str]):
		self.holding = set(holding)
		self.groups = {}
		self.children = defaultdict(list)
		for group in frappe.get_all("Item Group", fields=GROUP_FIELDS, order_by="lft asc"):
			self.groups[group.name] = group
			self.children[group.parent_item_group or ""].append(group)
		for siblings in self.children.values():
			siblings.sort(key=group_order)
		self.listed = self.find_listed()
		self.taken = set()
		self.nodes = self.build()

	def find_listed(self) -> set[str]:
		"""Groups holding a product, and every group above them."""
		listed = set()
		for name in self.holding:
			while name in self.groups and name not in listed:
				listed.add(name)
				name = self.groups[name].parent_item_group
		return listed

	def build(self) -> list[frappe._dict]:
		"""The listed groups under the tree's root, each with its listed subgroups. The root itself
		("All Item Groups") only gets a node, without children, when a product is filed directly on it."""
		nodes = []
		for root in self.children[""]:
			if root.name in self.holding:
				nodes.append(self.node(root, []))
			nodes += self.branch(root.name)
		return nodes

	def branch(self, parent: str) -> list[frappe._dict]:
		return [self.node(group) for group in self.children[parent] if group.name in self.listed]

	def node(self, group, children: list | None = None) -> frappe._dict:
		node = frappe._dict(name=group.name, title=group.item_group_name or group.name, anchor=self.anchor(group))
		node.children = self.branch(group.name) if children is None else children
		return node

	def anchor(self, group) -> str:
		"""A unique page anchor for the group's section, which the Products page's category strip links
		to. Given in tree order, so it stays the same while the listed groups are unchanged."""
		base = ANCHOR_PREFIX + (slugify(group.item_group_name or group.name) or "group")
		anchor = first_free(base, self.taken.__contains__)
		self.taken.add(anchor)
		return anchor


def group_order(group) -> tuple:
	return (cint(group.ravi_display_order) or UNSET_ORDER, cstr(group.item_group_name or group.name).lower())


def walk(nodes: list) -> list:
	"""Nodes in reading order: each group, then its subgroups."""
	flat = []
	for node in nodes:
		flat.append(node)
		flat += walk(node.children)
	return flat
