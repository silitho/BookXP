"""No test reads or writes the settings of the person running it."""
import pytest

from bkx import core


@pytest.fixture(autouse=True)
def own_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("BKX_CONFIG", str(tmp_path / "config.json"))
    yield
    core.use_names(None)
