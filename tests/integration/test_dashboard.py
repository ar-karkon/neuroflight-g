"""Smoke test: the dashboard renders all four labs without exceptions."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

pytestmark = pytest.mark.integration
APP = Path(__file__).resolve().parents[2] / "dashboard" / "app.py"


def test_dashboard_renders():
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not at.exception, at.exception
    assert [t.label for t in at.tabs] == ["Flight Lab", "Cerebral Lab", "Agent Lab", "Benchmark Lab"]
