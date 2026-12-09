"""Tests for reverse dependency traversal."""

import unittest

from src import repository
from src.graph import build_graph
from src.reverse import ReverseSource


class ReverseTests(unittest.TestCase):
    """Check direct and transitive reverse dependencies."""

    def setUp(self):
        """Create a reversed test repository."""
        self.source = ReverseSource(
            repository.TestRepository("examples/test-repository.json")
        )

    def test_direct_reverse(self):
        self.assertEqual(self.source.dependencies("A"), ["D", "F"])

    def test_reverse_with_cycle(self):
        graph = build_graph(self.source, "A", 3)
        self.assertEqual(set(graph["A"]), {"D", "F"})
        self.assertIn("A", graph["B"])

    def test_no_dependents(self):
        self.assertEqual(self.source.dependencies("G"), [])
