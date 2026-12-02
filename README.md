# Fairband

Fairband is a local equity research workbench that pairs a rule-based valuation engine with an MCP
server for your AI agents. It pulls market data from Financial Modeling Prep (FMP) using your API
key, runs mechanical valuations, and gives you a single web interface to screen companies, inspect
financials, track watchlists, and read research. Your agent connects over MCP to read that same
data, challenge the model's assumptions where needed, and write full research reports back into
the workbench. It currently only supports Claude Code.

https://github.com/user-attachments/assets/ee4693c1-5cac-4ea8-aeca-cf68aab9e75f

A research request on Alphabet, from the Screen to the finished report. The agent's 17-minute run
is shown at high speed.

## Architecture

```mermaid
flowchart LR
    you(["You"]) --> pages["Fairband web interface"]
    agent(["Your agent (Claude Code)"]) -- "56 MCP tools" --> mcp["MCP server"]
    pages --> server["Fairband server and valuation engine"]
    mcp --> server
    server -. "starts research session" .-> agent
    server <--> db[("SQLite database on your disk")]
    server -- "your FMP key" --> fmp["Financial Modeling Prep"]
```

Fairband is made up of four parts:

- **Valuation engine:** Deterministic and rule-based. It sorts each company into one of six
  lifecycle phases, pairs it with a moat class (Wide, Narrow, or None), and values it under that
  phase's rules. See [docs/method-overview.md](docs/method-overview.md) for a short overview of
  the method.
- **SQLite database:** A single database file on your disk storing raw FMP data, valuation
  snapshots, and everything you or your agent writes.
- **Web interface:** A screener across all companies, a page for each company (overview,
  financials, estimates, investor relations, and research), plus pages for watchlists,
  methodology, settings, and the inbox.
- **MCP server:** Exposes 56 tools so your agent can query stored data, request additional data
  from FMP through the server, and save notes, findings, moat classes, updated valuations, and
  full reports.

## Screenshots

### Screener
Every company in one table, showing lifecycle phase, fair value band, mechanical and reviewed
valuations, and where the price sits relative to value.

![Screener table with one row per company](docs/images/screen.png)

### Company overview
Company profile, mechanical and reviewed valuations (buy, fair, and trim levels), your agent's
stance, price and volume chart, and key statistics.

![Company Overview tab](docs/images/company-overview.png)

### Financials
Annual and quarterly income statement, balance sheet, cash flow, segments, and ratios, with
clickable rows you can plot on the chart.

![Company Financials tab](docs/images/company-financials.png)

### Research reports
Agent-written reports with a section outline, cited numbers (underlined figures link back to
stored data), and inline charts.

![A research report in the Research tab of a company page](docs/images/research-report.png)

![Financial section of a research report with charts](docs/images/research-charts.png)

## Research workflow

1. Click **Request research** on a company page. Fairband creates a work item in the inbox and can
   automatically open a terminal running Claude Code on it.
2. The agent claims the work item and follows the research playbook, pulling the mechanical
   valuation, financials, estimates, filings, recent earnings call transcript, and news over MCP.
3. If the agent disagrees with any of the engine's inputs (or the moat class), it updates them with
   a written explanation and supporting evidence. Fairband recalculates and shows the reviewed
   valuation alongside the mechanical one.
4. The agent submits the report; Fairband validates its citations and saves it.
5. The report appears in the company's **Research** tab along with its expiration date.
6. The **Messages** tab of the Inbox shows a message for the finished report, and the browser
   shows a notification.

To turn the notifications on, click **Turn on notifications** once on the Messages tab. They need
a Fairband tab open in the browser, which can stay in the background. Chrome's Memory Saver can
put a tab that has been in the background for a long time to sleep, and a sleeping tab shows no
notification. To prevent this, add the address (`127.0.0.1:8470`) in Chrome under Settings,
Performance, **Always keep these sites active**.

## Quickstart

Requirements: Python 3.13+, [uv](https://docs.astral.sh/uv/), and an FMP API key. I run Fairband
on Linux under WSL, and it currently supports FMP's Ultimate and Premium plans only.

1. Clone the repo and install dependencies:

   ```bash
   git clone https://github.com/kabanami/fairband.git
   cd fairband
   uv sync
   ```

2. Run setup in a terminal:

   ```bash
   uv run fairband setup
   ```

   - It asks for your FMP key, with the input hidden, and for your plan, chosen by its number
     (1 Ultimate, 2 Premium), checks the key with one call to FMP and saves both in
     `~/.config/fairband/keys.toml`, outside the repo.
   - It asks whether Fairband should start when you log in (to Windows, on Windows and on WSL2),
     and sets that up for your system. On WSL2 a second question, no by default, adds the line to
     `.wslconfig` without which WSL stops Fairband with its last terminal. WSL reads that line at
     its next full start (a restart of Windows), and only with it does Fairband start when you log
     on to Windows.
   - It offers to connect Claude Code (step 3) where `claude` is on your path, its last question,
     and prints the commands otherwise.
   - It starts the server in that terminal, until Ctrl-C, where Fairband does not start at login
     (setting that up has started the server already), and follows the first download in the
     terminal, with its count and a bar, until it ends.
   - It opens http://127.0.0.1:8470 in your browser when the download ends, or after about a
     minute and a half where none is due.

3. Connect Claude Code. Setup does this for you on a yes where `claude` is on your path, and
   prints these commands otherwise, with your clone's absolute path in place of `<repo>` (on
   Windows the link is a junction, `mklink /J`):

   ```bash
   claude mcp add --scope user fairband -- uv run --directory <repo> fairband mcp
   mkdir -p ~/.claude/skills
   ln -s <repo>/playbook/fairband-research ~/.claude/skills/fairband-research
   ```

