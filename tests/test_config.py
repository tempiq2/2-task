"""Tests for command line options."""

import unittest

from src.config import read_args


class ConfigTests(unittest.TestCase):
    """Check valid and invalid input."""

    def test_valid(self):
        args = read_args([
            "--package", "example:demo", "--repository", "https://a.test"
        ])
        self.assertEqual(args.max_depth, 3)
        self.assertFalse(args.test)

    def test_negative_depth(self):
        with self.assertRaises(SystemExit):
            read_args([
                "--package", "example:demo", "--repository", "https://a.test",
                "--max-depth", "-1",
            ])

    def test_invalid_url(self):
        with self.assertRaises(SystemExit):
            read_args(["--package", "x:y", "--repository", "not-an-url"])

    def test_invalid_package(self):
        with self.assertRaises(SystemExit):
            read_args(["--package", "x", "--repository", "https://a.test"])

    def test_invalid_test_file(self):
        with self.assertRaises(SystemExit):
            read_args([
                "--test", "--package", "A", "--repository", "missing.json"
            ])
