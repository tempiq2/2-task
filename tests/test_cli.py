"""End-to-end command-line tests without network access."""

import subprocess
import sys
import unittest


class CliTests(unittest.TestCase):
    """Run the application as a Python module."""

    def run_cli(self, *args):
        """Run against the test fixture and capture output."""
        command = [sys.executable, "-m", "src", "--test", "--repository",
                   "examples/test-repository.json", "--package", "A", *args]
        return subprocess.run(command, text=True, capture_output=True,
                              check=False)

    def test_dot_and_tree(self):
        result = self.run_cli("--max-depth", "2", "--ascii")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"A" -> "B"', result.stdout)
        self.assertIn("`-- C", result.stderr)

    def test_reverse_stage(self):
        result = self.run_cli("--stage", "4", "--max-depth", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("A: D, F", result.stdout)

    def test_stage_one(self):
        result = self.run_cli("--stage", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("package = A", result.stdout)
