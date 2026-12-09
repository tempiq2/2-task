"""Read Maven metadata and POM files using only the standard library."""

from dataclasses import dataclass, field
import re
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
import xml.etree.ElementTree as element_tree

TIMEOUT = 20
COORDINATE_PART_COUNT = 3
PROPERTY = re.compile(r"\$\{([^}]+)\}")
SAFE_PART = re.compile(r"[A-Za-z0-9_.+-]+")


@dataclass(frozen=True)
class Coordinate:
    """Identify a Maven artifact version."""

    group: str
    artifact: str
    version: str

    def __str__(self):
        """Return the standard Maven coordinate."""
        return f"{self.group}:{self.artifact}:{self.version}"


@dataclass(frozen=True)
class Dependency:
    """A declared dependency with its scope and optional flag."""

    coordinate: Coordinate
    scope: str = "compile"
    optional: bool = False


@dataclass
class Model:
    """The supported effective model of a POM."""

    properties: dict = field(default_factory=dict)
    management: dict = field(default_factory=dict)
    dependencies: list = field(default_factory=list)


def text(element, name, default=""):
    """Read a direct XML child using namespace-insensitive names."""
    for child in element:
        if child.tag.split("}")[-1] == name:
            return (child.text or "").strip()
    return default


def child(element, name):
    """Return a direct child with the requested local name."""
    return next((item for item in element
                 if item.tag.split("}")[-1] == name), None)


def expand(value, properties):
    """Substitute known POM properties until the expression stabilizes."""
    for _ in range(len(properties) + 2):
        updated = PROPERTY.sub(lambda m: properties.get(m[1], m[0]), value)
        if updated == value:
            break
        value = updated
    return value


def checked_part(value, label):
    """Reject unresolved properties, ranges, and unsafe path components."""
    if not SAFE_PART.fullmatch(value or "") or value in (".", ".."):
        raise ValueError(f"unsupported or missing {label}: {value!r}")
    return value


def parse_coordinate(value):
    """Parse a coordinate with its explicit version."""
    pieces = value.split(":")
    if len(pieces) != COORDINATE_PART_COUNT:
        raise ValueError(f"expected group:artifact:version, got {value!r}")
    return Coordinate(*(checked_part(part, "coordinate") for part in pieces))


