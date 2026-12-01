# Automatic Refresh, Part 3: Install Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A new user gets from `uv sync` to a valued Screen with one command, `fairband setup`,
and no press on the page; and the server starts by itself when the user logs in, with no
terminal open, on Linux, on Windows and on WSL2.

**Architecture:** A new package `fairband.install` holds the pieces of `fairband setup`: the
writer of the keys file, one `System` object through which every act on the machine goes (a
program run, the Windows Run key, the clock, the terminal), and three ways to start at login
behind one interface: a systemd user unit on Linux, a value in the user's Run key on Windows,
and on WSL2 the unit with linger, one value of `.wslconfig` and a Run value that starts the
distribution with `wslg.exe`. The setup's flow takes its `System` as an argument, so every test
runs it on a double and no test touches systemd, the registry, `.wslconfig` or the user's home.
The server gains two small things the install needs: it refuses a taken port before it touches
the store, and it can write its output to a log file. The page gains the sentence of a store
with no FMP key.

**Tech Stack:** Python 3.13 (`getpass`, `tomllib`, `subprocess`, `winreg` on Windows alone),
FastAPI, plain ES5 scripts; pytest on doubles, on both of the CI's systems (Ubuntu and Windows).

**Spec:** `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md`. Read it first; section
numbers below are its. This plan builds its part 3 (section 5): 4.7, the no-key sentence of 4.6
point 15, and the README's Quickstart. Parts 1 and 2 are live.

## Rulings and departures, for the founder

Each is Claude's call, made while writing this plan on 2026-12-01 from a survey of the code and
from the vendors' documents (10.3 says that none of 4.7 was tested). Each can be overturned
before the build.

1. **Windows starts Fairband from the user's Run key, not from a shortcut and not from a logon
   task.** 4.7 names a shortcut in the Startup folder (Windows) and a logon task (WSL2). A
   shortcut made from Python needs the script host's COM object, whose future under the removal
   of VBScript Microsoft does not state. A logon task for "any user" needs administrator rights.
   A value under `HKCU\...\CurrentVersion\Run` needs neither, shows in Task Manager's Startup
   apps where the user can turn it off, and is one mechanism for both cases.
2. **On WSL2 the Run value runs `wslg.exe -d <distribution> --exec /bin/true`.** `wslg.exe`
   opens no console window. With `instanceIdleTimeout=-1` the distribution then stays up with no
   lasting process.
3. **`instanceIdleTimeout=-1` goes under `[general]` of `.wslconfig`** and needs WSL 2.5.4 or
   newer; on an older WSL setup says so and leaves the file alone. It applies to every
   distribution and takes effect at WSL's next full start, so setup shows the change, makes it
   on a second yes (4.7), keeps every other line of the file, and never runs `wsl --shutdown`.
4. **Setup checks the key with one call** before it writes the file: a key FMP refuses is asked
   again. 4.7 does not ask for this; without it a wrong key shows as three failed downloads.
5. **Setup refuses to go on where a server it did not register already answers.** The server
   reads the key once, at its start, and a second server on a taken port would mark a running
   refresh interrupted before it failed. Setup says how to stop the running one.
6. **`fairband setup --remove` takes the unit and the Run value away** and leaves linger and
   `.wslconfig` as they are, with one sentence that says so: both are settings of the system,
   and `.wslconfig` is shared by every distribution.
7. **A server with no console writes a log file**, `server.log` in the data folder: under
   `pythonw.exe` there is no output, and the web server's first log line would fail on it.
8. **macOS and a Linux with no systemd user session get no start at login**; setup says so and
   does every other step.

Three questions on the acceptance (section 7, point 3), with the founder's answers of
2026-12-01:

- **A clean account.** The design asks for a clean user account on each system. On his own
  account the store is full, so the first pull is not seen. The first pull is accepted on
  scratch folders and the start at login on his real account ("ok option B"); a real new
  Windows user is for later, before other people are told to install.
- **Native Windows** is run ("yes"): a clone on the Windows side, his key typed there by him,
  and a first pull of about 45,000 calls into a second store. Of the Windows test of
  2026-11-24, uv and its Python 3.13 are still on the Windows side; the clone, in `%TEMP%`, was
  deleted that day, and no key or data folder stands there.
- **Native Linux** is not tried, and that is accepted ("no need to test on a Linux box"): the
  unit is the same one WSL uses; it is tested on WSL's systemd and on the CI's doubles, and the
  README says so. "The focus now is covering windows in its 2 flavors."

## Global Constraints

- Work only in the worktree `.claude/worktrees/automatic-refresh-install`, on the branch
  `worktree-automatic-refresh-install`. Never edit the main checkout: the live server serves its
  page files.
- Never start a server on the live data folder (`~/.local/share/fairband`) and never send a
  write to the live server. A scratch server takes a scratch data folder, a spare port and
  `--no-schedule` (`CLAUDE.md`).
- **No test and no step of the build changes the machine.** No test runs `systemctl`,
  `loginctl`, `reg.exe`, `wslg.exe`, `cmd.exe`, `powershell.exe` or `claude`, opens the
  registry, writes under the real home, or reads or writes a real `.wslconfig`: every such act
  goes through `System`, and the tests give a double. The real acts run in Task 8's acceptance
  alone, on the founder's word, and nothing there needs administrator rights.
- No test calls a vendor or reads the real clock. Test fixtures are synthetic.
- **The key** is never printed, echoed, logged or stored outside `keys.toml`: not in a unit
  file, not in a Run value, not in a progress line, not in an error's words (an error names the
  file's path alone), not in a command setup prints or runs.
- No change to `fairband.engine.METHOD_VERSION`, to the policy file or its version, to the
  schema, to an MCP tool's name or arguments, or to an agent's write.
