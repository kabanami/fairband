# Fairband

[![kabanami/fairband MCP server](https://glama.ai/mcp/servers/kabanami/fairband/badges/score.svg)](https://glama.ai/mcp/servers/kabanami/fairband)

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
    agent(["Your agent (Claude Code)"]) -- "64 MCP tools" --> mcp["MCP server"]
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
  financials, estimates, investor relations, research, and valuation), a portfolio page, plus
  pages for watchlists, methodology, settings, and the inbox. The valuation tab shows how a
  company's value is calculated and lets you change its inputs, such as the growth rate or a
  hurdle rate for that company, and save the result as the reviewed valuation.
- **MCP server:** Exposes 64 tools so your agent can query stored data, request additional data
  from FMP through the server, and save notes, findings, moat classes, updated valuations, and
  full reports with their slides. It can also create and edit watchlists for you.

**Portfolio:** Record your transactions (opening positions, buys, sells, dividends, deposits and
withdrawals) and Fairband computes your holdings and cash from them. The portfolio page shows each
holding in the screener's table with its cost basis, market value, gain and weight beside its
fair value, and a strip that splits the portfolio by holding. The transactions stay in your local
database. Fairband sends them nowhere; an agent you connect over MCP can read your portfolio when
you ask it to.

## Screenshots

### Screener
Every company in one table, showing lifecycle phase, fair value band, mechanical and reviewed
valuations, and where the price sits relative to value. A company with several equal share
classes, such as GOOG and GOOGL, has one row per ticker and a single value.

![Screener table with one row per company](docs/images/screen.png)

### Live prices
Live prices during US market hours.

![Screener with live prices during US market hours](docs/images/live-prices.png)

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
on Linux under WSL, and it currently supports FMP's Ultimate and Premium plans only. It also runs
on native Windows: use the same commands in PowerShell.

1. Clone the repo and install dependencies:

   ```bash
   git clone https://github.com/kabanami/fairband.git
   cd fairband
   uv sync
   ```

2. Run setup:

   ```bash
   uv run fairband setup
   ```

   Setup asks a few questions, then downloads the data:

   - **FMP key and plan.** Enter your key (the input is hidden) and pick your plan. Setup
     validates the key with one API call and saves both to `~/.config/fairband/keys.toml`,
     outside the repo.
   - **Start on login.** Setup can register Fairband to start in the background when you log
     in. On WSL2 that means when you log in to Windows, and setup asks one more question
     (default: no): whether to add `instanceIdleTimeout=-1` to your `.wslconfig`. Without that
     line, WSL shuts the distro down when its last terminal closes, so Fairband only runs while
     a WSL terminal is open. The line takes effect after the next full WSL restart, for example
     a Windows reboot.
   - **Claude Code.** If `claude` is on your PATH, setup offers to connect it for you (step 3).
     Otherwise it prints the commands.
   - **First download.** Setup shows the download's progress in the terminal. When the download
     finishes, it opens http://127.0.0.1:8470 in your browser. If you skipped start on login,
     the server keeps running in that terminal until you press Ctrl-C. If no download is due,
     for example when you re-run setup, the page opens after up to 90 seconds.

3. Connect Claude Code, if setup didn't do it for you:

   ```bash
   claude mcp add --scope user fairband -- uv run --directory <repo> fairband mcp
   mkdir -p ~/.claude/skills
   ln -s <repo>/playbook/fairband-research ~/.claude/skills/fairband-research
   ```

   Replace `<repo>` with the absolute path to your clone. On Windows, setup prints the
   equivalent commands; the link is a directory junction (`mklink /J`).

The first download fetches data for every company from FMP. It takes about 20 to 30 minutes on
the Ultimate plan and about 70 minutes on Premium, and the screener fills in when it finishes.
Keep the setup terminal open until then. The database in `~/.local/share/fairband` grows to
several gigabytes.

### Automatic updates

After the first download, Fairband keeps the data up to date on its own:

- **Live prices.** While the page is open during US trading hours, prices update every 10
  seconds by default. Quotes can be up to 15 minutes delayed. The **Refresh prices** button is
  hidden while live prices are on: during the session, and after the close until the day's
  prices are stored.
- **Daily close.** After each market close, the server runs one price refresh to store the day's
  prices.
- **New results.** Every hour, the server checks which companies reported new results and
  refreshes them.
- **Full refresh.** Every 7 days at 02:00 local time, the server refreshes everything.

You can change the price interval, the number of days and the time under **Automatic updates**
on the Settings page. After you change a universe setting, click **Refresh all**.

To turn automatic updates off, including the first download, start the server with
`uv run fairband serve --no-schedule`. If Fairband starts on login, switch **Automatic updates**
off on the Settings page instead, because a second server exits immediately while the first one
is running. The switch only prevents new runs. To stop a download that is already running, click
**Cancel** in the page header.

### Manual setup

To skip `fairband setup`, create `~/.config/fairband/keys.toml` yourself (outside the repo):

```toml
[keys]
fmp = "your-fmp-key"

[fmp]
plan = "premium"  # your FMP plan: "premium" or "ultimate" (the default)
```

Then start the server with `uv run fairband serve` and open http://127.0.0.1:8470. The server
runs for as long as that terminal is open, and it starts the first download on its own.

### Start on login

Start on login works on Linux with systemd, on Windows, and on WSL2. I tested it by hand on WSL2
and on Windows in December 2026, and not yet on Linux without WSL. macOS isn't supported yet:
setup does everything else there.

- To remove it, run `uv run fairband setup --remove`. Your keys file and your data are kept.
- After a `git pull`, restart the background server so it runs the new code. On Linux and WSL2,
  run `systemctl --user restart fairband.service`. On Windows, end `pythonw.exe` in Task
  Manager, then sign in again or start the server manually.
- While the background server is running, `uv run fairband serve` exits immediately with
  code 3.
- If you delete the clone you ran setup from, remove start on login by hand. On Linux and WSL2,
  run `systemctl --user disable --now fairband.service` and delete
  `~/.config/systemd/user/fairband.service`. On Windows and WSL2, delete the `Fairband` value
  under `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run` in Registry Editor.

See [docs/agents.md](docs/agents.md) for configuring automatic terminal launching from the UI,
agent identity, and connecting other MCP hosts.

## MCP server and tools

`fairband mcp` runs as a stdio MCP server spawned by your agent host. It's a thin client over
the local HTTP API (`127.0.0.1:8470`), so it doesn't access the database or your FMP key
directly.

The 64 tools fall into three groups:

- **Stored data reads (29):** Query the screener, valuations, financial statements, quarterly
  figures, estimates, price history, multiples, peers, existing research and its slides, policy
  settings, methodology docs, and the owner's portfolio.
- **Vendor reads (9):** Fetch transcripts, news, segments, insider trades, and filings from FMP
  through the local server. The data is saved to SQLite so reports can cite it, and anything
  already cached by a recent refresh is reused when available.
- **Writes (26):** Register agent identity, manage inbox work items, save notes, findings,
  guidance, moat classes, updated valuations, kill criteria, and full reports and their slides,
  trigger refreshes, or create and edit watchlists (for example, "make a watchlist of the largest
  semiconductor companies").

Before making any writes, an agent has to call `identify` with its model name; every research
write is tagged with that identity. See [tools.md](playbook/fairband-research/reference/tools.md) for the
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