class MavenRepository:
    """Fetch POM and metadata directly from a Maven-compatible repository."""

    def __init__(self, url):
        """Initialize a repository and caches."""
        self.url = url.rstrip("/")
        self.models = {}
        self.active = set()

    def fetch(self, path):
        """Fetch and parse an XML document."""
        url = f"{self.url}/{path}"
        request = Request(url, headers={"User-Agent": "maven-graph-18/1.0"})
        try:
            with urlopen(request, timeout=TIMEOUT) as response:
                return element_tree.fromstring(response.read())
        except (
            URLError, OSError, element_tree.ParseError, ValueError
        ) as error:
            raise ValueError(f"cannot read {url}: {error}") from error

    def artifact_path(self, group, artifact):
        """Build the repository path for group and artifact identifiers."""
        checked_part(group, "groupId")
        checked_part(artifact, "artifactId")
        group_path = "/".join(quote(p, safe="") for p in group.split("."))
        return f"{group_path}/{quote(artifact, safe='')}"

    def resolve_root(self, package, version=None):
        """Resolve the root using metadata release/latest if unspecified."""
        group, artifact = package.split(":", 1)
        if not version:
            path = self.artifact_path(group, artifact) + "/maven-metadata.xml"
            versioning = child(self.fetch(path), "versioning")
            if versioning is None:
                raise ValueError(f"no versioning metadata for {package}")
            version = text(versioning, "release") or text(versioning, "latest")
        checked_part(version, "version")
        return Coordinate(group, artifact, version)

    def pom(self, coordinate):
        """Fetch a POM by coordinate."""
        path = self.artifact_path(coordinate.group, coordinate.artifact)
        version = checked_part(coordinate.version, "version")
        filename = f"{coordinate.artifact}-{version}.pom"
        return self.fetch(f"{path}/{quote(version, safe='')}/{filename}")

    def model(self, coordinate):
        """Resolve supported inheritance and dependency management."""
        if coordinate in self.models:
            return self.models[coordinate]
        if coordinate in self.active:
            raise ValueError(f"cyclic parent or BOM references: {coordinate}")
        self.active.add(coordinate)
        try:
            result = self.build_model(coordinate)
            self.models[coordinate] = result
            return result
        finally:
            self.active.remove(coordinate)

    def parent_model(self, root):
        """Load a parent POM when it is declared."""
        parent = child(root, "parent")
        if parent is None:
            return Model()
        parts = [text(parent, name) for name in ("groupId", "artifactId",
                                                 "version")]
        return self.model(parse_coordinate(":".join(parts)))

    def build_model(self, coordinate):
        """Merge a parent, local properties, management, and dependencies."""
        root = self.pom(coordinate)
        parent = self.parent_model(root)
        properties = dict(parent.properties)
        node = child(root, "properties")
        if node is not None:
            properties.update({x.tag.split("}")[-1]: (x.text or "").strip()
                               for x in node})
        self.set_project_properties(properties, coordinate, root)
        management = dict(parent.management)
        self.merge_management(root, properties, management)
        deps = {str(d.coordinate).rsplit(":", 1)[0]: d
                for d in parent.dependencies}
        for dep in self.read_dependencies(root, properties, management):
            key = f"{dep.coordinate.group}:{dep.coordinate.artifact}"
            deps[key] = dep
        return Model(properties, management, list(deps.values()))

    def set_project_properties(self, props, coordinate, root):
        """Set standard project and parent properties."""
        for prefix in ("project", "pom"):
            props[f"{prefix}.groupId"] = coordinate.group
            props[f"{prefix}.artifactId"] = coordinate.artifact
            props[f"{prefix}.version"] = coordinate.version
        parent = child(root, "parent")
        if parent is not None:
            for name in ("groupId", "artifactId", "version"):
                props[f"project.parent.{name}"] = text(parent, name)
                props[f"parent.{name}"] = text(parent, name)

    def merge_management(self, root, props, management):
        """Merge local managed dependencies and imported BOMs."""
        section = child(root, "dependencyManagement")
        if section is not None:
            section = child(section, "dependencies")
        if section is None:
            return
        for item in section:
            if item.tag.split("}")[-1] != "dependency":
                continue
            self.add_managed(item, props, management)

    def add_managed(self, item, props, management):
        """Add one management declaration or import one BOM."""
        group = expand(text(item, "groupId"), props)
        artifact = expand(text(item, "artifactId"), props)
        version = expand(text(item, "version"), props)
        scope = expand(text(item, "scope"), props)
        kind = expand(text(item, "type"), props)
        key = (group, artifact)
        if scope == "import" and kind == "pom":
            bom = parse_coordinate(f"{group}:{artifact}:{version}")
            for bom_key, bom_version in self.model(bom).management.items():
                management.setdefault(bom_key, bom_version)
        elif version:
            management[key] = version

    def read_dependencies(self, root, props, management):
        """Read direct dependencies from a POM, excluding management entries."""
        section = child(root, "dependencies")
        if section is None:
            return []
        result = []
        for item in section:
            if item.tag.split("}")[-1] == "dependency":
                result.append(self.read_dependency(item, props, management))
        return result

    def read_dependency(self, item, props, management):
        """Resolve the coordinates and attributes of one dependency."""
        group = expand(text(item, "groupId"), props)
        artifact = expand(text(item, "artifactId"), props)
        version = text(item, "version")
        version = version or management.get((group, artifact), "")
        version = expand(version, props)
        coordinate = parse_coordinate(f"{group}:{artifact}:{version}")
        scope = expand(text(item, "scope", "compile"), props)
        optional = expand(text(item, "optional", "false"), props) == "true"
        return Dependency(coordinate, scope, optional)

    def direct_dependencies(self, coordinate):
        """Get direct dependencies, including scopes excluded from the graph."""
        return self.model(coordinate).dependencies
