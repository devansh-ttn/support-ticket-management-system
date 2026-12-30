"""No code path may set `status` except `TicketService.change_status` (phase 6 DoD)."""

import ast
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "src" / "app"


def _status_writes(path: Path) -> list[tuple[str, int]]:
    hits: list[tuple[str, int]] = []
    tree = ast.parse(path.read_text())
    for func in (
        n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)
    ):
        for node in ast.walk(func):
            targets = (
                node.targets
                if isinstance(node, ast.Assign)
                else [node.target]
                if isinstance(node, ast.AugAssign | ast.AnnAssign)
                else []
            )
            for target in targets:
                if isinstance(target, ast.Attribute) and target.attr == "status":
                    hits.append((func.name, node.lineno))
            # setattr(ticket, "status", ...) and dynamic setattr loops
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "setattr"
                and len(node.args) > 1
                and isinstance(node.args[1], ast.Constant)
                and node.args[1].value == "status"
            ):
                hits.append((func.name, node.lineno))
    return hits


def test_only_change_status_assigns_ticket_status() -> None:
    writers = {
        f"{path.relative_to(APP)}::{name}"
        for path in APP.rglob("*.py")
        for name, _ in _status_writes(path)
    }
    assert writers == {"services/ticket.py::change_status"}


def test_generic_update_cannot_receive_status() -> None:
    from app.schemas.ticket import TicketUpdate

    assert "status" not in TicketUpdate.model_fields
