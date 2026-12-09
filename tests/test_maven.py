"""Offline Maven metadata and POM tests."""

import unittest
import xml.etree.ElementTree as element_tree

from src.maven import Coordinate, MavenRepository


POMS = {
    "g/parent/1/parent-1.pom": """<project>
      <properties><lib.version>2</lib.version></properties>
      <dependencyManagement><dependencies><dependency>
        <groupId>g</groupId><artifactId>lib</artifactId>
        <version>${lib.version}</version>
      </dependency></dependencies></dependencyManagement>
    </project>""",
    "g/app/1/app-1.pom": """<project>
      <parent><groupId>g</groupId><artifactId>parent</artifactId>
        <version>1</version></parent>
      <dependencies><dependency><groupId>g</groupId>
        <artifactId>lib</artifactId></dependency></dependencies>
    </project>""",
    "g/app/maven-metadata.xml": """<metadata><versioning>
      <release>1</release></versioning></metadata>""",
}


class FakeRepository(MavenRepository):
    """Return deterministic XML without network access."""

    def fetch(self, path):
        """Read one XML fixture."""
        return element_tree.fromstring(POMS[path])


class MavenTests(unittest.TestCase):
    """Check parent, managed version and metadata handling."""

    def test_parent_and_management(self):
        repo = FakeRepository("https://example.invalid")
        coordinate = repo.resolve_root("g:app")
        self.assertEqual(coordinate, Coordinate("g", "app", "1"))
        result = repo.direct_dependencies(coordinate)
        self.assertEqual(result[0].coordinate, Coordinate("g", "lib", "2"))

    def test_reject_range(self):
        repo = FakeRepository("https://example.invalid")
        with self.assertRaises(ValueError):
            repo.resolve_root("g:app", "[1,2)")