- `mypy src` and the tests run on Ubuntu and on Windows in the CI. Code that is one system's
  alone (`winreg`, `os.getuid`, a file's mode) stands behind `sys.platform` in a form mypy
  reads, and a test that needs one system is skipped on the other as `tests/support/system.py`
  does it.
- Scripts stay in the files' own manner: `var`, `function`, no arrow functions, a block comment
  on each function.
- Every test is written first and seen to fail. A test that is removed or rewritten is named in
  the message of the commit that does it.
- Exact names, words and values:
  - the command `fairband setup` and its flag `--remove`; the flag `fairband serve --log-file
    PATH`; the exit code 3 of a `serve` whose port is taken;
  - the unit `fairband.service` in `$XDG_CONFIG_HOME/systemd/user/` (else
    `~/.config/systemd/user/`), with `Restart=on-failure`, `RestartSec=5` and
    `WantedBy=default.target`; the commands `systemctl --user daemon-reload`, `enable --now`,
    `disable --now`, `restart`, `is-active`, `is-system-running`; `loginctl enable-linger`;
  - the Run key `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, the value's name
    `Fairband`, a command of 260 characters at most;
  - `.wslconfig` in the Windows user's profile folder, the section `[general]`, the line
    `instanceIdleTimeout=-1`, WSL 2.5.4 or newer;
  - the log file `server.log` in the data folder;
  - the answer of `GET /api/refresh/current` gains `fmpKey`, true or false, with or without a
    run alive;
  - the Screen's sentence: "Fairband has no FMP key. Run `fairband setup`.", the command in the
    code font;
  - the keys file's form, as `config.py` reads it: `fmp` under `[keys]`, `plan` under `[fmp]`,
    the plans `ultimate` and `premium`.
- Every dispatched subagent, reviewers included, runs on Opus 5.5 at xhigh (the founder,
  2026-11-10).
- Before every commit, from the worktree, with no pipe after a step:
  `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q`.
  A commit of documents alone runs the short check of `CLAUDE.md`.
- A commit message is one plain sentence in the imperative and ends with
  `Co-Authored-By: Claude <model> <noreply@anthropic.com>`, naming the model that wrote the
  change. Nothing is pushed without the founder's word.

## Review Focus

Each is pinned by a test in the task named.

1. **A server that already runs**, the founder's own case. Setup must start no second server and
   interrupt no refresh: `serve` on a taken port ends before it opens the store, and setup asks
   the port first (Tasks 1 and 7).
2. **The key in the wrong place.** After a whole setup on the double, the key's text stands in
   the keys file and nowhere else: not in what the console printed, a unit, a Run value, a
   command run or a raised error (Tasks 3 and 7).
3. **A `.wslconfig` that holds other settings.** The founder's has `[wsl2]` and
   `[experimental]`. The merge keeps every line and its line ends, adds `[general]` where there
   is none, replaces an older `instanceIdleTimeout` in place, and writes nothing where the line
   already stands (Task 6).
4. **A path with a space.** `C:\Users\First Last\...` and a Linux home with a space: the unit's
   `ExecStart` and the Run value quote the program, and a Run command over 260 characters is
   refused with a sentence, not cut (Tasks 4 and 5).
5. **A machine that lacks a piece.** No systemd user session, Windows programs switched off in
   WSL, no `wslg.exe`, no `claude` on the path, standard input that is no terminal: setup says
   what it could not do in one sentence each and does the other steps; `--remove` where nothing
   is registered says so and ends well (Tasks 4, 6 and 7).

---

### Task 1: A server that refuses a taken port and can write a log file

**Files:**
- Modify: `src/fairband/__main__.py`
- Test: `tests/test_cli_serve.py` (new), `tests/test_package.py`

**Interfaces:**
- Consumes: `_serve`, `_build_parser`, `_HOST`, `DEFAULT_PORT` (`__main__.py`).
- Produces:
  - `fairband serve --log-file PATH`: before anything is logged, the server's standard output
    and standard error become that file, opened for appending in UTF-8 with line buffering, its
    folder made where missing. Without the flag nothing changes.
  - `def port_taken(host: str, port: int) -> bool` in `__main__.py`: whether a listener answers
    a connection there.
  - `_serve` asks `port_taken` first: where it is, it logs "port <N> is taken: a Fairband
    server, or another program, already listens there" and returns 3, before the settings'
    folders are made, the store is opened or migrated, or a refresh is marked interrupted.

- [ ] **Step 1: Write the failing tests** in `tests/test_cli_serve.py`

```python
def test_serve_on_a_taken_port_ends_with_3_and_leaves_the_store_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("FAIRBAND_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.delenv("FAIRBAND_FMP_KEY", raising=False)
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        port = taken.getsockname()[1]
        assert cli.port_taken("127.0.0.1", port) is True
        assert cli.main(["serve", "--port", str(port), "--no-schedule"]) == 3
    assert not (tmp_path / "data").exists()              # no store was opened or made
    assert f"port {port} is taken" in caplog.text


def test_a_free_port_is_not_taken() -> None:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    assert cli.port_taken("127.0.0.1", port) is False


def test_the_log_file_takes_the_server_s_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAIRBAND_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.delenv("FAIRBAND_FMP_KEY", raising=False)

    def fake_run(app: object, **options: object) -> None:
        # the web server's log formatter asks this of standard output as it starts
        assert sys.stdout.isatty() is False
        print("to standard output")
        print("to standard error", file=sys.stderr)

    monkeypatch.setattr("uvicorn.run", fake_run)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    log = tmp_path / "logs" / "server.log"
    streams = (sys.stdout, sys.stderr)
    try:
        code = cli.main(["serve", "--port", str(port), "--no-schedule", "--log-file", str(log)])
    finally:
        sys.stdout, sys.stderr = streams
    assert code == 0
    text = log.read_text(encoding="utf-8")
    assert "to standard output" in text and "to standard error" in text
```

In `tests/test_package.py`: `parse_args(["serve", "--log-file", "x.log"]).log_file` is the path,
and it is `None` without the flag.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/test_cli_serve.py tests/test_package.py`
Expected: FAIL, no `port_taken` and an unknown argument `--log-file`.

- [ ] **Step 3: Add the flag, `port_taken` and the check to `_serve`.** The test of the log file
  puts the real streams back at its end; the redirect itself is `main`'s first act for `serve`,
  so it also holds under `pythonw.exe`, where the two streams are `None`.

- [ ] **Step 4: Run the two files and see them pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/__main__.py tests/test_cli_serve.py tests/test_package.py
git commit -m "Make serve refuse a taken port before it opens the store, and write its output to a log file where one is given."
```

### Task 2: The key on the page

**Files:**
- Modify: `src/fairband/web/app.py`, `src/fairband/__main__.py`, `src/fairband/config.py`,
  `src/fairband/web/static/app.js`, `src/fairband/web/static/controls.js`,
  `playbook/fairband-research/reference/tools.md`
- Test: `tests/web/test_refresh_api.py`, `tests/web/test_header.py`, `tests/web/header.mjs`,
  `tests/test_config.py`

**Interfaces:**
- Consumes: `create_app`, the handler `refresh_current` and `progress_json`; `emptySentence`,
  `noSnapshot`, `runningKind` and the redraw as a run is first seen (part 2).
- Produces:
  - `create_app(..., has_fmp_key: bool = True)`; `_serve` passes `keys.fmp is not None`.
  - `GET /api/refresh/current` answers `"fmpKey": true | false` beside `refresh`, in both of its
    forms.
  - `controls.js`: `FairbandPage.fmpKey = function () {...}`: what the last answer said, and
    `true` before any answer. Where the value changes while the Screen holds no snapshot, the
    Screen is drawn again, as it is when a run is first seen.
  - `app.js`: where the Screen holds no snapshot, no first pull's sentence is held and
    `fmpKey()` is `false`, the Screen draws "Fairband has no FMP key. Run `fairband setup`.",
    the words `fairband setup` in a `code` element. A full run alive still draws the first
    pull's sentence.
  - `MissingKey`'s sentence begins "no fmp key: run `fairband setup`, or set fmp under [keys]
    in ..." and keeps the rest of its words.

- [ ] **Step 1: Write the failing tests**

In `tests/web/test_refresh_api.py`: every test that pins the whole answer gains `"fmpKey": True`
(the file's `NO_RUN` and its neighbours; each rewritten test is named in the commit message),
and two new tests:

```python
def test_the_answer_says_that_the_server_holds_no_key(client_without_key) -> None:
    assert client_without_key.get("/api/refresh/current").json()["fmpKey"] is False


def test_serve_tells_the_app_whether_it_holds_a_key(serve_handing, monkeypatch) -> None:
    monkeypatch.delenv("FAIRBAND_FMP_KEY", raising=False)
    assert serve_handing()["has_fmp_key"] is False       # the kwargs `create_app` was given
```

In `tests/web/test_header.py`, through `tests/web/header.mjs`:

- `test_a_store_with_no_key_draws_its_sentence`: placeholders or no row, the answer holds no
  run and `fmpKey` false: the Screen's text is "Fairband has no FMP key. Run fairband setup.",
  its `code` element holds `fairband setup`, and no table is drawn.
- `test_a_first_pull_keeps_its_sentence_whatever_the_key`: a `full` run alive with `fmpKey`
  false: the first pull's sentence.
- `test_the_sentence_follows_the_key`: `fmpKey` false, then true with no run: the Screen moves
  to "No snapshots yet. Run a refresh." with no read of the rows.
- `test_a_screen_with_snapshots_draws_its_table_whatever_the_key`.

In `tests/test_config.py`: the test of `MissingKey`'s words expects the new beginning.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_refresh_api.py tests/web/test_header.py tests/test_config.py`
Expected: FAIL, no `fmpKey` in the answer.

- [ ] **Step 3: Build it.** The tools' reference page (`playbook/.../tools.md`) names the keys of
  `refresh_status`'s answer: add `fmpKey` there. The design's 4.6 point 15 is brought up to date
  in Task 8.

- [ ] **Step 4: Run the three files and see them pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband tests/web tests/test_config.py playbook/fairband-research/reference/tools.md
git commit -m "Say on the Screen that a store with no FMP key needs fairband setup, the refresh's state carrying whether the server holds a key."
```

### Task 3: The keys file's writer

**Files:**
- Create: `src/fairband/install/__init__.py`, `src/fairband/install/keys_file.py`
- Test: `tests/install/__init__.py`, `tests/install/test_keys_file.py`

**Interfaces:**
- Consumes: `keys_path(settings)`, `load_keys`, `Settings` (`config.py`); `plan_named`
  (`plans.py`).
- Produces, in `fairband.install.keys_file`:

```python
def keys_text(key: str, plan: str, before: str | None = None) -> str
def write_keys_file(settings: Settings, key: str, plan: str) -> Path
```

  - `keys_text`: the keys file's whole text with `fmp` under `[keys]` and `plan` under `[fmp]`.
    With `before`, the text of a file already there, every other table and name of it is kept
    as `tomllib` reads it, and its comments are lost (the file is written again from its
    values). A key that holds a quote, a backslash or a line end is written as TOML asks, so
    `load_keys` reads back the same key. A `before` that is no TOML is a `ValueError` that
    names no value.
  - `write_keys_file`: makes the config folder where missing (mode 700 where the system knows
    modes), writes the text to a temporary file in that folder made with mode 600 from its
    first byte, and puts it in the keys file's place whole. It answers the path. A plan that
    `plan_named` refuses is a `ValueError` and nothing is written.

- [ ] **Step 1: Write the failing tests** in `tests/install/test_keys_file.py`

```python
KEY = 'k"ey\\with-odd\'chars'


def test_the_written_file_reads_back_the_same_key_and_plan(settings: Settings) -> None:
    path = write_keys_file(settings, KEY, "Premium ")
    keys = load_keys(settings, env={})
    assert keys.fmp == KEY and keys.plan == plan_named("premium")
    assert path == settings.config_dir / "keys.toml"


@needs_linux_file_modes
def test_the_file_is_the_user_s_alone_from_its_first_byte(settings: Settings) -> None:
    path = write_keys_file(settings, "abc", "ultimate")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert list(path.parent.iterdir()) == [path]         # no temporary file is left


def test_other_tables_of_a_file_already_there_are_kept(settings: Settings) -> None:
    settings.config_dir.mkdir(parents=True)
    (settings.config_dir / "keys.toml").write_text('[keys]\nfmp = "old"\nother = "x"\n')
    write_keys_file(settings, "new", "ultimate")
    data = tomllib.loads((settings.config_dir / "keys.toml").read_text())
    assert data["keys"] == {"fmp": "new", "other": "x"} and data["fmp"]["plan"] == "ultimate"


def test_a_plan_the_code_does_not_know_writes_nothing(settings: Settings) -> None:
    with pytest.raises(ValueError, match="ultimate or premium"):
        write_keys_file(settings, "abc", "starter")
    assert not (settings.config_dir / "keys.toml").exists()


def test_an_unreadable_file_s_error_names_no_value(settings: Settings) -> None:
    with pytest.raises(ValueError) as raised:
        keys_text("abc", "ultimate", before='[keys]\nfmp = "SECRET')
    assert "SECRET" not in str(raised.value)
```

`settings` is a fixture of `tests/install/conftest.py`: `load_settings` on a temporary home.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/install/test_keys_file.py`
Expected: FAIL, `No module named 'fairband.install'`.

- [ ] **Step 3: Write the two functions.** No added package: the text is written by hand for
  strings and plain tables, the only forms a keys file holds; a value of another form in
  `before` is a `ValueError` that names its table and name, never its value.

- [ ] **Step 4: Run the file and see it pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/install tests/install
git commit -m "Add the writer of the keys file, the user's alone from its first byte."
```

### Task 4: The system, and the start at login on Linux

**Files:**
- Create: `src/fairband/install/system.py`, `src/fairband/install/login.py`,
  `src/fairband/install/systemd.py`, `tests/support/install.py`
- Test: `tests/install/test_system.py`, `tests/install/test_systemd.py`

**Interfaces:**
- Produces, in `fairband.install.system`:

```python
Platform = Literal["linux", "wsl", "windows", "other"]

@dataclass(frozen=True)
class Ran:
    code: int          # 127 where the program is not found; the run never raises
    out: str           # standard output and standard error together

class RunKey(Protocol):                      # the user's Run key (Task 5 and Task 6 build two)
    def get(self, name: str) -> str | None: ...
    def put(self, name: str, command: str) -> None: ...
    def delete(self, name: str) -> bool: ...

@dataclass(frozen=True)
class System:
    platform: Platform
    environ: Mapping[str, str]
    home: Path
    python: Path                             # the interpreter that runs setup
    run: Callable[[Sequence[str], Path | None], Ran]     # a list, no shell; the second is cwd
    which: Callable[[str], str | None]

def detect(sys_platform: str, environ: Mapping[str, str], release: str) -> Platform
def this_system() -> System
```

  - `detect`: `"windows"` for `win32`; for `linux`, `"wsl"` where `WSL_DISTRO_NAME` is set or
    the kernel's release holds `microsoft`, else `"linux"`; `"other"` for anything else.
- In `fairband.install.login`:

```python
class NotAvailable(Exception):
    """The start at login cannot be registered here; its text is one sentence for the user."""

class StartAtLogin(Protocol):
    def registered(self) -> bool: ...
    def register(self, settings: Settings) -> list[str]: ...   # the sentences of what it did
    def restart(self) -> None: ...                             # start the server, or again
    def serves(self) -> bool: ...        # whether a server this registration started runs now
    def remove(self) -> list[str]: ...
```

- In `fairband.install.systemd`:

```python
UNIT = "fairband.service"

def unit_path(system: System) -> Path
def unit_text(system: System, settings: Settings) -> str
class SystemdUnit:                           # a StartAtLogin
    def __init__(self, system: System) -> None
```

  - `unit_text`: `[Unit]` with `Description=Fairband`; `[Service]` with
    `ExecStart="<python>" -m fairband serve`, the interpreter's absolute path in double quotes,
    `Restart=on-failure`, `RestartSec=5`, and one `Environment="NAME=value"` line for each of
    `FAIRBAND_DATA_DIR`, `XDG_DATA_HOME` and `XDG_CONFIG_HOME` that `system.environ` holds, and
    for no other name (never `FAIRBAND_FMP_KEY`); `[Install]` with `WantedBy=default.target`.
  - `register`: raises `NotAvailable("This system has no systemd user session, so Fairband
    cannot start at login here.")` where `systemctl --user is-system-running` prints neither
    `running` nor `degraded`; else writes the unit, runs `daemon-reload` and `enable --now`.
  - `restart`: `systemctl --user restart fairband.service`. `serves`: `is-active` prints
    `active`. `registered`: the unit file is there.
  - `remove`: `disable --now`, deletes the file, `daemon-reload`; where no file is there it does
    nothing and says "Fairband was not set to start at login."
- In `tests/support/install.py`: `Machine`, a double that builds a `System` over a temporary
  home: `ran`, every argv in order; `answers`, what a program prints by its first words (for
  example `("systemctl", "--user", "is-system-running")` gives `Ran(0, "running\n")`); `found`,
  the programs `which` finds; an in-memory `RunKey`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize(
    ("sys_platform", "environ", "release", "expected"),
    [("win32", {}, "", "windows"), ("linux", {"WSL_DISTRO_NAME": "Ubuntu"}, "", "wsl"),
     ("linux", {}, "6.6.87.2-microsoft-standard-WSL2", "wsl"), ("linux", {}, "6.8.0", "linux"),
     ("darwin", {}, "", "other")],
)
def test_the_platform_is_told_from_three_facts(sys_platform, environ, release, expected) -> None:
    assert detect(sys_platform, environ, release) == expected


def test_the_unit_quotes_a_path_with_a_space_and_names_no_key(machine: Machine) -> None:
    machine.python = Path("/home/first last/fairband/.venv/bin/python")
    machine.environ |= {"FAIRBAND_DATA_DIR": "/data/f b", "FAIRBAND_FMP_KEY": "SECRET"}
    text = unit_text(machine.system(), machine.settings())
    assert 'ExecStart="/home/first last/fairband/.venv/bin/python" -m fairband serve' in text
    assert 'Environment="FAIRBAND_DATA_DIR=/data/f b"' in text
    assert "SECRET" not in text and "FAIRBAND_FMP_KEY" not in text
    assert "Restart=on-failure" in text and "WantedBy=default.target" in text


def test_register_writes_the_unit_and_enables_it(machine: Machine) -> None:
    unit = SystemdUnit(machine.system())
    said = unit.register(machine.settings())
    assert unit_path(machine.system()).read_text() == unit_text(machine.system(), machine.settings())
    assert machine.ran[-2:] == [["systemctl", "--user", "daemon-reload"],
                                ["systemctl", "--user", "enable", "--now", "fairband.service"]]
    assert unit.registered() and said


@pytest.mark.parametrize("answer", [Ran(1, "Failed to connect to bus: No medium found\n"),
                                    Ran(127, ""), Ran(1, "offline\n")])
def test_no_user_session_registers_nothing(machine: Machine, answer: Ran) -> None:
    machine.answers[("systemctl", "--user", "is-system-running")] = answer
    with pytest.raises(NotAvailable, match="no systemd user session"):
        SystemdUnit(machine.system()).register(machine.settings())
    assert not unit_path(machine.system()).exists()


def test_a_degraded_session_is_a_session(machine: Machine) -> None:
    machine.answers[("systemctl", "--user", "is-system-running")] = Ran(1, "degraded\n")
    SystemdUnit(machine.system()).register(machine.settings())


def test_remove_disables_deletes_and_reloads_and_says_so_where_nothing_is_there(machine) -> None:
    unit = SystemdUnit(machine.system())
    assert unit.remove() == ["Fairband was not set to start at login."] and machine.ran == []
    unit.register(machine.settings())
    unit.remove()
    assert not unit.registered()
    assert machine.ran[-2:] == [["systemctl", "--user", "disable", "--now", "fairband.service"],
                                ["systemctl", "--user", "daemon-reload"]]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/install/test_system.py tests/install/test_systemd.py`
Expected: FAIL, no `fairband.install.system`.

- [ ] **Step 3: Write the three modules and the double.** `this_system` is the one place that
  reads `sys.platform`, `os.environ`, `platform.release()` and `subprocess.run`; one test calls
  it and asserts its platform against the system the test runs on, and nothing else.

- [ ] **Step 4: Run the two files and see them pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/install tests/install tests/support/install.py
git commit -m "Add the install's view of the system and the start at login as a systemd user unit."
```

### Task 5: The start at login on Windows

**Files:**
- Create: `src/fairband/install/windows.py`
- Test: `tests/install/test_windows.py`

**Interfaces:**
- Consumes: `System`, `RunKey`, `StartAtLogin`, `NotAvailable` (Task 4); `serve --log-file`
  (Task 1).
- Produces:

```python
RUN_NAME = "Fairband"
RUN_LIMIT = 260

def windowed_python(python: Path) -> Path
def launch_command(system: System, settings: Settings) -> list[str]
def run_value(words: Sequence[str]) -> str
class WinregRunKey:                          # a RunKey over `winreg`; Windows alone
class WindowsRun:                            # a StartAtLogin
    def __init__(self, system: System, key: RunKey, spawn: Callable[[Sequence[str]], None]) -> None
```

  - `windowed_python`: `pythonw.exe` beside the interpreter; `NotAvailable("No pythonw.exe
    stands beside <path>, so Fairband cannot start without a console window.")` where there is
    none.
  - `launch_command`: `[<pythonw>, "-m", "fairband", "serve", "--log-file",
    <data folder>\server.log]`.
  - `run_value`: the words as one Windows command line, each word that holds a space or a quote
    in double quotes (`subprocess.list2cmdline`); over `RUN_LIMIT` characters it raises
    `NotAvailable` with the count and the limit.
  - `WindowsRun.register`: puts the value under `RUN_NAME`, then `restart`. `restart`: `spawn`
    the launch command, detached, where no server answers on the port (`port_taken`, Task 1).
    `serves`: always false: Windows gives the registration no way to tell whose server answers
    nor to stop it, so setup treats any server that answers as one to stop by hand (Task 7,
    step 0). `remove`: deletes the value; a running server is left running, and the sentence
    says so.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_launcher_runs_with_no_console_and_writes_a_log(machine: Machine) -> None:
    machine.windows(python=r"C:\Users\First Last\fairband\.venv\Scripts\python.exe")
    words = launch_command(machine.system(), machine.settings())
    assert words[0].endswith(r"Scripts\pythonw.exe") and words[1:4] == ["-m", "fairband", "serve"]
    assert words[4] == "--log-file" and words[5].endswith("server.log")
    value = run_value(words)
    assert value.startswith('"C:\\Users\\First Last\\fairband\\.venv\\Scripts\\pythonw.exe" -m')


def test_a_command_past_260_characters_is_refused_whole(machine: Machine) -> None:
    with pytest.raises(NotAvailable, match="260"):
        run_value(["C:\\" + "d" * 250 + "\\pythonw.exe", "-m", "fairband", "serve"])


def test_no_pythonw_is_said_in_a_sentence(machine: Machine) -> None:
    machine.windows(python=r"C:\py\python.exe", pythonw=False)
    with pytest.raises(NotAvailable, match="pythonw.exe"):
        launch_command(machine.system(), machine.settings())


def test_register_puts_the_value_and_starts_the_server_once(machine: Machine) -> None:
    run = WindowsRun(machine.system(), machine.run_key, machine.spawned.append)
    run.register(machine.settings())
    assert machine.run_key.get("Fairband") == run_value(launch_command(machine.system(), machine.settings()))
    assert len(machine.spawned) == 1
    machine.serving = True
    run.restart()
    assert len(machine.spawned) == 1                     # a server answers: none is started


def test_remove_deletes_the_value_and_leaves_the_server(machine: Machine) -> None:
    run = WindowsRun(machine.system(), machine.run_key, machine.spawned.append)
    run.register(machine.settings())
    said = run.remove()
    assert machine.run_key.get("Fairband") is None and any("still runs" in s for s in said)
```

One more test, skipped off Windows as `tests/support/system.py` skips by system: `WinregRunKey`
puts, gets and deletes a value under a name of the test's own, and deletes it in a `finally`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/install/test_windows.py`
Expected: FAIL, no `fairband.install.windows`.

- [ ] **Step 3: Write the module.** `winreg` is imported inside `if sys.platform == "win32":`,
  so `mypy src` passes on both systems.

- [ ] **Step 4: Run the file and see it pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/install/windows.py tests/install/test_windows.py tests/support/install.py
git commit -m "Add the start at login on Windows as a value of the user's Run key that starts the server with no console."
```

### Task 6: The start at login on WSL2

**Files:**
- Create: `src/fairband/install/wsl.py`
- Test: `tests/install/test_wsl.py`

**Interfaces:**
- Consumes: `SystemdUnit` (Task 4), `RunKey`, `run_value`, `RUN_NAME` (Task 5), `System`.
- Produces:

```python
IDLE_LINE = "instanceIdleTimeout=-1"

def wsl_version(system: System) -> tuple[int, int, int] | None
def windows_path(system: System, linux_or_variable: str) -> Path | None
def wslconfig_path(system: System) -> Path | None
def with_idle_off(text: str | None) -> str | None
class RegExeRunKey:                          # a RunKey over `reg.exe`, from inside WSL
class WslStart:                              # a StartAtLogin
    def __init__(self, system: System, confirm: Callable[[str], bool]) -> None
```

  - `wsl_version`: the first three numbers of `wsl.exe --version`'s first line; `None` where
    the program is not found or prints no version. Its output may come in UTF-16.
  - `wslconfig_path`: `.wslconfig` in the Windows user's profile folder as a Linux path: the
    folder asked with `cmd.exe /c echo %USERPROFILE%` run from `/mnt/c`, turned with
    `wslpath -u`; `None` where either fails.
  - `with_idle_off`: the file's text with `IDLE_LINE` under `[general]`; `None` where the text
    already holds it there with nothing to change. `text` of `None` is no file. Every other
    line is kept as it is; the file's own line ends (`\r\n` or `\n`) are used for the lines
    added; an `instanceIdleTimeout` of another value under `[general]` is replaced in place; a
    key of that name under another section is left alone; names are matched whatever their
    case, as WSL reads them.
  - `WslStart.register`, in this order, each step's sentence in its answer:
    1. the unit, as `SystemdUnit.register` (its `NotAvailable` goes out: with no unit nothing
       else is done);
    2. `loginctl enable-linger`; a failure is a sentence, not an error;
    3. `.wslconfig`: where `wsl_version` is under 2.5.4 or unknown, a sentence and no change;
       else where `with_idle_off` answers a text, `confirm` is asked with the path and the two
       lines to add and the words "applies to every WSL distribution" and "at WSL's next full
       start"; on a yes the file is written, on a no a sentence says the distribution will stop
       after its last terminal closes;
    4. the Run value: `"<Program Files>\WSL\wslg.exe" -d <distribution> --exec /bin/true`
       through `RegExeRunKey`, the distribution from `WSL_DISTRO_NAME`; where `wslg.exe` is not
       there, `wsl.exe` in its place and a sentence that a console window will show for a
       moment; where `reg.exe` cannot run (Windows programs switched off), a sentence with the
       value to add by hand.
  - `restart` and `serves` are the unit's. `remove`: the unit's `remove` and the Run value's
    delete, and one sentence: "Linger and the line in .wslconfig are left as they are."

- [ ] **Step 1: Write the failing tests**

```python
FOUNDERS = "[wsl2]\r\nmemory=20GB\r\nswap=16GB\r\n\r\n[experimental]\r\nautoMemoryReclaim=gradual\r\n"


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (None, "[general]\ninstanceIdleTimeout=-1\n"),
        (FOUNDERS, FOUNDERS + "\r\n[general]\r\ninstanceIdleTimeout=-1\r\n"),
        ("[general]\ninstanceIdleTimeout=15000\nx=1\n", "[general]\ninstanceIdleTimeout=-1\nx=1\n"),
        ("[General]\nInstanceIdleTimeout = -1\n", None),
        ("[general]\nx=1\n[wsl2]\ninstanceIdleTimeout=5\n",
         "[general]\nx=1\ninstanceIdleTimeout=-1\n[wsl2]\ninstanceIdleTimeout=5\n"),
        ("# a comment\n[wsl2]\nmemory=8GB", "# a comment\n[wsl2]\nmemory=8GB\n\n[general]\ninstanceIdleTimeout=-1\n"),
    ],
)
def test_the_merge_keeps_every_other_line(before: str | None, after: str | None) -> None:
    assert with_idle_off(before) == after


@pytest.mark.parametrize(("printed", "version"), [
    ("WSL version: 2.6.1.0\nKernel version: 6.6.87.2-1\n", (2, 6, 1)),
    ("W\x00S\x00L\x00 \x00v\x00e\x00r\x00s\x00i\x00o\x00n\x00:\x00 \x002\x00.\x005\x00.\x004\x00.\x000\x00", (2, 5, 4)),
    ("", None),
])
def test_the_version_is_read_from_the_first_line(machine, printed, version) -> None:
    machine.wsl(version_output=printed)
    assert wsl_version(machine.system()) == version


def test_register_does_the_four_steps_in_order(machine: Machine) -> None:
    machine.wsl(distribution="Ubuntu", wslconfig=FOUNDERS)
    asked: list[str] = []
    said = WslStart(machine.system(), lambda q: asked.append(q) or True).register(machine.settings())
    programs = [argv[0] for argv in machine.ran]
    assert programs.index("systemctl") < programs.index("loginctl") < programs.index("reg.exe")
    assert ["loginctl", "enable-linger"] in machine.ran
    assert machine.wslconfig_text().endswith("[general]\r\ninstanceIdleTimeout=-1\r\n")
    assert "every WSL distribution" in asked[0] and "next full start" in asked[0]
    assert machine.run_key.get("Fairband") == '"C:\\Program Files\\WSL\\wslg.exe" -d Ubuntu --exec /bin/true'
    assert ["wsl.exe", "--shutdown"] not in machine.ran and said


def test_a_no_leaves_wslconfig_and_does_the_other_steps(machine: Machine) -> None:
    machine.wsl(distribution="Ubuntu", wslconfig=FOUNDERS)
    said = WslStart(machine.system(), lambda q: False).register(machine.settings())
    assert machine.wslconfig_text() == FOUNDERS and machine.run_key.get("Fairband")
    assert any("stop after its last terminal closes" in s for s in said)


def test_an_older_wsl_is_told_and_its_file_left(machine: Machine) -> None:
    machine.wsl(distribution="Ubuntu", version_output="WSL version: 2.4.13.0\n", wslconfig=FOUNDERS)
    said = WslStart(machine.system(), lambda q: True).register(machine.settings())
    assert machine.wslconfig_text() == FOUNDERS and any("2.5.4" in s for s in said)


@pytest.mark.parametrize("missing", ["reg.exe", "wslg.exe", "cmd.exe"])
def test_a_missing_windows_piece_is_a_sentence_and_the_unit_stands(machine, missing) -> None:
    machine.wsl(distribution="Ubuntu", wslconfig=FOUNDERS, without=missing)
    said = WslStart(machine.system(), lambda q: True).register(machine.settings())
    assert unit_path(machine.system()).exists() and said


def test_remove_takes_the_unit_and_the_value_and_says_what_stays(machine: Machine) -> None:
    machine.wsl(distribution="Ubuntu", wslconfig=FOUNDERS)
    start = WslStart(machine.system(), lambda q: True)
    start.register(machine.settings())
    said = start.remove()
    assert not start.registered() and machine.run_key.get("Fairband") is None
    assert "Linger and the line in .wslconfig are left as they are." in said
    assert "instanceIdleTimeout=-1" in machine.wslconfig_text()
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/install/test_wsl.py`
Expected: FAIL, no `fairband.install.wsl`.

- [ ] **Step 3: Write the module.** The file is written through a temporary file in its own
  folder, as the schedule file is. `RegExeRunKey` runs `reg.exe query`, `add ... /f` and
  `delete ... /f` on the Run key, each as a list with no shell.

- [ ] **Step 4: Run the file and see it pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/install/wsl.py tests/install/test_wsl.py tests/support/install.py
git commit -m "Add the start at login on WSL2: the unit, linger, the idle value of .wslconfig on a second yes and a Run value that starts the distribution with no console."
```

### Task 7: `fairband setup`

**Files:**
- Create: `src/fairband/install/flow.py`
- Modify: `src/fairband/__main__.py`
- Test: `tests/install/test_flow.py`, `tests/test_cli_setup.py`, `tests/test_package.py`

**Interfaces:**
- Consumes: Tasks 1 to 6; `load_keys`, `keys_path`, `FMP_KEY_ENV` (`config.py`); the keys of
  the `refresh` object of `GET /api/refresh/current` (`stage`, `done`, `failed`, `remaining`);
  the stages' words of `controls.js`'s `STAGE_WORDS`, copied into the flow as a table.
- Produces:

```python
@dataclass(frozen=True)
class Console:
    say: Callable[[str], None]
    ask: Callable[[str], str]                # one line, echoed
    ask_hidden: Callable[[str], str]         # one line, not echoed
    interactive: bool                        # standard input is a terminal

@dataclass(frozen=True)
class Parts:                                 # what the flow needs from outside; all doubled in tests
    system: System
    console: Console
    settings: Settings
    login: StartAtLogin | None               # None where this platform has none
    check_key: Callable[[str, str], str | None]   # a sentence where FMP refuses the key
    serving: Callable[[], bool]              # a server answers on the port
    current: Callable[[], Mapping[str, Any] | None]   # the refresh state's answer, None on a fault
    start_here: Callable[[], Callable[[], int]]   # start the server as a child; answers its wait
    open_page: Callable[[str], bool]
    sleep: Callable[[float], None]
    repo: Path | None                        # the clone's root where the playbook stands

def run_setup(parts: Parts) -> int
def run_remove(parts: Parts) -> int
def login_for(system: System, confirm: Callable[[str], bool]) -> StartAtLogin | None
def progress_line(refresh: Mapping[str, Any]) -> str
```

  - `fairband setup` and `fairband setup --remove` in `__main__.py` build the real `Parts` and
    call the two functions.
  - `run_setup`, in this order:
    0. Where `console.interactive` is false: "Run fairband setup in a terminal: it asks for your
       FMP key." and 2. Where `serving()` is true and (`login` is `None` or not
       `login.serves()`): "A server already answers on port 8470. Stop it, then run fairband
       setup again." and 1; on Windows the sentence adds where to stop it: Task Manager, the
       process `pythonw.exe`.
    1. **The key.** Where `FAIRBAND_FMP_KEY` is set: one sentence that the key comes from the
       environment, and no question. Else, where a keys file holds a key: "A keys file is
       already at <path>. Replace its FMP key? [y/N]: "; a no keeps the file. Else, or on a
       yes: "FMP API key (the input is hidden): " through `ask_hidden`, an empty answer asked
       again; "Your FMP plan, ultimate or premium [ultimate]: ", an answer `plan_named` refuses
       asked again; `check_key`: a sentence back prints it and asks the key again, three times
       at most, then 1; then `write_keys_file` and the path said.
    2. **The start at login.** Where `login` is `None`: one sentence that this system has none.
       Else "Start Fairband when you log in? [Y/n]: "; on a yes `login.register`, each
       sentence said; a `NotAvailable` is said and the flow goes on with no start at login.
    3. **The server.** Registered: `login.restart()`. Not registered: `start_here()` and
       "The server runs in this terminal. Keep it open; Ctrl-C stops Fairband."
    4. **The progress and the page.** Wait up to 60 seconds for `serving()`, else a sentence
       with the log's place and 1. `open_page("http://127.0.0.1:8470")`; a false prints the
       address. Read `current()` every 2 seconds: a `full` run alive draws `progress_line` (on
       one line that is written again where the console is a terminal); the flow goes on when
       no run is alive after one was seen, or when none came in 90 seconds (the store already
       holds its data). Then "Fairband is ready at http://127.0.0.1:8470".
    5. **Claude Code.** Where `repo` is known: the two commands with the clone's path in them
       (on Windows the junction's command of `docs/agents.md` in the link's place); where
       `claude` is on the path, "Register Fairband's tools and its research playbook in Claude
       Code now? [Y/n]: " and on a yes both are run and each result said; else both are
       printed. Where `repo` is `None`, the README's two lines are printed as they stand.
    6. Where the server is this terminal's child: wait for it and answer its code. Else 0.
  - Ctrl-C in step 4 or 5 ends setup with 130 and one sentence: where the start at login is
    registered, that the server goes on running.
  - `progress_line`: the stage's words and the count, for example `fetching 461 of 1,570`
    (`done + failed` of `done + failed + remaining`), the words alone where the total is 0.
  - `run_remove`: `login.remove()`'s sentences, or the one sentence where the platform has no
    start at login; 0. It asks nothing and touches no key.
  - `login_for`: `SystemdUnit` on Linux, `WindowsRun` on Windows, `WslStart` on WSL, `None`
    elsewhere.

