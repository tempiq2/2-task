"""Reverse dependencies for a finite, enumerable repository."""


class ReverseSource:
    """Provide reversed edges for all packages of a test repository."""

    def __init__(self, repository):
        """Build a reverse adjacency list for the complete test repository."""
        self.graph = {name: [] for name in repository.graph}
        for package in repository.graph:
            for dependency in repository.dependencies(package):
                if package not in self.graph[dependency]:
                    self.graph[dependency].append(package)

    def dependencies(self, package):
        """Return packages that directly depend on the requested package."""
        if package not in self.graph:
            raise ValueError(f"test package not found: {package}")
        return self.graph[package]
