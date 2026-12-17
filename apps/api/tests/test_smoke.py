"""Smoke tests for the SARLens API Python 3.12 foundation."""

from __future__ import annotations

import sys

import sarlens_api


def test_python_minor_version_is_locked_to_3_12() -> None:
    assert sys.version_info[:2] == (3, 12)


def test_api_package_import_and_status() -> None:
    status = sarlens_api.get_service_status()
    assert status == {
        "service": "sarlens-api",
        "version": "0.1.0",
        "status": "foundation",
    }
