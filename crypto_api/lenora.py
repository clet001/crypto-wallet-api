#!/usr/bin/env python3
"""Project-local command launcher."""

from importlib import import_module
from pathlib import Path
import sys

from lenapi_bootstrap import configure_project

PROJECT_PACKAGE = Path(__file__).resolve().parent.name


def _prepare_cli():
    configure_project(__file__, PROJECT_PACKAGE)
    project_app = import_module(f"{PROJECT_PACKAGE}.app")
    project_models = import_module(f"{PROJECT_PACKAGE}.app.models")
    sys.modules["app"] = project_app
    sys.modules["app.models"] = project_models


def main():
    _prepare_cli()
    from lenapi.cli import main as lenapi_main

    lenapi_main()


if __name__ == "__main__":
    main()
