/* The page's header, its status line and the Statistics view, loaded after app.js, finder.js and
   messages.js. The header is the design system's AppHeader: the seven views in the founder's
   order (Screen, Watchlists, Portfolio, Statistics, Methodology, Settings, Inbox; spec 2026-11-23
   refresh experience, 4.6; spec 2026-12-09 portfolio, 10.1), then in its right slot the finder
   (finder.js) on every view but the Screen, the refresh controls and the engine stamp; the URL
   hash names the open view, and on the Watchlists view its list, whose table is the Screen's,
   shown under the list's head (spec 2026-11-22 7.3), on the Portfolio view its tab, #portfolio
   for Holdings, whose table is the Screen's too, and #portfolio/transactions for Transactions,
   and on the Inbox view its tab, #inbox for Messages and #inbox/queue for the
   Work queue. Inbox carries the count of the unread messages, as messages.js counts them on the
   work items read every thirty seconds, the page hidden or shown (spec 2026-11-25 owner's inbox,
   7.4, 7.5 and 7.7). Under the header, the status line: the running refresh's one run bar
   (the design system's RunProgress), or how the last one ended in one line, its calibration's
   breakdown behind Details ▾ (growth-routes spec 6.1); the company page draws the run bar and a
   notice alone, not the last refresh's line or Details ▾ (the company page's design, the decision
   log of 2026-11-17). The page asks /api/refresh/current as it loads, hidden or not, then every 30
   seconds while no refresh runs and every 2 seconds while one does, never while the page is hidden
   (spec 2026-11-23 refresh experience, 4.3). While live prices run (prices.js), Refresh prices
   leaves the header and the last refresh's line begins with the time the prices were read (spec
   2026-11-27 automatic refresh, 4.6 points 2 and 12). While a refresh runs, one Cancel stands
   where the Refresh buttons were and the stamp is gone; under a run of the whole screen the
   tables keep their old figures at ink-faint (4.1), but under one the scheduler started (spec
   2026-11-27 automatic refresh, 4.6 point 1) and under a run of named companies nothing fades
   (4.1). A run of
   the whole screen this page started, the reader's own press, also locks the page under the
   refresh layer, its run bar and Cancel in a panel over a dark scrim: nothing under it answers, a
   change of the address is put back and Escape does nothing, until the run ends or, on a long run,
   the reader keeps reading (4.1); a whole run the page did not start, an agent's or another tab's,
   locks nothing. When any run ends, whoever started it, the rows load again, with the open drawer,
   the statistics when that view is open and the company page when the run covered its company; the
   figures the run changed are marked as they land, and after a run of the whole screen that ended
   done the status line counts them (4.2). The Statistics view, once named Groups, is one plain
   table from /api/statistics (spec 6.3; spec 2026-11-23 refresh experience, 4.5), with no chart,
   each group's name a link that opens the Screen on the group; #statistics names it, and the old
   #groups opens it. The company page (company.js) is a panel no header view names:
   #company/<symbol> opens its Overview, #company/<symbol>/financials its Financials tab,
   #company/<symbol>/estimates its Estimates tab, #company/<symbol>/investor-relations its Investor
   relations tab, with a call (/2026Q4) or /filings after it, #company/<symbol>/research its
   Research tab on the company's latest report and #company/<symbol>/research/<id> on the report
   with that id (the company page's design, 7.1; the Financials tab's design, 7.1; the Investor
   relations tab's design, 7.1; the Research tab's design, 7.1). The report page left (the Research
   tab's design, 9): its addresses, #report/<symbol> and #report/<symbol>/<id>, open the Research
   tab on the same report, the hash replaced by the tab's. */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var P = FairbandPage;
  var POLL_MS = 2000;
  var IDLE_MS = 30000;
  var INBOX_MS = 30000;
  /* The kinds of a run of the whole screen where it names no company (spec 2026-11-23 refresh
     experience, 4.1), and the newest runs the refresh's state answers while none runs (4.3). */
  var WHOLE_KINDS = ['price', 'full', 'revalue'];
  var RECENT = 20;
  /* The refresh layer's words (4.1): its title by the run's kind, the id that labels the dialog,
     the sentence and what it goes on to say where Keep reading stands; the kinds of a long run,
     on which Keep reading stands, a whole revalue running for minutes as a full refresh does. */
  var LAYER_TITLES = { price: 'Refreshing prices', full: 'Refreshing all', revalue: 'Revaluing' };
  var LAYER_TITLE = 'app-layer-title';
  var LOCKED = 'The page is locked until the refresh ends.';
  var KEEP = ' Keep reading removes the lock; the refresh goes on.';
  var LONG_KINDS = ['full', 'revalue'];
  /* Where the browser tab keeps the id of the run this page started (keepMine). */
  var MINE_KEY = 'fairband.refresh.mine';
  /* The hover of the prices' time in the status line (pricesAt; spec 2026-11-27 automatic
     refresh, 4.6 point 12), which the company page's head gives its own (company.js). */
  var BEHIND = 'Quotes run up to 15 minutes behind the market.';
  var BY = { sector: 'Sector', industry: 'Industry', phase: 'Phase', cap: 'Cap band' };
  var RECOMPUTING = 'is-recomputing';
  var UNCLASSIFIED = 'unclassified'; /* the calibration's name for a company without a phase */
  /* The refusals the refresh writes for a company it failed, by the text they start with. */
  var FAILED_REASONS = ['data fetch failed', 'data fetch incomplete', 'valuation failed'];
  /* The server's stage names as the run bar's lowercase verb phrases (spec 4.3). */
  var STAGE_WORDS = {
    universe: 'reading the universe', classes: 'reading share classes', deciles: 'ranking',
    fetch: 'fetching',
    rates: 'fetching exchange rates', backfill: 'reading stored statements', value: 'valuing',
    quotes: 'fetching prices', fx: 'quoting exchange rates', reprice: 'repricing',
    moat: 'reading the moat table', done: 'finishing'
  };

  /* The views in the header's order, each with its panel, a section of the page; then the company
     page's panel, which no header view names: the drawer's Company page and a ticker's link open
     it. */
  var VIEWS = ['screen', 'watchlists', 'portfolio', 'statistics', 'methodology', 'settings',
    'inbox', 'company'];
  /* The company page's tabs in the row's order, the Overview first: the tab of a hash that names
     none, or one the page does not know. */
  var COMPANY_TABS =
    ['overview', 'financials', 'estimates', 'investor-relations', 'research', 'valuation'];
  var panels = {};
  VIEWS.forEach(function (id) { panels[id] = document.getElementById(id); });
  var header = ReactDOM.createRoot(document.getElementById('header'));
  var bar = ReactDOM.createRoot(document.getElementById('controls'));
  var groupsRoot = ReactDOM.createRoot(panels.statistics);
  /* The refresh layer's mount, the body's child after main.app-page (index.html). */
  var layerMount = document.getElementById('layer');
  var layer = ReactDOM.createRoot(layerMount);
  var state = {
    tab: 'screen',
    by: 'sector',
    groups: null, groupsLoading: false, groupsError: null,
    running: null, /* the progress, while a refresh runs */
    /* The server holds an FMP key, as the last answer of the refresh's state said (fmpKey): true
       before any answer, so a page that loads does not show the no-key sentence for a moment
       where the server holds one (spec 2026-11-27 automatic refresh, 4.6 point 15). */
    fmpKey: true,
    last: null, /* the last refresh's record */
    notice: null, /* { text, caution }: what the last request came to */
    cancelAsked: false, /* Cancel was accepted: it stays disabled until the run ends */
    detailsOpen: false, /* the last refresh's Details ▾ menu is open */
    unread: 0, /* the unread messages: the Inbox entry's count (messages.js) */
    seen: null, /* the id of the newest refresh the rows were read under; null before an answer */
    ended: null, /* { id, kind, status }: the newest whole run the last follow took in, or null */
    changes: null, /* { id, kind, prices, values, fresh }: what the last whole run that ended done
                      changed on the rows, as the page counted it (onChanged), fresh for MARK_MS
                      after it was counted; or null */
    kept: null, /* the id of the run the reader kept reading under (Keep reading), or null */
    mine: storedMine(), /* the id of the run this page started (keepMine), or null */
    address: null, /* the address the page held as the last lock began (lockPage), which a change
                      of the address is put back to while the lock holds (fromHash) */
    statusFailed: false /* the last read of the refresh's state failed */
  };
  var shut = false; /* the page was locked at the last draw (lockPage) */
  var locks = 0; /* the locks so far: each draws a panel of its own (layerView) */
  var lastPanel = null; /* the panel the layer last drew, which it keeps as the lock lifts */
  var focusKept = null; /* the element that held the focus as the lock began (lockPage) */
  var viewed = false; /* a view has opened (show) */
  var timer = null;
  var inboxTimer = null;
  var freshTimer = null; /* ends the count's freshness (onChanged) */
  var latestPoll = 0;
  var latestInbox = 0;
  var latestGroups = 0;
  var started = false; /* a refresh was started here and its end is not seen yet */

  /* ------------------------------------------------------------------ polling */

  /* The refresh's state (spec 2026-11-23 refresh experience, 4.3), read as the page loads
     (`atLoad`), after each request (post), every 2 seconds while a run is alive and every 30 while
     none is; never while the page is hidden but as it loads, and at once as it shows again. The
     read as the page loads goes while it is hidden too, a tab the browser restored in the
     background, so the page knows the run its rows were read under and follows a run that ends
     before it is first shown. An answer with a run alive draws its bar; where no run was alive at
     the answer before, the run is first seen, and the rows are kept as its baseline
     (FairbandPage.baseline), against which its end is marked (4.2); where it is the page's first
     answer, the rows were read under the run before, so the run's end is followed. An
     answer with none alive follows the runs that ended (followRuns). As a run is first seen, or
     a run of another kind is alive in its place, the Screen is drawn again where it holds no
     snapshot (screenOnKind); not as a run leaves, since the rows read at its end draw it
     (spec 2026-11-27 automatic refresh, 4.6 point 15). Every answer says whether the server
     holds an FMP key (state.fmpKey), and the Screen is drawn again in the same way where that
     changes, so its no-key sentence comes and goes with the key (the same point). A read that
     fails keeps the run it knew, and so the lock, with Keep reading in the layer (keeps) until a
     read answers again (4.1); and the key it knew. */
  function poll(atLoad) {
    clearTimeout(timer);
    if (document.hidden && atLoad !== true) return;
    var request = ++latestPoll;
    P.getJson('/api/refresh/current', true)
      .then(function (body) {
        if (request !== latestPoll) return;
        var alive = state.running !== null; /* a run was alive at the answer before */
        var kind = runningKind(); /* and its kind */
        var keyed = state.fmpKey; /* and whether the server held a key */
        state.statusFailed = false;
        if (state.notice && state.notice.fromPoll) state.notice = null; /* it answers again */
        state.running = body.refresh;
        state.fmpKey = body.fmpKey !== false; /* a key is held unless the server says none is */
        if (body.refresh !== null) {
          /* the rows as the run began, which its end's marks are set against (4.2) */
          if (!alive) P.baseline();
          state.detailsOpen = false; /* the run bar replaces the line */
          if (state.seen === null) state.seen = body.refresh.id - 1;
        } else {
          /* `shown` is the run the line, Details and the header's stamp describe: the last one,
             but for a moat write's revalue of one company, which the server passes over, so
             they stay about the last run of the whole screen (the founder, 2026-11-22). */
          state.last = body.shown;
          followRuns(body, alive);
        }
        if ((body.refresh !== null && runningKind() !== kind) || state.fmpKey !== keyed) {
          screenOnKind();
        }
        timer = setTimeout(poll, body.refresh !== null ? POLL_MS : IDLE_MS);
        render();
      })
      .catch(function (err) {
        if (request !== latestPoll) return;
        /* Ask again all the same, so the buttons and the faded tables recover once the server
           answers: on a run's cycle while one was alive, else on the idle one. */
        var alive = state.running !== null || started;
        timer = setTimeout(poll, alive ? POLL_MS : IDLE_MS);
        state.statusFailed = true;
        notify('The refresh status did not load: ' + err.message + (alive
          ? '. The page asks again every 2 seconds.' : '. The page asks again every 30 seconds.'),
          true, true);
      });
  }
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) poll();
  });

  /* The kind of the run alive, 'price', 'full', 'revalue' or 'scoped', or null while none is
     (FairbandPage.runningKind): the Screen that holds no snapshot says the first pull's sentence
     while a full refresh runs (app.js, emptySentence; spec 2026-11-27 automatic refresh, 4.6
     point 15). */
  function runningKind() {
    return state.running !== null ? state.running.kind : null;
  }

  /* The Screen drawn again, with no read, where its rows hold no snapshot, as a run is first seen
     or a run of another kind is alive in its place, or as the server's FMP key is found held
     where it was not, or the other way: its sentence follows the kind and the key (4.6 point
     15), and nothing else would draw it before the rows' next read; but once it says the first
     pull's it keeps it, whatever run is alive, until a read of the rows lands or fails (app.js,
     emptySentence). Not as a run leaves (the same point): every run that leaves is followed by
     a read of the rows, whatever its end (followRuns), and that read draws the table, or the
     old sentence where it brings no snapshot, so the first pull's sentence, "The Screen fills
     when it ends", stays until then and no second of "Run a refresh" reads as a failure. A
     Screen with snapshots is not drawn again, which would cost a draw of every row for
     nothing. */
  function screenOnKind() {
    var rows = P.rows();
    if (rows && P.noSnapshot(rows)) P.redraw();
  }

  /* The runs an answer with none alive gives to follow, whoever started them (spec 2026-11-23
     refresh experience, 4.3): those of `recent` newer than state.seen, the run the rows were read
     under, but a run still running, which another process runs (the command-line tool) and whose
     end is followed when it comes. Where `recent` is full and does not reach back to the run after
     state.seen, runs are missing: they are followed as one run of the whole screen. The first
     answer follows none, since the rows the page read as it loaded hold them. Runs are followed
     where there are some, or a run was alive at the answer before (`alive`), or the page started
     one: the rows are read again, the open drawer, the statistics where that view shows, the
     portfolio where it shows (spec 2026-12-09 portfolio, 10.1), and the
     company page where a run covered its company (covers); a company page no run covered is left
     as it is, so its reader is not moved. state.ended is the newest whole run among them, else
     null. state.seen then stops before the oldest run still running, else at the last run. */
  function followRuns(body, alive) {
    var recent = body.recent || [];
    var first = state.seen === null;
    var runs = first ? [] : recent.filter(function (run) {
      return run.id > state.seen && run.status !== 'running';
    });
    var missing = !first && recent.length >= RECENT &&
      recent[recent.length - 1].id > state.seen + 1;
    var running = recent.filter(function (run) { return run.status === 'running'; });
    /* the oldest running is the last, `recent` being the newest first */
    state.seen = running.length ? running[running.length - 1].id - 1
      : body.last ? body.last.id : 0;
    if (!runs.length && !missing && !alive && !started) return;
    var ended = runs.filter(whole)[0];
    started = false;
    state.notice = null; /* the notice (already running, cancel asked) no longer holds */
    state.cancelAsked = false;
    state.ended = ended ? { id: ended.id, kind: ended.kind, status: ended.status } : null;
    P.reload(true);
    P.reloadDrawer(); /* its review, secondary valuation and item may have moved */
    if (state.tab === 'statistics') loadGroups();
    if (state.tab === 'portfolio' && P.onShow.portfolio) P.onShow.portfolio();
    if (state.tab === 'company' && (missing || runs.some(covers))) P.onShow.company(true);
  }

  /* A run of the whole screen: a price refresh, a full refresh or a revalue, naming no company,
     its `symbols` null (spec 2026-11-23 refresh experience, 4.1). A scoped refresh and a revalue
     of named companies (an agent's, a moat write's) are not, nor a run whose kind the server
     cannot say yet, nor one whose answer has no `symbols` at all, as the server sends before its
     restart. */
  function whole(run) {
    return run.symbols === null && WHOLE_KINDS.indexOf(run.kind) !== -1;
  }

  /* A run that ended covered the company page's company where it is a run of the whole screen or
     names the company (4.3). */
  function covers(run) {
    return whole(run) || (run.symbols || []).indexOf(P.company.symbol) !== -1;
  }

  /* The page is locked while a run of the whole screen that this page started is alive
     (state.mine), but for the run the reader kept reading under (keepReading; spec 2026-11-23
     refresh experience, 4.1): the lock is for the reader's own press (Claude's ruling at the final
     review, 2026-11-24). A whole run the page did not start, an agent's or another tab's, locks
     nothing: the panels fade, the run bar stands in the status line and Cancel in the header. A
     run the server does not report alive, the command-line tool's, locks nothing, as it draws no
     bar. */
  function locked() {
    var run = state.running;
    return run !== null && whole(run) && run.id === state.mine && state.kept !== run.id;
  }

  /* The id of the run this page started, as the browser tab keeps it, so a reload during the
     reader's own run locks again (4.1); null where it keeps none, or refuses its storage. */
  function storedMine() {
    try {
      var id = JSON.parse(window.sessionStorage.getItem(MINE_KEY));
      if (typeof id === 'number') return id;
    } catch (e) { /* no storage, or not a number: none */ }
    return null;
  }

  /* The run `id` is this page's own: kept in memory, and for the tab in its session storage. */
  function keepMine(id) {
    state.mine = id;
    try {
      window.sessionStorage.setItem(MINE_KEY, JSON.stringify(id));
    } catch (e) { /* no storage: the id lives in memory until the page reloads */ }
  }

  /* A notice under the status line; one from a failed poll clears when a poll answers. */
  function notify(text, caution, fromPoll) {
    state.notice = text ? { text: text, caution: caution, fromPoll: !!fromPoll } : null;
    render();
  }

  /* The header's Inbox count (spec 2026-11-25 owner's inbox, 7.5 and 7.7): the work items read
     as the page loads and every thirty seconds after, whether a refresh runs or not, on a cycle
     of their own, each read handed to messages.js, which counts the unread messages and notifies
     a new one (countInbox). The read writes nothing on the server, so it runs while the page is
     hidden too, as slowly as the browser lets a hidden tab's timers run, and a message that ends
     meanwhile is notified; shown again, the page reads at once. While the Inbox view shows, its
     table follows each read too (onInbox). A failed read keeps the count it had; the next read
     comes all the same. */
  function pollInbox() {
    clearTimeout(inboxTimer);
    var request = ++latestInbox;
    P.getJson('/api/inbox', true)
      .then(function (body) {
        if (request !== latestInbox) return;
        countInbox(body.items);
        if (P.onInbox) P.onInbox(body.items);
      })
      .catch(function () { /* the count stays as it was */ })
      .then(function () {
        if (request === latestInbox) inboxTimer = setTimeout(pollInbox, INBOX_MS);
      });
  }
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) pollInbox();
  });

  /* An inbox read's items handed to messages.js, which keeps its lists and makes its
     notifications by them and gives the unread messages, the header's count (7.3 and 7.6). */
  function countInbox(items) {
    setUnread(P.messages.landed(items));
  }

  /* The header's count is `n` unread messages; the header draws again where it moved. At 0 it
     shows none. */
  function setUnread(n) {
    if (n === state.unread) return;
    state.unread = n;
    render();
  }
  /* The count read again where messages.js says it may have moved: another tab's write of its
     lists, the Messages tab shown, a grant. */
  P.messages.listen(function () { setUnread(P.messages.unread()); });

  /* The Inbox view's own read, after its write, so the count matches the table it draws: a poll
     still in flight, which may predate the write, is dropped, and the next one comes thirty
     seconds on. */
  function inboxRead(items) {
    ++latestInbox;
    clearTimeout(inboxTimer);
    countInbox(items);
    inboxTimer = setTimeout(pollInbox, INBOX_MS);
  }

  /* A POST, then the status read at once. 409 and 503 have their own words; any other refusal
     (a 403, a 400) and a request that never arrived read in caution. `onOk` takes the answer's
     body. */
  function post(url, body, onOk) {
    notify(null);
    P.api.post(url, body)
      .then(function (r) {
        if (r.status === 409) notify('A refresh is already running.', false);
        else if (r.status === 503) {
          notify('No refresh worker.', false);
        } else if (!r.ok) {
          var detail = r.body && r.body.detail ? String(r.body.detail) : 'no reason given';
          notify('The server refused the request: ' + detail + '.', true);
        } else if (onOk) onOk(r.body);
        poll();
      })
      .catch(function (err) {
        notify('The request did not reach the server: ' + err.message +
          '. Reload the page to try again.', true);
      });
  }

  /* A refresh the reader starts from the header: the run the server answers is this page's own,
     which locks the page where it is a run of the whole screen (4.1). */
  function start(kind) {
    post('/api/refresh', { kind: kind }, function (answer) {
      started = true;
      if (answer && answer.refreshId != null) keepMine(answer.refreshId);
    });
  }

  function cancel() {
    post('/api/refresh/cancel', {}, function () {
      state.cancelAsked = true;
      notify('Cancel asked: the refresh stops after the companies in flight.', false);
    });
  }

  /* ----------------------------------------------------------- the statistics */

  /* The Statistics view's groups by the grouping chosen (spec 2026-11-23 refresh experience,
     4.5), read at the live prices where the server holds them (live=1), so the medians and the
     shares are the Screen's (spec 2026-11-27 automatic refresh, 4.2); only the newest read
     lands. */
  function loadGroups() {
    var request = ++latestGroups;
    state.groupsLoading = true;
    render();
    P.getJson('/api/statistics?by=' + encodeURIComponent(state.by) + '&live=1')
      .then(function (body) {
        if (request !== latestGroups) return;
        state.groups = body;
        state.groupsLoading = false;
        state.groupsError = null;
        render();
      })
      .catch(function (err) {
        if (request !== latestGroups) return;
        state.groupsLoading = false;
        state.groupsError = 'The statistics did not load: ' + err.message +
          '. Choose the grouping again to retry.';
        render();
      });
  }

  /* Opens a view: its panel shows and the others hide, the hash names it (the Screen has none)
     and its loader runs, the statistics' here and each later view's through P.onShow. A view the
     page does not know is the Screen. A section of the Methodology view stays in P.section for that
     view's script to scroll to; one named while the view is open runs its loader again
     (spec 2026-11-04 6). The company page takes a company's symbol, a tab and, on the Research
     tab, a report's id, `report`, on the Investor relations tab its word (keepCompany), kept in
     P.company for its script; without a symbol it is the Screen, and another symbol, tab or id
     while it is open runs its loader again; a change of tab or of id replaces the hash as a change
     of view does, so the browser's Back never steps through the tabs (the company page's design,
     7.1; the Research tab's design, 7.1). The watchlist page takes a list's id (keepList), kept
     in P.listId for its script, #watchlists/<id>; another id, or none, while it is open runs its
     loader again, which opens the list the id names, else the default or the first by name
     (watchlists.js; spec 2026-11-22 7.3). Its table and drawer are the Screen's (spec 2026-11-22
     6, approach A), so the Screen's panel shows under the page's own head there too, as it does
     under the Portfolio view's on its Holdings tab (spec 2026-12-09 portfolio, 10.1), and the
     table is told which of the three views it draws (tableOf, P.tableView) once the panels show,
     since it reads the Screen's place from the scroller as it leaves the Screen and a hidden
     scroller reads none; no other view or tab tells it, so it keeps its mode while hidden.
     The Portfolio view takes its tab (keepPortfolioTab), kept in P.portfolioTab for its script:
     Transactions, #portfolio/transactions, or Holdings, #portfolio, for any other word or none;
     another tab while it is open runs its loader again.
     The Inbox view takes its tab (keepInboxTab), kept in P.inboxTab for its script: the Work
     queue, #inbox/queue, or Messages, #inbox, for any other word or none; another tab while it is
     open runs its loader again, which tells messages.js whether the Messages tab shows. Any
     other view shown tells messages.js the Messages tab no longer does, so its marks go (spec
     2026-11-25 owner's inbox, 7.3 and 7.4).
     A view shown closes the watchlist popup and the Notes box (FairbandPage.closePopups), which
     no press closes when the browser's Back or Forward moves the hash; the view it replaces runs
     its hook of leaving (onLeave), the company page's dropping the Valuation tab's unsaved
     changes (the Valuation tab's design, 6.6). Once a view has opened
     (viewed), fromHash holds the address while the page is locked (spec 2026-11-23 refresh
     experience, 4.1). */
  function show(tab, section, id, report) {
    viewed = true;
    if (VIEWS.indexOf(tab) === -1 || (tab === 'company' && !section)) tab = 'screen';
    var opened = state.tab !== tab;
    P.section = tab === 'methodology' && section ? section : null;
    var moved = tab === 'company' && keepCompany(section, id, report);
    var listed = tab === 'watchlists' && keepList(section);
    var turned = tab === 'inbox' && keepInboxTab(section);
    var paged = tab === 'portfolio' && keepPortfolioTab(section);
    history.replaceState(null, '', tab === 'screen' ? location.pathname
      : '#' + tab + (P.section ? '/' + P.section : '') + (tab === 'company' ? companyPath() : '') +
        (tab === 'inbox' && P.inboxTab === 'queue' ? '/queue' : '') +
        (tab === 'portfolio' && P.portfolioTab === 'transactions' ? '/transactions' : '') +
        (tab === 'watchlists' && P.listId != null ? '/' + P.listId : ''));
    if (!opened && !P.section && !moved && !listed && !turned && !paged) return;
    if (tab !== 'inbox') P.messages.watch(false);
    if (opened && P.onLeave[state.tab]) P.onLeave[state.tab]();
    state.tab = tab;
    state.detailsOpen = false; /* a view opened with no press, by Back or Forward, shuts it too */
    P.closePopups();
    var table = tableOf(tab);
    VIEWS.forEach(function (id) {
      panels[id].hidden = id !== tab && !(id === 'screen' && table !== null);
    });
    if (table) P.tableView(table);
    if (tab === 'statistics') loadGroups();
    if (P.onShow[tab]) P.onShow[tab]();
    render();
  }

  /* A press on a view of the header: the loading bar's element shows first, then the view opens
     (FairbandPage.working, app.js). A press on the Screen reads nothing, since the rows are
     held, and the browser draws them for 0.3 to 0.6 seconds (the founder, 2026-12-19: "when I
     click the screen link from the menu, the animation is not showing, that is one of the
     slowest pages"). */
  function press(tab) { P.working(function () { show(tab); }); }

  /* The Inbox's tab a hash names, kept in P.inboxTab: 'queue', the Work queue, for the word
     queue, else 'messages', the Messages tab (spec 2026-11-25 owner's inbox, 7.4). True when it
     is not the tab already kept. */
  function keepInboxTab(word) {
    var tab = word === 'queue' ? 'queue' : 'messages';
    var kept = P.inboxTab;
    P.inboxTab = tab;
    return kept !== tab;
  }

  /* The Portfolio view's tab a hash names, kept in P.portfolioTab: 'transactions', the list of
     transactions, for the word transactions, else 'holdings', the Holdings tab (spec 2026-12-09
     portfolio, 10.1). True when it is not the tab already kept. */
  function keepPortfolioTab(word) {
    var tab = word === 'transactions' ? 'transactions' : 'holdings';
    var kept = P.portfolioTab;
    P.portfolioTab = tab;
    return kept !== tab;
  }

  /* The view the one table draws on the view `tab` (app.js, tableView): 'screen' on the Screen,
     'list' on the watchlist page and 'portfolio' on the Portfolio view's Holdings tab; null on
     every other view and tab, where the Screen's panel hides. */
  function tableOf(tab) {
    if (tab === 'screen') return 'screen';
    if (tab === 'watchlists') return 'list';
    return tab === 'portfolio' && P.portfolioTab === 'holdings' ? 'portfolio' : null;
  }

  /* The list a hash names, kept in P.listId: the whole number its word spells, else null, the
     default list or the first by name (watchlists.js). True when it is not the id already
     kept. */
  function keepList(word) {
    var id = /^\d+$/.test(String(word)) ? Number(word) : null;
    var kept = P.listId;
    P.listId = id;
    return kept !== id;
  }

  /* The company a hash names, kept in P.company: the symbol decoded, as the links encode it, and
     upper-cased, as the store keeps it; the tab, the Overview for none or one the page does not
     know; and the tab's id: the report's, a whole number on the Research tab, else null, the
     company's latest report there; on the Investor relations tab its word, a call, the fiscal
     year and the quarter as 2026Q4, or filings, its Filings view, else null, the Earnings calls
     view on the newest call (the Investor relations tab's design, 7.1); null on any other tab.
     True when it is not the company, tab and id already kept. */
  function keepCompany(symbol, tab, id) {
    var name = symbol;
    try { name = decodeURIComponent(symbol); } catch (e) { /* a malformed escape stays as typed */ }
    var shown = COMPANY_TABS.indexOf(tab) === -1 ? COMPANY_TABS[0] : tab;
    var word = String(id);
    var company = {
      symbol: name.toUpperCase(), tab: shown,
      id: shown === 'research' && /^\d+$/.test(word) ? Number(word)
        : shown === 'investor-relations' && /^(filings|\d{4}Q[1-4])$/.test(word) ? word : null
    };
    var kept = P.company;
    P.company = company;
    return !kept || kept.symbol !== company.symbol || kept.tab !== company.tab ||
      kept.id !== company.id;
  }

  /* The kept company's part of the hash, the symbol encoded as the links encode it: /AAPL for the
     Overview, which names no tab, /AAPL/estimates, /AAPL/research/12 for a report's id, or
     /AAPL/investor-relations/2026Q4 and /AAPL/investor-relations/filings for the Investor
     relations tab's word. */
  function companyPath() {
    var tab = P.company.tab;
    var id = P.company.id;
    return '/' + encodeURIComponent(P.company.symbol) + (tab === COMPANY_TABS[0] ? '' : '/' + tab) +
      (id == null ? '' : '/' + id);
  }

  /* The view a hash names, on load and when a link changes it: #watchlists, the watchlist page
     on the default list, or the first by name, #watchlists/<id>, on the list with that id;
     #statistics, the Statistics view, and #groups, its old address, which a bookmark may still
     name, the hash replaced by the view's (spec 2026-11-23 refresh experience, 4.5);
     #methodology, #settings, #methodology/<section-id>, the Methodology view at that section;
     #inbox, the Inbox view on its Messages tab, and #inbox/queue, on its Work queue, another word
     after #inbox put right to #inbox (spec 2026-11-25 owner's inbox, 7.4);
     #company/<symbol>, the company page's Overview, #company/<symbol>/financials, its Financials
     tab, #company/<symbol>/estimates, its Estimates tab, #company/<symbol>/investor-relations,
     its Investor relations tab, #company/<symbol>/investor-relations/2026Q4 on that call and
     #company/<symbol>/investor-relations/filings on its Filings view, a word the tab cannot read
     put right to the tab alone, #company/<symbol>/research, its Research tab on the latest report,
     or #company/<symbol>/research/<id>, on that report, and #company/<symbol>/valuation, its
     Valuation tab (the Valuation tab's design, 6.1). The report page's addresses, which a link
     or a bookmark may still name, #report/<symbol> and #report/<symbol>/<id>, open the Research
     tab on the same report, the company's latest where no id is given, the hash replaced by the
     tab's; #report with no symbol is the Screen, as show has it (the Research tab's design,
     7.1). While the page is locked, a change of the address (Back, Forward, a hash typed) shows
     nothing and is put back to the address the page held as the lock began (state.address,
     lockPage), whatever wrote it: show, or the watchlist page naming its list (spec 2026-11-23
     refresh experience, 4.1). The first view opens all the same where the lock began before it,
     as the page loads, and its address is the one held. */
  function fromHash() {
    if (locked() && viewed) {
      history.replaceState(null, '', state.address);
      return;
    }
    var parts = location.hash.slice(1).split('/');
    if (parts[0] === 'groups') parts[0] = 'statistics';
    if (parts[0] === 'report') show('company', parts[1], 'research', parts[2]);
    else show(parts[0], parts[1], parts[2], parts[3]);
    if (locked()) state.address = address();
  }

  /* The address the page holds: its path and its hash. */
  function address() { return location.pathname + location.hash; }

  function groupBy(event) {
    state.by = event.target.value;
    loadGroups();
  }

  /* ----------------------------------------------------------------- the text */

  function count(n) { return Number(n).toLocaleString('en-US'); }

  /* An engine phase name as the design system writes it: Mature growth. */
  function phaseName(name) { return F.PHASES[P.PHASE_NUMBER[name]] || name; }

  /* The run bar's props from the poll's refresh body. The server's counts are per stage and add up
     to the stage's symbols, so they make the total. In the universe and deciles stages the server
     reports every symbol done, yet none is fetched or valued: nothing is done, and the word says
     what is happening. An unknown stage name is shown as it is. */
  function runProps(r) {
    var total = r.done + r.failed + r.remaining;
    var stage = STAGE_WORDS[r.stage] || r.stage;
    if (r.stage === 'universe' || r.stage === 'deciles') {
      return { total: total, done: 0, failed: r.failed, stage: stage };
    }
    return { total: total, done: r.done, failed: r.failed, stage: stage };
  }

  /* The last refresh, from its kind (spec 6.1): full done 1 Nov 2026, 01:20 · 1,052 of 1,759
     valued, then · 3 failed when the run failed companies. A price refresh counts those
     repriced, and those skipped for want of a snapshot. A record without a calibration, a run
     that failed, was cancelled or was scoped, says its message instead. The finish reads in the
     reader's local time. While the line describes the whole run whose changes the page counted
     (state.changes), the count ends it, · 1,546 prices changed, in the tint a changed cell takes
     while the count is fresh (changed; spec 2026-11-23 refresh experience, 4.2). */
  function lastLine(last) {
    if (!last) return ['No refresh has run yet.'];
    var c = last.calibration;
    var finished = last.finishedAt ? P.localIso(last.finishedAt) : null;
    var when = finished ? h('time', {
      key: 'when', dateTime: finished, title: finished
    }, F.formatDate(finished)) : null;
    var line = [last.kind + ' ' + last.status + (when ? ' ' : ''), when];
    if (!c) return line.concat(last.message ? [' · ' + last.message] : [], changed(last));
    line = line.concat(c.repriced != null
      ? [' · ', count(c.repriced), ' of ', count(c.total), ' repriced']
      : [' · ', count(c.valued), ' of ', count(c.total), ' valued']);
    var failed = failedOf(c);
    if (failed > 0) line = line.concat([' · ', count(failed), ' failed']);
    if (c.skipped > 0) line = line.concat([' · ', count(c.skipped), ' skipped']);
    return line.concat(changed(last));
  }

  /* The time the server last read the live prices, in the reader's local time, in a span whose
     hover says the quotes run behind, then · : `prices 14:32 · `, which begins the last run's
     line while live prices are shown (spec 2026-11-27 automatic refresh, 4.6 point 12); one time
     for the page and no vendor's name (the brand book). Nothing before prices.js has loaded,
     with no live prices or before the server has read any. */
  function pricesAt() {
    var prices = P.prices;
    if (!prices || !prices.live() || prices.at() == null) return [];
    return [h('span', {
      key: 'prices', title: BEHIND
    }, 'prices ' + prices.clock(new Date(prices.at()))), ' · '];
  }

  /* The count of what the run `last` changed, · and its words in a span, where the page counted
     it for that run; else nothing. The span takes the tint's class, fb-changed, only while the
     count is fresh, so the tint plays once, as the rows land, and not again when the line is
     drawn anew (back from the company page, which draws none). The words stand until the line
     describes another run, or the page is loaded again: they are kept nowhere else (4.2). */
  function changed(last) {
    var c = state.changes;
    if (!c || c.id !== last.id) return [];
    return [' · ', h('span', {
      key: 'changes', className: c.fresh ? 'fb-changed' : null
    }, changeWords(c))];
  }

  /* The count's words (spec 2026-11-23 refresh experience, 4.2): 1,546 prices changed, 37
     values changed, both where both moved; where none did, no price changed after a price
     refresh and no figure changed after another run. */
  function changeWords(c) {
    var p = c.prices ? count(c.prices) + (c.prices === 1 ? ' price changed' : ' prices changed')
      : null;
    var v = c.values ? count(c.values) + (c.values === 1 ? ' value changed' : ' values changed')
      : null;
    if (p && v) return p + ', ' + v;
    return p || v || (c.kind === 'price' ? 'no price changed' : 'no figure changed');
  }

  /* The companies a run failed. A price refresh's calibration counts them; a full refresh's or a
     revalue's does not, so they are its refusals of the three reasons the refresh itself writes
     (refresh/run.py): a fetch that failed, one a rate limit stopped, a valuation that raised. A
     listed-only company's failed fetch is not among them: that calibration counts the company
     under listed_only alone (spec 2026-12-30 listed-only companies, 5.5). */
  function failedOf(c) {
    if (c.failed != null) return c.failed;
    return Object.keys(c.refused || {}).reduce(function (n, reason) {
      return FAILED_REASONS.some(function (head) { return reason.indexOf(head) === 0; })
        ? n + c.refused[reason] : n;
    }, 0);
  }

  /* Details ▾ beside the line of a full refresh or a revalue: in the bundle's sectioned menu (the
     Filters menu's markup), the companies a classifier check flagged; the phases in phase order,
     unclassified last, those with none left out; then, where there are any (a run stored before
     them counts none), Listed only, the companies the run listed with no method, which the
     calibration counts apart, not among the phases, and the CLI prints after them (spec
     2026-12-30 listed-only companies, 5.5): a section of its own with no head, between two rules;
     the refusals grouped by the text before their first colon, the most frequent first. A press
     outside it or Escape closes it (spec 6.3). */
  function detailsMenu(c) {
    var phaseRows = Object.keys(c.phases || {})
      .filter(function (p) { return c.phases[p] > 0; })
      .sort(function (a, b) { return phaseOrder(a) - phaseOrder(b); })
      .map(function (p) {
        return detailsRow(p, p === UNCLASSIFIED ? 'Unclassified' : phaseName(p), c.phases[p]);
      });
    var listed = c.listed_only > 0
      ? menuSection(null, detailsRow('listed only', 'Listed only', c.listed_only)) : null;
    var reasons = {};
    Object.keys(c.refused || {}).forEach(function (reason) {
      var head = reason.split(':')[0];
      reasons[head] = (reasons[head] || 0) + c.refused[reason];
    });
    var refused = Object.keys(reasons)
      .sort(function (a, b) { return reasons[b] - reasons[a] || (a < b ? -1 : a > b ? 1 : 0); });
    return h('div', { className: 'fb-screen__cols app-details' },
      h(F.Button, {
        size: 'sm', onClick: function () { state.detailsOpen = !state.detailsOpen; render(); },
        'aria-expanded': state.detailsOpen ? 'true' : 'false'
      }, 'Details ▾'),
      state.detailsOpen ? h('div', { className: 'fb-menu fb-menu--filters' },
        h('div', { className: 'fb-menu__body' },
          menuSection('FLAGGED', h('div', { className: 'body app-details__row' },
            count(c.flagged) + ' flagged by a classifier check')),
          h('hr'),
          menuSection('PHASES', phaseRows.length ? phaseRows : none()),
          h('hr'),
          listed, listed ? h('hr') : null,
          menuSection('REFUSED', refused.length ? refused.map(function (reason) {
            return detailsRow(reason, reason, reasons[reason]);
          }) : none()))) : null);
  }

  function none() { return h('div', { className: 'body app-details__row app-muted' }, 'none'); }

  /* A section of the menu: its head, then its rows; with no head (null), its rows alone. */
  function menuSection(head, rows) {
    return h('div', { className: 'fb-menu__sec' },
      head ? h('span', { className: 'fb-menu__h label' }, head) : null, rows);
  }

  /* A word and its count, the count in mono. */
  function detailsRow(key, word, n) {
    return h('div', { key: key, className: 'app-details__row' },
      h('span', { className: 'body' }, word), h('span', { className: 'figure-sm' }, count(n)));
  }

  /* A phase's place in phase order; unclassified, and any name the page does not know, last. */
  function phaseOrder(name) { return P.PHASE_NUMBER[name] || 7; }

  /* ------------------------------------------------------------------ render */

  function render() {
    var alive = state.running !== null;
    var lock = locked();
    lockPage(lock);
    /* Every panel's tables fade while a run of the whole screen is alive, but the Methodology
       view's: its examples are figures as of a named date, not the running refresh's. The
       Research tab's appendixes keep theirs (index.html): they are the records of the snapshot
       the report rests on. A run of named companies fades nothing (spec 2026-11-23 refresh
       experience, 4.1), nor a run the scheduler started, whose progress says so (`automatic`):
       under it the tables keep their ink (spec 2026-11-27 automatic refresh, 4.6 point 1). */
    var faded = alive && whole(state.running) && !state.running.automatic;
    VIEWS.forEach(function (id) {
      if (id !== 'methodology') panels[id].classList.toggle(RECOMPUTING, faded);
    });
    /* The stamp is the latest refresh's finish, whatever its status (the status line says how it
       ended; on a page of one company, only where it did not end done). While a run is alive, or
       before any refresh finished, there is none: an absent stamp, never a placeholder. */
    var ran = alive || !state.last ? null : state.last.finishedAt;
    header.render(h(F.AppHeader, {
      views: [{ id: 'screen', label: 'Screen' }, { id: 'watchlists', label: 'Watchlists' },
        { id: 'portfolio', label: 'Portfolio' },
        { id: 'statistics', label: 'Statistics' }, { id: 'methodology', label: 'Methodology' },
        { id: 'settings', label: 'Settings' },
        { id: 'inbox', label: 'Inbox', count: state.unread }],
      /* the company page is no header view: none is marked while it shows */
      view: state.tab === 'company' ? '' : state.tab,
      onViewChange: press,
      engineRanAt: ran ? P.localIso(ran) : null,
      /* the right slot: the finder (finder.js) on every view but the Screen, whose table has a
         field of its own, then the refresh controls */
      children: [
        state.tab === 'screen' ? null : h(P.finder.view, { key: 'finder' }),
        actions(alive)
      ]
    }));
    /* The status line: during a run, the run bar, or the stage word alone while the stage reports
       a total of 0 (the component draws nothing for it); else how the last refresh ended. A div,
       since the bar is a block a p cannot hold. Details ▾ stands beside the line, outside the
       status region, when the calibration has a breakdown; the run bar keeps the full width.
       A page of one company, the company page, draws neither the last refresh's line nor
       Details ▾: both describe the universe, and the header's stamp says when the engine ran (the
       founder, 2026-11-17). A run's bar and a notice still draw there, since the header has
       neither, and so does the line of a run that did not end done: the stamp is that run's
       finish too, and would read as a fresh run over figures it did not renew. The status region
       stays, empty, so a run that starts is announced from a region the page already had. A bar
       that draws nothing takes no room. The last run's line begins with the prices' time while
       live prices are shown (pricesAt), but on the company page, whose head has its own. */
    var one = state.tab === 'company';
    var quiet = one && !(state.last && state.last.status !== 'done');
    var run = alive ? runProps(state.running) : null;
    var status = run ? [run.total > 0 ? h(F.RunProgress, runProps(state.running)) : run.stage]
      : quiet ? [] : (one ? [] : pricesAt()).concat(lastLine(state.last));
    var c = !run && !one && state.last ? state.last.calibration : null;
    var details = c && c.phases ? detailsMenu(c) : null;
    var notice = state.notice;
    var bare = !status.length && !notice;
    bar.render(h('div', { className: 'app-bar' + (bare ? ' app-bar--bare' : '') },
      h('div', { className: details ? 'app-statusline' : null },
        h.apply(null, ['div', { className: 'caption app-status', role: 'status' }].concat(status)),
        details),
      notice ? h('p', {
        className: 'caption app-status' + (notice.caution ? ' app-status--caution' : '')
      }, notice.text) : null));
    layer.render(layerView(lock));
    if (state.tab === 'statistics') groupsRoot.render(groupsView());
  }

  /* -------------------------------------------------------------- the refresh layer */

  /* The refresh layer (spec 2026-11-23 refresh experience, 4.1): while the page is locked, a
     modal dialog over the whole page, the header included, labelled by its title, which names the
     run's kind. In its panel, the run bar as the status line draws it, or the stage word alone
     while the stage reports a total of 0; the sentence; the notice, where there is one; Cancel,
     which does what the header's does, disabled once asked; and Keep reading, where it stands
     (keeps). The panel itself takes the focus as the layer turns on (focusPanel), so a key pressed
     by reflex neither cancels the run nor lifts the lock; Tab reaches the buttons. Escape does
     nothing to it. Not locked, the layer is hidden from a screen reader and inert, and keeps the
     panel it last drew (lastPanel), so the scrim and the panel fade out together over 150 ms
     (index.html); before the first lock it holds none. Each lock draws a panel of its own, keyed
     by the count of locks, so the panel a lock draws mounts, and takes the focus, as it turns
     on. `inert: ''` is React 18's form for an attribute it does not know, which it writes as
     given; a later React, which knows `inert`, reads `''` as false. */
  function layerView(on) {
    if (!on) {
      return h('div', { className: 'app-layer', 'aria-hidden': 'true', inert: '' }, lastPanel);
    }
    var run = runProps(state.running);
    var keep = keeps(state.running);
    var notice = state.notice;
    lastPanel = h('div', {
      key: 'lock-' + locks, className: 'app-layer__panel', tabIndex: -1, ref: focusPanel
    },
      h('h2', { id: LAYER_TITLE, className: 'heading app-layer__title' },
        LAYER_TITLES[state.running.kind]),
      run.total > 0 ? h(F.RunProgress, run)
        : h('div', { className: 'caption app-layer__stage' }, run.stage),
      h('p', { className: 'caption app-layer__say' }, LOCKED + (keep ? KEEP : '')),
      notice ? h('p', {
        className: 'caption app-layer__notice' +
          (notice.caution ? ' app-layer__notice--caution' : '')
      }, notice.text) : null,
      h('div', { className: 'app-layer__buttons' },
        h(F.Button, {
          key: 'cancel', variant: 'quiet', size: 'sm', disabled: state.cancelAsked,
          onClick: cancel
        }, 'Cancel'),
        keep ? h(F.Button, {
          key: 'keep', variant: 'primary', size: 'sm', onClick: keepReading
        }, 'Keep reading') : null));
    return h('div', {
      className: 'app-layer is-on', role: 'dialog', 'aria-modal': 'true',
      'aria-labelledby': LAYER_TITLE
    }, lastPanel);
  }

  /* Keep reading stands on a long run, a full refresh or a revalue of the whole screen, and on
     any run while the last read of the refresh's state failed: the page cannot know then that the
     run goes on (the server restarts), and the reader is never held behind the layer (4.1). */
  function keeps(run) {
    return LONG_KINDS.indexOf(run.kind) !== -1 || state.statusFailed;
  }

  /* Keep reading lifts the lock for the run alive, on this page alone: the run goes on, and the
     page is as under a run today, the run bar in the status line, the tables faint and Cancel in
     the header. Another run the page starts locks it again, and so does a reload during this one:
     the choice is the page's own state, kept nowhere else (4.1). */
  function keepReading() {
    if (state.running) state.kept = state.running.id;
    render();
  }

  /* The panel's ref: the panel takes the focus as it is drawn, which is as the layer turns on.
     React calls it with the panel once, as the lock's panel mounts, after the layer has lost its
     inert, and with null as it goes. */
  function focusPanel(panel) {
    if (panel) panel.focus();
  }

  /* Locks the page or frees it (4.1). While it is locked, every child of the body but the layer's
     mount is inert: main.app-page and the mounts the scripts add beside it (the watchlist
     popup's, the Notes box's, the moat box's), so no pointer, key or focus reaches what is under
     the layer. It is set at each draw while locked, so a mount added under the lock is covered
     too, and taken off once as the lock lifts. As the lock turns on, the element that held the
     focus is kept (focusKept), before it turns inert and the layer's panel takes the focus; the
     page's address is kept for the lock (state.address, which fromHash puts back); the lock is
     counted, so the layer draws a panel of its own; the root's overflow is hidden, so the page
     under the layer cannot be dragged sideways where the status line's run bar is wider than a
     narrow window (B-305); and the open popups close (FairbandPage.closePopups): they would stand
     under the layer, out of reach. As the lock lifts, the root's overflow is the stylesheet's
     again, and the focus goes back to the element kept, where it is still in the document; gone,
     the focus stays where the browser puts it. */
  function lockPage(on) {
    if (on && !shut) focusKept = document.activeElement;
    if (on || shut) {
      Array.prototype.forEach.call(document.body.children, function (child) {
        if (child !== layerMount) child.inert = on;
      });
    }
    if (on && !shut) {
      state.address = address();
      locks += 1;
      document.documentElement.style.overflow = 'hidden';
      P.closePopups();
    }
    if (!on && shut) {
      document.documentElement.style.overflow = '';
      var kept = focusKept;
      focusKept = null;
      if (kept && kept !== document.body && kept.isConnected) kept.focus();
    }
    shut = on;
  }

  /* Escape does nothing while the page is locked: the layer does not close, and nothing under it
     answers. Its default is prevented before any other listener runs, so the drawer, whose
     Escape gives way to one a control has acted on (app.js), stays open (4.1). */
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && locked()) event.preventDefault();
  }, true);

  /* A refresh button's words: the full ones, and the short ones index.html shows in their place
     below 400px, where the full ones no longer fit beside the lockup (B-82). The button names
     itself in full either way. */
  function label(full, short) {
    return [
      h('span', { key: 'l', className: 'app-actions__long' }, full),
      h('span', { key: 's', className: 'app-actions__short' }, short)
    ];
  }

  /* The refresh controls in the header, small: the two refreshes while no run is alive, else one
     Cancel in their place, disabled once a cancel was asked until the run ends. Refresh prices
     leaves the header while live prices run, and stands wherever none run, before prices.js has
     loaded or answered too; Refresh all stays, wanted after a change of a universe setting (spec
     2026-11-27 automatic refresh, 4.6 point 2). */
  function actions(alive) {
    var live = !!P.prices && P.prices.live();
    var buttons = alive ? [
      h(F.Button, {
        key: 'cancel', variant: 'quiet', size: 'sm', disabled: state.cancelAsked, onClick: cancel
      }, 'Cancel')
    ] : [
      live ? null : h(F.Button, {
        key: 'price', size: 'sm', 'aria-label': 'Refresh prices',
        onClick: function () { start('price'); }
      }, label('Refresh prices', 'Prices')),
      h(F.Button, {
        key: 'full', variant: 'primary', size: 'sm', 'aria-label': 'Refresh all',
        onClick: function () { start('full'); }
      }, label('Refresh all', 'Full'))
    ];
    return h('div', { key: 'actions', className: 'app-actions' }, buttons);
  }

  /* The Statistics view: the table of the groups last loaded; while others load, it stays,
     faded. Its figures read what the Screen shows, as rows.statistics_rows counts them: the
     row's shown phase and its own value, the reviewed one where Reviewed is filled, so a group's
     count is the companies the Screen shows under the group's filter (spec 2026-11-23 refresh
     experience, 4.5), each once, through its main ticker's row (spec 2026-12-02 share classes,
     5.9). */
  function groupsView() {
    var g = state.groups;
    var picker = h('label', { className: 'label app-by' }, 'Group by ',
      h('select', { className: 'control app-select', value: state.by, onChange: groupBy },
        Object.keys(BY).map(function (by) {
          return h('option', { key: by, value: by }, BY[by]);
        })));
    var body = null;
    if (state.groupsError) body = h('p', { className: 'body app-note' }, state.groupsError);
    else if (g && g.groups.length === 0) {
      body = h('p', { className: 'body app-note' }, 'No companies to group yet. Run a refresh.');
    } else if (g) body = groupsTable(g);
    return h('div', { className: state.groupsLoading ? 'app-groups is-loading' : 'app-groups' },
      h('div', { className: 'app-groups__bar' }, picker),
      body,
      g && g.groups.length ? h('p', { className: 'caption app-muted app-groups__note' },
        'The median and the share read the value the Screen shows, the reviewed one where a ' +
        'company has it, over the companies with a value; below value is a price in its ' +
        'Below or Well below band.') : null);
  }

  /* Each group's name is a link to the page's own path, whose press stays on the page and opens
     the Screen with the group's filter alone (FairbandPage.filterScreen, app.js); a group with no
     filter, none or unclassified, names a field its rows lack and is plain text (4.5). */
  function groupsTable(g) {
    function figure(v, text) {
      return h('td', { className: 'figure fb-num' + (v == null ? ' app-muted' : '') }, text);
    }
    function name(row) {
      var word = g.by === 'phase' ? phaseName(row.name) : row.name;
      return row.filter ? h('a', {
        className: 'app-link', href: location.pathname,
        onClick: function (event) {
          event.preventDefault();
          P.working(function () { P.filterScreen(row.filter); });
        }
      }, word) : word;
    }
    return h('table', { className: 'fb-table app-groups__table' },
      h('thead', null, h('tr', null,
        h('th', { className: 'label' }, BY[g.by]),
        h('th', { className: 'label fb-num' }, 'Companies'),
        h('th', { className: 'label fb-num' }, 'Valued'),
        h('th', { className: 'label fb-num' }, 'Median price ÷ value'),
        h('th', { className: 'label fb-num' }, 'Below value'))),
      h('tbody', null, g.groups.map(function (row) {
        return h('tr', { key: row.name },
          h('td', { className: 'body' }, name(row)),
          figure(row.count, count(row.count)),
          figure(row.valued, count(row.valued)),
          figure(row.medianPriceToValue, F.formatPercent(row.medianPriceToValue)),
          figure(row.shareBelowValue, F.formatPercent(row.shareBelowValue)));
      })));
  }

  /* Details ▾ closes on a press or focus outside it and on Escape, as the screen's menus do. Each
     menu closes itself on a press or focus outside it, so opening one, by pointer or by keyboard,
     closes the others (spec 6.3). Registered once; each reads state.detailsOpen. */
  function closeDetailsOutside(event) {
    if (!state.detailsOpen) return;
    if (event.target instanceof Element && event.target.closest('.app-details')) return;
    state.detailsOpen = false;
    render();
  }
  document.addEventListener('pointerdown', closeDetailsOutside);
  document.addEventListener('focusin', closeDetailsOutside);
  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape' || !state.detailsOpen) return;
    state.detailsOpen = false;
    render();
  });

  /* What the later views use: show opens a view; each view registers its loader in onShow, and
     onShow[tab]() runs each time that view opens; a view may register in onLeave a hook that
     onLeave[tab]() runs as another view opens in its place (the company page's, which tells its
     tabs, company.js); section is the Methodology section a hash
     named; company is the company, the tab and the id the company page shows,
     { symbol, tab, id }, the id null but on a report of the Research tab and on a word of the
     Investor relations tab; listId is the list's id the address names, a number or null, which
     the watchlist page sets too as the reader chooses a list; inboxTab is the Inbox view's tab
     the address names, 'messages' or 'queue'; portfolioTab is the Portfolio view's,
     'holdings' or 'transactions'; running() is true
     while a refresh runs, and runningKind() is its kind, or null (spec 2026-11-27 automatic
     refresh, 4.6 point 15); fmpKey() is whether the server holds an FMP key, as the last answer
     of the refresh's state said, true before any answer (the same point); followRefresh(id)
     follows a refresh another view started (the Settings view's revalue) as the header follows
     its own: the run bar while it runs, the rows loaded again when it ends; `id`, the run its
     answer gave, is the page's own, which locks the page
     where it is a run of the whole screen, and with none, after a 409, the run is followed with no
     lock (4.1); countInbox(items) hands the header the Inbox view's own read, which goes to
     messages.js as the header's own reads do, so its count of the unread messages follows; the
     Inbox view sets onInbox(items), which each of the header's own reads calls; onPrices(),
     which prices.js calls after each answer of the live prices, the header and the status line
     drawn again (spec 2026-11-27 automatic refresh, 4.6 points 2 and 12);
     onChanged({ prices, values }), which the screen's reload calls as the rows a run's end read
     land, marked, keeps their count for the status line where the run followed was a run of the
     whole screen that ended done, fresh for MARK_MS, as the rows' marks are, then drawn once more
     without its tint (spec 2026-11-23 refresh experience, 4.2). */
  P.show = show;
  P.onShow = {};
  P.onLeave = {};
  P.listId = null;
  P.inboxTab = 'messages';
  P.portfolioTab = 'holdings';
  P.section = null;
  P.company = null;
  P.running = function () { return state.running !== null; };
  P.runningKind = runningKind;
  P.fmpKey = function () { return state.fmpKey; };
  P.followRefresh = function (id) {
    started = true;
    if (id != null) keepMine(id);
    poll();
  };
  P.countInbox = inboxRead;
  /* Each answer of the live prices (prices.js) draws the header and the status line again: the
     prices' time and Refresh prices follow it (spec 2026-11-27 automatic refresh, 4.6 points 2
     and 12). */
  P.onPrices = render;
  P.onChanged = function (counts) {
    var ended = state.ended;
    if (!ended || ended.status !== 'done') return;
    var changes = {
      id: ended.id, kind: ended.kind, prices: counts.prices, values: counts.values, fresh: true
    };
    state.changes = changes;
    clearTimeout(freshTimer);
    freshTimer = setTimeout(function () {
      freshTimer = null;
      changes.fresh = false;
      render();
    }, P.MARK_MS);
    render();
  };

  /* A change of the address (a link, the finder, a notification, the browser's Back and
     Forward) opens its view with the loading bar's element shown first (FairbandPage.working):
     Back from a company's page to the Screen reads nothing and held the page 0.5 seconds. */
  window.addEventListener('hashchange', function () { P.working(fromHash); });
  /* The first view opens once the page's later scripts have run and registered their loaders,
     with no wait for a frame: no press asked for it, and the page's first reads show the bar. */
  document.addEventListener('DOMContentLoaded', fromHash);

  render();
  poll(true);
  pollInbox();
})();
