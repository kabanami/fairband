"""The schedule tests' store: a migrated temporary database (``db_path``), a connection to it
(``conn``) and the factory a scheduled piece of work opens its own from (``conn_factory``)."""

import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing
from pathlib import Path

import pytest

from fairband.store.db import connect, migrate


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "f.db"
    with closing(connect(path)) as conn:
        migrate(conn)
    return path


@pytest.fixture
def conn(db_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(connect(db_path)) as conn:
        yield conn


@pytest.fixture
def conn_factory(db_path: Path) -> Callable[[], sqlite3.Connection]:
    return lambda: connect(db_path)
