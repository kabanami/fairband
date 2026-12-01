"""The start at login (spec 2026-11-27 automatic refresh, 4.7): the one interface through which
``fairband setup`` makes the server start when the user logs in, keeps it started and takes it
away again, whatever the system does to start it. ``fairband.install.systemd`` builds it on Linux.
"""

from typing import Protocol

from fairband.config import Settings


class NotAvailable(Exception):
    """The start at login cannot be registered here; its text is one sentence for the user."""


class StartAtLogin(Protocol):
    """``registered``: whether the start at login is set. ``register``: set it, or set it again
    over what is there; it answers the sentences of what it did. ``restart``: start the server,
    or start it again. ``serves``: whether a server this registration started runs now.
    ``remove``: take the start at login away; it answers the sentences of what it did. An act
    that cannot be done raises ``NotAvailable``."""

    def registered(self) -> bool: ...
    def register(self, settings: Settings) -> list[str]: ...
    def restart(self) -> None: ...
    def serves(self) -> bool: ...
    def remove(self) -> list[str]: ...
