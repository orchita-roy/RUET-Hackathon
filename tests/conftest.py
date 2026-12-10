from __future__ import annotations

import pytest

import app.main as main
from nightwatch.engine import NightWatch


@pytest.fixture(autouse=True)
def fresh_engine():
    main.engine = NightWatch()
    yield
