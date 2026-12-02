# Setup: the corrections of part 3's acceptance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Correct the two faults that part 3's acceptance found in the start at login on WSL, and
build the founder's three requests on what `fairband setup` asks and shows.

**Architecture:** No new module. Task 1 changes `install/wsl.py` (linger names the user, the Run
value's command, no Run value where linger failed). Task 2 changes `install/flow.py` (every
question before the server and the download, the progress with a bar, the page opened last, the
plan asked by number, the login question that names Windows). Each task changes the documents
that describe what it changed.

**Tech Stack:** Python 3.13, uv, pytest. No new dependency.

**Spec:** `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md`, section 4.7 and the
decision log (section 11). This plan changes 4.7 where the founder's words of 2026-12-02 and the
acceptance's measurements overrule it; the two tasks write those changes into the design.

## Where this comes from

Part 3 (`docs/superpowers/plans/2026-12-01-automatic-refresh-install.md`) is merged into local
main at 44cdfbf and is under acceptance by the founder's hands on his WSL2 machine (WSL 2.6.1.0,
Windows 10.0.26200). Steps 1 to 5 of that acceptance are done. They found two faults and the
founder gave three requests. His words, 2026-12-02:

1. "the page should not open after answering the 'Start Fairband when you log in? [Y/n]'. the
   loading of data should happen in the terminal with no page opened yet. the terminal should
   mention it is fetching company data, and it should show the count or a progress bar." Then:
   "that fetch should only be in the terminal, and the page should not open yet until after the
   setup is complete ... its confusing to the user that you open a page, but the terminal still
   has setup questions that need to be answered." And: "you can show the count and a progress
   bar together if that works." And: "the page should be opened after all answers in the
   terminal have been supplied so that the user's attention is not split between the page and
   the terminal."
2. On "Your FMP plan, ultimate or premium [ultimate]:": "its not clear to the user what the
   input options are, is it possible to make it clear?"
3. (Fault.) `loginctl enable-linger`, run by setup with no argument, ended with code 1. With no
   argument logind takes the owner of the caller's session, and a WSL shell is in none
   (`/proc/self/cgroup` is `0::/init.scope`, `XDG_SESSION_ID` is empty). Shown on his machine:
   `loginctl enable-linger <his user's name>` ended with code 0, with no password.
4. "the question here is not clear 'Start Fairband when you log in? [Y/n]:'. Be specific, say
   when you login to windows."
