"""The install tests: the settings of a temporary home (``settings``), so no test reads or writes
the real config folder."""

from pathlib import Path

import pytest

from fairband.config import Settings, load_settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return load_settings(env={}, home=tmp_path)
