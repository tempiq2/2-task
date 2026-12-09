"""Tests for iterative traversal, depth limits, and cycles."""

import unittest

from src import repository
from src.graph import build_graph


class GraphTests(unittest.TestCase):
    """Exercise graphs with cycles, shared nodes and different depths."""

    def setUp(self):
        """Load the shared sample graph."""
        self.repo = repository.TestRepository("examples/test-repository.json")

    def test_cycle_preserved(self):
        graph = build_graph(self.repo, "A", 3)
        self.assertIn("A", graph["D"])
        self.assertEqual(set(graph), {"A", "B", "C", "D", "E"})

    def test_depth_zero(self):
        self.assertEqual(build_graph(self.repo, "A", 0), {"A": []})

    def test_depth_one(self):
        graph = build_graph(self.repo, "A", 1)
        self.assertEqual(graph, {"A": ["B", "C"], "B": [], "C": []})

    def test_shorter_path_revisits_node(self):
        self.repo.graph = {
            "A": ["B", "C"], "B": ["C"], "C": ["D"], "D": []
        }
        graph = build_graph(self.repo, "A", 2)
        self.assertEqual(graph["C"], ["D"])

    def test_missing_root(self):
        with self.assertRaises(ValueError):
            build_graph(self.repo, "Z", 1)
