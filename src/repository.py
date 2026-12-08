"""Dependency sources for test graphs and Maven artifacts."""

import json
import re
from pathlib import Path

RUNTIME_SCOPES = {"compile", "runtime"}
NAME = re.compile(r"[A-Z]+")


class TestRepository:
    """A finite repository described by a JSON adjacency map."""

    def __init__(self, path):
        """Read and validate test packages and their dependencies."""
        try:
            self.graph = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"cannot read test repository: {error}") from error
        self.validate()

    def validate(self):
        """Check names, types, and references."""
        if not isinstance(self.graph, dict):
            raise ValueError("test repository must be a JSON object")
        for package, dependencies in self.graph.items():
            if not NAME.fullmatch(package) or not isinstance(
                dependencies, list
            ):
                raise ValueError(f"invalid test package entry: {package!r}")
            for dependency in dependencies:
                if not isinstance(dependency, str) or (
                    dependency not in self.graph
                ):
                    raise ValueError(f"unknown dependency {dependency!r}")

    def dependencies(self, package):
        """Return the direct neighbors of a test package."""
        if package not in self.graph:
            raise ValueError(f"test package not found: {package}")
        return list(dict.fromkeys(self.graph[package]))


class MavenGraphSource:
    """Adapt resolved POM dependencies to the graph interface."""

    def __init__(self, repository):
        """Wrap a Maven repository."""
        self.repository = repository

    def dependencies(self, package):
        """Return nonoptional compile and runtime dependencies."""
        dependencies = self.repository.direct_dependencies(package)
        return [item.coordinate for item in dependencies
                if item.scope in RUNTIME_SCOPES and not item.optional]
