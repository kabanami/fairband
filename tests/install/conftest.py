"""The install tests: the settings of a temporary home (``settings``) and the double of a machine
over a temporary home (``machine``), so no test reads or writes the real config folder or acts on
the real machine."""

from pathlib import Path

import pytest
from support.install import Machine

from fairband.config import Settings, load_settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return load_settings(env={}, home=tmp_path)


@pytest.fixture
def machine(tmp_path: Path) -> Machine:
    home = tmp_path / "home"
    home.mkdir()
    return Machine(home)