The first download pulls data for every company from FMP, which takes about 20 to 30 minutes on
the Ultimate plan and about 70 on Premium, and the Screen fills when it ends; keep setup's
terminal open until then. The database in `~/.local/share/fairband` will grow to several
gigabytes.

After that, prices update by themselves while the page is shown during US trading hours, every
10 seconds by default (a setting under **Automatic updates** on the Settings page), and the
header hides **Refresh prices** while live prices are shown: in the session, and after it
until the day's prices are stored. Quotes run up to 15 minutes behind the market.
After each close the server runs one price refresh by itself, which stores the day's prices.
Each hour it finds the companies that filed new results and refreshes them, and every 7 days at
02:00 by your computer's clock it runs a full refresh; the days and the time are settings too.
Click **Refresh all** after you change a universe setting. Start the server with
`uv run fairband serve --no-schedule` to turn all of this off, the first download included; where
Fairband starts at login, turn **Automatic updates** off on the Settings page instead, since a
second server ends at once while that one runs. The switch stops what would start after it; a
download already under way is stopped with **Cancel** in the page's header.

By hand, with no setup, write your key and plan to `~/.config/fairband/keys.toml` (outside the
repo):

```toml
[keys]
fmp = "your-fmp-key"

[fmp]
plan = "premium"  # your FMP plan: "premium" or "ultimate" (the default)
```

Then start the server with `uv run fairband serve` and open http://127.0.0.1:8470. It runs while
that terminal is open and starts the first download by itself.

`uv run fairband setup --remove` takes the start at login away; your keys file and your data stay.
The start at login is built for Linux with systemd, for Windows and for WSL2. It was tried by hand
on WSL2 and on Windows on 2026-12-02, and not yet on Linux without WSL. macOS has none yet: there
setup does every other step.

After a `git pull`, restart the server that starts at login so it runs the new code: on Linux and
WSL2 with `systemctl --user restart fairband.service`; on Windows end `pythonw.exe` in Task
Manager, then sign in again or start it by hand. A `uv run fairband serve` of your own ends at once
(code 3) while that server runs. Where the clone that ran setup is gone, take the start at login
away by hand: on Linux and WSL2 run `systemctl --user disable --now fairband.service` and delete
`~/.config/systemd/user/fairband.service`; on Windows and WSL2 delete the value `Fairband` under
`HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run` (Registry Editor).

See [docs/agents.md](docs/agents.md) for configuring automatic terminal launching from the UI,
agent identity, and connecting other MCP hosts.

## MCP server and tools

`fairband mcp` runs as a stdio MCP server spawned by your agent host. It's a thin client over
the local HTTP API (`127.0.0.1:8470`), so it doesn't access the database or your FMP key
directly.

The 56 tools fall into three groups:

- **Stored data reads (26):** Query the screener, valuations, financial statements, quarterly
  figures, estimates, price history, multiples, peers, existing research, policy settings, and
  methodology docs.
- **Vendor reads (9):** Fetch transcripts, news, segments, insider trades, and filings from FMP
  through the local server. The data is saved to SQLite so reports can cite it, and anything
  already cached by a recent refresh is reused when available.
- **Writes (21):** Register agent identity, manage inbox work items, save notes, findings,
  guidance, moat classes, updated valuations, kill criteria, and full reports, or trigger
  refreshes.

Before making any writes, an agent has to call `identify` with its model name; every write is
tagged with that identity. See [tools.md](playbook/fairband-research/reference/tools.md) for the
full tool reference and [playbook/fairband-research](playbook/fairband-research/) for the
step-by-step research playbook.

## Valuation methodology

See [docs/method-overview.md](docs/method-overview.md) for a short overview, or
[docs/method.md](docs/method.md) for the full valuation rules. The web UI also includes a
**Methodology** view with worked examples.

## Status

Fairband is a personal project shared as-is, with no guarantee of support. Issues are welcome; if
you want to submit a pull request, please open an issue first.

The project is still early and the valuation rules change regularly. Nothing in this repository
is investment advice.

No market data is included in this repository. The screenshots were taken using my own FMP
subscription; to run Fairband yourself, you'll need your own API key and must follow your data
vendor's terms.

## License

Licensed under the [Apache License 2.0](LICENSE). Third-party software and font notices are in
[NOTICE](NOTICE). Per Section 6 of the license, this does not grant rights to use the Fairband
name or logo.

## Author

Khalid Abanami ([LinkedIn](https://www.linkedin.com/in/khalid-abanami-a034108/))
