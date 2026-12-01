"""The ``serve`` command before it serves (plan 2026-12-01 automatic refresh, the install, task 1):
it refuses a port another listener holds before it touches the store, and with ``--log-file`` it
writes its output to that file, as a server started at login with no console must. No test starts
a server: uvicorn's ``run`` is replaced, and each port is one the test opened or found free."""

import logging
import socket
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

import fairband.__main__ as cli

QUIETED = ("httpx", "httpcore")


@pytest.fixture(autouse=True)
def quieted_loggers() -> Iterator[None]:
    """The levels of httpx's and httpcore's loggers as the test found them, put back after it:
    ``serve`` sets them to WARNING."""
    levels = {name: logging.getLogger(name).level for name in QUIETED}
    yield
    for name, level in levels.items():
        logging.getLogger(name).setLevel(level)


@pytest.fixture
def server_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """``serve`` on a temporary data and config folder, with no key in the environment."""
    monkeypatch.setenv("FAIRBAND_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.delenv("FAIRBAND_FMP_KEY", raising=False)


def free_port() -> int:
    """A port no listener holds on 127.0.0.1: the system's pick for a socket bound and closed."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
    return port


@pytest.mark.usefixtures("server_env")
def test_serve_on_a_taken_port_ends_with_3_and_leaves_the_store_alone(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        port = taken.getsockname()[1]
        assert cli.port_taken("127.0.0.1", port) is True
        assert cli.main(["serve", "--port", str(port), "--no-schedule"]) == 3
    assert not (tmp_path / "data").exists()  # no store was opened or made
    assert f"port {port} is taken" in caplog.text
    [record] = [r for r in caplog.records if r.name == "fairband"]
    assert record.levelno == logging.ERROR
    assert record.getMessage() == (
        f"port {port} is taken: a Fairband server, or another program, already listens there"
    )


def test_a_free_port_is_not_taken() -> None:
    assert cli.port_taken("127.0.0.1", free_port()) is False


@pytest.mark.usefixtures("server_env")
def test_the_log_file_takes_the_server_s_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_run(app: object, **options: object) -> None:
        # the web server's log formatter asks this of standard output as it starts
        assert sys.stdout.isatty() is False
        print("to standard output")
        print("to standard error", file=sys.stderr)

    monkeypatch.setattr("uvicorn.run", fake_run)
    log = tmp_path / "logs" / "server.log"
    streams = (sys.stdout, sys.stderr)
    try:
        code = cli.main(
            ["serve", "--port", str(free_port()), "--no-schedule", "--log-file", str(log)]
        )
    finally:
        written, (sys.stdout, sys.stderr) = sys.stdout, streams
        if written is not streams[0]:
            written.close()
    assert code == 0
    text = log.read_text(encoding="utf-8")
    assert "to standard output" in text and "to standard error" in text


@pytest.mark.usefixtures("server_env")
def test_the_log_file_appends_and_is_in_place_before_logging_is_set_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The handler ``logging.basicConfig`` makes writes to standard error as it is then, so the
    redirect comes first and the server's first line goes to the file; a file already there keeps
    what it held."""
    log = tmp_path / "server.log"
    log.write_text("an earlier start\n", encoding="utf-8")
    seen: list[str] = []
    monkeypatch.setattr(
        logging, "basicConfig", lambda **options: seen.append(getattr(sys.stderr, "name", ""))
    )
    monkeypatch.setattr("uvicorn.run", lambda app, **options: print("serving"))
    streams = (sys.stdout, sys.stderr)
    try:
        code = cli.main(
            ["serve", "--port", str(free_port()), "--no-schedule", "--log-file", str(log)]
        )
    finally:
        written, (sys.stdout, sys.stderr) = sys.stdout, streams
        if written is not streams[0]:
            written.close()
    assert code == 0
    assert seen == [str(log)]
    assert log.read_text(encoding="utf-8") == "an earlier start\nserving\n"


@pytest.mark.usefixtures("server_env")
def test_a_log_file_that_cannot_be_opened_ends_serve_with_2_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Its folder cannot be made where a file holds the name: ``serve`` says so on standard error,
    which stays where it was, and opens no store."""
    blocker = tmp_path / "blocker"
    blocker.write_text("", encoding="utf-8")
    log = blocker / "server.log"
    streams = (sys.stdout, sys.stderr)
    code = cli.main(["serve", "--port", str(free_port()), "--no-schedule", "--log-file", str(log)])
    assert (sys.stdout, sys.stderr) == streams
    assert code == 2
    assert f"cannot write the log file {log}: " in capsys.readouterr().err
    assert not (tmp_path / "data").exists()
