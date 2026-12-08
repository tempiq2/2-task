"""Tests for DOT and ASCII visualization."""

import unittest

from src.render import to_ascii, to_dot


class RenderTests(unittest.TestCase):
    """Test escaping, isolated nodes, repeated nodes, and cycles."""

    def test_dot_contains_edge_and_isolated_node(self):
        dot = to_dot({"A": ["B"], "B": [], "C": []})
        self.assertIn('"A" -> "B";', dot)
        self.assertIn('"C";', dot)

    def test_dot_escapes_quotes(self):
        dot = to_dot({'A"B': []})
        self.assertIn('"A\\"B";', dot)

    def test_ascii_cycle_and_repeat(self):
        graph = {"A": ["B", "C"], "B": ["A"], "C": ["B"]}
        tree = to_ascii(graph, "A")
        self.assertIn("A (cycle)", tree)
        self.assertIn("B (seen)", tree)