5. (Fault.) At the Windows logon a message box showed wslg.exe's usage text, and no server ran
   until a WSL terminal opened. Cause, read in Microsoft's public source
   (github.com/microsoft/WSL, `src/windows/common/WslClient.cpp`, `WslgMain`): wslg.exe accepts
   `-d`/`--distribution`, `-u`/`--user`, `--cd`, `--shell-type <standard|login|none>` and `--`
   alone, and refuses any other word that starts with `-`. `--exec` is a word of wsl.exe alone.
   Shown on his machine: with the Run value
   `"C:\Program Files\WSL\wslg.exe" -d Ubuntu --shell-type none -- /bin/true`, set by hand, a
   restart of Windows showed no message box, systemd started `fairband.service` 12 seconds after
   WSL's kernel with no terminal opened, the server ran as one process for the 14 minutes before
   the first terminal, and the **Test** button opened the research window. Also measured: WSL's
   init starts systemd only when the first session is made (its source says so, at the socket
   that starts the distribution's init), so a distribution that Windows only touches runs no
   unit: the Run value's command is what makes that first session.

Also found by the controller at step 2, to mend with request 1: the last progress line stayed at
`valuing 1,553 of 1,576`, short of the full count, because the run ended between two reads.

## Global Constraints

- Work in this worktree alone: `.claude/worktrees/automatic-refresh-install`. Never `cd` to the
  main checkout. Push nothing.
- Never print, log, store or commit a key: not in a URL, a log line, the database, an error
  message or a test fixture. Never read `~/.config/fairband/keys.toml`.
- Never run on this machine: `fairband setup` (with or without `--remove`), `fairband serve`,
  `systemctl`, `loginctl`, `reg.exe`, `cmd.exe`, `wsl.exe`, `wslg.exe`, `powershell.exe`,
  `claude`. Every one of them is doubled in the tests (`tests/support/install.py`, `Machine`).
- No test calls a vendor, reads the real clock, opens a browser, starts a process that is not a
  Python one-liner of the test's own, or opens a socket.
- Every test passes on `windows-latest` too (the CI runs both systems): no POSIX-only call
  outside a test that is skipped there, paths through `pathlib`.
- Use `uv run` for every command. Before every commit:
  `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q`
  (about 9 minutes; run it once, not after every edit, and never through a pipe that hides its
  exit code).
- TDD: the test first, run it to see it fail for the expected reason, then the code.
- A commit's message is one plain sentence in the imperative, as `git log` shows; it names each
  test it rewrote or replaced, as the last commits on this branch do. It ends with a blank line
  and `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Write the message to a file
  with the Write tool and commit with `git commit -F <file>`.
- Sentences a user reads are plain, complete sentences in the style of the ones beside them. The
  exact texts below are binding: copy them verbatim.
- A line drawn in place is ASCII alone and at most 79 characters, so that it fits an 80-column
  terminal and a Windows console's code page.
- Do not change what this plan does not name: no other question, sentence, order or module.

## Review Focus

1. A progress line longer than the terminal is wide wraps, and the next draw no longer replaces
   it: no line `progress_line` gives, for any stage of `STAGE_WORDS` with counts up to
   `999,999 of 999,999`, is longer than 79 characters. Test in Task 2.
2. A run that ends between two reads leaves the last line short of the full count: a run that
   ended `done` ends with the complete line. Test in Task 2.
3. The plan's answer typed otherwise than the question says: ` 2 `, `PREMIUM`, `0`, `3`, `1.`,
   `two`: the first two are taken, the others get `Type 1 or 2.` and the question again. Test in
   Task 2.
4. Ctrl-C at the Claude Code question, which now comes before the server: with no server
   started it says `Setup stopped.` alone; with the start at login registered in this run it
   says that the server goes on running. Tests in Task 2.
5. A user's name that cannot be read (`id -un` ends with a code other than 0, or prints nothing)
   or that is not one plain word: no `loginctl` runs and the sentence says why. Test in Task 1.

---

### Task 1: Linger for the named user and the Run value's command (`install/wsl.py`)

**Files:**
- Modify: `src/fairband/install/wsl.py` (the module's text, lines 1 to 60; `_linger`, lines
  297 to 306; `register`, lines 264 to 279; `_run_value`, line 361)
- Modify: `tests/install/test_wsl.py`, and `tests/install/test_flow.py` where it holds the Run
  value's text (line 765) or linger's command
- Modify: `tests/support/install.py` only if its `Machine` must answer `id -un`
- Modify: `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md` (4.7, lines about 685
  to 700; 7, line about 847; 10.3, line about 927; a new entry at the end of the decision log)
- Modify: `README.md` (only where it names `loginctl` or the Run value's command; today it does
  not, so most likely nothing)
- Modify: `docs/backlog.md` (the row B-339: take its leftover (1) out, since this task builds it)

**Interfaces:**
- Consumes: `System.run(words, cwd) -> Ran` (`Ran.code`, `Ran.out`), `System.environ`.
- Produces: no new public name. `WslStart.register` and `WslStart.remove` keep their signatures.

**What to build**

1. **The user's name.** `WslStart` reads it with `self._system.run(["id", "-un"], None)`: the
   output stripped. It is good where the code is 0 and the name matches
   `[A-Za-z0-9_][A-Za-z0-9_.-]*\$?` in full (a Linux user's name; the pattern keeps a word that
   starts with `-` away from `loginctl`).
2. **Linger.** `_linger` runs `["loginctl", "enable-linger", <name>]`. Its sentences:
   - done (unchanged): `Linger is on for your user: systemd starts Fairband when this
     distribution starts, with no terminal open.`
   - the name not read: `Your user's name could not be read (`id -un` ended with code {code}), so
     linger was not turned on.` Where the code is 0 and the name is empty or not one plain word,
     the bracket reads `(`id -un` gave no plain name)`.
   - `loginctl` failed: ``The command `loginctl enable-linger {name}` ended with code {code}, so
     linger was not turned on.``
   - after either failure sentence, these two, in this order:
     `Without linger, Fairband starts only when a session of your user opens in this
     distribution, as a WSL terminal does, and stops when the last one closes.`
     and, where the name was read:
     ``To turn linger on by hand, run `loginctl enable-linger {name}`, then run fairband setup
     again.``
3. **No Run value where linger failed** (B-339's leftover 1). In `register`: where linger is not
   on, do what the case without the idle line does for the value: `_take_away()` (an older value
   deleted and said), and put none. The `.wslconfig` step still runs before it, as today. Say
   nothing of the Windows logon there: the three linger sentences say when Fairband starts.
   `_NO_LOGON` stays for the case with linger on and no idle line, as today. `_run_value` then
   loses its `lingers` parameter: it runs only with linger on, and its sentence always carries
   `, and Fairband in it,`.
4. **The Run value's command.** Where the program is wslg.exe (found, or its usual place):
   `[program, "-d", name, "--shell-type", "none", "--", "/bin/true"]`. Where it is `wsl.exe`
   (wslg.exe not there): `["wsl.exe", "-d", name, "--exec", "/bin/true"]`, as today. On the
   founder's machine the value reads
   `"C:\Program Files\WSL\wslg.exe" -d Ubuntu --shell-type none -- /bin/true`: the test's
   constant `WSLG_VALUE` is exactly that string.
5. **The module's text** of `wsl.py`: point 2 says linger names the user and why (a WSL shell is
   in no logind session, so `loginctl` with no argument finds no owner); point 4 gives the new
   command and why (`--exec` is a word of wsl.exe alone; wslg.exe shows its usage text in a
   message box on any word it does not know; `--shell-type none` is its exec mode); and one
   sentence that WSL's init starts systemd only when the first session is made, so the value's
   command is what starts Fairband at the logon.

- [ ] **Step 1: Write the failing tests** in `tests/install/test_wsl.py`, with the file's own
  `Machine` double (read `tests/support/install.py` first to see how it answers a command and
  records the words it ran):
  - `test_linger_names_the_user_id_un_gives`: after `register`, the words run hold
    `["id", "-un"]` and then `["loginctl", "enable-linger", "ana"]` (the double answers
    `id -un` with `ana\n`), and none is `["loginctl", "enable-linger"]`.
  - `test_a_user_s_name_that_cannot_be_read_turns_no_linger_on` (parametrized: `id -un` ends
    with 1; ends with 0 and prints nothing; prints `-rf`; prints `two words`): no words that
    start with `loginctl` ran; the sentences are the name-not-read one with the right bracket
    and the `Without linger` one; no `To turn linger on by hand` sentence.
  - rewrite `test_a_linger_that_fails_is_a_sentence_and_the_other_steps_run`: the three
    sentences of point 2 verbatim with the name and the code; the `.wslconfig` step still ran;
    no Run value was put.
  - `test_a_linger_that_fails_takes_an_older_run_value_away`: with a value `Fairband` already in
    the double's Run key, `register` deletes it and says `_DELETED`'s sentence.
  - rewrite `test_a_linger_that_fails_and_a_no_say_nothing_after_linger_s_sentence_of_fairband`
    to the new sentences.
  - change `WSLG_VALUE` to the string of point 4, and every expected text that holds
    `--exec /bin/true` after `wslg.exe` (lines about 353, 652, 733, 740, 813; in
    `tests/install/test_flow.py` line about 765). `WSL_EXE_VALUE` stays
    `wsl.exe -d Ubuntu --exec /bin/true`.
  - `test_the_value_for_wslg_uses_only_words_wslg_exe_knows`: split `WSLG_VALUE` with
    `shlex.split(value, posix=False)` and assert the words after the program are exactly
    `["-d", "Ubuntu", "--shell-type", "none", "--", "/bin/true"]`.
- [ ] **Step 2: Run them and see them fail**

  Run: `uv run pytest -q tests/install/test_wsl.py`
  Expected: the new and rewritten tests FAIL (the old command, the old sentences); the others
  pass.
- [ ] **Step 3: Write the code** of points 1 to 5.
- [ ] **Step 4: Run the tests of the folder**

  Run: `uv run pytest -q tests/install`
  Expected: all pass.
- [ ] **Step 5: The documents.** In the design: 4.7's lines on linger and on the Run value say
  what the code now does; section 7's line on undoing says `loginctl disable-linger <your user's
  name>`; 10.3's sentence that `loginctl enable-linger`, with no user named, needs no root is
  corrected (true in a desktop session; in a WSL shell it fails, as measured 2026-12-02); and one
  new decision-log entry, dated 2026-12-02, in the log's own style, gives faults 3 and 5 of
  "Where this comes from" with their causes, what was shown on the founder's machine, and that
  WSL's init starts systemd at the first session. Name no machine, no person and no home path in
  it. In `docs/backlog.md`, B-339 loses its leftover (1) and its other leftovers are renumbered.
- [ ] **Step 6: The full check, then commit**

  Run: `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q`
  Expected: no finding, every test passes (6,387 passed and 8 skipped before this task, plus the
  new tests).

### Task 2: Every question first, the download in the terminal, the page last (`install/flow.py`)

**Files:**
- Modify: `src/fairband/install/flow.py` (the module's text; the constants at lines 95 to 228;
  `progress_line`; `run_setup`; `_ask_plan`; `_the_start_at_login`; `_follow`)
- Modify: `tests/install/test_flow.py`; `tests/install/test_real.py` only if it holds a text
  that changed
- Modify: `README.md` (the bullets of step 2 of "Install", lines about 110 to 119)
- Modify: `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md` (4.7's numbered order,
  its questions, and a new entry at the end of the decision log)
- Modify: `docs/agents.md` only if it says when setup asks about Claude Code or opens the page

**Interfaces:**
- Consumes: `Console` (`say`, `ask`, `ask_hidden`, `draw`), `Parts`, `PLANS` and `plan_named`
  of `fairband.plans` (`Plan.name`, `Plan.label`), `System.platform`
  (`"linux" | "wsl" | "windows" | "other"`).
- Produces: `progress_line(refresh) -> str`, same signature, new text. `run_setup(parts) -> int`,
  same codes. No new public name.

**The new order of `run_setup`** (the module's text is rewritten to it):

0. As today (no terminal: 2; a foreign server on the port: 1).
1. The key, as today, with the plan asked by number (below).
2. The start at login, as today, its question by platform (below).
3. **Claude Code**: `_claude_code(parts)` runs here, before setup starts the server in this
   terminal, starts one again or follows the download; a registration made at step 2 has already
   started its server (so corrected by the final review, which found "before any server is
   started by setup" untrue on a yes at step 2).
4. The server, as today (kept running, started again, or started in this terminal), the wait for
   the port, the read of the state, the end with 1 where the server holds no key. **No page.**
5. The progress (below).
6. **The page**, then the last sentence: `parts.open_page(ADDRESS)`, and `_OPEN` where it
   answers false, on each end that follows a server that answers: the download ended `done`; no
   download started in 90 seconds; the download failed, was cancelled or was interrupted. Not
   where the server held no key, stopped answering, or setup was stopped.
7. The wait for the child, as today.

A Ctrl-C or the end of the input at the Claude Code question ends with 130: where a server runs
apart from this terminal (the start at login served before setup began, or it was registered in
this run), the sentence is today's `_STOPPED_GOES_ON` with `_GOES_ON_WHILE`; else `_STOPPED`
alone, since setup started no server yet. A stop inside the registration stays
`_StoppedRegistering`, as today.

**The texts**

- The plan's question, said and asked in this form (the two lines of plans come from `PLANS` in
  its order, `plan.label`):

  ```
  Your FMP plan:
    1. Ultimate
    2. Premium
  Type 1 or 2, then press Enter (Enter alone means 1): 
  ```

  The first three lines are said (`console.say`), the last is asked (`console.ask`). An empty
  answer is plan 1. A number of the list, with spaces around it or not, is that plan. A plan's
  name in any case (`premium`, `ULTIMATE`) is that plan too, as before. Any other answer says
  `Type 1 or 2.` and asks the last line again, without the list.
- The login question: on `windows` and `wsl`,
  `Start Fairband when you log in to Windows? [Y/n]: `; on `linux`,
  `Start Fairband when you log in to this computer? [Y/n]: `.
- The progress line: the stage's words and count as today, then two spaces, a bar of 20
  characters in square brackets and the percent in a field of 3, all ASCII:

  ```
  fetching 461 of 1,570  [#####...............]  29%
  reading the universe 0 of 1,570  [....................]   0%
  valuing 5 of 5  [####################] 100%
  ```

  `n` is done plus failed (0 in the universe and deciles stages, as today), `total` is done plus
  failed plus remaining; the bar holds `n * 20 // total` characters `#` and the rest `.`; the
  percent is `n * 100 // total`. Where the stage counts none (`total` is 0) the line is the words
  alone, as today.
- While no full run was seen yet, said once, before the first read's wait, and not at all where
  the first state read already holds a full run:
  `Checking whether a download is due. This takes up to 90 seconds.` (so corrected by the final
  review: the scheduler ticks once as the server starts, not a minute after it, and setup waits
  up to `NO_RUN_S` for a full run to show)
- When the first full run is seen, said once, in this order, before its first line is drawn:
  `Fairband is fetching company data now. The page opens when the download ends.`
  `A full download takes about 20 to 30 minutes on the Ultimate plan and about 70 on Premium.`
  then, where the server runs apart, on every platform:
  `Keep this terminal open until the download ends.` (so set by the founder after the final
  review, in place of the platform's sentence of `_DOWNLOAD` and the address to open)
- When a full run that was seen ended `done`, drawn in place of the last line (said, where
  `draw` is `None`): `download complete  [####################] 100%`
- Where no full run came in `NO_RUN_S` seconds, said before the page opens:
  `No download started, so the data in the store is as it was.`
- The sentence of a download that did not end `done` becomes
  `The first download {ended_so}. The status line of the page says why. Fairband tries again by
  itself.` (the page is opened just before it).
- `_READY` stays `Fairband is ready at http://127.0.0.1:8470`, said after the page opened.

- [ ] **Step 1: Write the failing tests** in `tests/install/test_flow.py`, with the file's own
  doubles (`parts: Setup`, `machine: Machine`; read the file's head and `tests/support` first):
  - rewrite the table of `test_the_progress_line` to the three lines above and to
    `ranking 0 of 1,570  [....................]   0%`,
    `fetching 1,569 of 1,570  [###################.]  99%` (never 100 before the end) and the
    two lines of words alone (`reading the universe`, `starting`).
  - `test_no_progress_line_is_wider_than_79_characters`: for every stage of `STAGE_WORDS`,
    `len(progress_line({"stage": stage, "done": 999_999, "failed": 0, "remaining": 0})) <= 79`
    and the line is ASCII (`line.isascii()`).
  - rewrite `test_a_whole_setup_says_its_sentences_in_order`,
    `test_a_setup_with_the_server_here_says_its_sentences_in_order`,
    `test_a_whole_setup_on_wsl_with_a_yes_to_wslconfig_says_its_sentences_in_order` and
    `test_a_whole_setup_on_wsl_with_a_no_to_wslconfig_says_its_sentences_in_order` to the new
    order and texts: every question asked before the first read of the state; the browser's
    double opened after the last line of the progress and before `READY`.
  - `test_the_page_opens_only_after_the_download_ended`: with a state that plays a full run of
    three reads and then none, the browser's double was not opened while any read still held the
    run, and was opened once before `READY` was said.
  - `test_claude_code_is_asked_before_the_server_starts_in_this_terminal`: with no start at
    login, the Claude Code question is asked before `start_here` is called.
  - `test_a_run_that_ended_between_two_reads_ends_with_the_complete_line`: the last read of the
    run says `valuing 1,553 of 1,576`; the next holds no run and a newest full run `done`; the
    last line drawn is `download complete  [####################] 100%`.
  - `test_a_download_that_failed_leaves_its_last_line_and_opens_the_page`: no complete line; the
    browser's double opened; the sentence is the new one with `failed`.
  - rewrite `test_a_store_that_holds_its_data_is_ready_after_90_seconds_with_no_run`: says
    `Checking whether a download is due. This takes up to 90 seconds.` first, then
    `No download started, so the data in the store is as it was.`, opens the page, says `READY`.
  - `test_a_run_already_alive_at_the_first_read_is_not_preceded_by_the_checking_sentence`.
  - `test_the_first_full_run_seen_says_what_happens_and_how_long_it_takes`: the two sentences,
    in order, once, before the first line; then the platform's `DOWNLOAD` sentence where the
    server runs apart.
  - rewrite `test_a_blank_key_and_a_plan_fmp_does_not_sell_are_asked_again` and add
    `test_the_plan_is_asked_by_number` (parametrized over the answers ``""`` → ultimate, `1` →
    ultimate, ` 2 ` → premium, `PREMIUM` → premium, `ultimate` → ultimate; and over the wrong
    answers `0`, `3`, `1.`, `two`, each followed by `2`: `Type 1 or 2.` said once, premium
    written): the three lines said and the question asked are the texts above verbatim, and the
    keys file holds the plan's name.
  - `test_the_login_question_names_windows_or_this_computer` (parametrized: `windows` and `wsl`
    ask the first text, `linux` the second), and change every expected
    `Start Fairband when you log in? [Y/n]: ` in the file (lines about 354, 394, 638, 767, 799).
  - rewrite `test_ctrl_c_at_the_question_of_claude_code_with_the_server_here_says_how_to_start_it`
    as `test_ctrl_c_at_the_question_of_claude_code_with_no_server_started_says_setup_stopped`
    (130, the last sentence `Setup stopped.`, `start_here` never called), and
    `test_ctrl_c_at_the_question_of_claude_code_ends_with_130` so that, with the start at login
    registered in this run, the sentence is the platform's `GOES_ON`.
  - rewrite `test_a_page_the_browser_did_not_open_prints_the_address`: `Open
    http://127.0.0.1:8470 in your browser.` is said after the progress and before `READY`.
- [ ] **Step 2: Run them and see them fail**

  Run: `uv run pytest -q tests/install/test_flow.py`
  Expected: the new and rewritten tests FAIL on the old order and texts.
- [ ] **Step 3: Write the code**: the constants, `progress_line`, `_ask_plan`, the question by
  platform in `_the_start_at_login`, `_follow` (the checking sentence, the two sentences at the
  first run, the complete line), `run_setup` in the new order, and the module's text rewritten to
  the new order (its points 3, 4 and 5 change places and words).
- [ ] **Step 4: Run the tests of the folder**

  Run: `uv run pytest -q tests/install`
  Expected: all pass.
- [ ] **Step 5: The documents.** `README.md`, step 2 of "Install": the bullets in the new order
  (the key and the plan chosen by number; the start at login, "when you log in to Windows" there
  and on WSL2; the offer to connect Claude Code; the server started and the first download
  followed in the terminal with its count and a bar; the page opened in the browser when the
  download ends). The design's 4.7: its numbered order and its questions as built; and one new
  decision-log entry, dated 2026-12-02, in the log's own style, that gives requests 1, 2 and 4
  of "Where this comes from" in the founder's words and what was built for each, with the
  reason 4.7 gave for the earlier order (Claude Code before the long wait, the page open at
  once) and that the founder overruled it. Name no machine and no home path.
- [ ] **Step 6: The full check, then commit**

  Run: `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q`
  Expected: no finding, every test passes.
