"""Import-lint: `routers -> services -> repositories -> models`, one direction only."""

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[2] / "src" / "app"

# layer -> app layers it must NOT import
FORBIDDEN: dict[str, set[str]] = {
    "models": {"routers", "services", "repositories"},
    "repositories": {"routers", "services"},
    "services": {"routers"},
    "routers": {"repositories"},
    "domain": {"routers", "services", "repositories"},
}
# Services take a typed `Actor`, never Litestar request objects.
SERVICE_FORBIDDEN_THIRD_PARTY = {"litestar"}


def _imports(path: Path) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            modules |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module)
    return modules


def _layer_files() -> list[tuple[str, Path]]:
    return [(layer, file) for layer in FORBIDDEN for file in sorted((APP / layer).glob("*.py"))]


@pytest.mark.parametrize(("layer", "file"), _layer_files(), ids=lambda v: getattr(v, "name", v))
def test_layer_imports_only_flow_downwards(layer: str, file: Path) -> None:
    offending = {
        module
        for module in _imports(file)
        if module.startswith("app.") and module.split(".")[1] in FORBIDDEN[layer]
    }
    assert not offending, f"{layer}/{file.name} must not import {sorted(offending)}"


@pytest.mark.parametrize("file", sorted((APP / "services").glob("*.py")), ids=lambda f: f.name)
def test_services_do_not_import_litestar(file: Path) -> None:
    offending = {m for m in _imports(file) if m.split(".")[0] in SERVICE_FORBIDDEN_THIRD_PARTY}
    assert not offending, f"services/{file.name} must not import {sorted(offending)}"


def test_the_checker_sees_every_layer() -> None:
    layers = {layer for layer, _ in _layer_files()}
    assert layers == set(FORBIDDEN)
