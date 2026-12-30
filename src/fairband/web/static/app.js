/* The screen page: fetches /api/screen and renders the design system's ScreenTable, and beside it
   the detail drawer of the row the reader opens (spec 6.4), fetched from /api/companies/{symbol}.
   No JSX and no build step: React.createElement against window.Fairband. The server sorts and the
   engine computes; this script asks for an order, remembers the chosen columns in the reader's
   order, narrows the loaded rows to the reader's find and filters and lays out what the engine
   produced, rounded for display only. Each row's watchlist mark opens a popup that puts the
   company on the reader's lists, from /api/watchlists (spec 2026-11-04 9.4); its ticker is a link
   to the company's page, and its name too (the founder, 2026-11-24), and the rest of the row
   opens the drawer (the company page's design, 12). The drawer is a card under its bar: the
   company, its value, its price chart and a few of its figures, read with the company page's
   Overview answer from /api/companies/{symbol}/page/overview (the founder, 2026-11-26), and at
   its bottom edge two buttons: Company page, which opens the company's page, and Request
   research, which posts a research request to the work inbox (the company page's design, 11;
   spec 2026-11-06 Tier 2, 18.2). Where launching
   is set up, a request also opens the window where Claude Code starts, and the line under the
   button follows its launch (spec 2026-11-16 agent launch, 10). At the bar's left, Notes opens a
   box of the company's notes, from /api/companies/{symbol}/notes, which takes a new one (the
   company page's design, 11.1); the company page's head draws it too. The company page's head
   stamps the company's moat class, with the chip of the owner's or an agent's class, and draws
   the control that opens the moat box, where the owner sets a class or returns to Fairband's
   (spec 2026-11-19 8.8); the drawer's head draws neither (the founder, 2026-11-26). The same
   table and drawer draw the
   watchlist page's one list (spec 2026-11-22 7.1 and 7.2), with a FIND, filters and a sort of
   its own, and the portfolio's holdings (spec 2026-12-09 portfolio, 10.3), with a sort and a
   column list of their own and no FIND and no Filters: controls.js says which of the three views
   shows (tableView), watchlists.js which list (selectList) and portfolio.js which rows the
   holdings are (FairbandPage.portfolio.held). The header, the status line and the Statistics
   view are controls.js, loaded after this script; it reaches the screen through
   window.FairbandPage. */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var COLUMNS_KEY = 'fairband.columns';
  /* The mark that the saved columns have had the Day column, '1' (loadColumns). */
  var DAY_KEY = 'fairband.columns.day';
  /* The mark that the saved columns have had the Quality column, '1' (loadColumns; spec
     2026-12-27 quality rank, 10). */
  var QUALITY_KEY = 'fairband.columns.quality';
  /* Where the browser keeps the portfolio's own column list (loadPortfolioColumns; spec
     2026-12-09 portfolio, 10.3). */
  var PORTFOLIO_COLUMNS_KEY = 'fairband.portfolio.columns';

  /* The columns that draw a row key under another name sort by that key; the agent's stance
     names its own, which the server orders by the words (spec 2026-11-06 Tier 2, 18.1). */
  var SORT_KEYS = { band: 'fairLow', designation: 'priceToValue', entered: 'enteredAt',
                    agentStance: 'agentStance' };
  /* The engine's phase names, as PhaseBadge's numbers. */
  var PHASE_NUMBER = {
    'Start-up': 1, 'Young Growth': 2, 'High Growth': 3,
    'Mature Growth': 4, 'Mature Stable': 5, 'Decline': 6
  };
  /* A work item's two modes, as the inbox takes them (spec 2026-11-06 Tier 2, 8). */
  var REQUEST_MODES = ['valuation review', 'full report'];
  /* A work item's open states: work not yet done, which the header's Inbox count counts and the
     owner may decline (spec 2026-11-06 Tier 2, 8 and 18.5). */
  var OPEN_STATES = ['pending', 'claimed'];
  /* The note on a mechanical value (spec 2026-11-19 7.5), which the value's hover ends with: the
     screen's, the Mechanical column's head and its values in the table, on the Screen and on the
     watchlist page, where the company is not open; and the open company's, in the drawer and on
     the company page, where Request research is at hand. */
  var SCREEN_NOTE = 'Preliminary estimate only. To ask an agent for a reviewed valuation, open ' +
    'the company and click Request research.';
  var OPEN_NOTE = 'Preliminary estimate only. To ask an agent for a reviewed valuation, click ' +
    'Request research.';
  /* The figures a row shows that a run's end compares, by their keys (spec 2026-11-23 refresh
     experience, 4.2), and how long a changed figure stays marked: past the 3 seconds of a moved
     price's arrow, at full strength for 2.5 and fading in 0.5 (spec 2026-11-27 automatic
     refresh, 4.6 point 3; the founder, 2026-11-28), and so past every other figure's 1.2-second
     grey tint, with the margin of 100 ms it had, so the marks are taken off once both have
     ended. */
  var CHANGE_KEYS = ['price', 'fairValue', 'fairLow', 'fairHigh', 'buyLevel', 'trimLevel',
    'priceToValue', 'designation', 'reviewed', 'mechanical', 'phase'];
  var MARK_MS = 3100;
  /* The refusal of a placeholder row, a company admitted and not yet valued (rows.py,
     placeholder_row), and the Screen's three sentences where it holds no snapshot (noSnapshot):
     the first pull's, while a full refresh runs and until the rows are read again; the no-key
     one, where the server holds no FMP key, which names the command that asks for it in the code
     font; and the old one (spec 2026-11-27 automatic refresh, 4.6 point 15). */
  var NOT_YET_VALUED = 'not yet valued';
  var FIRST_PULL = 'Fairband is downloading the data of every company. The first download ' +
    'takes about 20 to 30 minutes on FMP\'s Ultimate plan and about 70 on Premium. The Screen ' +
    'fills when it ends.';
  var NO_KEY = h(React.Fragment, null, 'Fairband has no FMP key. Run ',
    h('code', { className: 'figure' }, 'fairband setup'), '.');
  var NO_SNAPSHOT = 'No snapshots yet. Run a refresh.';

  var mount = document.getElementById('screen');
  var root = ReactDOM.createRoot(mount);
  var state = {
    rows: null,
    error: null,
    sort: { column: 'ticker', direction: 'asc' },
    columns: loadColumns(),
    /* The FIND text and the Filters menu's choice. Neither is saved: every page load starts
       with the whole screen (screen-controls spec 4.4). */
    query: '',
    filters: F.EMPTY_FILTERS,
    /* The view the table draws (tableView): 'screen', the Screen's rows; 'list', the watchlist
       page's list; or 'portfolio', the owner's holdings. */
    table: 'screen',
    /* The watchlist page's own FIND, filters and sort, and the list it shows (spec 2026-11-22,
       7.1); rows holds the screen's rows in this sort where it differs from the Screen's, and
       error the sentence of a read of them that failed, which the list alone shows. */
    list: { id: null, query: '', filters: F.EMPTY_FILTERS,
            sort: { column: 'ticker', direction: 'asc' }, rows: null, error: null },
    /* The portfolio's own sort, which starts on Weight, largest first, and is not saved; its
       columns (loadPortfolioColumns); and the ticker of the holding pointed, its row or its part
       of the strip under the pointer, 'cash' for the strip's cash, or null (point; spec
       2026-12-09 portfolio, 10.3 and 10.4). Its FIND and filters stay empty: the table hands it
       neither. */
    portfolio: { sort: { column: 'weight', direction: 'desc' }, query: '',
                 filters: F.EMPTY_FILTERS, columns: loadPortfolioColumns(), pointed: null },
    screenTop: 0, /* where the Screen's scroller stood when another view took the table */
    drawer: null, /* { symbol, body, loading, error } while open */
    watchlists: null, /* the reader's lists, by name, once loaded: [{ id, name, symbols, … }] */
    watchlistsError: null,
    watch: null, /* { symbol, anchor, ids, name, error } while a mark's popup is open */
    pastFirstScreen: false, /* the table is scrolled more than one screen down: Top shows */
    request: null, /* Request research of one company: { symbol, open, mode, note, error, … } */
    notes: null, /* { symbol, anchor, after, notes, loading, error } while a Notes box is open */
    noteDraft: null, /* Add a note's draft, of one company: { symbol, text, error, posting } */
    moat: null /* { symbol, row, anchor, after, pick, draft, error, posting } while the moat box
                  is open */
  };
  var latest = 0;
  /* The Screen drew the first pull's sentence, which it keeps until a read of the rows lands or
     fails (emptySentence, load). */
  var firstPull = false;
  var latestList = 0;
  var latestDetail = 0;
  var markTimer = null; /* takes off the marks a run's end set (unmarkLater) */
  /* The rows held as a run was first seen alive, { screen, list }, against which the rows its end
     reads are marked, each part dropped as its marked rows land; null while none is held
     (baseline). */
  var before = null;
  /* A marked read of the Screen's rows, or of the list's, is out or was overtaken by a newer one:
     the next rows of that part to land are marked (load, loadList). */
  var marking = { screen: false, list: false };

  /* The columns the table draws as the page loads: the reader's saved list (normalise), else the
     bundle's defaults. A list saved before the Quality column existed gains it once
     (withQuality), and one saved before the Day column existed gains that once (withDay). */
  function loadColumns() {
    try {
      var saved = JSON.parse(window.localStorage.getItem(COLUMNS_KEY));
      if (Array.isArray(saved)) return withDay(withQuality(normalise(saved)));
    } catch (e) { /* no storage, or not a list: the default */ }
    return F.DEFAULT_COLUMNS.slice();
  }

  /* A saved list of `columns` with the Quality column (spec 2026-12-27 quality rank, 10): a list
     the page has not marked (QUALITY_KEY) gains it right after Phase where it lacks it, after
     Company where it has no Phase, else after Ticker, and is kept under COLUMNS_KEY with this
     mark alone, so the column comes once and, removed later, stays removed. It sets no Day mark
     (keepColumns sets both), so a list from before both columns still gains the Day column
     (withDay). A marked list is the reader's as it stands. */
  function withQuality(columns) {
    if (window.localStorage.getItem(QUALITY_KEY) === '1') return columns;
    var after = ['phase', 'name', 'ticker'].filter(function (key) {
      return columns.indexOf(key) !== -1;
    })[0];
    var at = columns.indexOf(after) + 1;
    var shown = columns.indexOf('quality') !== -1 ? columns
      : columns.slice(0, at).concat(['quality'], columns.slice(at));
    try {
      window.localStorage.setItem(COLUMNS_KEY, JSON.stringify(shown));
      window.localStorage.setItem(QUALITY_KEY, '1');
    } catch (e) { /* no storage: the column shows until the page reloads */ }
    return shown;
  }

  /* A saved list of `columns` with the Day column (spec 2026-11-27 automatic refresh, 4.6 point
     4): a list the page has not marked (DAY_KEY) gains it right after Price, where it lacks it,
     and is kept with the mark (keepColumns), so the column comes once and, hidden later, stays
     hidden. A marked list is the reader's as it stands. */
  function withDay(columns) {
    if (window.localStorage.getItem(DAY_KEY) === '1') return columns;
    var at = columns.indexOf('price') + 1;
    var shown = columns.indexOf('dayChange') !== -1 ? columns
      : columns.slice(0, at).concat(['dayChange'], columns.slice(at));
    keepColumns(shown);
    return shown;
  }

  /* A saved list's order is the table's. A list saved before the order mattered, or by an older
     build, may name a column the bundle no longer has, repeat one, or lack a locked one: unknown
     keys and repeats go, a missing Ticker goes first and a missing Price last, since neither can
     be switched off. A list saved under method 0.5 names the column Price vs value replaced by
     its old key: Price vs value takes that key's place. */
  function normalise(columns) {
    var named = columns.map(function (key) { return key === 'stance' ? 'designation' : key; });
    var kept = named.filter(function (key, i) {
      return F.COLUMN_KEYS.indexOf(key) !== -1 && named.indexOf(key) === i;
    });
    if (kept.indexOf('ticker') === -1) kept.unshift('ticker');
    if (kept.indexOf('price') === -1) kept.push('price');
    return kept;
  }

  /* The portfolio's columns as the page loads (spec 2026-12-09 portfolio, 10.3): the list the
     reader saved under its own key (normalise), else the bundle's default of fourteen. */
  function loadPortfolioColumns() {
    try {
      var saved = JSON.parse(window.localStorage.getItem(PORTFOLIO_COLUMNS_KEY));
      if (Array.isArray(saved)) return normalise(saved);
    } catch (e) { /* no storage, or not a list: the default */ }
    return F.PORTFOLIO_COLUMNS.slice();
  }

  /* The reader's choice in the table's chooser: drawn at once and kept, the portfolio's under
     its own key while the portfolio shows (spec 2026-12-09 portfolio, 10.3), else the list the
     Screen and the watchlist page share (keepColumns). */
  function setColumns(columns) {
    if (state.table === 'portfolio') {
      state.portfolio.columns = columns;
      try {
        window.localStorage.setItem(PORTFOLIO_COLUMNS_KEY, JSON.stringify(columns));
      } catch (e) { /* no storage: the choice lasts until the page reloads */ }
    } else {
      state.columns = columns;
      keepColumns(columns);
    }
    render();
  }

  /* The table's `columns` kept in the browser's local storage with the marks that they have had
     the Day column and the Quality column, so a list the reader chose, either column hidden in it
     or not, is never given it again (withDay, withQuality). */
  function keepColumns(columns) {
    try {
      window.localStorage.setItem(COLUMNS_KEY, JSON.stringify(columns));
      window.localStorage.setItem(DAY_KEY, '1');
      window.localStorage.setItem(QUALITY_KEY, '1');
    } catch (e) { /* no storage: the choice lasts until the page reloads */ }
  }

  /* The view the table draws, whose FIND, filters and sort the table's controls write: the
     watchlist page's own (state.list) or the portfolio's (state.portfolio) while it shows, else
     the Screen's, held on state itself. */
  function shown() { return state.table === 'screen' ? state : state[state.table]; }

  function setQuery(query) {
    shown().query = query;
    render();
  }

  /* The filters of the view that shows, keeping the industries its menu still lists, which it
     reads from that view's rows (tableRows): the selected list's or the Screen's. */
  function setFilters(filters) {
    shown().filters = listedFilters(filters, tableRows() || []);
    render();
  }

  /* A choice in the table's Filters or Columns menu. Either draws every row again, which held
     the page 0.1 to 0.55 seconds on 1,571 rows, so the loading bar's element shows first
     (working). The words typed in FIND are kept at once (setQuery): a field cannot wait two
     frames for its own letters. */
  function chooseFilters(filters) { working(function () { setFilters(filters); }); }
  function chooseColumns(columns) { working(function () { setColumns(columns); }); }

  /* A symbol's row from another view (the Methodology page's examples): the symbol in the
     Screen's own FIND, the Screen's filters cleared so nothing hides its row, and the Screen view
     open; the watchlist page's FIND and filters stay as they are. */
  function find(symbol) {
    state.query = symbol;
    state.filters = F.EMPTY_FILTERS;
    render();
    window.FairbandPage.show('screen');
  }

  /* A group's filter from the Statistics view (controls.js; spec 2026-11-23 refresh experience,
     4.5): the Screen's filters cleared and `filter` set over them, keeping the industries the
     menu lists from the loaded rows (listedFilters), the Screen's own FIND cleared, and the Screen
     view open at its top; the watchlist page's FIND and filters stay as they are. Both places the
     Screen was left at go to 0: the one kept as the list took the table (screenTop), which the
     Screen's table takes as it mounts again, and the one the browser keeps on the scroller while
     the Statistics view hides it, which it gives back as the Screen shows. */
  function filterScreen(filter) {
    state.query = '';
    state.filters = listedFilters(Object.assign({}, F.EMPTY_FILTERS, filter), state.rows || []);
    state.screenTop = 0;
    render();
    window.FairbandPage.show('screen');
    var main = document.querySelector('.app-main');
    if (main) main.scrollTop = 0;
  }

  /* The loading bar under the header (the founder, 2026-12-19: with no sign of a wait "the user
     is unsure what is happening"; of a spinner and a bar on a mockup he chose the bar). The page
     counts what it waits for, its requests (reading) and its own drawing (working): the bar's
     element, #wait, shows while any is out (began) and hides as the last one ends (ended). The
     element showing is not yet the bar seen: its rule (index.html) gives the bar its strength
     0.2 seconds after the element shows, so a wait that ends sooner draws nothing, and no timer
     runs here. */
  var out = 0;
  function began() {
    out += 1;
    document.getElementById('wait').hidden = false;
  }
  function ended() {
    out -= 1;
    if (out === 0) document.getElementById('wait').hidden = true;
  }

  /* `then` runs two frames on, at the start of the second frame from now. The browser moves
     the bar through a drawing that holds the page only where a frame went out between the
     element showing and that drawing, and takes the bar away with the frame in which the
     element hides. React draws in a task of its own after the script that asked, so the next
     frame may go out before that drawing; the second follows it. */
  function inTwoFrames(then) {
    window.requestAnimationFrame(function () { window.requestAnimationFrame(then); });
  }

  /* A request the page waits for: `promise` is one, out until it lands or fails and what the
     page draws of it is on the page, two frames on (measured, 2026-12-19: of four sorts of the
     Screen, one lost the bar as its read landed, 0.4 seconds before the sorted rows showed). A
     hidden page gets no frame and has no reader: there the count ends with the landing. The
     promise comes back as it was handed, for the caller's own then. */
  function reading(promise) {
    var landed = function () {
      if (document.hidden) ended();
      else inTwoFrames(ended);
    };
    began();
    promise.then(landed, landed);
    return promise;
  }

  /* Work of the page's own that a press starts and that can hold the page (the founder,
     2026-12-19: "when I click the screen link from the menu, the animation is not showing").
     A press on the Screen reads nothing: the rows are held, and the wait is the browser drawing
     them, 1,571 rows in 0.3 to 0.6 seconds, as is a change of the table's filters or columns.
     So the element shows now, `work` runs two frames on, after the frame that shows the
     element, and the count ends two frames after `work`; a read `work` starts keeps the element
     shown past it. The wait before `work`, about a thirtieth of a second, is the price. */
  function working(work) {
    began();
    inTwoFrames(function () {
      try {
        work();
      } finally {
        inTwoFrames(ended);
      }
    });
  }

  /* A read of the page's own, counted for the loading bar (reading); `quiet` true for a read no
     press started, which a timer or a notification runs (the refresh's state, the header's
     inbox, a launch that is followed, a notification's words): the bar says the page is at work
     for the reader, so such a read shows none. Every write is a press's, and counted (send). */
  function getJson(url, quiet) {
    var answer = fetch(url).then(function (response) {
      if (!response.ok) throw new Error('the server answered ' + response.status);
      return response.json();
    });
    return quiet === true ? answer : reading(answer);
  }

  /* The server refuses a write without the X-Fairband-Request header (D11): a cross-site form
     cannot send it, nor a cross-origin script without a preflight the server never answers. The
     refresh controls post through here, the watchlist popup posts and puts, and the Watchlists
     view also renames and deletes; the promise gives the status and the parsed body, null when
     the answer is not JSON (a 500's plain text), so the refusal names the status. The loading
     bar counts each write until its answer is read (reading): a press started it, and the page
     waits for the server as it does for a read. */
  function send(method, url, body) {
    return reading(fetch(url, {
      method: method,
      headers: { 'Content-Type': 'application/json', 'X-Fairband-Request': '1' },
      body: JSON.stringify(body || {})
    }).then(function (response) {
      return response.json().catch(function () { return null; }).then(function (json) {
        return { ok: response.ok, status: response.status, body: json };
      });
    }));
  }

  var api = {
    post: function (url, body) { return send('POST', url, body); },
    put: function (url, body) { return send('PUT', url, body); },
    patch: function (url, body) { return send('PATCH', url, body); },
    del: function (url) { return send('DELETE', url); }
  };

  /* The server writes a timestamp in UTC (+00:00), and the design system prints a string's own
     hour and minute, so a UTC stamp would read as the reader's clock and be hours off. This is
     the same instant in the browser's offset (2026-10-31T22:20:00+00:00 is
     2026-11-01T01:20:00+03:00 at +03:00), so datetime stays true and the text reads as local
     time: the header's engine stamp, the last-refresh line, the table's Entered dates and the
     drawer's timestamps. A plain date (no T) is a day, not an instant, and passes through; so
     does a string Date cannot read. */
  function localIso(iso) {
    if (!iso || String(iso).indexOf('T') < 0) return iso;
    var d = new Date(iso);
    if (isNaN(d.getTime())) return iso;
    var offset = -d.getTimezoneOffset();
    var abs = Math.abs(offset);
    return d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate()) + 'T' +
      two(d.getHours()) + ':' + two(d.getMinutes()) + ':' + two(d.getSeconds()) +
      (offset < 0 ? '-' : '+') + two(Math.floor(abs / 60)) + ':' + two(abs % 60);
  }

  function two(n) { return (n < 10 ? '0' : '') + n; }

  /* Whether the page reads a launch again (spec 2026-11-16 agent launch, 7.4 and 10): while it is
     opening, opened or started, under LAUNCH_FOLLOW_S seconds after it was made by the server's
     clock, and, for a work item's launch, while the item is pending, past overdue too, since a
     claim may still arrive. A test waits for no claim: its launch is read again while it is
     opening or opened and not overdue, and once it has started only while it is under
     TEST_STARTED_S seconds old, so that a Claude Code that ends at once shows. No launch is not
     read. The Settings page's Test and the request button both follow a launch by it. */
  var LAUNCH_FOLLOW_S = 600;
  var TEST_STARTED_S = 60;
  function following(launch) {
    if (!launch || ['opening', 'opened', 'started'].indexOf(launch.state) === -1) return false;
    if (!(launch.ageSeconds < LAUNCH_FOLLOW_S)) return false;
    if (launch.test) {
      return launch.state === 'started' ? launch.ageSeconds < TEST_STARTED_S : !launch.overdue;
    }
    return launch.itemState === 'pending';
  }

  /* What controls.js uses: the screen's reload when a refresh ends, reload(true), which marks what
     the run changed and hands its count to onChanged, which controls.js sets, and baseline, which
     keeps the rows as a run is first seen alive for the marks of its end (spec 2026-11-23 refresh
     experience, 4.2); redraw, the screen's draw with no read, and noSnapshot, by which it draws
     the Screen again as a run is first seen where the rows hold no snapshot, so the Screen's
     sentence follows the run's kind until it says the first pull's (runningKind; spec 2026-11-27
     automatic refresh, 4.6 point 15), and as the server's FMP key changes, so it follows the key
     (fmpKey), and not as a run leaves, whose read at the end draws it (the same point), the write
     helpers and a refused write's sentence and its reason
     (refusalDetail), the GET helper, whose read the loading bar counts but where it is handed
     `quiet`, reading, by which a view counts a read it fetches itself, and working, by which a
     press shows the bar's element before work that holds the page (a view opened), the
     local-time helper, whether a launch is followed (following), the phase numbers, a work
     item's open states and
     filterScreen, by which the Statistics view opens the Screen on a group's filter; and the
     later views, find, the lists (null until they load), their reload, which settles once they are
     in, and watch, the marks' onWatch, which opens the popup, under the element it is handed
     where it is handed one (the company page's Watchlists ▾); closePopups, which closes the popup,
     the Notes box and the moat box as controls.js shows a view; companyHref, the address a ticker
     links to, which the header's finder and the Inbox view's ticker link to as the table's does
     (the company page's design, 12); SCREEN_NOTE, the note on a mechanical value, which the
     table hands ScreenTable, and OPEN_NOTE, the open company's (spec 2026-11-19 7.5);
     researchHref, the address of a report, on the company page's Research tab (the Research tab's
     design, 7.1); the loaded rows (null until they load), shown, the row the page holds for a
     company, or null, whose live figures the company page's head shows (spec 2026-11-27
     automatic refresh, 4.2 "One company in full"), reloadDetail, which reads the drawer's
     company again after another view's write about it (the Inbox view's decline, spec 2026-11-06
     Tier 2, 18.5), and reloadDrawer, which reads whichever company the drawer shows again when a
     run ends; tableView, which turns the one table to the view that shows of the three: the
     watchlist page's list, the portfolio's holdings or the screen, and selectList, by which the
     page's head names the list it draws (spec 2026-11-22 7.1); SORT_KEYS, the keys a column
     sorts by, which the portfolio's sort reads (portfolio.js; spec 2026-12-09 portfolio, 10.3);
     point and pointed, by which the portfolio's strip points a holding and reads the one pointed,
     a part or a row under the pointer (10.4).
     prices.js lays each answer of /api/prices on the rows the
     page holds through applyPrices and adds prices, the last answer's state and the next ask, and
     calls onPrices after each answer, which controls.js sets (spec 2026-11-27 automatic refresh,
     4.2). messages.js adds messages, the owner's messages as the page
     keeps them; controls.js adds show, onShow, section, inboxTab, portfolioTab, running,
     runningKind, fmpKey,
     by which the Screen with no snapshot says the server holds no FMP key (4.6 point 15), and
     countInbox,
     inbox_messages.js inboxMessages, the Inbox view's Messages tab, the Inbox view onInbox,
     portfolio.js portfolio, the holdings' rows, their sort, the head's figures, the strip's
     parts, the list's cells, the view's read and keep, a write's answer kept as the book,
     portfolio_form.js portfolioForm, the Record a transaction dialog, its open and its view, and
     agents.js adds agents, the Settings view's Agents section; a view
     drawn from the rows or the lists sets onRender, which runs after each draw of the screen, so it
     draws again as they load and change (the company page's runs the Watchlists view's, set before
     it, then its own). A report's parts after its sections (report_parts.js, 18.4) draw with this
     script's parts: the inputs table, a table of figures by year, an input's figure in its unit,
     the secondary valuation's rows and path, the guidance table, the phase evidence, pairs, a date,
     a total in a currency, an exchange rate and a count; the line that says what the figures are in
     (currencyLine) is the drawer's and the Research tab's, the same line in both. The company page
     (company.js; the company page's design, 7) draws its head with the logo, the phase numbers, its
     price marked for MARK_MS where a run's end changed it, as the table's cells are (4.2), the
     moat stamp (moatStamp), the chip of whose class it is (moatChip) and the control that opens the
     moat box (moatControl, spec 2026-11-19 8.8), the Notes control as the drawer's bar draws it
     (notesControl, 11.1) and Request research with a request of its own (asking), whose following
     of a launch the page stops as it starts to read another company (stopLaunch) and starts as its
     read lands (followItem), opens the watchlists popup under its head's button (watch) on the
     company's row or, the lists loaded, on the company alone (rows, watchlists), and says when it
     turns to another company (notesShown), so a note drafted on another goes; for a listed-only
     company (listedOnly, as the drawer reads it; spec 2026-12-30 listed-only companies, 5.8) the
     head draws no moat stamp, chip or control and no Request research, and the tabs' row no
     Research and no Valuation; its Fairband value
     block (company_overview.js, 8.2) draws the meter, the four levels under it in the screen's
     words (levelRows), the basis chip of the band they draw (bandBasis) and the local day of its
     report (localIso); its Research tab (company_research.js, the Research tab's design) numbers a
     report's cites by its references (footnotes), its value card (7.5) writes the meter's gap as
     every meter does (gapText), and its Records (company_research_records.js, 7.10) a guidance
     record's figures and a store word as the guidance table writes them (guided, words). The Inbox
     view's row (inbox.js, B-210) keeps a request for each pending item too, posts its launch
     (openLaunch) and draws the line's words (launchWords) from the item the line is drawn from
     (lineItem). The header's finder (finder.js) finds the rows the Screen's field finds (finds).
     The drawer with its bar (drawer), its parts (sections), the Notes box (notesBox), the moat box
     (moatBox), the open item's line (launchLine), an input's value (inputValue), a figure a share
     in a currency (money), a logo's ground (logoGround), the screen's narrowing (narrow), the
     industries its menu lists (industriesOf), the filters it keeps (listedFilters), a list's
     rows (listRows) and the marks of a run's end (marks) are here for the tests, which read them
     in node (tests/web/page.mjs and tests/web/moat.mjs); so are a row at a live quote (priced),
     its band word on its edges (band) and the order of a table sorted by a column that follows
     the price (liveOrder), the server's arithmetic and order (spec 2026-11-27 automatic refresh,
     4.2 and 4.6 point 8; tests/web/test_prices_page.py). */
  window.FairbandPage = {
    reload: load, marks: marks, MARK_MS: MARK_MS, baseline: baseline,
    redraw: render, noSnapshot: noSnapshot,
    band: band, priced: priced, liveOrder: liveOrder, applyPrices: applyPrices,
    api: api, refusal: refusal, refusalDetail: refusalDetail, getJson: getJson, reading: reading,
    working: working,
    localIso: localIso, following: following,
    PHASE_NUMBER: PHASE_NUMBER, OPEN_STATES: OPEN_STATES,
    find: find, finds: finds, filterScreen: filterScreen,
    narrow: narrow, industriesOf: industriesOf, listedFilters: listedFilters,
    listRows: listRows, tableView: tableView, selectList: selectList, SORT_KEYS: SORT_KEYS,
    point: point, pointed: function () { return state.portfolio.pointed; },
    watchlists: function () { return state.watchlists; },
    reloadWatchlists: reloadWatchlists,
    watch: watch, closePopups: closePopups,
    companyHref: companyHref, researchHref: researchHref,
    SCREEN_NOTE: SCREEN_NOTE, OPEN_NOTE: OPEN_NOTE,
    rows: function () { return state.rows; }, shown: shownRow,
    reloadDetail: reloadDetail, reloadDrawer: reloadDrawer,
    meter: meter, gapText: gapText, levelRows: levelRows, bandBasis: bandBasis,
    heldOf: heldOf, heldLine: heldLine, heldPart: heldPart,
    reviewAgainUrl: reviewAgainUrl,
    inputsTable: inputsTable, figuresTable: figuresTable, inputFigure: inputFigure,
    inputValue: inputValue,
    secondaryRows: secondaryRows, secondaryPath: secondaryPath, guidanceTable: guidanceTable,
    guided: guided, words: words,
    phaseEvidence: phaseEvidence, pairs: pairs, when: when, whole: whole, money: money,
    rate: rate, plain: plain,
    footnotes: footnotes, asking: asking, requestResearch: requestResearch,
    launchLine: launchLine, launchWords: launchWords, lineItem: lineItem,
    openLaunch: openLaunch, stopLaunch: stopLaunch, followItem: followItem,
    currencyLine: currencyLine, logo: logo, logoGround: logoGround, listedOnly: listedOnly,
    moatStamp: moatStamp, moatChip: moatChip, moatControl: moatControl, moatBox: moatBox,
    notesControl: notesControl, notesBox: notesBox, notesShown: notesShown,
    drawer: drawer, sections: sections
  };

  /* The screen's rows in the Screen's sort; only the newest read lands, and takes the last price
     answer where that is newer than the prices it was read at (atLastPrices), before any mark,
     and each row the answer quoted stands on the live box where the read was served at held
     prices (boxed). The list follows every reload (loadList). With `mark` true, a run's end
     (controls.js), the rows that land are marked (marks) against the baseline, the rows held as
     the run was first seen alive, where one is held, else against those the page holds
     (against); the count of what changed goes to onChanged, which controls.js sets, where there
     were rows to count against, and the marks come off after MARK_MS (unmarkLater; spec
     2026-11-23 refresh experience, 4.2).
     A marked read that a newer read overtakes (a sort just after the run's end) hands its mark
     on: the next rows to land are marked. Any other argument marks nothing of its own. */
  function load(mark) {
    var request = ++latest;
    if (mark === true) marking.screen = true;
    getJson(screenPath(state.sort))
      .then(function (body) {
        if (request !== latest) return;
        firstPull = false; /* the rows that land say what the Screen draws */
        var held = state.rows;
        state.rows = boxed(atLastPrices(body.rows.map(localRow), body.pricesAt, state.sort),
          body.pricesAt != null);
        var base = marking.screen ? against('screen', held) : null;
        if (base) {
          var got = marks(state.rows, atLandingPrices(base, state.rows, body.pricesAt));
          state.rows = got.rows;
          unmarkLater();
          var page = window.FairbandPage;
          if (page.onChanged) page.onChanged({ prices: got.prices, values: got.values });
        }
        state.error = null;
        render();
      })
      .catch(function (err) {
        if (request !== latest) return;
        firstPull = false;
        state.error = 'The screen did not load: ' + err.message + '. Reload the page to try again.';
        render();
      });
    loadList(mark);
  }

  /* The watchlist page's rows in the list's own sort (spec 2026-11-22 7.1), read only while that
     page shows and its sort differs from the Screen's. While the two agree the list is drawn from
     the Screen's rows (listSource): nothing is read, a read still out is dropped and a failed
     one's sentence goes. The newest read lands in list.rows, with the last price answer laid on
     it and its quoted rows on the live box as on the Screen's (atLastPrices, boxed); a failed
     one's sentence stands in list.error, which the list shows in its table's place and the
     Screen never does, until a later read lands (tableView reads again as the page shows
     again).
     With `mark` true, a run's end, the rows that land are marked against the baseline's list
     rows, else the list's rows held, as the Screen's are (load), and a marked read overtaken
     hands its mark on. Where no read of its own goes, the list drawn from the Screen's rows or
     not shown, its mark and its baseline go. */
  function loadList(mark) {
    var list = state.list;
    if (mark === true) marking.list = true;
    if (sameSort(list.sort, state.sort)) {
      latestList++;
      list.error = null;
      if (marking.list) against('list', null);
      return;
    }
    if (state.table !== 'list') {
      if (marking.list) against('list', null);
      return;
    }
    var request = ++latestList;
    getJson(screenPath(list.sort))
      .then(function (body) {
        if (request !== latestList) return;
        var held = list.rows;
        list.rows = boxed(atLastPrices(body.rows.map(localRow), body.pricesAt, list.sort),
          body.pricesAt != null);
        var base = marking.list ? against('list', held) : null;
        if (base) {
          list.rows = marks(list.rows, atLandingPrices(base, list.rows, body.pricesAt)).rows;
          unmarkLater();
        }
        list.error = null;
        render();
      })
      .catch(function (err) {
        if (request !== latestList) return;
        list.error = 'The list did not load: ' + err.message + '. Reload the page to try again.';
        render();
      });
  }

  /* The screen's address in `sort`'s order: a column that draws a row key under another name
     asks by that key (SORT_KEYS). It asks for the figures at the live price where the server
     holds one (live=1), so a page that loads opens on them and the server's sort by a column
     that follows the price is right (spec 2026-11-27 automatic refresh, 4.2). */
  function screenPath(sort) {
    var key = SORT_KEYS[sort.column] || sort.column;
    return '/api/screen?sort=' + encodeURIComponent(key) + '&dir=' + sort.direction + '&live=1';
  }

  /* Whether two sorts are the same order: the same column the same way. */
  function sameSort(a, b) { return a.column === b.column && a.direction === b.direction; }

  /* The rows `fresh` marked against the rows `held`, by ticker, on the figures a row shows
     (CHANGE_KEYS; spec 2026-11-23 refresh experience, 4.2), each compared as the row holds it: a
     fresh row whose ticker `held` has and that differs on any of them is a copy that carries
     `changed`, those keys each true, which ScreenTable tints, all but the price's cell (spec
     2026-11-27 automatic refresh, 4.6 point 3), and, where its price moved between two numbers,
     `priceMove`, 1 up or -1 down, the arrow before it, which alone marks it. A row that is new,
     or the same, is the fresh row itself; a row gone is not there. `prices` counts the rows
     whose price changed, `values` those whose fair value did. With nothing held, nothing is
     marked and both are 0. Pure: neither list is changed. */
  function marks(fresh, held) {
    var before = Object.create(null);
    (held || []).forEach(function (r) { before[r.ticker] = r; });
    var prices = 0;
    var values = 0;
    var rows = fresh.map(function (r) {
      var was = before[r.ticker];
      if (!was) return r;
      var changed = {};
      CHANGE_KEYS.forEach(function (key) { if (r[key] !== was[key]) changed[key] = true; });
      if (!Object.keys(changed).length) return r;
      var row = Object.assign({}, r, { changed: changed });
      if (changed.price) prices++;
      if (changed.fairValue) values++;
      if (changed.price && typeof r.price === 'number' && typeof was.price === 'number') {
        row.priceMove = r.price > was.price ? 1 : -1;
      }
      return row;
    });
    return { rows: rows, prices: prices, values: values };
  }

  /* The baseline of a run's marks (spec 2026-11-23 refresh experience, 4.2): the Screen's rows
     and the list's as they are now, kept where none is held. controls.js calls it as a run is
     first seen alive, so a read of the rows in the run's middle (a sort, a watchlist write, after
     Keep reading or under a run the page did not start), which brings in rows the run already
     rewrote, takes nothing from the marks and the count at its end. */
  function baseline() {
    if (before === null) before = { screen: state.rows, list: state.list.rows };
  }

  /* The rows the marked rows of `part`, 'screen' or 'list', are set against as they land: the
     baseline's, where it holds that part's rows, else `held`, the rows the page held (4.2). The
     part's marking ends, and its baseline is dropped; the baseline goes with its last part. */
  function against(part, held) {
    marking[part] = false;
    if (before === null) return held;
    var rows = before[part];
    delete before[part];
    if (!('screen' in before) && !('list' in before)) before = null;
    return rows || held;
  }

  /* The marks a run's end set, taken off the Screen's rows and the list's MARK_MS after the last
     rows landed, in one draw: the tint and the arrow have gone by then (spec 2026-11-23 refresh
     experience, 4.2; the arrow's 3 seconds, spec 2026-11-27 automatic refresh, 4.6 point 3). The
     live box stays: livePrice is no mark. */
  function unmarkLater() {
    clearTimeout(markTimer);
    markTimer = setTimeout(function () {
      markTimer = null;
      state.rows = unmarked(state.rows);
      state.list.rows = unmarked(state.list.rows);
      render();
    }, MARK_MS);
  }

  /* `rows` without their marks, `changed` and `priceMove`, once their tint and their arrow have
     gone (spec 2026-11-23 refresh experience, 4.2); a row that carries none stays as it is. Null
     for null. */
  function unmarked(rows) {
    return rows && rows.map(function (r) {
      if (!r.changed) return r;
      var row = Object.assign({}, r);
      delete row.changed;
      delete row.priceMove;
      return row;
    });
  }

  /* A row with its entered time in the reader's offset, so the Entered cell shows the local date
     (the local-offset ISO in datetime), and its report's time likewise, so the coverage mark's
     title gives the local date; watched when the company is on a list, which fills its mark. */
  function localRow(r) {
    var row = Object.assign({}, r, { watched: (r.watchlists || []).length > 0 });
    if (r.covered) row.covered = Object.assign({}, r.covered, { at: localIso(r.covered.at) });
    return r.enteredAt ? Object.assign(row, { enteredAt: localIso(r.enteredAt) }) : row;
  }

  /* The address a ticker links to (spec 2026-11-16 company page, 12): in the table, on the Screen
     and on the watchlist page (ScreenTable's companyHref), where the company's name links to it
     too (the founder, 2026-11-24), in the drawer's head, its ticker and its name (the founder,
     2026-11-26; sections), in the header's finder (finder.js) and
     in the Inbox view's rows (inbox.js); the company's page, the symbol encoded as the drawer's
     Company page encodes it. */
  function companyHref(row) {
    return '#company/' + encodeURIComponent(row.ticker);
  }

  /* The address of a report (the Research tab's design, 7.1): the company page's Research tab on
     the report `id`, the symbol encoded as companyHref encodes it, #company/AAPL/research/12, or
     #company/AAPL/research, the company's latest report, where no id is given. The Inbox view's
     link to an item's report, the Overview's link to the latest and the tab's reports on file
     name it; it is here, in the first script, so each of them finds it whatever its own place. */
  function researchHref(symbol, id) {
    return '#company/' + encodeURIComponent(symbol) + '/research' + (id == null ? '' : '/' + id);
  }

  /* A header click, or Enter or Space on a focused header: the sorted column turns its
     direction; another column sorts ascending. The sort is the view's that shows (shown()): the
     Screen's reads the screen again in its order (load), the list's reads its own rows only
     where it then differs from the Screen's (loadList), and the portfolio's reads nothing, since
     the page orders the holdings itself (portfolio.js; spec 2026-12-09 portfolio, 10.3). */
  function sortBy(column) {
    var view = shown();
    var turn = view.sort.column === column && view.sort.direction === 'asc';
    view.sort = { column: column, direction: turn ? 'desc' : 'asc' };
    render();
    if (state.table === 'list') loadList();
    else if (state.table === 'screen') load();
  }

  /* A row click, or Enter or Space on a focused row. The previous company stays in the drawer,
     faded, until the new one lands. */
  function open(row) {
    var d = state.drawer;
    if (d && d.symbol === row.ticker && !d.error) return;
    /* the company the drawer showed no longer follows its launch (spec 2026-11-16 agent launch,
       10), whether the new one's read lands or fails, and the drawer turning to another company
       drops a note drafted on another (notesShown) */
    if (state.request && state.request.symbol !== row.ticker) stopLaunch(state.request);
    if (!d || d.symbol !== row.ticker) notesShown(row.ticker);
    var request = ++latestDetail;
    state.drawer = {
      symbol: row.ticker, body: d && d.body, page: d && d.page, loading: true, error: null
    };
    render();
    readDrawer(row.ticker)
      .then(function (read) {
        if (request !== latestDetail) return;
        landed(row.ticker, read[0], read[1]);
        render();
      })
      .catch(function (err) {
        if (request !== latestDetail) return;
        state.drawer = {
          symbol: row.ticker, body: null, page: null, loading: false,
          error: 'The detail for ' + row.ticker + ' did not load: ' + err.message +
            '. Open the row again to retry.'
        };
        render();
      });
  }

  /* The drawer's two reads of a company as one, [detail, page]: its detail, and the company
     page's Overview answer, whose prices the drawer's chart draws and whose trading rows its
     figures list (sections; the founder, 2026-11-26). Both are plain GETs from the store alone,
     so opening a row calls no vendor. A failed second read answers null: the drawer then shows
     the company with no chart and no trading rows. */
  function readDrawer(symbol) {
    var path = '/api/companies/' + encodeURIComponent(symbol);
    return Promise.all([
      getJson(path),
      getJson(path + '/page/overview').catch(function () { return null; })
    ]);
  }

  /* The drawer closes, and its company's request no longer follows its launch. */
  function close() {
    latestDetail++;
    if (state.request) stopLaunch(state.request);
    state.drawer = null;
    render();
  }

  /* Escape closes the drawer, unless a menu is open: then Escape closes the menu first. Only while
     its panel shows, on the Screen, on the watchlist page and on the portfolio's Holdings tab: in
     another view the drawer is hidden, and Escape belongs to that view. An Escape a control has
     acted on, which says so by preventDefault, is that control's alone, so Escape closes the
     innermost thing: on the watchlist page the Rename field, Delete's dialog, Add a company's
     text (watchlists.js) and the header's finder's open list (finder.js); a second Escape closes
     the drawer. */
  document.addEventListener('keydown', function (event) {
    if (event.defaultPrevented) return;
    if (event.key === 'Escape' && state.drawer && !mount.hidden &&
        !document.querySelector('.fb-menu')) close();
  });

  /* ------------------------------------------------------- the live prices */

  /* The columns whose figures follow the price (spec 2026-11-27 automatic refresh, 4.6 point 8;
     the two distances from a 52-week level, the founder, 2026-12-04): where a table is sorted by
     one of them, a price update puts its rows in their new order itself (liveOrder), since the
     server sorted them at the prices of their read. */
  var LIVE_COLUMNS = ['price', 'dayChange', 'designation', 'peReported', 'peForward',
    'fromHigh52w', 'fromLow52w'];

  /* The last answer of /api/prices laid on the rows (applyPrices), kept so a read of the rows
     that lands after it at older prices takes it too (atLastPrices); null before one, and once
     an answer turns live prices off. */
  var lastPrices = null;

  /* The band word of price ÷ value `ratio` on a row's four `edges` (spec 2026-11-27 automatic
     refresh, 4.2 and 4.6 point 9): the engine's own comparison (engine/designation.py,
     designation_for), each edge the start of the band above it but the fair band's high end,
     which is Near's own. The page compares with the edges, never with the levels in dollars, a
     level over its value missing a written edge by a step of a double for some values. */
  function band(ratio, edges) {
    if (ratio < edges[0]) return 'well-below';
    if (ratio < edges[1]) return 'below';
    if (ratio <= edges[2]) return 'near';
    if (ratio < edges[3]) return 'above';
    return 'well-above';
  }

  /* `row` at the live `quote`, [price, change], of the session's `day`, 'YYYY-MM-DD' (spec
     2026-11-27 automatic refresh, 4.2 "What the page computes"): the server's live row
     (web/rows.py, live_row) figure for figure, so the page and a read with live=1 never differ.
     The price is the quote's, its date the day, and the day's change the quote's (changeOfDay);
     where the row has its edges and a value above zero, price ÷ value is the price over that
     value and the word its band (band); P/E and forward P/E each move by the new price over the
     row's, as a price refresh moves them, where the row has them, so a refused row keeps its
     nothing; and the price stands against the row's 52-week high and low, the record's two
     levels, which stay (fromLevel; the founder, 2026-12-04). Every other figure stays the
     record's. A row with no price above zero, a
     placeholder's, and a quote with none come back as they are, so nothing divides by zero.
     Pure: the row changed is a copy. */
  function priced(row, quote, day) {
    var old = row.price;
    var price = quote[0];
    if (typeof old !== 'number' || old <= 0 || !(price > 0)) return row;
    var moved = price / old;
    var live = {
      price: price, priceDate: day, dayChange: changeOfDay(price, quote[1]),
      peReported: movedBy(row.peReported, moved), peForward: movedBy(row.peForward, moved),
      fromHigh52w: fromLevel(price, row.high52w), fromLow52w: fromLevel(price, row.low52w)
    };
    var value = row.fairValue;
    if (row.edges != null && value != null && value > 0) {
      live.priceToValue = price / value;
      live.designation = band(live.priceToValue, row.edges);
    }
    return Object.assign({}, row, live);
  }

  /* The day's change in percent, as the server writes it (schedule/prices.py, day_change):
     `change` over the previous close, `price` less `change`; null where that close is zero or
     less. */
  function changeOfDay(price, change) {
    var previous = price - change;
    return previous > 0 ? change / previous * 100 : null;
  }

  /* A multiple of the price moved with it, × `by`, the new price over the old; null for none. */
  function movedBy(figure, by) { return figure == null ? null : figure * by; }

  /* `price` against `level`, a row's 52-week high or low, as the server writes it (web/rows.py,
     _from_level): price ÷ level − 1, below zero under the level and above zero over it; null
     with no level, or one of zero or less, which nothing divides by. */
  function fromLevel(price, level) {
    return typeof level === 'number' && level > 0 ? price / level - 1 : null;
  }

  /* `rows` in the server's order for `sort` where its column follows the price (LIVE_COLUMNS;
     spec 2026-11-27 automatic refresh, 4.6 point 8), by the figure the server sorts the column by
     (SORT_KEYS: Price vs value by price ÷ value), on the rule of web/rows.py's sort_rows over
     rows read by ticker: a row with no figure last in either direction, and equal figures, the
     rows with none among them, in ticker order in either direction. By any other column, the
     rows as they came, in the order of the server's last read. Pure: the order is a copy. */
  function liveOrder(rows, sort) {
    if (LIVE_COLUMNS.indexOf(sort.column) === -1) return rows;
    var key = SORT_KEYS[sort.column] || sort.column;
    var down = sort.direction === 'desc';
    return rows.slice().sort(function (a, b) {
      var x = a[key];
      var y = b[key];
      if (x == null || y == null) {
        if (x == null && y == null) return byTicker(a, b);
        return x == null ? 1 : -1;
      }
      if (x !== y) return (x < y) !== down ? -1 : 1;
      return byTicker(a, b);
    });
  }

  /* Two rows in the order of their tickers, compared as plain strings, as the server's are. */
  function byTicker(a, b) {
    return a.ticker < b.ticker ? -1 : a.ticker > b.ticker ? 1 : 0;
  }

  /* An answer of /api/prices (prices.js) laid on every row the page holds, in one draw (spec
     2026-11-27 automatic refresh, 4.2 and 4.6 points 3, 8, 10 and 14): the Screen's rows, the
     list's own where it holds some, and the baseline's where one is held, so a run's end marks
     and counts what the run changed against the figures last shown, live ones included. A row
     whose price moved is marked on its price alone (changed.price), with the arrow of its move
     (priceMove), and the marks come off after MARK_MS (unmarkLater); a table sorted by a column
     that follows the price takes its new order (liveOrder). Each row the answer quoted stands
     on the live box, and no other (boxed). It reads no rows and compares no run's end, so no
     count moves. An answer with no price changes nothing: live prices off, or none read yet by
     a server restarted inside a session. The answer laid is kept for the reads that land after
     it (lastPrices); one with live prices off drops the one kept, and the rows prices.js reads
     again then land with no box. */
  function applyPrices(body) {
    var quotes = body.prices || {};
    if (!body.live) lastPrices = null;
    if (!body.live || !Object.keys(quotes).length) return;
    lastPrices = body;
    state.rows = boxed(liveRows(state.rows, quotes, body.day, state.sort), true);
    state.list.rows = boxed(liveRows(state.list.rows, quotes, body.day, state.list.sort), true);
    if (before !== null) {
      if (before.screen) before.screen = atQuotes(before.screen, quotes, body.day);
      if (before.list) before.list = atQuotes(before.list, quotes, body.day);
    }
    render();
    unmarkLater();
  }

  /* `rows` at the `quotes` (atQuotes), each row whose price moved marked on its price with the
     arrow of its move, beside any mark a run's end set on it, which comes off with them; in
     `sort`'s order where its column follows the price (liveOrder). Null for null. */
  function liveRows(rows, quotes, day, sort) {
    if (!rows) return rows;
    var live = atQuotes(rows, quotes, day).map(function (row, i) {
      var was = rows[i];
      if (row === was || row.price === was.price) return row;
      return Object.assign(row, {
        changed: Object.assign({}, was.changed, { price: true }),
        priceMove: row.price > was.price ? 1 : -1
      });
    });
    return liveOrder(live, sort);
  }

  /* `rows` of a read of the Screen that landed, served at the held prices the server read at
     `at` (the answer's pricesAt, null where it laid none), with the last price answer laid on
     them where that answer is newer (lastPrices; spec 2026-11-27 automatic refresh, 4.2, and the
     final review): a read set off before the answer and landing after it would put the rows back
     to older prices for an interval, the next answer would mark moves the reader saw already, and
     a run's end would count price moves the run never made. A row laid twice at one price gives
     the same figures (priced). In `sort`'s order where its column follows the price
     (liveOrder). A read that laid no held prices answers the records, newer than any answer
     before them where a record of the prices was stored, so it lands as it is. Pure. */
  function atLastPrices(rows, at, sort) {
    var last = lastPrices;
    if (!last || at == null || !(Date.parse(at) < Date.parse(last.at))) return rows;
    return liveOrder(atQuotes(rows, last.prices, last.day), sort);
  }

  /* The rows `base` a run's end marks the landing `rows` against (marks), re-priced at the
     landing rows' own prices where the read was served at held prices read at `at` newer than
     the page's last price answer, or the page holds none (spec 2026-11-27 automatic refresh, 4.6
     point 14; the final review's second round): the server reads its prices ahead of the answers
     it gives, so such a read carries live moves the page has not laid yet, and a run's end counts
     and marks what the run changed, never a live move. Row by row through priced, so a baseline
     row's price, price ÷ value, band word and P/Es are those at the landing price, its day's
     change the landing row's; a row at the landing price stays as it is, and a value, a level or
     a word the run changed still differs. A read that laid no held prices answers the records:
     after the day's record the count runs from the last answer to the close (4.6 point 14), so
     the baseline stays. Pure. */
  function atLandingPrices(base, rows, at) {
    var last = lastPrices;
    if (!base || at == null || (last && !(Date.parse(at) > Date.parse(last.at)))) return base;
    var landed = Object.create(null);
    rows.forEach(function (r) { landed[r.ticker] = r; });
    return base.map(function (was) {
      var r = landed[was.ticker];
      if (!r || typeof r.price !== 'number' || r.price === was.price) return was;
      var row = priced(was, [r.price, 0], r.priceDate);
      return row === was ? was : Object.assign(row, { dayChange: r.dayChange });
    });
  }

  /* `rows` with the key livePrice, true, on each row whose company the page's last price answer
     quoted (lastPrices), and on no other, where `live` says the rows stand at live prices: laid
     at that answer, or read from the server at the prices it held (pricesAt). Rows of the
     records, read at no held prices, carry it on none. ScreenTable draws the Price and the Day
     figure of a row that carries it on the grey box (spec 2026-11-27 automatic refresh, 4.6
     point 11; the founder, 2026-11-28: "I want the price and day columns to be highlighted
     during trading, and the highlight going away after the close"): so the box holds through a
     read of the rows, a sort, a filter and the marks taken off, and leaves with the live prices,
     as the rows of the records land. A row FMP gave no quote keeps its own figures and no box.
     Pure: a row whose key changes is a copy; null for null. */
  function boxed(rows, live) {
    if (!rows) return rows;
    var quotes = live && lastPrices ? lastPrices.prices : {};
    return rows.map(function (r) {
      var on = Object.prototype.hasOwnProperty.call(quotes, r.ticker);
      if (on === (r.livePrice === true)) return r;
      var row = Object.assign({}, r);
      if (on) row.livePrice = true;
      else delete row.livePrice;
      return row;
    });
  }

  /* `rows` at the `quotes` of the session's `day`, by ticker: each row whose company has a quote
     priced (priced), the others as they are. */
  function atQuotes(rows, quotes, day) {
    return rows.map(function (r) {
      return Object.prototype.hasOwnProperty.call(quotes, r.ticker)
        ? priced(r, quotes[r.ticker], day) : r;
    });
  }

  /* ------------------------------------------------------- find and filters */

  /* An empty group narrows nothing; a non-empty one keeps only the rows whose value it names, or,
     where the row holds several (its watchlists), one of them. */
  function within(list, value) {
    if (!list.length) return true;
    if (Array.isArray(value)) return value.some(function (v) { return list.indexOf(v) !== -1; });
    return list.indexOf(value) !== -1;
  }

  /* Whether a text, trimmed and in lower case, finds a row: its ticker starts with the text, or
     its name holds it. The Screen's field and the header's finder (finder.js) share it. */
  function finds(r, needle) {
    return r.ticker.toLowerCase().indexOf(needle) === 0 ||
      (r.name || '').toLowerCase().indexOf(needle) !== -1;
  }

  /* The design system's reference rule (the gallery's apply). ScreenTable narrows nothing, so the
     page keeps the rows it loaded and draws the ones that pass; the server's order stands. The
     ticker matches by prefix and the name anywhere. A field a row lacks matches no filter: a
     placeholder has no designation or phase, and may have no sector or cap; a refusal has no
     designation unless the value in its Reviewed column lends one (spec 2026-11-06 Tier 2, 18.1,
     plan 3), the server's word, never derived here; a row without a published report has no
     stance, the agent's word (18.1). The row's phase is already the menu's number (the server
     maps the engine's phase name through PHASE_NUMBER), and its cap band is the menu's id once
     lower-cased (Mega is mega); small never matches, the universe's floor being $2 bn. A row on
     any chosen watchlist matches (spec 2026-11-04 9.4). A Quality band is the count of segments
     the row's bar fills (the bundle's qualitySegments), by the whole number the page shows of the
     rank: 80.5 reads 81 and is in the band 81 to 100; a row with no rank fills none and matches
     no band (B-484). No filter reads the row's flags: the
     Clean filter has gone with the Flags and the Warnings columns (spec 2026-11-19 7.5). */
  function narrow(rows, query, filters) {
    var needle = (query || '').trim().toLowerCase();
    return rows.filter(function (r) {
      var found = !needle || finds(r, needle);
      return found &&
        within(filters.designation, r.designation) &&
        within(filters.stance, r.agentStance) &&
        within(filters.phase, r.phase) &&
        within(filters.quality, F.qualitySegments(r.quality)) &&
        within(filters.cap, (r.capBand || '').toLowerCase()) &&
        within(filters.sector, r.sector) &&
        within(filters.industry, r.industry) &&
        within(filters.watchlist, r.watchlists || []) &&
        (!filters.reviewedOnly || r.reviewed != null) &&
        (!filters.hideExpired || r.freshness !== 'expired');
    });
  }

  /* The menu's sectors: the screener's names found on the loaded rows, sorted, rather than the
     GICS names the design system lists by default. */
  function sectorsOf(rows) {
    var seen = {};
    rows.forEach(function (r) { if (r.sector != null) seen[r.sector] = true; });
    return Object.keys(seen).sort();
  }

  /* The menu's industries (B-32; the founder, 2026-11-22): the names found on the loaded rows of
     the chosen sectors, sorted; none before a sector is chosen, since every sector's together are
     over a hundred, too many for a menu. */
  function industriesOf(rows, sectors) {
    var seen = {};
    rows.forEach(function (r) {
      if (r.industry != null && sectors.indexOf(r.sector) !== -1) seen[r.industry] = true;
    });
    return Object.keys(seen).sort();
  }

  /* The filters with the chosen industries the menu still lists: a sector unticked takes its
     chosen industries along, so none narrows the rows from out of sight. Filters that lose none
     come back as they are. */
  function listedFilters(filters, rows) {
    var names = industriesOf(rows, filters.sector);
    var kept = filters.industry.filter(function (name) { return names.indexOf(name) !== -1; });
    return kept.length === filters.industry.length ? filters
      : Object.assign({}, filters, { industry: kept });
  }

  function note(text) { return h('p', { className: 'body app-note' }, text); }

  /* Whether the Screen's rows hold no snapshot at all: no row, or only placeholder rows, whose
     refusal says the company is not yet valued. A row with a snapshot is one, valued or refused by
     the engine. Such a Screen draws one sentence in its table's place, so a first pull shows no
     table of rows that read "not yet valued" (spec 2026-11-27 automatic refresh, 4.6 point 15). */
  function noSnapshot(rows) {
    return rows.every(function (r) { return r.refusal === NOT_YET_VALUED; });
  }

  /* The sentence of a Screen that holds no snapshot: the first pull's while a full refresh runs
     (FairbandPage.runningKind, which controls.js sets), which on such a store is the first
     download of every company's data, and once drawn, whatever run is alive, until a read of the
     rows lands or fails (firstPull, which load clears); else, where the server holds no FMP key
     (FairbandPage.fmpKey, which controls.js sets), the no-key one, which sends the reader to the
     command that asks for the key, since no refresh that fetches can run; else the old one, a
     refresh to run. So a draw before the read at the download's end, or a price record that
     follows the download inside one read of the refresh's state, draws no "Run a refresh" (spec
     2026-11-27 automatic refresh, 4.6 point 15). */
  function emptySentence() {
    var page = window.FairbandPage;
    if (page.runningKind && page.runningKind() === 'full') firstPull = true;
    if (firstPull) return FIRST_PULL;
    return page.fmpKey && !page.fmpKey() ? NO_KEY : NO_SNAPSHOT;
  }

  /* ------------------------------------------------------- the watchlist page's list */

  /* A list's rows (spec 2026-11-22 7.1): those of `rows`, the screen's, whose ticker is in
     `symbols`, in the rows' order, the server's, each watched; then, by ticker, one for each
     symbol with no row (it left the universe, or has no snapshot yet), its ticker alone and an
     em dash in every other cell. Such a row matches FIND by its ticker and no filter (narrow), and
     stands after the rows that have data, by ticker, whatever the sort. */
  function listRows(rows, symbols) {
    var found = {};
    var kept = rows.filter(function (r) {
      if (symbols.indexOf(r.ticker) === -1) return false;
      found[r.ticker] = true;
      return true;
    }).map(function (r) { return Object.assign({}, r, { watched: true }); });
    var missing = symbols.filter(function (symbol) { return !found[symbol]; }).sort();
    return kept.concat(missing.map(function (symbol) {
      return { ticker: symbol, name: null, price: null, mechanical: null, reviewed: null,
               phase: null, fairLow: null, fairHigh: null, watched: true };
    }));
  }

  /* The rows the list is drawn from: its own read (loadList) where its sort differs from the
     Screen's and a read is in; else the Screen's rows. While a read in a new order is out, the
     rows stand in the old order, as a new sort on the Screen leaves them until its read lands:
     the Screen's own on the list's first read in another order, the earlier read's after that. */
  function listSource() {
    var list = state.list;
    return !sameSort(list.sort, state.sort) && list.rows ? list.rows : state.rows;
  }

  /* The selected list's rows (listRows), before FIND and the filters narrow them; null while the
     lists or the rows are not loaded, or no list the lists hold is selected. */
  function listed() {
    var id = state.list.id;
    var source = listSource();
    var chosen = (state.watchlists || []).filter(function (w) { return w.id === id; })[0];
    if (!chosen || !source) return null;
    return listRows(source, chosen.symbols.map(function (s) { return s.symbol; }));
  }

  /* The rows the table draws, before FIND and the filters narrow them: on the watchlist page the
     selected list's (listed), on the portfolio the holdings in the portfolio's sort, the row under
     the pointer marked (portfolio.js, held; spec 2026-12-09 portfolio, 10.3), else the Screen's.
     Null while what they are drawn from is not loaded. */
  function tableRows() {
    if (state.table === 'list') return listed();
    if (state.table === 'portfolio') {
      var page = window.FairbandPage;
      return page.portfolio.held(state.rows, state.portfolio.sort, state.portfolio.pointed);
    }
    return state.rows;
  }

  /* The view the one table draws, `table`, of the three (controls.js, as it shows the Screen,
     the watchlist page or the portfolio's Holdings tab): 'screen', 'list' or 'portfolio'.
     Leaving the Screen keeps the place its scroller stood at, which the Screen's table takes back
     as it mounts again (Screen, top), and only then, so a turn from the list to the portfolio
     keeps the Screen's; turning to the list reads its rows where its sort needs a read of its own
     (loadList). No change, no work. */
  function tableView(table) {
    if (table === state.table) return;
    if (state.table === 'screen') {
      var main = document.querySelector('.app-main');
      state.screenTop = main ? main.scrollTop : 0; /* none before the first draw lands */
    }
    state.table = table;
    if (table === 'list') loadList();
    render();
  }

  /* The holding pointed on the portfolio, by its ticker, 'cash' for the strip's cash part, or
     null (spec 2026-12-09 portfolio, 10.4): the row under the pointer (the table's onPoint) or
     the part of the strip under it (portfolio.js). Kept, the page draws again: the table marks
     the holding's row and the strip dims every other part. No change, no draw. */
  function point(ticker) {
    if (ticker === state.portfolio.pointed) return;
    state.portfolio.pointed = ticker;
    render();
  }

  /* The list the watchlist page draws, by its id, or null for none (watchlists.js, its head).
     Another list clears the list's FIND and filters, keeps its sort and starts its table at the
     top; the id already selected changes nothing and draws nothing, since the head names its list
     again on every draw (onRender). */
  function selectList(id) {
    var list = state.list;
    if (id === list.id) return;
    list.id = id;
    list.query = '';
    list.filters = F.EMPTY_FILTERS;
    var main = document.querySelector('.app-main');
    if (main && state.table === 'list') main.scrollTop = 0; /* the Screen's place is the Screen's */
    render();
  }

  /* ------------------------------------------------------- the watchlist popup */

  /* The popup has a root of its own at the end of the page, so it opens over the table, on the
     Screen and on the watchlist page, over the company page's head and over the drawer. */
  var watchMount = document.body.appendChild(document.createElement('div'));
  var watchRoot = ReactDOM.createRoot(watchMount);
  var latestLists = 0;
  var writes = Promise.resolve();

  /* The mark a click last landed on, by pointer, Enter or Space, read before ScreenTable hands
     onWatch the row alone: the popup opens under it. */
  var pressedMark = null;
  document.addEventListener('click', function (event) {
    pressedMark = event.target instanceof Element ? event.target.closest('.fb-watch') : null;
  }, true);

  /* The lists, on load and after every write; the screen draws again for the menu's names, the
     chip and the Watchlists column, and a chosen list that is gone leaves the filter. The promise
     settles once they are in or their failure is noted; it never rejects. */
  function reloadWatchlists() {
    var request = ++latestLists;
    return getJson('/api/watchlists')
      .then(function (lists) {
        if (request !== latestLists) return;
        state.watchlists = lists;
        state.watchlistsError = null;
        var ids = lists.map(function (w) { return w.id; });
        var kept = state.filters.watchlist.filter(function (id) { return ids.indexOf(id) !== -1; });
        if (kept.length < state.filters.watchlist.length) {
          state.filters = Object.assign({}, state.filters, { watchlist: kept });
        }
        render();
      })
      .catch(function (err) {
        if (request !== latestLists) return;
        state.watchlistsError = 'The watchlists did not load: ' + err.message +
          '. Reload the page to try again.';
        render();
      });
  }

  /* The ids of the lists a company is on, from the lists; before they load, from its row. */
  function membersOf(symbol, row) {
    if (!state.watchlists) return ((row && row.watchlists) || []).slice();
    return state.watchlists.filter(function (w) {
      return w.symbols.some(function (s) { return s.symbol === symbol; });
    }).map(function (w) { return w.id; });
  }

  /* onWatch: a mark opens its popup, closing a Notes box and the moat box, or closes it when the
     popup is its own. The popup opens under `mark` where one is given, the company page's
     Watchlists ▾ (the company page's design, 7.2), else under the mark the click landed on. */
  function watch(row, mark) {
    var anchor = mark || pressedMark;
    if (!anchor || (state.watch && state.watch.anchor === anchor)) {
      closeWatch();
      return;
    }
    closeNotes();
    closeMoat();
    state.watch = {
      symbol: row.ticker, anchor: anchor, ids: membersOf(row.ticker, row), name: '', error: null
    };
    renderWatch();
  }

  function closeWatch() {
    state.watch = null;
    renderWatch();
  }

  /* A view is shown (controls.js, show): the watchlist popup, the Notes box and the moat box
     close, so none stays drawn over a view the browser's Back or Forward, or a link, opened with
     no press. */
  function closePopups() {
    if (state.watch) closeWatch();
    if (state.notes) closeNotes();
    if (state.moat) closeMoat();
  }

  function renderWatch() {
    watchRoot.render(state.watch ? h(WatchMenu, {
      watch: state.watch, lists: state.watchlists || [], error: state.watchlistsError
    }) : null);
  }

  function putMemberships(symbol, ids) {
    return api.put('/api/watchlists/memberships/' + encodeURIComponent(symbol), { ids: ids });
  }

  /* A box changed: the company's lists as the boxes now stand, written at once. */
  function toggleList(w, id) {
    w.ids = w.ids.indexOf(id) === -1 ? w.ids.concat([id])
      : w.ids.filter(function (held) { return held !== id; });
    var ids = w.ids;
    queue(w, function () {
      return putMemberships(w.symbol, ids).then(function (r) { return refusal('Not saved', r); });
    });
  }

  /* Add: the list is created, then the company put on it beside the lists it is on, one step. */
  function addList(w) {
    var name = w.name.trim();
    if (!name) return;
    queue(w, function () {
      return api.post('/api/watchlists', { name: name }).then(function (r) {
        if (!r.ok) return refusal('Not created', r);
        w.name = '';
        w.ids = w.ids.concat([r.body.id]);
        return putMemberships(w.symbol, w.ids).then(function (put) {
          return refusal('Not saved', put);
        });
      });
    });
  }

  /* A refused write's sentence, led by the write's own head, with the server's reason as it
     arrived (refusalDetail); null for a write it took. The popup's, and every later view's
     through FairbandPage. */
  function refusal(head, r) {
    if (r.ok) return null;
    return head + ': ' + refusalDetail(r) + '.';
  }

  /* A refused write's reason: the server's sentence as it arrived, or its status when it sent
     none. */
  function refusalDetail(r) {
    return r.body && typeof r.body.detail === 'string' ? r.body.detail
      : 'the server answered ' + r.status;
  }

  /* The popup's writes run one after another in the order made, so a quick second change never
     lands before the first. After each, the rows and the lists load again and the mark follows;
     a refused write shows its sentence and puts the boxes back as the server has them. */
  function queue(w, step) {
    w.error = null;
    renderWatch();
    writes = writes.then(step).catch(function (err) {
      return 'Not saved: ' + err.message + '.';
    }).then(function (error) {
      w.error = error;
      load();
      return reloadWatchlists();
    }).then(function () {
      if (w.error) w.ids = membersOf(w.symbol, null);
      renderWatch();
    });
  }

  /* The popup, in the bundle's menu style as Details ▾ draws it: a box per list, ticked where the
     company is on it, then the New watchlist field and Add. Fixed under the mark, or over it when
     the mark sits low in the window (place); it follows the mark as the page scrolls and closes
     when the mark is gone (its row narrowed away) or hidden. It stands at the end of the page,
     away from the mark, so focus moves into it as it opens. */
  function WatchMenu(props) {
    var w = props.watch;
    var ref = React.useRef(null);
    React.useLayoutEffect(function () {
      if (!w.anchor.getClientRects().length) { /* gone, or its view hidden */
        closeWatch();
        return;
      }
      place(ref.current, w.anchor);
    });
    React.useEffect(function () {
      var first = ref.current.querySelector('input');
      if (first) first.focus();
    }, [w.anchor]);
    var lists = props.lists;
    var error = w.error || props.error;
    return h('div', {
      ref: ref, className: 'fb-menu fb-menu--filters app-watch', role: 'group',
      'aria-label': 'Watchlists for ' + w.symbol
    },
      h('div', { className: 'fb-menu__body' },
        h('div', { className: 'fb-menu__sec' },
          h('span', { className: 'fb-menu__h label' }, 'WATCHLISTS'),
          lists.length ? lists.map(function (list) {
            return h('label', { key: list.id, className: 'fb-menu__row control' },
              h('input', {
                type: 'checkbox', checked: w.ids.indexOf(list.id) !== -1,
                onChange: function () { toggleList(w, list.id); }
              }),
              h('span', null, list.name));
          }) : h('div', { className: 'body app-muted app-watch__none' }, 'none'))),
      h('div', { className: 'fb-menu__foot' },
        h('form', {
          className: 'app-watch__new',
          onSubmit: function (event) { event.preventDefault(); addList(w); }
        },
          h('input', {
            type: 'text', className: 'control app-watch__name', placeholder: 'New watchlist',
            'aria-label': 'New watchlist', maxLength: 60, value: w.name,
            onChange: function (event) { w.name = event.target.value; renderWatch(); }
          }),
          h(F.Button, { type: 'submit', size: 'sm', disabled: !w.name.trim() }, 'Add')),
        error ? h('p', { className: 'caption app-watch__error' }, error) : null));
  }

  /* The popup closes on a press or focus outside it and its mark, and on Escape, which hands
     focus back to the mark: the three listeners controls.js gives Details ▾. A press on its own
     mark belongs to the mark, which closes it through onWatch. It follows its mark when anything
     scrolls and when the window resizes. */
  function closeWatchOutside(event) {
    var w = state.watch;
    if (!w || !(event.target instanceof Node)) return;
    if (watchMount.contains(event.target) || w.anchor.contains(event.target)) return;
    closeWatch();
  }
  document.addEventListener('pointerdown', closeWatchOutside);
  document.addEventListener('focusin', closeWatchOutside);
  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape' || !state.watch) return;
    var anchor = state.watch.anchor;
    closeWatch();
    if (anchor.isConnected) anchor.focus();
  });
  document.addEventListener('scroll', function () { if (state.watch) renderWatch(); }, true);
  window.addEventListener('resize', function () { if (state.watch) renderWatch(); });

  /* A popup fixed under its control, `anchor`, or over it when the control sits low in the
     window, from the control's left edge and inside the window: the watchlist popup and the
     Notes box. */
  function place(menu, anchor) {
    var rect = anchor.getBoundingClientRect();
    var style = menu.style;
    var below = rect.bottom < window.innerHeight * 0.6;
    style.left = Math.max(0, Math.min(rect.left, window.innerWidth - menu.offsetWidth)) + 'px';
    style.top = below ? rect.bottom + 4 + 'px' : 'auto';
    style.bottom = below ? 'auto' : window.innerHeight - rect.top + 4 + 'px';
  }

  /* ------------------------------------------------------- the sticky bar and Top */

  /* The design system's ScreenTable, its bar measured. The bar sticks at the top of the scroller
     and the header cells stick under it at --bar-height, which follows the bar's height as its
     chips wrap (classifier-designation spec 8.2). Sideways, the bar stays in view within
     --scroller-width, the scroller's width less its scrollbar, which follows the window and the
     drawer. The Columns menu, which hangs from the bar, ends inside the scroller at
     --scroller-height, the scroller's height less its sideways scrollbar, which follows the
     window and what stands above the scroller, a watchlist's head or the portfolio's (spec
     2026-12-09 portfolio, 10.3). A scroller made taller can leave Top's threshold behind
     without a scroll, so the observer asks again. The observer lives as long as the table;
     without ResizeObserver the header takes the bar's one-line height, the bar the screen's
     width and the menu 12rem short of the window's height. The Statistics view
     hides the screen, whose scroller then measures 0 wide: the observer keeps the last measures,
     and takes new ones when the screen shows again. The Screen, the watchlist page and the
     portfolio share the scroller, and the table mounts afresh as the view changes (its key):
     mounted, it puts the scroller at `top`, the top on the list and the portfolio or the place
     the Screen's was left at (tableView). The root draws after render returns, so tableView
     cannot set the place itself; the effect runs with the new rows in the document. The Screen's
     place is used once, so a later mount of its table (after a failed load) starts at the top:
     the table mounted for the Screen (`list` false) clears it, whichever view shows by the time
     its effect runs. */
  function Screen(props) {
    React.useEffect(function () {
      var scroller = document.querySelector('.app-main');
      if (scroller) scroller.scrollTop = props.top || 0;
      if (!props.list) state.screenTop = 0;
      var bar = document.querySelector('.fb-screen__bar');
      if (!bar || typeof ResizeObserver === 'undefined') return undefined;
      var main = bar.closest('.app-main');
      var observer = new ResizeObserver(function () {
        if (main.clientWidth === 0) return;
        main.style.setProperty('--bar-height', bar.offsetHeight + 'px');
        main.style.setProperty('--scroller-width', main.clientWidth + 'px');
        main.style.setProperty('--scroller-height', main.clientHeight + 'px');
        pastFirstScreen(main);
      });
      observer.observe(bar);
      observer.observe(main);
      return function () { observer.disconnect(); };
    }, []);
    return h(F.ScreenTable, props);
  }

  function scrolled(event) { pastFirstScreen(event.currentTarget); }

  /* Top shows while the scroller is more than one screen down, and only then (spec 8.3); the
     page draws again only when that changes, not on every scroll. */
  function pastFirstScreen(main) {
    var past = main.scrollTop > main.clientHeight;
    if (past === state.pastFirstScreen) return;
    state.pastFirstScreen = past;
    render();
  }

  /* Back to the top at once, no smooth scrolling, and focus to FIND, since Top goes there, where
     the table has one: the portfolio's has none (spec 2026-12-09 portfolio, 10.3). */
  function toTop() {
    var main = document.querySelector('.app-main');
    main.scrollTop = 0;
    var q = document.getElementById('fb-q');
    if (q) q.focus();
  }

  /* The table, Top and the drawer, which draw alike on the three views. The table is the view's
     that shows (shown()), on `all`, its rows before its FIND and filters narrow them (tableRows):
     on the Screen the screen's, on the watchlist page the selected list's (listed), whose Filters
     menu has no WATCHLISTS section, since the page's selector chooses the list (spec 2026-11-22
     7.1), and on the portfolio the holdings, under the portfolio's scope and with its own
     columns, no FIND and no Filters, the row under the pointer pointed (point; spec 2026-12-09
     portfolio, 10.3 and 10.4). The list draws nothing
     while the lists or the rows are out or no list is selected, and a sentence of its own where
     it holds no company. The portfolio draws nothing while the portfolio or the rows are out, or
     while it holds no holding (the portfolio plan's ruling 13). The Screen draws one sentence and
     no table where its rows hold no snapshot (noSnapshot, emptySentence). A failed load of the
     Screen's rows shows its sentence on every view; a failed read of the list's own, on the list
     alone (loadList). The key mounts the table afresh as the view changes, which puts it at its
     place in the one scroller (Screen): the list and the portfolio at their top, the Screen
     where another view found it. */
  function render() {
    var d = state.drawer;
    var view = shown();
    var portfolio = state.table === 'portfolio';
    var all = tableRows();
    var main = null;
    if (state.error) {
      main = note(state.error);
    } else if (state.table === 'list' && state.list.error) {
      main = note(state.list.error);
    } else if (state.table === 'list' && all && all.length === 0) {
      main = note('No companies on this list yet.');
    } else if (state.table === 'screen' && all && noSnapshot(all)) {
      main = note(emptySentence());
    } else if (all && (all.length > 0 || !portfolio)) {
      /* A narrowing that leaves no row still draws the table: its bar says 0 of the total and
         offers Clear. The drawer stays open when its row is narrowed away. */
      var rows = narrow(all, view.query, view.filters);
      main = h(Screen, {
        key: state.table,
        list: state.table !== 'screen',
        listFilter: state.table === 'list' ? false : undefined,
        top: state.table === 'screen' ? state.screenTop : 0,
        scope: portfolio ? 'portfolio' : undefined,
        rows: d ? rows.map(function (r) {
          return r.ticker === d.symbol ? Object.assign({}, r, { selected: true }) : r;
        }) : rows,
        total: all.length,
        query: view.query,
        onQueryChange: portfolio ? undefined : setQuery,
        filters: view.filters,
        onFiltersChange: portfolio ? undefined : chooseFilters,
        sectors: sectorsOf(all),
        industries: industriesOf(all, view.filters.sector),
        columns: portfolio ? state.portfolio.columns : state.columns,
        onColumnsChange: chooseColumns,
        sort: view.sort,
        onSort: sortBy,
        onOpen: open,
        onPoint: portfolio ? function (r) { point(r ? r.ticker : null); } : undefined,
        onWatch: watch,
        companyHref: companyHref,
        mechanicalNote: SCREEN_NOTE,
        watchlists: state.watchlists || [],
        chooser: true
      });
    }
    /* Top comes after the table and before the drawer, so Shift+Tab from the drawer reaches it. */
    root.render(h('div', { className: d ? 'app-layout app-layout--drawer' : 'app-layout' },
      h('div', { className: 'app-main', onScroll: scrolled }, main),
      state.pastFirstScreen ? h(F.Button, {
        variant: 'quiet', size: 'sm', 'aria-label': 'Back to top', className: 'app-top',
        onClick: toTop
      }, 'Top ↑') : null,
      d ? drawer(d) : null));
    renderWatch();
    renderNotes();
    renderMoat();
    var page = window.FairbandPage;
    if (page.onRender) page.onRender();
  }

  /* ------------------------------------------------------------------ the drawer */

  /* The drawer of `d`, { symbol, body, page, loading, error }. Its bar: Notes for the drawer's
     company at its left (notesControl, the company page's design, 11.1), with the count of its
     notes while the drawer holds its detail and none while the drawer turns to it or its read
     failed, a note taken reading the detail again (reread); Close at its right. Under the bar
     the company's parts (sections) on its detail and the company page's Overview answer, a
     failed read's sentence, or the ticker alone while the first read is out. The last of the
     parts, the buttons, leaves the body and stands at the drawer's bottom edge while the body
     scrolls (index.html; the founder, 2026-11-26), fading with the body while the drawer turns
     to another company. */
  function drawer(d) {
    var content;
    var buttons = null;
    if (d.error) content = note(d.error);
    else if (d.body) {
      content = sections(d.body, d.page, d.loading);
      buttons = content.pop();
    } else content = h('h2', { className: 'ticker app-drawer__ticker' }, d.symbol);
    return h('aside', { className: 'app-drawer', 'aria-label': 'Detail for ' + d.symbol },
      h('div', { className: 'app-drawer__bar' },
        notesControl(d.symbol, d.body && !d.loading ? d.body.noteCount : null,
          reread(d.symbol)),
        h(F.Button, { variant: 'quiet', size: 'sm', onClick: close }, 'Close')),
      h('div', { className: d.loading ? 'app-drawer__body is-loading' : 'app-drawer__body' },
        content),
      buttons);
  }

  /* The drawer under its bar, form A (the company page's design, 11) as the founder changed it
     on 2026-11-26, in this order and nothing else: the head, two rows, the logo and the ticker,
     then the name, the ticker and the name each a link to the company page at the address the
     table's ticker links to (companyHref), the name's out of the Tab order as the table's is,
     with no phase badge, no moat stamp and no chip of whose class it is, which the screen's row
     and the company page show; one caption, the sector and the industry (sectorLine); the
     company brief whole, which the page's style cuts at six lines; the value band, the meter
     and under it three levels in the screen's words, the fair value, the buy level and the trim
     level (levelRows less the Fair band's row, whose two ends the meter names; the company page
     keeps the four), or where
     the meter draws no band a refused row's sentence in its place; for a company in another
     currency or an ADR, the line that says what its figures are in (currencyLine, spec
     2026-11-10 7.4); the company page's price chart in its compact form (company_chart.js), on
     the prices of `answer`, the company page's Overview answer, keyed on the company so each
     company's opens at 1Y; the figures (facts); then Company page, a link to the company page,
     and Request research with its menu, the server's refusal under it and the open item's line,
     which the drawer stands at its bottom edge (drawer) and which fade, as the body does,
     while the drawer is `loading` another company. A listed-only company's drawer is a refused
     row's less Request research, Company page alone in its row (listedOnly; spec 2026-12-30
     listed-only companies, 5.8). The rest of what a company has is on its page. `answer` is
     null where the second read failed (readDrawer): the drawer then draws no chart and no
     trading rows.
     The band and its meter stand at the same place whatever the company (the founder,
     2026-11-24). So every part over the band is drawn for every company, empty where the company
     has none, and the page's style gives each one height: the name and the caption one line, a
     longer one cut with an ellipsis and whole in its hover, the brief six lines. The line on
     what the figures are in, one line or two, stood in the head and is under the band for that
     reason. */
  function sections(body, answer, loading) {
    var r = body.result;
    var name = (body.company && body.company.name) || null;
    var sector = sectorLine(body.company);
    var currency = currencyLine(body);
    var rows = levelRows(body);
    var ask = asked(r.symbol);
    var page = window.FairbandPage;
    var href = companyHref({ ticker: r.symbol });
    return [
      h('header', { key: 'head', className: 'app-drawer__head' },
        h('div', { className: 'app-drawer__id' },
          logo(body, 'app-drawer__logo'),
          h('h2', { className: 'ticker app-drawer__ticker' },
            h('a', { className: 'app-drawer__link', href: href }, r.symbol))),
        h('p', { className: 'body app-drawer__name', title: name },
          name ? h('a', { className: 'app-drawer__link', href: href, tabIndex: -1 }, name)
            : null)),
      h('p', {
        key: 'sector', className: 'caption app-muted app-drawer__sector', title: sector || null
      }, sector),
      h('p', { key: 'brief', className: 'body app-drawer__brief' }, body.brief),
      rows ? h('section', { key: 'band', className: 'app-drawer__band' }, meter(body),
        pairs(rows.filter(function (row) { return row[0] !== 'Fair band'; })
          .map(function (row) { return [row[0], row[1], true]; })),
        heldPart(body, render, function () { load(); reloadDetail(r.symbol); }))
        : r.refusal ? h('section', { key: 'band', className: 'app-drawer__band' },
          h('p', { className: 'body app-refusal' }, r.refusal)) : null,
      currency ? h('p', { key: 'currency', className: 'caption app-muted app-drawer__currency' },
        currency) : null,
      answer && answer.prices ? h('section', { key: 'chart', className: 'app-drawer__chart' },
        h(page.companyChart.Chart, { key: r.symbol, prices: answer.prices, compact: true }))
        : null,
      facts(body, answer),
      h('div', {
        key: 'actions', className: 'app-drawer__actions' + (loading ? ' is-loading' : '')
      },
        h(F.Button, { variant: 'primary', href: '#company/' + encodeURIComponent(r.symbol) },
          'Company page'),
        listedOnly(body) ? null
          : requestResearch(ask, body.item, render, reread(r.symbol), body.launchReady))
    ];
  }

  /* The drawer's figures under its chart (the founder, 2026-11-26), two groups in the company
     page's words. Valuation: P/E and Forward P/E, the figures the screen's columns of those names
     show (multipleText): the company's row's where the page holds it, live between two price
     refreshes (shownRow; spec 2026-11-27 automatic refresh, 4.2 "One company in full"), else the
     multiples of the detail's result. Trading: the rows of the
     company page's Price facts on `answer`, the company page's Overview answer, from the page's
     own function (company_overview.js, tradingRows), so the two views show the same rows, the
     two ranges each over its bar, whose dot stands at the price the page's own rule gives from
     the answer's stored quote and the row (rangeDots; the founder, 2026-12-04); and
     under them the day of the answer's data, in the company page's words. The multiples are the
     detail's or the row's, so Valuation draws without the answer; the Trading rows and the day
     wait for it. Vendor reference data, shown plain: no chip, no cite and no vendor's name. */
  function facts(body, answer) {
    var multiples = (body.result.intermediates || {}).multiples || {};
    var row = shownRow(body.result.symbol);
    var page = window.FairbandPage.companyPage;
    var trading = answer && answer.trading
      ? page.tradingRows(answer.trading, page.rangeDots(answer.quote, row)) : null;
    return h('section', { key: 'facts', className: 'app-drawer__facts' },
      factGroup('Valuation', [
        ['P/E', multipleText(row ? row.peReported : multiples.pe_reported)],
        ['Forward P/E', multipleText(row ? row.peForward : multiples.pe_forward)]
      ]),
      trading ? factGroup('Trading', trading) : null,
      trading && answer.dataDate ? h('p', { className: 'caption app-muted app-drawer__asof' },
        'data ' + F.formatDate(String(answer.dataDate).slice(0, 10))) : null);
  }

  /* A group of the drawer's figures: its title in label, then its rows, [name, figure], the
     name at the left and the figure at the right edge. */
  function factGroup(title, rows) {
    return h('div', { key: title, className: 'app-drawer__group' },
      h('h3', { className: 'label app-drawer__grouptitle' }, title),
      h('dl', { className: 'app-facts' }, rows.map(function (row) {
        return h(React.Fragment, { key: row[0] },
          h('dt', { className: 'caption' }, row[0]),
          h('dd', { className: 'figure-sm' }, row[1]));
      })));
  }

  /* A multiple as the screen's P/E columns write it: 19.4x, to one decimal, a minus (U+2212)
     below zero; the dash without one. */
  function multipleText(v) {
    if (v == null || isNaN(Number(v))) return '—';
    var text = Math.abs(Number(v)).toFixed(1) + 'x';
    return Number(v) < 0 && /[1-9]/.test(text) ? '−' + text : text;
  }

  /* The meter of a company's detail (spec 2026-11-06 Tier 2, 18.2 and 18.4), as the drawer and
     the company page's Overview draw it. The head beside the price says price ÷ value over the
     value's name in one form, "0.82 × the reviewed value", two decimals always, and no word, the
     chip having left it (spec 2026-11-27 automatic refresh, 4.6 points 6 and 7), and the caption
     only what the head does not (18.2 item 2, plan 4). The price is the one the page shows
     (shownPrice), the row's live one between two price refreshes (4.2 "One company in full"),
     and the ratio is that price over the band's own value (ratioOf): a valued row whose review
     on the latest snapshot has a value, the review's band and its ratio over the reviewed
     value, its caption the mechanical value in words, as the row's band and levels follow the
     reviewed value (plan 3); else a valued row's mechanical band against the price, its ratio
     over the mechanical value; a refused row whose review on the latest snapshot has a value,
     the review's band, the reviewed marker on the value itself, its ratio over the reviewed
     value, the bundle's caption "reviewed" and the value (the ruling of 2026-11-08); else a
     refused row whose secondary valuation counts on the latest snapshot, the secondary's band,
     its ratio over the secondary valuation (the ruling of 2026-11-07); else none. The scale is
     off: the drawer and the Overview name the levels under it. `hero` false sets the meter's
     price in figure, under the company page's one headline figure, the price in its head; the
     drawer passes none. The mechanical value carries its hover (mechanicalHover, spec 2026-11-19
     7.5): on a valued row with no counting review it is the meter's fair value, whose marker
     takes the hover as its title (fairTitle); on a reviewed one it is the caption, which takes
     it (captionTitle). A refused row's meter draws no mechanical value and has neither. */
  function meter(body, hero) {
    var r = body.result;
    var review = body.review;
    var secondary = body.secondary;
    var price = shownPrice(body);
    if (isValued(r)) {
      if (isReviewed(body)) {
        return h(F.BandMeter, {
          low: review.levels.fairLow, high: review.levels.fairHigh, price: price,
          fairValue: review.value, buyLevel: review.levels.buy, trimLevel: review.levels.trim,
          showScale: false, gap: gapText(ratioOf(price, review.value), 'the reviewed value'),
          caption: 'mechanical ' + F.formatMoney(r.value), hero: hero,
          captionTitle: mechanicalHover(body)
        });
      }
      if (isBanded(body)) {
        /* a secondary valuation that holds the row after the route values the company (spec
           2026-11-23 held reviewed value, 5.9): its band, as the screen's row shows it, with the
           mechanical value in the caption */
        return h(F.BandMeter, {
          low: secondary.levels.fairLow, high: secondary.levels.fairHigh, price: price,
          fairValue: secondary.valuePerShare, buyLevel: secondary.levels.buy,
          trimLevel: secondary.levels.trim, showScale: false,
          gap: gapText(ratioOf(price, secondary.valuePerShare), 'the secondary valuation'),
          caption: 'mechanical ' + F.formatMoney(r.value), hero: hero,
          captionTitle: mechanicalHover(body)
        });
      }
      return h(F.BandMeter, {
        low: r.levels.fair_low, high: r.levels.fair_high, price: price, fairValue: r.value,
        buyLevel: r.levels.buy, trimLevel: r.levels.trim, showScale: false,
        gap: gapText(ratioOf(price, r.value), 'the mechanical value'), hero: hero,
        fairTitle: mechanicalHover(body)
      });
    }
    if (isReviewBanded(body)) {
      return h(F.BandMeter, {
        low: review.levels.fairLow, high: review.levels.fairHigh, price: price,
        fairValue: review.value, buyLevel: review.levels.buy, trimLevel: review.levels.trim,
        reviewedValue: review.value, showScale: false,
        gap: gapText(ratioOf(price, review.value), 'the reviewed value'), hero: hero
      });
    }
    if (!isBanded(body)) return null;
    return h(F.BandMeter, {
      low: secondary.levels.fairLow, high: secondary.levels.fairHigh, price: price,
      fairValue: secondary.valuePerShare, buyLevel: secondary.levels.buy,
      trimLevel: secondary.levels.trim, showScale: false,
      gap: gapText(ratioOf(price, secondary.valuePerShare), 'the secondary valuation'),
      hero: hero
    });
  }

  /* The row the page holds for the company `symbol`, the Screen's, which carries its live
     figures between two price refreshes (applyPrices; spec 2026-11-27 automatic refresh, 4.2
     "One company in full"); null where the rows have not loaded or hold none for it. */
  function shownRow(symbol) {
    return (state.rows || []).filter(function (row) { return row.ticker === symbol; })[0] || null;
  }

  /* The price the drawer and the company page show for the company of the detail `body`: its
     row's (shownRow), the live price between two price refreshes, else the detail's own (4.2
     "One company in full"). */
  function shownPrice(body) {
    var row = shownRow(body.result.symbol);
    return row && row.price != null ? row.price : body.result.price;
  }

  /* Price ÷ value, `price` over `value`, where both are above zero; else null, which draws no
     gap. */
  function ratioOf(price, value) {
    return price > 0 && value > 0 ? price / value : null;
  }

  /* The hover of the detail's mechanical value (spec 2026-11-19 7.5): the count and the plain
     words of its snapshot's quality warnings, then the open company's note, OPEN_NOTE, where
     Request research is at hand; the note alone with none. */
  function mechanicalHover(body) {
    return F.warningsHover(body.warnings || [], OPEN_NOTE);
  }

  /* A row the engine valued: a value, its levels and a price to draw them against. */
  function isValued(r) {
    return r.value != null && r.levels != null && r.price != null;
  }

  /* A valued row whose review, which the detail carries only while it counts on the latest
     snapshot, has a value and its levels: its meter and the levels named under it are the
     review's, as the screen row's band and levels are (spec 2026-11-06 Tier 2, 18.1 and 18.2,
     plan 3). */
  function isReviewed(body) {
    var v = body.review;
    return isValued(body.result) && !!v && v.value != null && !!v.levels;
  }

  /* A refused row whose review, which the detail carries only while it counts on the latest
     snapshot, has a value, its levels, and a price to draw them against: its meter is the
     review's, as the row's Reviewed cell shows that value. */
  function isReviewBanded(body) {
    var r = body.result;
    var v = body.review;
    return !isValued(r) && !!r.refusal && !!v && v.value != null && !!v.levels &&
      r.price != null;
  }

  /* A row whose review has no value there and whose secondary valuation has levels, and a price
     to draw them against: its meter is the secondary's. The secondary valuation holds the row
     (its `held`, spec 2026-11-23 held reviewed value, 5.9), on a refused row or on one the route
     now values; one the detail carries with no `held`, made on a valued snapshot before the
     secondary route refused such a call, bands a refused row alone, as before. */
  function isBanded(body) {
    var r = body.result;
    var s = body.secondary;
    var v = body.review;
    if ((v && v.value != null) || !s || !s.levels || r.price == null) return false;
    return s.held ? true : !isValued(r) && !!r.refusal;
  }

  /* The held record whose value the meter draws (spec 2026-11-23 held reviewed value, 5.7): the
     review's state where the band is a review's, the secondary valuation's where it is a
     secondary's; null on a mechanical band and where the server sent none. */
  function heldOf(body) {
    if (isReviewed(body) || isReviewBanded(body)) return body.review.held || null;
    return isBanded(body) ? body.secondary.held || null : null;
  }

  /* The one line a value expired early adds under its levels (5.7), and nothing for a value that
     is current, aging or expired by its date: Expired's glyph and colour, "Expired early", the
     day a refresh first found a reason where one is stored, and the count of the reasons, as a
     button that says whether its detail is open. `view` is { open, error, busy }. Opened, the
     detail lists the reasons, one a line, then the reading's line where it is no reason, a
     refusal's sentence, and Review again where `again` is given: a review's, never a secondary
     valuation's, which an agent makes again. Nothing else on the page shows the reading. */
  function heldLine(held, view, toggle, again) {
    if (!held || held.state !== 'expired-early') return null;
    var at = view || {};
    var count = held.reasons.length;
    var lines = held.reasons.concat(held.readingLine ? [held.readingLine] : []);
    return h('div', { key: 'held', className: 'app-held' },
      h('button', {
        type: 'button', className: 'app-held__line caption', 'aria-expanded': !!at.open,
        onClick: toggle
      },
      h('span', { className: 'fb-mark fb-mark--expired' }, '×'),
      ' Expired early' + (held.earlyAt ? ' ' + F.formatDate(held.earlyAt) : '') + ' · ' + count +
        (count === 1 ? ' reason ' : ' reasons '),
      h('span', { 'aria-hidden': 'true' }, at.open ? '▾' : '▸')),
      at.open ? h('div', { className: 'app-held__detail' },
        lines.map(function (line, i) {
          return h('p', { key: i, className: 'caption app-held__reason' }, line);
        }),
        at.error ? h('p', { className: 'caption app-refusal' }, at.error) : null,
        again ? h(F.Button, {
          variant: 'quiet', size: 'sm', disabled: !!at.busy, onClick: again
        }, 'Review again') : null) : null);
  }

  /* Each company's line as the reader left it, by symbol: open or closed, the refusal of its
     last Review again, and whether one is out. */
  var heldViews = {};

  function reviewAgainUrl(symbol) {
    return '/api/companies/' + encodeURIComponent(symbol) + '/review';
  }

  /* The held value's line for the detail `body` (heldLine), with its state on this page: `redraw`
     draws the view again, and `after` reads the company again once a review is made. Review
     again posts the owner's act (5.6); a refusal stays in the opened detail. */
  function heldPart(body, redraw, after) {
    var held = heldOf(body);
    if (!held) return null;
    var symbol = body.result.symbol;
    var view = heldViews[symbol] || {};
    function set(changes) {
      heldViews[symbol] = Object.assign({}, heldViews[symbol], changes);
      redraw();
    }
    function again() {
      set({ busy: true, error: null });
      api.post(reviewAgainUrl(symbol)).then(function (answer) {
        if (answer.ok) {
          delete heldViews[symbol];
          after();
        } else {
          set({ busy: false, error: refusalDetail(answer) });
        }
      });
    }
    var isReview = isReviewed(body) || isReviewBanded(body);
    return heldLine(held, view, function () { set({ open: !view.open }); },
      isReview ? again : null);
  }

  /* The four levels under the meter in the screen's words, as [name, text] pairs (the company
     page's design, 8.2 and 11): Fair value, Buy level, Fair band and Trim level of the value the
     meter draws (meter). The review's where it counts and has a value, on a valued row (spec
     2026-11-06 Tier 2, 18.1 and 18.2, plan 3) or a refused one; else a valued row's own, the
     snapshot's; else a refused row's secondary valuation's; null where the meter draws no band.
     The engine's own levels stay on the snapshot and in the report's Appendix A. Where the band
     is a valued row's own, its Fair value is the mechanical value: the figure is a span whose
     title is the value's hover (mechanicalHover, spec 2026-11-19 7.5), led by the warnings mark
     where the detail is marked; every other figure, a reviewed or a refused row's included, is
     its text. */
  function levelRows(body) {
    var r = body.result;
    var v = body.review;
    var s = body.secondary;
    var band = isReviewed(body) || isReviewBanded(body)
      ? Object.assign({ value: v.value }, v.levels)
      : isBanded(body) ? Object.assign({ value: s.valuePerShare }, s.levels)
        : isValued(r) ? {
          value: r.value, buy: r.levels.buy, fairLow: r.levels.fair_low,
          fairHigh: r.levels.fair_high, trim: r.levels.trim
        } : null;
    if (!band) return null;
    var fair = F.formatMoney(band.value);
    if (isValued(r) && !isReviewed(body) && !isBanded(body)) {
      fair = h('span', { title: mechanicalHover(body) },
        body.marked ? h(F.WarningMark, { words: body.warnings || [] }) : null, fair);
    }
    return [
      ['Fair value', fair],
      ['Buy level', F.formatMoney(band.buy)],
      ['Fair band', F.formatMoney(band.fairLow) + ' – ' + F.formatMoney(band.fairHigh)],
      ['Trim level', F.formatMoney(band.trim)]
    ];
  }

  /* The basis of the band the meter draws (meter) and the four levels name (levelRows), by the
     branch they take: reviewed where they draw a review's band, on a valued row or a refused one,
     or a secondary valuation's; else mechanical, the engine's band or none. */
  function bandBasis(body) {
    return isReviewed(body) || isReviewBanded(body) || isBanded(body) ? 'reviewed' : 'mechanical';
  }

  /* A report's references, [{ n, ref, source }], as ReportReader's footnotes, ref → n (spec 13.1):
     the Research tab numbers a cite by the full report's list. */
  function footnotes(references) {
    var marks = {};
    (references || []).forEach(function (e) { marks[e.ref] = e.n; });
    return marks;
  }

  /* ----------------------------------------------------------- the drawer's requests */

  /* Request research's state for the drawer's company, kept until the drawer shows another. */
  function asked(symbol) {
    if (!state.request || state.request.symbol !== symbol) state.request = asking(symbol);
    return state.request;
  }

  /* A company's Request research, as the drawer and the company page each keep one, so the
     drawer on one company never resets the company page's on another: the menu closed, the mode a
     full report on a company with a report as on one without (the founder asked for a full report
     on the second run), and no note. Its launch (spec 2026-11-16 agent launch, 10): the menu's box
     Open Claude Code ticked (`launch`); no launch's post in flight (`opening`); no launch
     followed (`followed`, the launch as the page last read it); no timer (`timer`, held from the
     moment a read of the followed launch is due until its answer lands); no failed read of it in
     a row (`misses`); and the count of the following's stops (`round`), so a read or a post begun
     before a stop is dropped. */
  function asking(symbol) {
    return {
      symbol: symbol, open: false, mode: 'full report', note: '', error: null, posting: false,
      launch: true, opening: false, followed: null, timer: null, misses: 0, round: 0
    };
  }

  /* Request research (spec 18.2), as the drawer and the company page's head show it with or
     without a report (18.4): the button, disabled while an item is open or a launch's post is in
     flight, its menu, the server's refusal under it and the open item's line. `ask` is the view's
     request (asking), `redraw` draws the view again and `after` runs once a post ends, taken or
     refused, so the view reads its company again and the open item's line follows; `ready` is
     the detail read's launchReady, whether launching is set up (spec 2026-11-16 agent launch,
     10). */
  function requestResearch(ask, item, redraw, after, ready) {
    return h(React.Fragment, null,
      h('div', { className: 'app-request' },
        h(F.Button, {
          disabled: !!item || ask.opening,
          'aria-expanded': ask.open ? 'true' : 'false',
          onClick: function () { toggleRequest(ask, redraw); }
        }, 'Request research'),
        ask.open ? h(RequestMenu, { ask: ask, redraw: redraw, after: after, ready: ready }) : null),
      ask.error ? h('p', { className: 'caption app-request__error' }, ask.error) : null,
      requested(ask, item, redraw, after, ready));
  }

  function toggleRequest(ask, redraw) {
    ask.open = !ask.open;
    ask.error = null;
    redraw();
  }

  /* Request research's menu (spec 18.2), in the bundle's menu style as Details ▾ draws it: the
     mode, a radio each, the note line, where launching is set up the box Open Claude Code (spec
     2026-11-16 agent launch, 10), then Post. It opens under its button, from the button's right
     edge on the company page's head and, in the drawer, from the right edge of the row of
     buttons it stands in (index.html), focus on the chosen mode; Post, or Enter in the note line,
     sends it. A press or focus outside the button and its menu closes it, as the screen's menus
     close, and so does Escape, which hands focus back to the button; the listeners last as long
     as the menu, and the drawer's own Escape, registered first, sees the menu open and waits. */
  function RequestMenu(props) {
    var ask = props.ask;
    var redraw = props.redraw;
    var after = props.after;
    var ready = props.ready;
    var ref = React.useRef(null);
    React.useEffect(function () {
      var control = ref.current.parentNode;
      var chosen = ref.current.querySelector('input:checked');
      if (chosen) chosen.focus();
      function outside(event) {
        if (!(event.target instanceof Element) || control.contains(event.target)) return;
        ask.open = false;
        redraw();
      }
      function escape(event) {
        if (event.key !== 'Escape') return;
        ask.open = false;
        redraw();
        control.querySelector(':scope > .fb-btn').focus();
      }
      document.addEventListener('pointerdown', outside);
      document.addEventListener('focusin', outside);
      document.addEventListener('keydown', escape);
      return function () {
        document.removeEventListener('pointerdown', outside);
        document.removeEventListener('focusin', outside);
        document.removeEventListener('keydown', escape);
      };
    }, []);
    return h('form', {
      ref: ref, className: 'fb-menu fb-menu--filters app-request__menu',
      'aria-label': 'Request research on ' + ask.symbol,
      onSubmit: function (event) { event.preventDefault(); postRequest(ask, redraw, after, ready); }
    },
      h('div', { className: 'fb-menu__body' },
        h('div', { className: 'fb-menu__sec', role: 'radiogroup', 'aria-label': 'Mode' },
          h('span', { className: 'fb-menu__h label' }, 'MODE'),
          REQUEST_MODES.map(function (mode) {
            return h('label', { key: mode, className: 'fb-menu__row control' },
              h('input', {
                type: 'radio', name: 'app-request-mode', value: mode, checked: ask.mode === mode,
                onChange: function () { ask.mode = mode; redraw(); }
              }),
              h('span', null, mode));
          })),
        h('hr'),
        h('label', { className: 'fb-menu__sec app-request__line' },
          h('span', { className: 'fb-menu__h label' }, 'NOTE'),
          h('input', {
            type: 'text', className: 'control app-field', maxLength: 200, value: ask.note,
            placeholder: 'The request in your words, one line',
            onChange: function (event) { ask.note = event.target.value; redraw(); }
          })),
        ready ? h('div', { className: 'fb-menu__sec app-request__launch' },
          h('label', { className: 'fb-menu__row control' },
            h('input', {
              type: 'checkbox', checked: ask.launch,
              onChange: function () { ask.launch = !ask.launch; redraw(); }
            }),
            h('span', null, 'Open Claude Code'))) : null),
      h('div', { className: 'fb-menu__foot' },
        h(F.Button, { type: 'submit', size: 'sm', disabled: ask.posting }, 'Post')));
  }

  /* Post: the item, as the owner (no identity headers), with the request header every page write
     carries. The menu closes; a refusal, a second open item's 409 among them, shows the server's
     sentence under the button as it arrives, the note kept for another try. A post taken where
     launching is set up and Open Claude Code is ticked posts the item's launch (openLaunch), which
     runs `after` once its own post ends, unless the request was stopped (stopLaunch: the drawer
     closed or turned to another company) while the item's post was in flight; otherwise `after`
     runs, so the view reads its company again and the open item's line follows. */
  function postRequest(ask, redraw, after, ready) {
    if (ask.posting) return;
    ask.posting = true;
    ask.error = null;
    redraw();
    var posted = null;
    var round = ask.round;
    api.post('/api/inbox', { symbol: ask.symbol, mode: ask.mode, note: ask.note.trim() })
      .then(function (r) {
        if (!r.ok) throw new Error(r.body && r.body.detail ? String(r.body.detail)
          : 'the server answered ' + r.status);
        ask.note = '';
        posted = r.body.id;
      })
      .catch(function (err) { ask.error = err.message; })
      .then(function () {
        ask.posting = false;
        ask.open = false;
        if (posted !== null && ready && ask.launch && round === ask.round) {
          openLaunch(ask, posted, redraw, after);
        } else {
          after();
        }
      });
  }

  /* The open item's line under Request research, until the item is done or declined (launchLine
     of lineItem). A failure's line is in the request's error style. After its text, where
     launching is set up, the row's button, Open Claude Code or Open again, which posts a launch
     for the item. */
  function requested(ask, item, redraw, after, ready) {
    var line = launchLine(lineItem(ask, item), ready);
    if (!line) return null;
    return h('p', {
      className: line.failed ? 'caption app-request__error' : 'caption app-requested'
    },
      line.text,
      ready && line.action ? h(F.Button, {
        size: 'sm', variant: 'quiet', className: 'app-request__open',
        onClick: function () { openLaunch(ask, item.id, redraw, after); }
      }, line.action === 'open' ? 'Open Claude Code' : 'Open again') : null);
  }

  /* The item a request's line is drawn from: one with an opening launch while a launch's post is
     in flight, whatever the item's launch, before the item is read again too; else the item, with
     the launch the page follows in place of its own where it is that item's. */
  function lineItem(ask, item) {
    if (ask.opening) return { state: 'pending', launch: { state: 'opening' } };
    return item && ask.followed && ask.followed.itemId === item.id
      ? Object.assign({}, item, { launch: ask.followed }) : item;
  }

  /* The open item's line (spec 2026-11-16 agent launch, 10) from the item and its newest launch,
     as { text, failed, action }: its words (launchWords) after the word Requested, a failure's
     sentence whole. No item has no line. */
  function launchLine(item, ready) {
    var words = launchWords(item, ready);
    if (!words || words.failed) return words;
    return { text: 'Requested · ' + words.text, failed: false, action: words.action };
  }

  /* What the line says of the item and its newest launch, as { text, failed, action }: a claim
     whatever the launch; a pending item with no launch with the action 'open' where launching is
     set up (`ready`); a failure's sentence, and the two overdue ones, in the error style with the
     action 'again'; the others with none. No item has no words. The Inbox view's row, whose
     state cell says the item's state, shows them without the word Requested (B-210). */
  function launchWords(item, ready) {
    if (!item) return null;
    var launch = item.launch;
    if (item.state === 'claimed') return said('claimed by ' + item.claimedBy);
    if (!launch) return { text: 'pending', failed: false, action: ready ? 'open' : null };
    if (launch.state === 'opening') return said('opening a window…');
    if (launch.state === 'opened' && !launch.overdue) {
      return said('the window opened, Claude Code is starting…');
    }
    if (launch.state === 'opened') {
      return failure('The window opened, but nothing in it reported after 90 seconds. ' +
        'Check the window.');
    }
    if (launch.state === 'started' && !launch.overdue) {
      return said('Claude Code started, not claimed yet');
    }
    if (launch.state === 'started') {
      return failure('Claude Code started, but no agent claimed this request after 90 ' +
        'seconds. Check the window.');
    }
    if (launch.state === 'ended') {
      return failure('Claude Code ended before it claimed this request (exit code ' +
        launch.exitCode + ').');
    }
    if (launch.stage === 'window') {
      return failure('Could not open the window: ' + launch.detail + '. Check Settings, Agents.');
    }
    return failure('The window opened, but Claude Code did not start: ' + launch.detail +
      '. Check Settings, Agents.');
  }

  function said(text) { return { text: text, failed: false, action: null }; }

  function failure(text) { return { text: text, failed: true, action: 'again' }; }

  /* Open Claude Code, Open again, and a post taken with the box ticked: the item's launch,
     posted as the owner with the request header. Any following stops first, and while the post
     is in flight, up to the window command's 15 seconds, the line is the opening one. A 201 is
     the launch, which the page then follows; a 409, the item no longer pending or a launch for it
     in flight, shows no error, since the company read again draws the claim or that launch; any
     other refusal's sentence is the request's error, and a post that fails on the network says
     that the window was not opened and why. Either way `after` runs once the post ends, so the
     view reads its company again with the item and its launch; a request stopped meanwhile
     (stopLaunch) follows nothing. */
  function openLaunch(ask, itemId, redraw, after) {
    if (ask.opening) return;
    stopLaunch(ask);
    ask.followed = null;
    ask.opening = true;
    ask.error = null;
    redraw();
    var round = ask.round;
    api.post('/api/launches', { itemId: itemId })
      .then(function (r) {
        if (r.ok) ask.followed = r.body;
        else if (r.status !== 409) ask.error = refusalDetail(r);
      }, function (err) {
        ask.error = 'The window was not opened: ' + err.message + '.';
      })
      .then(function () {
        ask.opening = false;
        after();
        if (round === ask.round) followLaunch(ask, redraw, after);
      });
  }

  /* How long after an answer the page reads a followed launch again; how many reads in a row
     may fail before the following stops; and the words a failed read's sentence starts with. */
  var LAUNCH_READ_MS = 2000;
  var LAUNCH_MISSES = 30;
  var UNREAD = 'The launch could not be read: ';

  /* The page follows the request's launch (spec 2026-11-16 agent launch, 10): while it is
     followed (following), it is read again LAUNCH_READ_MS after the last answer and the view is
     drawn with each answer, with one timer for a request. Once an answer is no longer followed,
     the item claimed or no longer open, the launch failed or ended, or ten minutes past its
     making, the following ends and `after` runs once, so the view reads its company again and the
     line draws the claim or the failure. An answer from before a stop (stopLaunch) is dropped. A
     read that fails does not end the following: the next read runs LAUNCH_READ_MS later, and the
     request's error says the launch could not be read and that the page tries again, until a read
     succeeds and clears that sentence (unread). The LAUNCH_MISSES-th failed read in a row ends
     the following: `after` runs once, and the sentence says to reload the page. */
  function followLaunch(ask, redraw, after) {
    var launch = ask.followed;
    if (ask.timer !== null || !following(launch)) return;
    var round = ask.round;
    ask.timer = setTimeout(function () {
      getJson('/api/launches/' + launch.id, true).then(function (got) {
        if (round !== ask.round) return;
        ask.timer = null;
        ask.misses = 0;
        unread(ask);
        ask.followed = got;
        if (following(got)) followLaunch(ask, redraw, after);
        else after();
        redraw();
      }, function (err) {
        if (round !== ask.round) return;
        ask.timer = null;
        ask.misses++;
        if (ask.misses < LAUNCH_MISSES) {
          ask.error = UNREAD + err.message + '. Trying again.';
          followLaunch(ask, redraw, after);
        } else {
          ask.error = UNREAD + err.message + '. Reload the page.';
          after();
        }
        redraw();
      });
    }, LAUNCH_READ_MS);
  }

  /* The request's error goes where it is a failed read's sentence (followLaunch), and no other. */
  function unread(ask) {
    if (ask.error && ask.error.indexOf(UNREAD) === 0) ask.error = null;
  }

  /* The request's following stops: its timer is cleared, its count of failed reads goes back to
     none, and its round moves on, so a read begun before the stop is dropped when it lands, and a
     post begun before it (the item's or its launch's) follows nothing. The drawer stops it as it
     closes and as it turns to another company, the company page as it starts to read another
     company. */
  function stopLaunch(ask) {
    ask.round++;
    if (ask.timer !== null) clearTimeout(ask.timer);
    ask.timer = null;
    ask.misses = 0;
  }

  /* A view's read of its company has landed, with its open item or none. The launch the request
     follows goes once the read holds no open item, another item or a newer launch of it, and
     once no following runs, since the read is then the newer. Then, where no following runs and
     no launch's post is in flight, an open item whose launch is followed (following) starts the
     following, and a failed read's sentence goes (unread): a view that loads while a launch is in
     flight follows it. */
  function followItem(ask, item, redraw, after) {
    var held = ask.followed;
    if (held && (ask.timer === null || !item || held.itemId !== item.id ||
        (item.launch && item.launch.id > held.id))) {
      stopLaunch(ask);
      ask.followed = null;
    }
    if (ask.timer !== null || ask.opening || !item || !following(item.launch)) return;
    unread(ask);
    ask.followed = item.launch;
    followLaunch(ask, redraw, after);
  }

  /* The drawer's company read has landed (readDrawer), its detail and `page`, the company
     page's Overview answer, null where that read failed: the drawer shows them, and its request
     follows the open item's launch (followItem). */
  function landed(symbol, body, page) {
    state.drawer = { symbol: symbol, body: body, page: page, loading: false, error: null };
    followItem(asked(body.result.symbol), body.item, render, reread(body.result.symbol));
  }

  /* The drawer's `after` for a company's request: its detail read again. */
  function reread(symbol) {
    return function () { reloadDetail(symbol); };
  }

  /* The drawer's company read again in place after a write that changes its detail, while the
     drawer still shows it and nothing else is loading; a failed read leaves what it shows, and
     so does a failed second read: the drawer keeps the chart and the trading rows it had. */
  function reloadDetail(symbol) {
    var d = state.drawer;
    if (!d || d.symbol !== symbol || d.loading) {
      render();
      return;
    }
    var request = ++latestDetail;
    readDrawer(symbol)
      .then(function (read) {
        if (request !== latestDetail) return;
        landed(symbol, read[0], read[1] || d.page);
      })
      .catch(function () { /* the drawer keeps what it shows */ })
      .then(render);
  }

  /* The company the drawer shows read again in place when a run ends (controls.js), since a run
     may follow its review or drop an override (method 14.6). */
  function reloadDrawer() {
    var d = state.drawer;
    if (!d) return;
    reloadDetail(d.symbol);
  }

  /* ------------------------------------------------------------------- the notes */

  /* Notes (the company page's design, 11.1). The box has a root of its own at the end of the page,
     as the watchlist popup has, so it opens over the drawer and over the company page's head. */
  var notesMount = document.body.appendChild(document.createElement('div'));
  var notesRoot = ReactDOM.createRoot(notesMount);
  var latestNotes = 0;

  /* The Notes control of a company, `symbol`, in the quiet button's look: the word Notes, followed
     by `count`, the company's notes, when it has one or more (Notes 3). The drawer's bar draws it
     at its left and the company page's head before Watchlists ▾. A click opens the box under it
     (openNotes); `after` reads the view's company again once a note is taken, so the count
     follows. */
  function notesControl(symbol, count, after) {
    return h(F.Button, {
      variant: 'quiet', size: 'sm', className: 'app-notes-open',
      onClick: function (event) { openNotes(symbol, event.currentTarget, after); }
    }, count ? 'Notes ' + count : 'Notes');
  }

  /* A Notes control's click: the box opens under the control, `anchor`, with the company's draft
     (drafted), and reads the company's notes; the watchlist popup and the moat box close, so one
     box stands at a time. A click on the control whose box is open closes it. */
  function openNotes(symbol, anchor, after) {
    if (state.notes && state.notes.anchor === anchor) {
      closeNotes();
      return;
    }
    closeWatch();
    closeMoat();
    drafted(symbol);
    state.notes = {
      symbol: symbol, anchor: anchor, after: after, notes: null, loading: true, error: null
    };
    readNotes();
  }

  function closeNotes() {
    latestNotes++;
    state.notes = null;
    renderNotes();
  }

  /* The open box's notes, read: newest first, as the read gives them (store.research,
     notes_for). While the read is out the box shows what it holds, faded; a failed read's message
     takes the list's place. A read that lands after the box closed, or after a later read began,
     is dropped. */
  function readNotes() {
    var box = state.notes;
    var request = ++latestNotes;
    box.loading = true;
    renderNotes();
    getJson('/api/companies/' + encodeURIComponent(box.symbol) + '/notes')
      .then(function (body) {
        if (request !== latestNotes) return;
        box.notes = body.notes;
        box.error = null;
        box.loading = false;
        renderNotes();
      }, function (err) {
        if (request !== latestNotes) return;
        box.error = err.message;
        box.loading = false;
        renderNotes();
      });
  }

  function renderNotes() {
    notesRoot.render(state.notes ? h(NotesBox, { box: state.notes }) : null);
  }

  /* The box, fixed under its control as the watchlist popup is (place), or over it when the
     control sits low in the window; it follows the control as the page scrolls and closes when
     the control is gone (the drawer closed) or hidden (its view left). Focus moves into its field
     as it opens. */
  function NotesBox(props) {
    var box = props.box;
    var ref = React.useRef(null);
    React.useLayoutEffect(function () {
      if (!box.anchor.getClientRects().length) { /* gone, or its view hidden */
        closeNotes();
        return;
      }
      place(ref.current, box.anchor);
    });
    React.useEffect(function () {
      ref.current.querySelector('textarea').focus();
    }, [box.anchor]);
    return notesBox(Object.assign({}, box, { draft: drafted(box.symbol) }), ref);
  }

  /* The Notes box of `box`, { symbol, notes, loading, error, draft }, in the bundle's menu style as
     the watchlist popup draws it. Its list: the company's notes in their order, newest first,
     each its text as written and under it its principal chip, with its principal, its actor and
     its time in the reader's offset, which the chip draws as the day; No notes yet. where the
     read holds none, and nothing before the first read lands; while a read is out what the box
     holds, faded; a failed read's sentence in the list's place. The list scrolls under 240px.
     Under it Add a note as Details had it: the field, named for the company, holding the draft,
     Add a note, disabled for an empty draft and while the note is posted (postNote), then the
     server's sentence on a refusal, the text kept. `ref` is the box's own (NotesBox). */
  function notesBox(box, ref) {
    var draft = box.draft;
    var named = 'A note on ' + box.symbol;
    var listed = null;
    if (box.error) {
      listed = h('p', { className: 'caption app-notes-box__failed' },
        'The notes did not load: ' + box.error + '. Open Notes again to retry.');
    } else if (box.notes && box.notes.length) {
      listed = h('ul', { className: 'app-list app-notes-box__list' }, box.notes.map(function (n) {
        return h('li', { key: n.id },
          h('p', { className: 'body app-notes-box__text' }, n.text),
          h('div', { className: 'app-notes-box__chip' },
            h(F.PrincipalChip, { principal: n.principal, actor: n.actor, at: localIso(n.at) })));
      }));
    } else if (box.notes) {
      listed = h('p', { className: 'body app-muted app-notes-box__none' }, 'No notes yet.');
    }
    return h('div', {
      ref: ref, className: 'fb-menu fb-menu--filters app-notes-box', role: 'group',
      'aria-label': 'Notes'
    },
      h('div', {
        className: 'fb-menu__body app-notes-box__body' + (box.loading ? ' is-loading' : '')
      }, listed),
      h('div', { className: 'fb-menu__foot' },
        h('form', {
          className: 'app-notes-box__new',
          onSubmit: function (event) { event.preventDefault(); postNote(box.symbol); }
        },
          h('textarea', {
            className: 'control app-field app-notes-box__field', rows: 3, value: draft.text,
            placeholder: named, 'aria-label': named,
            onChange: function (event) { draft.text = event.target.value; renderNotes(); }
          }),
          h(F.Button, {
            type: 'submit', size: 'sm', disabled: draft.posting || !draft.text.trim()
          }, 'Add a note')),
        draft.error ? h('p', { className: 'caption app-notes-box__error' }, draft.error) : null));
  }

  /* The box closes on a press or focus outside it and its control, and on Escape, which hands
     focus back to the control, as the watchlist popup does; the drawer's own Escape sees the box,
     a menu, and waits. It follows its control when anything scrolls and when the window
     resizes. */
  function closeNotesOutside(event) {
    var box = state.notes;
    if (!box || !(event.target instanceof Node)) return;
    if (notesMount.contains(event.target) || box.anchor.contains(event.target)) return;
    closeNotes();
  }
  document.addEventListener('pointerdown', closeNotesOutside);
  document.addEventListener('focusin', closeNotesOutside);
  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape' || !state.notes) return;
    var anchor = state.notes.anchor;
    closeNotes();
    if (anchor.isConnected) anchor.focus();
  });
  document.addEventListener('scroll', function () { if (state.notes) renderNotes(); }, true);
  window.addEventListener('resize', function () { if (state.notes) renderNotes(); });

  /* Add a note's draft of a company, `symbol`: kept as its box closes, until the drawer or the
     company page turns to another company (notesShown) or a box opens on another. */
  function drafted(symbol) {
    if (!state.noteDraft || state.noteDraft.symbol !== symbol) {
      state.noteDraft = { symbol: symbol, text: '', error: null, posting: false };
    }
    return state.noteDraft;
  }

  /* A view turns to a company, `symbol`: the drawer as it opens another (open), the company page
     as it is asked for another (company.js). A note drafted on another company goes, and so does
     a box open on another, the Notes box or the moat box, whose control the page's head keeps
     from one company to the next. */
  function notesShown(symbol) {
    if (state.noteDraft && state.noteDraft.symbol !== symbol) state.noteDraft = null;
    if (state.notes && state.notes.symbol !== symbol) closeNotes();
    if (state.moat && state.moat.symbol !== symbol) closeMoat();
  }

  /* Add a note, from the open box: the note, as the owner, with the request header every page
     write carries; a refusal shows the server's sentence under the field (refusalDetail), the
     text kept. Taken, the field clears, a box still open on the company reads its notes again,
     so the new one is first, and the box's `after` reads the view's company again, so its
     control's count follows: the drawer's detail (reloadDetail) or the company page's own
     read; a control made without one reads nothing more. */
  function postNote(symbol) {
    var box = state.notes;
    var draft = drafted(symbol);
    var text = draft.text.trim();
    if (!text || draft.posting) return;
    draft.posting = true;
    draft.error = null;
    renderNotes();
    api.post('/api/companies/' + encodeURIComponent(symbol) + '/notes', { text: text })
      .then(function (r) {
        if (!r.ok) throw new Error(refusalDetail(r));
        draft.text = '';
        if (state.notes && state.notes.symbol === symbol) readNotes();
        if (box.after) box.after();
      })
      .catch(function (err) { draft.error = err.message; })
      .then(function () {
        draft.posting = false;
        renderNotes();
      });
  }

  /* ---------------------------------------------------------------- the moat class */

  /* The moat class (spec 2026-11-19 8.8 and 9): the stamp after the phase badge in the drawer's
     head and the company page's, the chip after it where the class is the owner's or an agent's,
     and on the company page alone the control that opens the moat box, where the owner sets a
     class or returns to Fairband's. The box has a root of its own at the end of the page, as the
     Notes box has, so it opens over the company page's head. */
  var moatMount = document.body.appendChild(document.createElement('div'));
  var moatRoot = ReactDOM.createRoot(moatMount);
  /* The stamp's words of the three classes, and the classes in the box's order. */
  var MOAT_WORDS = { Wide: 'WIDE MOAT', Narrow: 'NARROW MOAT', None: 'NO MOAT' };
  var MOAT_CLASSES = ['None', 'Narrow', 'Wide'];

  /* The moat stamp of a company's detail, `body` (the company page's design, 7.2): its `moat`,
     the class of the company's row of the moat table, a refused row's too, in the stamp's words;
     an outlined label in ink-muted with no fill, since the phase colours mean the phase alone. A
     company with no row, an entrant, is stamped MOAT NOT SET, its outline dashed. */
  function moatStamp(body) {
    if (body.moat == null) {
      return h('span', { className: 'label app-moat app-moat--unset' }, 'MOAT NOT SET');
    }
    return h('span', { className: 'label app-moat' }, MOAT_WORDS[body.moat]);
  }

  /* The chip after the stamp where the class in force, the detail's `moatClass`, is the owner's
     or an agent's: a compact principal chip, the agent's with its model, its hover the day of the
     write and the reason (moatHover), which the bundle writes after its principal's note. The
     file's class has none, nor has a company with no row: quiet is the signal that nothing was
     changed. */
  function moatChip(body) {
    var row = body.moatClass;
    if (!row || row.source === 'file') return null;
    return h(F.PrincipalChip, {
      principal: row.source, actor: row.actor, compact: true, reason: moatHover(row)
    });
  }

  /* The chip's hover after the bundle's note: 19 Nov 2026: <the reason>, or the day alone. */
  function moatHover(row) {
    var day = F.formatDate(moatDay(row));
    return row.reason ? day + ': ' + row.reason : day;
  }

  /* The day of a row's class, ISO: the file's own for the file's row; for the owner's or an
     agent's, the day of the write in the reader's offset (localIso), as a note's chip reads it. */
  function moatDay(row) {
    return row.source === 'file' ? row.judgedOn : localIso(row.at).slice(0, 10);
  }

  /* The company page's control, in the quiet button's look after the stamp and the chip: Change ▾
     on a company with a row, Set ▾ on one with none. A click opens the moat box under it
     (openMoat); `after` reads the page's company again once a write is taken. The drawer draws
     none. */
  function moatControl(body, after) {
    return h(F.Button, {
      variant: 'quiet', size: 'sm', className: 'app-moat-open',
      onClick: function (event) { openMoat(body, event.currentTarget, after); }
    }, body.moatClass ? 'Change ▾' : 'Set ▾');
  }

  /* A click on the control: the box opens under it, `anchor`, on the company of `body`, its
     symbol as the detail gives it, with its row, the class in force pressed and nothing typed;
     the watchlist popup and a Notes box close, so one box stands at a time. A click on the
     control whose box is open closes it. */
  function openMoat(body, anchor, after) {
    if (state.moat && state.moat.anchor === anchor) {
      closeMoat();
      return;
    }
    closeWatch();
    closeNotes();
    var row = body.moatClass || null;
    state.moat = {
      symbol: body.result.symbol, row: row, anchor: anchor, after: after,
      pick: row ? row.class : null, draft: '', error: null, posting: false
    };
    renderMoat();
  }

  function closeMoat() {
    state.moat = null;
    renderMoat();
  }

  function renderMoat() {
    moatRoot.render(state.moat ? h(MoatBox, { box: state.moat }) : null);
  }

  /* The box, fixed under its control as the Notes box is (place), or over it when the control
     sits low in the window; it follows the control as the page scrolls and closes when the
     control is gone or hidden (its view left). Focus moves to the class pressed, or the first
     class where none is, as it opens, without scrolling the box, so the line that says whose the
     class is stays in view. A refusal hands focus back to Set moat class, which the write's wait
     took it from, each time a write ends refused. */
  function MoatBox(props) {
    var box = props.box;
    var ref = React.useRef(null);
    React.useLayoutEffect(function () {
      if (!box.anchor.getClientRects().length) { /* gone, or its view hidden */
        closeMoat();
        return;
      }
      place(ref.current, box.anchor);
    });
    React.useEffect(function () {
      var menu = ref.current;
      (menu.querySelector('[aria-pressed="true"]') || menu.querySelector('button'))
        .focus({ preventScroll: true });
    }, [box.anchor]);
    React.useEffect(function () {
      if (box.posting || !box.error) return;
      var set = ref.current.querySelector('.app-moat-box__buttons button');
      if (set) set.focus({ preventScroll: true });
    }, [box.posting, box.error]);
    return moatBox(box, ref);
  }

  /* The moat box of `box`, { symbol, row, pick, draft, error, posting }, in the bundle's menu
     style as the Notes box draws it: the line that says whose the class is (moatLine), with the
     reason under it where one is on file, and none on a company with no row; the three classes
     as a segmented control, the one picked pressed, the class in force as the box opens; the
     field Reason (optional), holding the draft; then Set moat class, disabled with no class
     picked and while a write is out, and on the owner's or an agent's row of a company the file
     holds the return to the file's class, Use Fairband's class (Narrow); a refusal's sentence
     under the buttons, an alert, so a screen reader says it where the focus does not pass. `ref`
     is the box's own (MoatBox). */
  function moatBox(box, ref) {
    var row = box.row;
    var back = row && row.source !== 'file' && row.fileClass;
    return h('div', {
      ref: ref, className: 'fb-menu fb-menu--filters app-moat-box', role: 'group',
      'aria-label': 'Moat class'
    },
      h('div', { className: 'fb-menu__body app-moat-box__body' },
        row ? moatLine(row) : null,
        row && row.reason ? h('p', { className: 'body app-moat-box__reason' }, row.reason) : null,
        h('div', {
          className: 'app-fin__seg app-moat-box__classes', role: 'group', 'aria-label': 'Moat class'
        }, MOAT_CLASSES.map(function (moat) {
          return h('button', {
            key: moat, type: 'button', className: 'control',
            'aria-pressed': moat === box.pick ? 'true' : 'false',
            onClick: function () { box.pick = moat; renderMoat(); }
          }, moat);
        })),
        h('textarea', {
          className: 'control app-field app-moat-box__field', rows: 2, value: box.draft,
          placeholder: 'Reason (optional)', 'aria-label': 'Reason',
          onChange: function (event) { box.draft = event.target.value; renderMoat(); }
        })),
      h('div', { className: 'fb-menu__foot' },
        h('div', { className: 'app-moat-box__buttons' },
          h(F.Button, {
            size: 'sm', disabled: box.posting || !box.pick,
            onClick: function () { setMoat(box); }
          }, 'Set moat class'),
          back ? h(F.Button, {
            variant: 'quiet', size: 'sm', disabled: box.posting,
            onClick: function () { returnMoat(box); }
          }, 'Use Fairband\'s class (' + back + ')') : null),
        box.error ? h('p', { className: 'caption app-moat-box__error', role: 'alert' }, box.error)
          : null));
  }

  /* The line that says whose the class is, in the Words table's words: the file's, Fairband's
     class, table version 1, judged 19 Nov 2026., the version the number after the -v of the
     file's name (fairband-moat-v1); the owner's, Your class since 19 Nov 2026. Before: Narrow.;
     an agent's, its chip (moatChip), then since 19 Nov 2026. Before: Narrow.; no Before: without a
     class before it, and with one, Before: Narrow. in a span that does not wrap, so the line
     breaks before it and not inside it. The day is a date in the page's form (when). */
  function moatLine(row) {
    var day = when(moatDay(row));
    var before = row.previous
      ? [' ', h('span', { className: 'app-moat-box__before' }, 'Before: ' + row.previous + '.')]
      : [];
    var line;
    if (row.source === 'file') {
      line = ['Fairband\'s class, table version ' + String(row.fileVersion).replace(/^.*-v/, '') +
        ', judged ', day, '.'];
    } else if (row.source === 'owner') {
      line = ['Your class since ', day, '.'].concat(before);
    } else {
      line = [moatChip({ moatClass: row }), ' since ', day, '.'].concat(before);
    }
    return h.apply(null, ['p', { className: 'caption app-moat-box__whose' }].concat(line));
  }

  /* The company's address of its class, its symbol as the detail gives it, written as the page's
     other addresses of a company are, so a dot stays (BF.B). */
  function moatPath(symbol) {
    return '/api/companies/' + encodeURIComponent(symbol) + '/moat';
  }

  /* Set moat class: the class picked, as the owner, with the reason typed, trimmed, and none
     where it is blank, since the owner's class needs none (CLAUDE.md, the brand-book line). */
  function setMoat(box) {
    if (!box.pick) return;
    var body = { class: box.pick };
    var reason = box.draft.trim();
    if (reason) body.reason = reason;
    writeMoat(box, function () { return api.put(moatPath(box.symbol), body); });
  }

  /* The return to the file's class, the owner's alone. */
  function returnMoat(box) {
    writeMoat(box, function () { return api.del(moatPath(box.symbol)); });
  }

  /* A write of the box, one at a time, with the request header every page write carries (api):
     while it is out the buttons wait; a refusal shows the server's sentence under them
     (refusalDetail), what was picked and typed kept. Taken, the company was valued again: the box
     closes, where it is still open, and hands focus back to its control; the screen's rows load
     again, and so does the drawer's detail where the drawer, which outlives the turn to the
     company page, shows the company (reloadDetail), as a run's end reads both (controls.js); and
     the box's `after` reads the page's company again, so the stamp, the chip and the value
     follow. */
  function writeMoat(box, write) {
    if (box.posting) return;
    box.posting = true;
    box.error = null;
    renderMoat();
    write()
      .then(function (r) {
        if (!r.ok) throw new Error(refusalDetail(r));
        if (state.moat === box) {
          closeMoat();
          if (box.anchor.isConnected) box.anchor.focus();
        }
        load();
        reloadDetail(box.symbol);
        if (box.after) box.after();
      })
      .catch(function (err) { box.error = err.message; })
      .then(function () {
        box.posting = false;
        renderMoat();
      });
  }

  /* The box closes on a press or focus outside it and its control, and on Escape, which hands
     focus back to the control, as the Notes box does. It follows its control when anything
     scrolls and when the window resizes. */
  function closeMoatOutside(event) {
    var box = state.moat;
    if (!box || !(event.target instanceof Node)) return;
    if (moatMount.contains(event.target) || box.anchor.contains(event.target)) return;
    closeMoat();
  }
  document.addEventListener('pointerdown', closeMoatOutside);
  document.addEventListener('focusin', closeMoatOutside);
  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape' || !state.moat) return;
    var anchor = state.moat.anchor;
    closeMoat();
    if (anchor.isConnected) anchor.focus();
  });
  document.addEventListener('scroll', function () { if (state.moat) renderMoat(); }, true);
  window.addEventListener('resize', function () { if (state.moat) renderMoat(); });

  /* ------------------------------ the parts Appendix A and the Research tab's cards draw */

  /* An override's or a bridge line's value in its input's unit (overrides.TAGS): a word as it
     is, a multiple to two decimals with x, any other figure as the inputs table reads its unit. */
  function inputFigure(v, unit) {
    if (typeof v === 'string') return v;
    return unit === 'multiple' ? times(v) : inputValue({ value: v, unit: unit });
  }

  /* The secondary valuation: its form, its value a share and its levels where it has them. */
  function secondaryRows(s) {
    var rows = [
      ['Form', s.form, false],
      ['Value a share', F.formatMoney(s.valuePerShare), true]
    ];
    var l = s.levels;
    if (l) {
      rows.push(['Margin of safety', F.formatMoney(l.buy), true],
        ['Fair band', F.formatMoney(l.fairLow) + ' – ' + F.formatMoney(l.fairHigh), true],
        ['Trim level', F.formatMoney(l.trim), true]);
    }
    return rows;
  }

  /* The secondary valuation's path (spec 18.3): on the parts form each part's name and its value,
     a total in whole units of `code`, the reporting currency (spec 2026-11-10 7.6), with its note
     under it; on the drivers form the drivers in words, the rates as percentages. */
  function secondaryPath(s, code) {
    if (s.form === 'parts') {
      return h('ul', { className: 'app-list app-secondary__path' }, s.parts.map(function (p, i) {
        return h('li', { key: i },
          h('span', { className: 'app-line' },
            h('span', { className: 'body' }, p.name), ' ',
            h('span', { className: 'figure-sm' }, whole(p.value, code))),
          p.note ? h('p', { className: 'caption app-muted' }, p.note) : null);
      }));
    }
    var d = s.drivers;
    if (!d) return null;
    return h('div', { className: 'app-secondary__path' }, pairs([
      ['Years', plain(d.years), true],
      ['Revenue growth', percents(d.revenueGrowth), true],
      ['Operating margin', percents(d.operatingMargin), true],
      ['Tax rate', F.formatPercent(d.taxRate), true],
      ['Sales to capital', times(d.salesToCapital), true],
      ['Terminal growth', F.formatPercent(d.terminalGrowth), true]
    ]));
  }

  /* A list of rates, each a percent: 10.0%, 8.0%, 5.0%. */
  function percents(list) {
    return list.map(function (v) { return F.formatPercent(v); }).join(', ');
  }

  /* A guidance figure in its metric's unit (store.guidance.UNITS): EPS to cents, a margin or a
     growth rate as a percent, any other a total in whole units. A point is one figure. The money
     figures are in `code`, the record's currency (spec 2026-11-10 7.3, spec 2026-11-15 9.5). */
  var GUIDED_PERCENT = ['operating_margin', 'revenue_growth', 'eps_growth'];

  function guided(v, metric, code) {
    if (metric === 'eps') return money(v, code);
    if (GUIDED_PERCENT.indexOf(metric) !== -1) return F.formatPercent(v);
    return whole(v, code);
  }

  function guidedRange(g, code) {
    if (g.low === g.high) return guided(g.low, g.metric, code);
    return guided(g.low, g.metric, code) + ' – ' + guided(g.high, g.metric, code);
  }

  /* The guidance on file (spec 18.3, and Appendix A's, 18.4): each record's metric, period and
     basis, its call's date and its state in words, the overrides citing it, then its range and
     midpoint in the metric's unit, a money figure in the record's own currency, `g.currency`,
     `$` for USD and the code before the number otherwise, else in `code`, the reporting currency
     (spec 2026-11-15 9.5). Each record brings its state, the ids citing it and its currency,
     which the Research tab reads from Appendix A, whose record naming none is in the report's
     snapshot's currency. */
  function guidanceTable(guidance, code) {
    return h('table', { className: 'fb-table app-inputs' },
      h('thead', null, h('tr', null,
        h('th', { className: 'label' }, 'Guided'),
        h('th', { className: 'label fb-num' }, 'Range'))),
      h('tbody', null, guidance.map(function (g) {
        return h('tr', { key: g.id },
          h('td', null,
            h('span', { className: 'app-line' },
              h('span', { className: 'body' }, words(g.metric)), ' ',
              h('span', { className: 'figure-sm' }, g.period), ' ',
              h('span', { className: 'caption app-muted' }, g.basis)),
            h('span', { className: 'caption app-line' }, 'call ', when(g.asOf), ' · ', g.state),
            g.citedBy.length ? h('span', { className: 'caption app-line' },
              'cited by override ' + g.citedBy.join(', ')) : null),
          h('td', { className: 'fb-num' },
            h('span', { className: 'figure-sm app-line' }, guidedRange(g, g.currency || code)),
            h('span', { className: 'caption app-muted app-line' },
              'midpoint ' + guided(g.midpoint, g.metric, g.currency || code))));
      })));
  }

  /* A store word in a reader's words: target_margin is target margin. */
  function words(name) { return String(name).replace(/_/g, ' '); }

  /* The band meter's gap text, beside the price in its head (spec 2026-11-06 Tier 2, 18.2 item
     2, plan 4): price ÷ value over the value's name `of` in one form, "0.82 × the reviewed
     value", two decimals always (spec 2026-11-27 automatic refresh, 4.6 points 6 and 7): no word
     stands beside the figure now, so none needs keeping inside its band, and 0.8996 reads 0.90;
     the command line's line, which prints the word, keeps its rule (__main__.py). '' where
     there is no ratio (a row valued before the designation), which draws none. */
  function gapText(ratio, of) {
    return ratio == null ? '' : ratio.toFixed(2) + ' × ' + of;
  }

  /* [label, value, numeric] rows as a two-column list; numbers in mono, words in sans. */
  function pairs(rows) {
    return h('dl', { className: 'app-pairs' }, rows.map(function (row) {
      return h(React.Fragment, { key: row[0] },
        h('dt', { className: 'caption' }, row[0]),
        h('dd', { className: row[2] ? 'figure-sm' : 'body' }, row[1]));
    }));
  }

  function evidence(p, phase) {
    var rows = [['Phase', phase ? F.PHASES[phase] : '—', false]];
    if (p.reason) rows.push(['Reason', p.reason, false]);
    return rows.concat([
      ['Revenue growth, 3 years', F.formatPercent(p.growth_3y), true],
      ['Growth word', (p.growth_word || '—') +
        (p.growth_decile == null ? '' : ' · decile ' + p.growth_decile), false],
      ['Operating margin', F.formatPercent(p.margin), true],
      ['Margin trend', (p.margin_slope == null ? '—'
        : F.formatPercent(p.margin_slope).replace('%', ' points a year')) +
        (p.margin_direction ? ' · ' + p.margin_direction : ''), false],
      ['Free cash flow', p.fcf_sign || '—', false],
      ['Dickinson stage', p.dickinson || '—', false],
      ['Checks', p.checks.length
        ? p.checks.map(function (c) { return c.word; }).join(' · ') : 'none', false]
    ]);
  }

  /* A result's classifier evidence, a row a reading, for a report's Appendix A (18.4). */
  function phaseEvidence(p) {
    return pairs(evidence(p, PHASE_NUMBER[p.phase]));
  }

  /* -------------------------------------------------------------------- the head */

  /* The company's logo before its ticker (B-203), in the drawer's head and the company page's:
     an image of the detail read's `logo`, the address of the logo read, which the server names
     where the stored profile names a logo and fetches once; nothing without one. The ticker and
     the name stand beside it, so its alt is empty. The tile holds its place unseen until the
     image loads (logoLoaded), since the first read waits on the server's fetch and an empty
     white tile would flash meanwhile; an image that does not load hides itself and gives its
     place up. Its key is the address: the drawer's next company draws a new element, not one an
     earlier load marked. `className` is the head's own class; the company page's sets a larger
     size. */
  function logo(body, className) {
    if (!body.logo) return null;
    return h('img', {
      key: body.logo, className: 'app-logo ' + className, src: body.logo, alt: '',
      onLoad: logoLoaded,
      onError: function (event) { event.target.hidden = true; }
    });
  }

  var LOGO_SAMPLE = 64;

  /* A logo's image has loaded: the tile takes the ground the image needs, then shows
     (is-loaded). The tile is white unless the logo's marks are light where they meet its clear
     ground (logoGround), when it is dark (is-on-dark). A blank image is hidden like one that did
     not load. Where the browser gives no pixels the tile stays white. */
  function logoLoaded(event) {
    var image = event.target;
    var pixels = logoPixels(image);
    var ground = pixels ? logoGround(pixels, LOGO_SAMPLE) : 'white';
    if (ground === 'blank') { image.hidden = true; return; }
    if (ground === 'dark') image.classList.add('is-on-dark');
    image.classList.add('is-loaded');
  }

  /* The image's pixels, drawn LOGO_SAMPLE a side on a canvas: red, green, blue and alpha a
     pixel, row by row. The logo read is this page's own origin, so the canvas may be read. Null
     where the browser draws or gives none. */
  function logoPixels(image) {
    try {
      var canvas = document.createElement('canvas');
      canvas.width = LOGO_SAMPLE;
      canvas.height = LOGO_SAMPLE;
      var context = canvas.getContext('2d');
      context.drawImage(image, 0, 0, LOGO_SAMPLE, LOGO_SAMPLE);
      return context.getImageData(0, 0, LOGO_SAMPLE, LOGO_SAMPLE).data;
    } catch (error) {
      return null;
    }
  }

  /* The ground a logo needs (B-206), from its pixels (`data`, `size` a side). Many of FMP's
     logos are white marks on a clear ground, drawn for a dark page: on a white tile they are a
     plain white square. So the ground is read where the marks meet the clear pixels. A pixel at
     least half opaque is a mark's, any other is clear; a mark's pixel beside a clear one, left,
     right, above or below, is an edge pixel; one is light at a luma of 0.85 or more. 'dark'
     where more than half of the edge is light; 'white' otherwise, and for an image with no
     clear pixel beside a mark, which brings its own ground; 'blank' for an image with no mark,
     clear all over or light all over, as FMP holds for some companies. White lettering inside a
     coloured shape meets no clear pixel, so the shape's edge decides. */
  function logoGround(data, size) {
    function clear(x, y) {
      return x >= 0 && y >= 0 && x < size && y < size && data[4 * (y * size + x) + 3] < 128;
    }
    var marks = 0;
    var light = 0;
    var edge = 0;
    var lightEdge = 0;
    for (var y = 0; y < size; y += 1) {
      for (var x = 0; x < size; x += 1) {
        var i = 4 * (y * size + x);
        if (data[i + 3] < 128) continue;
        var luma = (0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]) / 255;
        var isLight = luma >= 0.85;
        var isEdge = clear(x - 1, y) || clear(x + 1, y) || clear(x, y - 1) || clear(x, y + 1);
        marks += 1;
        if (isLight) light += 1;
        if (isEdge) edge += 1;
        if (isEdge && isLight) lightEdge += 1;
      }
    }
    if (marks === 0 || (edge === 0 && light === marks)) return 'blank';
    return lightEdge > edge / 2 ? 'dark' : 'white';
  }

  /* The drawer's caption under its head (the company page's design, 11): the universe row's
     sector and industry, joined by a middle dot; the parts it has, '' without either. */
  function sectorLine(company) {
    return [company && company.sector, company && company.industry]
      .filter(function (part) { return !!part; }).join(' · ');
  }

  /* Whether the company of the detail `d` is listed only, a company Fairband has no method for
     (spec 2026-12-30 listed-only companies, 5.8): its universe row's flag, which the server reads
     from the main ticker's row; false for a ticker with no universe row. The drawer (sections) and
     the company page's head draw no Request research for it, the head no moat class, and the page
     no Research and no Valuation tab (company.js). */
  function listedOnly(d) {
    return !!(d.company && d.company.listedOnly);
  }

  /* -------------------------------------------------------- a table of figures by year */

  /* A row a year from year 1, a column for each [head, the figures by year, their format]. Wider
     than its column, the table scrolls on its own, by keyboard too: its box takes focus. */
  function figuresTable(columns) {
    return h('div', { className: 'app-scroll', tabIndex: 0 },
      h('table', { className: 'fb-table app-figures' },
        h('thead', null, h('tr', null,
          h('th', { className: 'label fb-num' }, 'Year'),
          columns.map(function (c) {
            return h('th', { key: c[0], className: 'label fb-num' }, c[0]);
          }))),
        h('tbody', null, columns[0][1].map(function (_, t) {
          return h('tr', { key: t },
            h('td', { className: 'fb-num figure-sm' }, plain(t + 1)),
            columns.map(function (c) {
              return h('td', { key: c[0], className: 'fb-num figure-sm' }, c[2](c[1][t]));
            }));
        }))));
  }

  /* ---------------------------------------------------------------- the inputs */

  /* A date as it is; a timestamp in the reader's local time. */
  function when(iso) {
    if (!iso) return '—';
    var local = localIso(iso);
    return h('time', { dateTime: local, title: local }, F.formatDate(local));
  }

  /* A minus is U+2212; a negative that rounds to zero loses its sign. */
  function minus(s) { return /^-[0.,]*$/.test(s) ? s.slice(1) : s.replace(/^-/, '−'); }

  function decimals(v, dp) {
    return minus(Number(v).toLocaleString('en-US',
      { minimumFractionDigits: dp, maximumFractionDigits: dp }));
  }

  /* A count: whole numbers as they are (a year stays 2027), separated from 10,000 up. */
  function plain(v) {
    var n = Number(v);
    if (Number.isInteger(n) && Math.abs(n) < 10000) return minus(String(n));
    return decimals(n, Number.isInteger(n) ? 0 : 2);
  }

  /* Whether `code`, a figure's currency, is one other than USD: such a figure takes its code
     before the number, a USD one, or one with none named, `$` as before (spec 2026-11-10 7.4). */
  function foreign(code) { return !!code && code !== 'USD'; }

  /* A figure in a currency other than USD: the code before the number, to `dp` decimals,
     SEK 837.14, −SEK 800,000,000. */
  function coded(v, code, dp) {
    return (v < 0 ? '−' : '') + code + ' ' + decimals(Math.abs(v), dp);
  }

  /* A total in whole dollars, with separators: $5,900,000,000; in another currency `code`,
     whole units with its code: SEK 800,000,000. */
  function dollars(v, code) {
    return foreign(code) ? coded(v, code, 0) : (v < 0 ? '−$' : '$') + decimals(Math.abs(v), 0);
  }

  /* A total in whole units of `code`, USD when none; an em dash for none. */
  function whole(v, code) { return v == null ? '—' : dollars(v, code); }

  /* A figure a share to cents: $104.64, or in another currency `code` SEK 837.14; an em dash for
     none. */
  function money(v, code) {
    if (!foreign(code)) return F.formatMoney(v);
    return v == null || isNaN(Number(v)) ? '—' : coded(Number(v), code, 2);
  }

  /* An exchange rate, units of a currency a US dollar: to two decimals, four below one, so a
     euro's 0.8612 keeps its figures (32.96, 8.00, 0.8612). */
  function rate(v) { return decimals(v, Math.abs(v) < 1 ? 4 : 2); }

  /* The ADR ratio, `adr_ratio`: a plain number, to four decimals at most (10; a snapshot valued
     before method 1.6 may hold 0.3333). */
  function adrFigure(v) {
    return minus(Number(v).toLocaleString('en-US', { maximumFractionDigits: 4 }));
  }

  /* A ratio of sales to capital, to two decimals with x: 1.38x; an em dash for none. */
  function times(v) { return v == null ? '—' : decimals(v, 2) + 'x'; }

  /* By unit: a price to cents, a total to whole units, a ratio to one decimal of a percent. A
     price and a total share the unit USD; a price is under a million. On a row in another
     currency a money input's unit is the code, SEK or SEK a share (spec 2026-11-10 7.4), and it
     reads with the code; the rate, `<code> per USD`, reads as a rate; the ADR ratio as a plain
     number, though its unit is `ratio`. */
  var CODE = /^[A-Z]{3}$/;
  var CODE_A_SHARE = /^([A-Z]{3}) a share$/;
  var PER_USD = / per USD$/;

  function inputValue(i) {
    var unit = i.unit || '';
    var share = CODE_A_SHARE.exec(unit);
    if (i.value == null) return '—';
    if (i.name === 'adr_ratio') return adrFigure(i.value);
    if (PER_USD.test(unit)) return rate(i.value);
    if (share) return money(i.value, share[1]);
    if (CODE.test(unit)) {
      return Math.abs(i.value) < 1e6 ? money(i.value, unit) : dollars(i.value, unit);
    }
    if (unit === 'ratio') return F.formatPercent(i.value);
    return plain(i.value);
  }

  /* What a company's figures are in (spec 2026-11-10 6.2, 7.4 and 10), the line under the value
     band of the drawer and under the Research tab's bar, the same line in both, from the company
     read: the reporting currency, that every per-share figure of an ADR is per ADS, and the rate
     its value was translated at, "Reports in TWD; an ADR: every per-share figure is per ADS;
     valued at TWD 32.96 per USD". It names no ratio, with one on file or none: the counts the
     ratio is found from cannot say which way a depositary's ratio runs (spec 2026-11-19 6.2). A
     company in USD that is no ADR, and has no ratio on file, has none: ''. */
  function currencyLine(body) {
    var code = body.currency || 'USD';
    var listed = !!body.isAdr || body.adrRatio != null;
    if (!foreign(code) && !listed) return '';
    var parts = ['Reports in ' + code];
    if (listed) parts.push('an ADR: every per-share figure is per ADS');
    if (foreign(code) && body.fxRate != null) {
      parts.push('valued at ' + code + ' ' + rate(body.fxRate) + ' per USD');
    }
    return parts.join('; ');
  }

  /* Each input on one row, its nine fields stacked so they fit a narrow column: the name, tag,
     kind and source, then the three dates in caption, and the value with its unit on the right. */
  function inputsTable(inputs) {
    return h('table', { className: 'fb-table app-inputs' },
      h('thead', null, h('tr', null,
        h('th', { className: 'label' }, 'Input'),
        h('th', { className: 'label fb-num' }, 'Value'))),
      h('tbody', null, inputs.map(function (i) {
        var p = i.provenance;
        return h('tr', { key: i.name },
          h('td', null,
            h('span', { className: 'app-line' },
              h('span', { className: 'figure-sm' }, i.name), ' ',
              h('code', { className: 'fb-tag figure-sm' }, i.tag)),
            h('span', { className: 'caption app-line' },
              (i.estimate_method ? i.kind + ' (' + i.estimate_method + ')' : i.kind) +
              ' · ' + p.source),
            i.note ? h('span', { className: 'caption app-muted app-line' }, i.note) : null,
            h('span', { className: 'caption app-muted app-line' },
              h('span', { className: 'app-nowrap' }, 'as of ', when(p.as_of)), ' · ',
              h('span', { className: 'app-nowrap' }, 'observed ', when(p.observed_at)), ' · ',
              h('span', { className: 'app-nowrap' }, 'entered ', when(p.entered_at)))),
          h('td', { className: 'fb-num' },
            h('span', { className: 'figure-sm app-line' }, inputValue(i)),
            h('span', { className: 'caption app-muted app-line' }, i.unit)));
      })));
  }

  render();
  load();
  reloadWatchlists();
})();
