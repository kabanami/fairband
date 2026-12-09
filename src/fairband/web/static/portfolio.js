/* The Portfolio view (spec 2026-12-09 portfolio, 10.1, 10.3 and 10.5), loaded after
   watchlists.js. On its Holdings tab the Screen's own table and drawer (app.js) draw the owner's
   holdings in the Screen's panel under this view's own, one row a holding, and this script says
   which rows they are (held). A holding's row is its company's Screen row, the live prices the
   page lays on it included, with the holding's shares, average cost and cost basis from the
   server over it, and the four figures of a price computed here at the row's own price (9, "Two
   places compute the price figures"), so they follow a live price in the draw that moves the
   Price cell. A holding whose company left the Screen has a row of its own from the server's
   answer, its stored price drawn as old, and stands last whatever the sort (10.5). The page
   sorts the holdings itself, every column by the figure the Screen's sort reads for it (the
   portfolio plan's ruling 2). The view reads /api/portfolio as it opens, as its tab turns and at
   a run's end while it shows (controls.js), keeps the answer and draws the table again. */
(function () {
  'use strict';

  var P = FairbandPage;
  /* The agent's stance words in the order the server sorts the Stance column by (the policy's
     stance_words; web/rows.py, sort_rows): a word outside them after them. */
  var STANCES = ['buy', 'hold', 'trim', 'avoid'];

  var state = {
    book: null, /* the last answer of /api/portfolio, { holdings, totals, transactions }, or null */
    /* the sentence of the last read where it failed, which the view's head shows (10.2), or
       null */
    error: null
  };
  var latest = 0;

  /* ------------------------------------------------------------------ the rows */

  /* One row a holding of `book`, an answer of /api/portfolio, in the book's order: the holding's
     row among `rows`, the Screen's rows the page holds, found by ticker, with the holding's
     shares, average cost (cost) and cost basis over it, and where that row has no price above
     zero, the stored price and its date from the holding in its place (the plan's ruling 12);
     where the Screen has no row, the ticker, no name, the stored price and its date from the
     holding, offScreen (10.5). Then on each, at
     its row's price (9): the market value, shares × price, none without a price above zero; the
     gain, the market value less the cost basis, and its share of the cost basis, none where that
     basis is zero or less; and the weight, the market value over the total value, the market
     values with the book's cash, none where that total is zero or less. Pure: every row is a
     copy. */
  function rowsOf(book, rows) {
    var screen = Object.create(null);
    rows.forEach(function (r) { screen[r.ticker] = r; });
    var held = book.holdings.map(function (holding) {
      var found = screen[holding.ticker] || {
        ticker: holding.ticker, name: '', price: holding.price, priceDate: holding.priceDate,
        offScreen: true
      };
      var row = Object.assign({}, found, {
        shares: holding.shares, cost: holding.cost, costBasis: holding.costBasis
      });
      if (!(row.price > 0)) {
        row.price = holding.price;
        row.priceDate = holding.priceDate;
      }
      row.marketValue = row.price > 0 ? row.shares * row.price : null;
      return row;
    });
    var total = held.reduce(function (sum, r) { return sum + (r.marketValue || 0); },
      book.totals.cash);
    held.forEach(function (r) {
      var valued = r.marketValue != null;
      r.gainValue = valued ? r.marketValue - r.costBasis : null;
      r.gain = valued && r.costBasis > 0 ? r.gainValue / r.costBasis : null;
      r.weight = valued && total > 0 ? r.marketValue / total : null;
    });
    return held;
  }

  /* `rows` in `sort`'s order, the page's for every column (the portfolio plan's ruling 2), on the
     rule of the server's sort_rows and app.js's liveOrder: by the figure the Screen's sort reads
     for the column (figure), compared as the server compares it (compare), a row with none last
     either way, equal figures by ticker; then the holdings whose company left the Screen, by
     ticker, whatever the sort (10.5). Pure: the order is a copy. */
  function order(rows, sort) {
    var key = P.SORT_KEYS[sort.column] || sort.column;
    var down = sort.direction === 'desc';
    var on = rows.filter(function (r) { return !r.offScreen; });
    var off = rows.filter(function (r) { return r.offScreen; });
    return on.sort(function (a, b) {
      var x = figure(a, key);
      var y = figure(b, key);
      if (x == null || y == null) {
        if (x == null && y == null) return byTicker(a, b);
        return x == null ? 1 : -1;
      }
      var by = compare(x, y);
      if (by !== 0) return down ? -by : by;
      return byTicker(a, b);
    }).concat(off.sort(byTicker));
  }

  /* What `row` sorts by under the key `key`: the agent's stance by its word's place among
     STANCES, a word outside them after them; every other key by its value, the watchlists by the
     list of their ids, an empty list a figure. Null where the row has none. */
  function figure(row, key) {
    var value = row[key];
    if (value == null) return null;
    if (key === 'agentStance') {
      var at = STANCES.indexOf(value);
      return at === -1 ? STANCES.length : at;
    }
    return value;
  }

  /* Two figures' order, -1, 0 or 1, as the server's sort_rows compares them: two lists (the
     watchlists' ids) element by element, the first differing element deciding and a list that is
     the start of the other first, as Python compares lists, so a Screen column orders the same
     companies alike on both views (10.3); strings and numbers by < and >. */
  function compare(x, y) {
    if (Array.isArray(x)) {
      for (var i = 0; i < x.length && i < y.length; i++) {
        if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1;
      }
      return x.length < y.length ? -1 : x.length > y.length ? 1 : 0;
    }
    return x < y ? -1 : x > y ? 1 : 0;
  }

  /* Two rows in the order of their tickers, compared as plain strings, as the server's are. */
  function byTicker(a, b) {
    return a.ticker < b.ticker ? -1 : a.ticker > b.ticker ? 1 : 0;
  }

  /* The view of `book` on `rows`, the Screen's: its holdings' rows (rowsOf), in `sort`'s order,
     the row whose ticker is `pointed` marked pointed, as the row under the pointer is (10.4). */
  function view(book, rows, sort, pointed) {
    var ordered = order(rowsOf(book, rows), sort);
    ordered.forEach(function (r) { if (r.ticker === pointed) r.pointed = true; });
    return { rows: ordered };
  }

  /* The rows the table draws on the Holdings tab (app.js, tableRows): the view's, on the book
     last read and `rows`, the Screen's rows the page holds; null while either is out. */
  function held(rows, sort, pointed) {
    if (!state.book || !rows) return null;
    return view(state.book, rows, sort, pointed).rows;
  }

  /* ------------------------------------------------------------------ the read */

  /* The portfolio read again; only the newest read lands. Its answer is kept as the book and the
     table drawn again; a read that fails keeps its sentence, which the head shows, and the book
     last read. */
  function load() {
    var request = ++latest;
    P.getJson('/api/portfolio')
      .then(function (book) {
        if (request !== latest) return;
        state.book = book;
        state.error = null;
        P.redraw();
      })
      .catch(function (err) {
        if (request !== latest) return;
        state.error = 'The portfolio did not load: ' + err.message +
          '. Reload the page to try again.';
        P.redraw();
      });
  }

  /* The view reads the portfolio each time it opens and as its tab turns (controls.js, show),
     and at a run's end while it shows (followRuns). The rows of a holding, their order, the
     view and the read are here for the table (held) and the tests. */
  P.onShow.portfolio = load;
  P.portfolio = { rowsOf: rowsOf, order: order, held: held, view: view, load: load };
})();