- [ ] **Step 1: Write the failing tests** in `tests/install/test_flow.py`

A fixture `parts` builds `Parts` over `Machine` with a scripted console (`answers`, the lines
typed in order; `printed`, everything said and every question), a `check_key` that accepts, a
login double that records its calls, a `current` that plays a list of answers, and a `sleep`
that only counts.

```python
KEY = "sk-live-0123456789abcdef"


def test_a_whole_setup_keeps_the_key_in_the_keys_file_alone(parts, machine) -> None:
    parts.console_answers(KEY, "premium", "y", "n")       # the key, the plan, login, Claude
    parts.plays([None, FULL_AT(0, 1570), FULL_AT(461, 1109), NO_RUN])
    assert run_setup(parts.build()) == 0
    assert load_keys(machine.settings(), env={}).fmp == KEY
    everything = "\n".join(parts.printed) + repr(machine.ran) + repr(machine.run_key.values)
    everything += "".join(p.read_text() for p in machine.files_outside_the_keys_file())
    assert KEY not in everything
    assert parts.hidden_questions == ["FMP API key (the input is hidden): "]
    assert "fetching 461 of 1,570" in "\n".join(parts.printed)
    assert "Fairband is ready at http://127.0.0.1:8470" in parts.printed


def test_a_server_that_already_answers_stops_setup_before_any_question(parts, machine) -> None:
    machine.serving = True
    assert run_setup(parts.build()) == 1
    assert parts.asked == [] and "Stop it, then run fairband setup again." in parts.printed[-1]
    assert not keys_path(machine.settings()).exists() and parts.login.calls == []


def test_a_server_the_registration_started_is_restarted_for_the_new_key(parts, machine) -> None:
    machine.serving, parts.login.is_serving, parts.login.is_registered = True, True, True
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 0
    assert "restart" in parts.login.calls


def test_a_key_fmp_refuses_is_asked_again_and_never_written(parts, machine) -> None:
    parts.check_key_answers("FMP refused this key.", None)
    parts.console_answers("wrong", "", KEY, "", "n", "n")
    assert run_setup(parts.build()) == 0
    assert load_keys(machine.settings(), env={}).fmp == KEY and "wrong" not in "\n".join(parts.printed)


def test_a_keys_file_already_there_is_kept_on_a_no(parts, machine) -> None:
    write_keys_file(machine.settings(), "old-key", "ultimate")
    parts.console_answers("", "n", "n")                   # keep the key, no login, no Claude
    assert run_setup(parts.build()) == 0
    assert load_keys(machine.settings(), env={}).fmp == "old-key" and parts.hidden_questions == []


def test_a_key_in_the_environment_is_not_asked(parts, machine) -> None:
    machine.environ["FAIRBAND_FMP_KEY"] = KEY
    parts.console_answers("n", "n")
    assert run_setup(parts.build()) == 0
    assert parts.hidden_questions == [] and KEY not in "\n".join(parts.printed)


def test_no_start_at_login_runs_the_server_in_this_terminal(parts, machine) -> None:
    parts.console_answers(KEY, "", "n", "n")
    parts.child_exits_with(0)
    assert run_setup(parts.build()) == 0
    assert parts.started_here == 1 and any("Keep it open" in line for line in parts.printed)


def test_a_start_at_login_this_system_lacks_is_said_and_setup_goes_on(parts, machine) -> None:
    parts.login.refuses(NotAvailable("This system has no systemd user session, so Fairband cannot start at login here."))
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 0
    assert any("no systemd user session" in line for line in parts.printed) and parts.started_here == 1


def test_a_store_that_holds_its_data_is_ready_after_90_seconds_with_no_run(parts) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([NO_RUN] * 60)
    assert run_setup(parts.build()) == 0 and parts.slept <= 95


def test_input_that_is_no_terminal_asks_nothing(parts) -> None:
    parts.interactive = False
    assert run_setup(parts.build()) == 2 and parts.asked == []


def test_the_two_commands_carry_the_clone_s_path_and_run_on_a_yes(parts, machine) -> None:
    machine.found.add("claude")
    parts.console_answers(KEY, "", "n", "y")
    parts.child_exits_with(0)
    run_setup(parts.build())
    assert ["claude", "mcp", "add", "--scope", "user", "fairband", "--", "uv", "run",
            "--directory", str(parts.repo), "fairband", "mcp"] in machine.ran


def test_remove_asks_nothing_and_touches_no_key(parts, machine) -> None:
    write_keys_file(machine.settings(), "old-key", "ultimate")
    assert run_remove(parts.build()) == 0
    assert parts.asked == [] and parts.login.calls == ["remove"]
    assert load_keys(machine.settings(), env={}).fmp == "old-key"


@pytest.mark.parametrize(("refresh", "line"), [
    ({"stage": "fetch", "done": 460, "failed": 1, "remaining": 1109}, "fetching 461 of 1,570"),
    ({"stage": "universe", "done": 0, "failed": 0, "remaining": 0}, "reading the universe"),
    ({"stage": "value", "done": 5, "failed": 0, "remaining": 0}, "valuing 5 of 5"),
])
def test_the_progress_line(refresh, line) -> None:
    assert progress_line(refresh) == line
```

