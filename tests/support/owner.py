"""The owner's applied override as the engine tests write it (spec 2026-12-05 valuation tab, 5.2):
the principal ``owner``, no actor and no reason, made at ``NOW``."""

from datetime import UTC, datetime

from fairband.engine.overrides import Override, OverrideTag

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)


def OWNER(tag: OverrideTag, value: float | str, id: int = 1) -> Override:
    """The owner's applied override: no actor, and no reason given."""
    return Override(id, tag, value, "owner", None, NOW, "")
