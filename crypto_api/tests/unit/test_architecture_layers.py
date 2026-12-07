"""Architectural boundary tests enforcing layered separation of concerns."""

import ast
from pathlib import Path

APPS_DIR = Path(__file__).resolve().parents[2] / "apps"


def _imported_names(file_path: Path) -> set[str]:
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imports.add(module)
            for alias in node.names:
                imports.add(f"{module}.{alias.name}" if module else alias.name)
    return imports


def test_services_are_decoupled_from_http_and_sql_drivers():
    forbidden_fragments = (
        "HTTPException",
        "Router",
        "JSONResponse",
        "Request",
        "Depends",
        "sqlalchemy",
        "crypto_api.core.http",
    )
    for service_file in APPS_DIR.glob("*/services.py"):
        imports = _imported_names(service_file)
        for imported in imports:
            assert not any(bad in imported for bad in forbidden_fragments), (
                f"{service_file} violates service layer boundary by importing {imported}"
            )


def test_routers_do_not_access_models_or_repositories_directly():
    forbidden_fragments = (".models", ".repositories", "sqlalchemy")
    for router_file in APPS_DIR.glob("*/router.py"):
        imports = _imported_names(router_file)
        for imported in imports:
            assert not any(bad in imported for bad in forbidden_fragments), (
                f"{router_file} violates presentation boundary by importing {imported}"
            )


def test_repositories_do_not_depend_on_presentation_or_services():
    forbidden_fragments = ("Router", "JSONResponse", ".schemas", ".services")
    for repo_file in APPS_DIR.glob("*/repositories.py"):
        imports = _imported_names(repo_file)
        for imported in imports:
            assert not any(bad in imported for bad in forbidden_fragments), (
                f"{repo_file} violates repository boundary by importing {imported}"
            )


def test_wallets_sector_does_not_depend_on_transactions_sector():
    for py_file in (APPS_DIR / "wallets").glob("*.py"):
        imports = _imported_names(py_file)
        for imported in imports:
            assert "apps.transactions" not in imported, (
                f"{py_file} introduces cyclic dependency on transactions sector"
            )