In `tests/test_cli_setup.py`: `cli.main(["setup"])` and `cli.main(["setup", "--remove"])` call
`run_setup` and `run_remove` (both replaced) with a `Parts` whose `system.platform` is this
system's; in `tests/test_package.py`: `parse_args(["setup", "--remove"]).remove` is true.
One test pins the stages' words against `controls.js`: each word of the flow's table equals
`STAGE_WORDS` there, read as text.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/install/test_flow.py tests/test_cli_setup.py tests/test_package.py`
Expected: FAIL, no `fairband.install.flow`.

- [ ] **Step 3: Write the flow and the command.** The real `Parts`: `ask_hidden` is
  `getpass.getpass`; `check_key` builds a client with the key typed, asks one company's profile
  and answers "FMP refused this key." for a 401 or a 403, `None` for an answer, and for any other
  fault a sentence that the key was not checked, after which the key is taken; `serving` is
  `port_taken`; `current` reads the refresh's state over loopback as `launch/run.py` reads the
  server; `open_page` is `explorer.exe <address>` on WSL and `webbrowser.open` elsewhere;
  `repo` is the folder two above the package where it holds `playbook/fairband-research`.

- [ ] **Step 4: Run the three files and see them pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/install/flow.py src/fairband/__main__.py tests/install/test_flow.py tests/test_cli_setup.py tests/test_package.py
git commit -m "Add fairband setup, which asks for the key, registers the start at login, starts the server and draws the first download, and its --remove."
```

