"""Provide a fresh login limiter configuration for each pytest case."""

import pytest

import app as module
from login_limits import LoginLimits


@pytest.fixture(autouse=True)
def isolated_login_limits(monkeypatch):
    monkeypatch.setattr(module, "login_limits", LoginLimits())
