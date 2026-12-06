#!/usr/bin/env python3
"""Project-local command launcher."""

from lenapi_bootstrap import configure_project
configure_project(__file__)

from lenapi.cli import main


if __name__ == "__main__":
    main()