### Task 8: The documents, the look and the acceptance

**Files:**
- Modify: `README.md`, `docs/agents.md`, `docs/backlog.md`,
  `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md`
- Test: the short check of `CLAUDE.md`

- [ ] **Step 1: The README's Quickstart, written again around setup.** Three steps: clone and
  `uv sync`; `uv run fairband setup`, with what it asks and does in four lines; Claude Code's
  two commands, which setup prints or runs. Below them the paragraph on what updates by itself,
  kept; one paragraph "By hand" with the keys file's form and `uv run fairband serve`; one line
  that takes the start at login away (`uv run fairband setup --remove`); and one sentence that
  the start at login is tried on WSL2 and on Windows, and not on native Linux or macOS, unless
  the acceptance shows otherwise. `docs/agents.md` is corrected where it tells the reader to
  write the keys file by hand as the only way.

- [ ] **Step 2: The design and the backlog.** 4.7 is rewritten to what was built (the Run key,
  `wslg.exe`, `[general]`, the WSL version, the log file, the key's check, the refusal where a
  server answers, what `--remove` leaves); 4.6 point 15 gains its third sentence as built; 10.3
  gains the documents read on 2026-12-01 and what they say; the decision log gains one
  paragraph on the build of part 3 with the eight rulings at the head of this plan and the
  founder's answers to its three questions; section 5 and the status paragraph say where part
  3 stands. B-332's row says what part 3 built.

- [ ] **Step 3: The look, in a headless browser** on a scratch store with no keys file and
  `--no-schedule`, in both themes: the Screen draws the no-key sentence with `fairband setup`
  in the code font and no table; with `GET /api/refresh/current` stubbed to `fmpKey` true the
  old sentence. And `fairband setup --remove` and `fairband setup` are each run once on scratch
  folders (`XDG_CONFIG_HOME`, `FAIRBAND_DATA_DIR`) with standard input from no terminal: each
  ends with its sentence and changes nothing.

- [ ] **Step 4: The acceptance with the founder (spec 7, point 3).** Each step needs his word and
  his hands: it changes his machine, and a full stop of WSL ends every terminal, this session's
  too. The steps were set again after the build's task review, each expectation checked against
  the code.
  1. **Before anything.** Read the machine's state: `systemctl --user is-system-running`,
     `loginctl show-user`, the Run key's values, `.wslconfig`. Stop the server that runs by hand
     on port 8470: setup refuses to go on while a server it did not register answers there.
  2. **Setup on scratch folders, WSL2.** In a WSL terminal, `FAIRBAND_DATA_DIR` and
     `XDG_CONFIG_HOME` set to two empty folders, then `uv run fairband setup`, the answer no to
     the start at login, and the answer no to the Claude Code question: a yes acts on his real
     home (`claude mcp add --scope user` and the link in `~/.claude/skills`), whatever the
     scratch folders. Expect: the key asked hidden and checked with one call; the keys file his
     alone (mode 600) in the scratch config folder; the server started in the terminal, its log
     in the scratch data folder; the page opened on Windows with the first pull's sentence; the
     Claude Code question, where `claude` is on the path, and on the no the commands printed;
     the progress; the table at the end and setup's end sentence. About 45,000 calls and 1.2 GB.
     Ctrl-C ends it. The key shows nowhere in the terminal.
  3. **The start at login on his real account, WSL2.** The two variables unset,
     `uv run fairband setup`: his keys file kept on a no to replacing its key; the unit
     registered and its server answering, the unit's sentence naming the interpreter it starts;
     linger on; `.wslconfig`, on his yes, gaining a blank line, `[general]` and
     `instanceIdleTimeout=-1` at its end, since his file has no `[general]` (where one is there,
     the one line alone, under it), every other line kept; the Run value read back as it was
     put, and its sentence saying that it starts the distribution from WSL's next full start. On
     a no, no Run value is put and the sentences say that Fairband runs while a WSL terminal is
     open. His store holds its data, so where no full refresh is due no download starts and
     setup says ready after 90 seconds; where one is due (the design, 4.5), the server starts it
     at its first tick and setup follows it to its end.
  4. **A restart of Windows**, or `wsl --shutdown` in a Windows terminal (which closes every WSL
     window) and a sign-out, since the Run value runs at a logon alone; then a logon, **no
     terminal opened**: the page loads within a few minutes, and still loads ten minutes later.
     Only this step shows that the distribution stays up with no terminal: before WSL's next
     full start it stops after its last terminal closes, as setup's own sentence says. Then, in
     a terminal opened after those ten minutes, `systemctl --user status fairband.service`
     (active since the logon, no restart in its log) and `wsl.exe --version`, both recorded.
     With the unit's server running, press **Test** in the Agents section of the Settings page
     (or **Request research** on a company page): the research window opens, which shows that
     the unit carries the `PATH` and `WSL_DISTRO_NAME` the server finds `wt.exe` by. If it does
     not open, the readout says so and the design documents the limit.
  5. **`uv run fairband setup --remove`:** the unit and the Run value are gone and the unit's
     server stopped; linger and the line in `.wslconfig` are left, as the sentence says.
  6. **Native Windows**, where he answered yes to the question at the head of this plan, with no
     server answering on port 8470: a server inside WSL answers on Windows' localhost too, so
     every WSL server is stopped first. A clone, `uv sync` and `uv run fairband setup` in a
     Windows terminal, a yes to the start at login. Expect: the key asked hidden; the Run value,
     its sentence naming the `pythonw.exe` it starts; no console window that stays;
     `server.log` growing in the data folder; in the middle of the first download, the terminal
     closed: `server.log` keeps growing and the page still answers, which shows the server
     outlives the terminal and `uv`; the first pull to its end, about 45,000 calls into a second
     store; the server still answering after setup has ended; after a sign-out and a sign-in the
     page loads with no terminal; then `--remove` takes the Run value away and its sentence says
     how to stop the server that still runs: check that what it says works in Task Manager.
  7. **The state he keeps.** He chooses whether Fairband starts at login on his real account.
     After steps 5 and 6 nothing is registered, so setup is run once more where he wants it,
     **from the main checkout after the merge**: the unit and the Run value name the
     interpreter of the clone that ran setup, and a worktree deleted later would leave a start
     that fails. Where he keeps no start at login, his server is started by hand as before
     step 1, and he may undo what `--remove` leaves: linger with `loginctl disable-linger`, and
     the line `instanceIdleTimeout=-1` (with `[general]`, where setup added it) taken out of
     `.wslconfig` by hand, which WSL reads at its next full start.
  8. Write what each step showed into the design's decision log as the readout, the WSL
     version and the Windows build with it, and into the memory note.

- [ ] **Step 5: Commit the documents**

```bash
git add README.md docs
git commit -m "Write the README's Quickstart around fairband setup, and record part 3 of the automatic refresh."
```

---

## What this plan leaves out

- The start at login on macOS (the design's non-goals).
- A port other than 8470 for a server started at login, a log file that is cut when it grows,
  and an update of the unit when the clone moves: backlog lines at the end of the build.
