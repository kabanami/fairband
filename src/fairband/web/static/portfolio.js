/* The Portfolio view (spec 2026-12-09 portfolio, 10.1 to 10.5 and 11.2), loaded after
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
   a run's end while it shows (controls.js), keeps the answer and draws the table again.
   The view's own panel holds the head (10.2): six figures from the same rows the table draws, so
   they follow a live price in the same draw, and the button that records a transaction; the
   strip of the holdings and cash under them (10.4); then the two tabs, Holdings and
   Transactions; and on the Transactions tab the list of transactions (11.2), read from
   /api/portfolio/transactions, in the table's place, each row with Reverse, which confirms in a
   dialog and writes the reversal. The panel draws after each draw of the screen (P.onRender). */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var P = FairbandPage;
  /* The agent's stance words in the order the server sorts the Stance column by (the policy's
     stance_words; web/rows.py, sort_rows): a word outside them after them. */
  var STANCES = ['buy', 'hold', 'trim', 'avoid'];
  /* The view's two tabs, each its word in the address and its name (10.1). */
  var TABS = [['holdings', 'Holdings'], ['transactions', 'Transactions']];
  /* A transaction's kind as the list names it (11.2). */
  var KINDS = {
    opening: 'Opening', buy: 'Buy', sell: 'Sell', dividend: 'Dividend', deposit: 'Deposit',
    withdrawal: 'Withdrawal'
  };
  /* The list's heads, then a last column with no head for Reverse; the figures' at the right. */
  var HEADS = ['Date', 'Kind', 'Ticker', 'Shares', 'Price', 'Fee', 'Cash', 'Realised gain', 'Note'];
  var FIGURES = ['Shares', 'Price', 'Fee', 'Cash', 'Realised gain'];
  /* The fields of a row that Reverse's dialog shows, in its order (11.2). */
  var SHOWN = ['date', 'kind', 'ticker', 'shares', 'price', 'fee', 'amount'];

  var panel = document.getElementById('portfolio');
  var root = ReactDOM.createRoot(panel);
  var state = {
    book: null, /* the last answer of /api/portfolio, { holdings, totals, transactions }, or null */
    /* the sentence of the last read where it failed, which the view's head shows (10.2), or
       null */
    error: null,
    /* the lines of the last answer of /api/portfolio/transactions, newest first, or null */
    lines: null,
    listError: null, /* the sentence of the last read of the list where it failed, or null */
    reversing: null, /* { line, key } while Reverse's dialog is open */
    pending: false, /* a reversal in flight: no other starts until it ends */
    refused: null, /* a refused reversal's sentence, under the list, or null */
    focus: null /* a selector in the view that takes focus once the view has drawn */
  };
  var latest = 0;
  var latestList = 0;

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

  /* ---------------------------------------------------------------- the figures */

  /* The portfolio's figures (9) on `rows`, the holdings' rows rowsOf gives, and `cash`, the
     book's: holdings, the sum of the market values; totalValue, holdings and cash; costBasis, the
     sum of the cost bases; gainValue, holdings less costBasis, and gain, its share of costBasis,
     none where that is zero or less; dayValue, the sum over the rows with a day change of
     shares × (price − the previous close, price ÷ (1 + dayChange ÷ 100)), and day, its share of
     totalValue less dayValue, none where that is zero or less. A row with no market value adds
     its cost basis alone. A day change of −100 or below adds nothing to the day, as no day change
     adds nothing: its previous close divides by zero (the controller's ruling R9). */
  function totals(rows, cash) {
    var holdings = 0;
    var basis = 0;
    var day = 0;
    rows.forEach(function (r) {
      basis += r.costBasis || 0;
      if (r.marketValue == null) return;
      holdings += r.marketValue;
      if (r.dayChange != null && r.dayChange > -100) {
        day += r.shares * (r.price - r.price / (1 + r.dayChange / 100));
      }
    });
    var total = holdings + cash;
    var gain = holdings - basis;
    return {
      totalValue: total, holdings: holdings, cash: cash, costBasis: basis,
      gainValue: gain, gain: basis > 0 ? gain / basis : null,
      dayValue: day, day: total - day > 0 ? day / (total - day) : null
    };
  }

  /* The strip's parts (10.4) of `rows`, the holdings' rows, at `t`, their totals: the holdings
     with a market value, largest first, equal values by ticker, then cash where it is above zero;
     none where no holding has a market value, and the strip is not drawn. Each part's share is of
     the total value, or, with cash at zero or below, of the holdings, so the parts fill the line,
     and its hover names that whole. A part is { id, share, words, className, title } (part). */
  function parts(rows, t) {
    var held = rows.filter(function (r) { return r.marketValue > 0; });
    if (!held.length) return [];
    var cash = t.cash > 0;
    var base = cash ? t.totalValue : t.holdings;
    var whole = cash ? 'the portfolio' : 'the holdings';
    var list = held.sort(function (a, b) {
      return b.marketValue - a.marketValue || byTicker(a, b);
    }).map(function (r) {
      return part(r.ticker, r.ticker, r.marketValue / base, r.marketValue,
        r.gainValue < 0 ? ' app-pf-seg--loss' : '', whole,
        ', gain ' + F.formatSignedPercent(r.gain));
    });
    if (cash) {
      list.push(part('cash', 'Cash', t.cash / base, t.cash, ' app-pf-seg--cash', whole, ''));
    }
    return list;
  }

  /* A part of the strip: `id`, its holding's ticker or 'cash'; `share`; its words, its name and
     its share at 5.5% or more, its name alone at 3% or more, none under; its class, app-pf-seg
     with `tone` (a loss, cash or none) and --bare under 3%; its hover, its name, its value, its
     share of `whole`, the portfolio or the holdings, and `gain`, a holding's gain in percent. */
  function part(id, name, share, value, tone, whole, gain) {
    var shown = F.formatPercent(share);
    return {
      id: id, share: share,
      words: share >= 0.055 ? [name, shown] : share >= 0.03 ? [name] : [],
      className: 'app-pf-seg' + tone + (share < 0.03 ? ' app-pf-seg--bare' : ''),
      title: name + ': ' + F.formatWholeMoney(value) + ', ' + shown + ' of ' + whole + gain
    };
  }

  /* The head's six figures (10.2) at `t`, the totals, each [label, figure, sub, tone]: money in
     whole dollars; Holdings' and Cash's sub their share of the total value, none where that is
     zero or less; the day's percent to two decimals with its sign; the gain's percent with its
     sign. The tone is the Day's alone, as the Screen's Day column's: 'up', 'down', or 'flat'
     where its percent reads 0.00, or, with no percent, where its dollars read $0. The gain has
     its sign and no tone: it is in ink. */
  function facts(t) {
    function share(v) { return t.totalValue > 0 ? F.formatPercent(v / t.totalValue) : null; }
    var percent = t.day == null ? null : Math.abs(t.day * 100).toFixed(2);
    var flat = percent == null ? Math.round(Math.abs(t.dayValue)) === 0 : percent === '0.00';
    var tone = flat ? 'flat' : (percent == null ? t.dayValue : t.day) > 0 ? 'up' : 'down';
    return [
      ['Total value', F.formatWholeMoney(t.totalValue), null, null],
      ['Holdings', F.formatWholeMoney(t.holdings), share(t.holdings), null],
      ['Cash', F.formatWholeMoney(t.cash), share(t.cash), null],
      ['Day', F.formatSignedWholeMoney(t.dayValue),
        percent == null ? null : { up: '+', down: '−', flat: '' }[tone] + percent + '%', tone],
      ['Cost basis', F.formatWholeMoney(t.costBasis), null, null],
      ['Gain', F.formatSignedWholeMoney(t.gainValue),
        t.gain == null ? null : F.formatSignedPercent(t.gain), null]
    ];
  }

  /* The view of `book` on `rows`, the Screen's: its holdings' rows (rowsOf), in `sort`'s order,
     the row whose ticker is `pointed` marked pointed, as the row under the pointer is (10.4); the
     totals of those rows and the strip's parts, so the table, the head and the strip follow a
     live price in one draw. */
  function view(book, rows, sort, pointed) {
    var held = rowsOf(book, rows);
    var t = totals(held, book.totals.cash);
    var ordered = order(held, sort);
    ordered.forEach(function (r) { if (r.ticker === pointed) r.pointed = true; });
    return { rows: ordered, totals: t, parts: parts(held, t) };
  }

  /* The rows the table draws on the Holdings tab (app.js, tableRows): the view's, on the book
     last read and `rows`, the Screen's rows the page holds; null while either is out. */
  function held(rows, sort, pointed) {
    if (!state.book || !rows) return null;
    return view(state.book, rows, sort, pointed).rows;
  }

  /* ------------------------------------------------------------------ the list */

  /* A line's cells in the list (11.2), as text: a row's date; its kind; its ticker, an em dash
     for cash; its shares; its price and its fee as entered, with their cents and up to four
     decimals; its effect on cash and a sale's realised gain, signed with their cents; its note;
     and Reverse, or, reversed, the date of its reversal. An em dash for a figure it has none of.
     A split's line: its date, no kind, its ticker and its one sentence, which spans the columns
     from Shares to Note. */
  function cells(line) {
    var day = F.formatDate(line.date);
    if (line.kind === 'split') {
      return [day, '', line.ticker, line.words + ': ' + F.formatShares(line.before) +
        ' shares become ' + F.formatShares(line.after)];
    }
    return [
      day, KINDS[line.kind] || line.kind, line.ticker || '—', F.formatShares(line.shares),
      entered(line.price), entered(line.fee), signedCents(line.cash), signedCents(line.realised),
      line.note || '', line.reversedOn ? 'reversed ' + F.formatDate(line.reversedOn) : 'Reverse'
    ];
  }

  /* A price or a fee as entered: its cents and up to four decimals, grouped, $1,480.00,
     $151.2345; an em dash for none. */
  function entered(v) {
    if (v == null) return '—';
    var shown = Math.abs(v).toFixed(4).replace(/(\.\d{2}\d*?)0+$/, '$1');
    return (v < 0 ? '−$' : '$') + grouped(shown);
  }

  /* An effect on cash or a realised gain: signed with its cents, grouped, +$24,999.00,
     −$14,401.00, $0.00 for anything that reads 0.00; an em dash for none. */
  function signedCents(v) {
    if (v == null) return '—';
    var shown = Math.abs(v).toFixed(2);
    return (shown === '0.00' ? '$' : v > 0 ? '+$' : '−$') + grouped(shown);
  }

  /* A figure's text with its whole part grouped in threes. */
  function grouped(text) {
    var at = text.split('.');
    return at[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (at.length > 1 ? '.' + at[1] : '');
  }

  /* ------------------------------------------------------------------ the reads */

  /* The portfolio read again, and on the Transactions tab the list; only the newest read lands.
     Its answer is kept as the book and the table drawn again; a read that fails keeps its
     sentence, which the head shows, and the book last read. */
  function load() {
    var request = ++latest;
    if (P.portfolioTab === 'transactions') loadList();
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

  /* The list of transactions read again; only the newest read lands, and the panel draws. A read
     that fails keeps its sentence, shown in the list's place, and the lines last read. */
  function loadList() {
    var request = ++latestList;
    P.getJson('/api/portfolio/transactions')
      .then(function (body) {
        if (request !== latestList) return;
        state.lines = body.lines;
        state.listError = null;
        draw();
      })
      .catch(function (err) {
        if (request !== latestList) return;
        state.listError = 'The transactions did not load: ' + err.message +
          '. Reload the page to try again.';
        draw();
      });
  }

  /* A portfolio a write answered (Reverse here, Record a transaction in portfolio_form.js) as
     the book, over any read of it still out; the list read again on the Transactions tab; and
     the page drawn again, the table with it (the controller's ruling R4). */
  function keep(book) {
    latest++;
    state.book = book;
    state.error = null;
    if (P.portfolioTab === 'transactions') loadList();
    P.redraw();
  }

  /* ------------------------------------------------------------------ Reverse */

  /* Reverse's dialog opens on `line`, unless a reversal is in flight; its request's key is made
     as it opens and kept until it closes, so a Confirm pressed again sends the same key. Focus
     goes to its Cancel. */
  function ask(line) {
    if (state.pending) return;
    state.reversing = {
      line: line,
      key: 'pf-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 10)
    };
    state.focus = '.app-dialog .fb-btn--quiet';
    draw();
  }

  /* Escape, a press beside the dialog or Cancel closes it while no reversal is in flight, and
     focus goes back to its row's Reverse. */
  function cancel() {
    if (!state.reversing || state.pending) return;
    state.focus = '.app-pf__list tr[data-id="' + state.reversing.line.id + '"] .app-pf__reverse';
    state.reversing = null;
    draw();
  }

  /* Confirm: one write at a time, the dialog reading confirming meanwhile. The dialog closes as
     the write ends, taken or refused, and focus goes to the tab shown. Taken, the answer's
     portfolio is the book and the list is read again (keep); refused, its sentence stands under
     the list, led by Not reversed, and the book and the list are read again (load). */
  function reverse() {
    var made = state.reversing;
    if (!made || state.pending) return;
    state.pending = true;
    state.refused = null;
    draw();
    P.api.post('/api/portfolio/transactions/' + made.line.id + '/reversal', { key: made.key })
      .then(function (r) {
        var refused = P.refusal('Not reversed', r);
        return { error: refused, book: refused || !r.body ? null : r.body.portfolio };
      }, function (err) {
        return { error: 'Not reversed: ' + err.message + '.', book: null };
      })
      .then(function (done) {
        state.pending = false;
        state.reversing = null;
        state.refused = done.error;
        state.focus = '.app-pf__tab[aria-selected="true"]';
        if (done.book) {
          keep(done.book);
          return;
        }
        draw();
        load();
      });
  }

  /* Reverse's dialog over the page (the plan's ruling 14): its payload the row's date, kind,
     ticker, shares, price, fee and amount, those it has. Escape and a press beside it close it,
     and Escape is the dialog's alone, while it confirms too, so an open drawer under it stays
     (app.js). */
  function dialog(made) {
    var line = made.line;
    return h('div', {
      className: 'app-dialog',
      onPointerDown: function (event) {
        if (event.target === event.currentTarget) cancel();
      },
      onKeyDown: function (event) {
        if (event.key !== 'Escape') return;
        event.preventDefault();
        cancel();
      }
    },
      h(F.ConfirmDialog, {
        title: 'Reverse this transaction',
        note: 'The transaction stays in the list, marked reversed, and leaves every figure.',
        payload: SHOWN.filter(function (k) { return line[k] != null; })
          .map(function (k) { return [k, line[k]]; }),
        state: state.pending ? 'confirming' : 'open',
        onConfirm: reverse,
        onCancel: cancel
      }));
  }

  /* ------------------------------------------------------------------ the view */

  /* One of the head's figures, `f` as facts gives it: its label over its figure, the first in
     figure-lg, with its sub after it and its tone's colour. */
  function fact(f, first) {
    return h('div', { key: f[0], className: 'app-pf__fact' },
      h('dt', { className: 'label' }, f[0]),
      h('dd', { className: (first ? 'figure-lg' : 'figure') + (f[3] ? ' app-pf__' + f[3] : '') },
        f[1], f[2] ? h('span', { className: 'app-pf__sub' }, f[2]) : null));
  }

  /* The head of `book` (10.2): with no transaction in force, the one sentence and the button;
     else, once `v`, the view's figures on the Screen's rows, is in, the six figures, the button
     at the row's end, and the strip under them where a holding has a value. The button opens the
     form (portfolio_form.js) on Opening positions while the portfolio holds no transaction, else
     on Buy (the controller's ruling R4); until that script is loaded it does nothing. */
  function head(book, v) {
    var button = h('div', { className: 'app-pf__actions' },
      h(F.Button, {
        variant: 'primary', size: 'sm', className: 'app-pf__record',
        onClick: function () {
          if (P.portfolioForm) P.portfolioForm.open(book.transactions === 0 ? 'opening' : 'buy');
        }
      }, 'Record a transaction'));
    if (book.transactions === 0) {
      return h('div', { className: 'app-pf' },
        h('p', { className: 'body app-note' },
          'No transaction yet. Record your opening positions to start.'),
        button);
    }
    if (!v) return null;
    return h(React.Fragment, null,
      h('div', { className: 'app-pf' },
        h('dl', { className: 'app-pf__facts' },
          facts(v.totals).map(function (f, i) { return fact(f, i === 0); })),
        button),
      v.parts.length ? strip(v.parts) : null);
  }

  /* The strip (10.4), one part a holding and one for cash, each as wide as its share; with no
     cash part, the holdings alone, each a share of the holdings, as its label says. The
     pointer on a part points its holding (FairbandPage.point), whose row the table marks, and
     leaving it points none; while one is pointed, by a part or by a row under the pointer
     (FairbandPage.pointed), every other part is dimmed, at once. */
  function strip(list) {
    var pointed = P.pointed();
    var cash = list.some(function (p) { return p.id === 'cash'; });
    return h('div', {
      className: 'app-pf-strip', role: 'img',
      'aria-label': cash ? 'The portfolio by holding, cash included'
        : 'The portfolio by holding, as shares of the holdings'
    }, list.map(function (p) {
      return h('div', {
        key: p.id, title: p.title,
        className: p.className + (pointed != null && pointed !== p.id ? ' is-dim' : ''),
        style: { flex: p.share + ' 1 0' },
        onMouseEnter: function () { P.point(p.id); },
        onMouseLeave: function () { P.point(null); }
      }, p.words[0] || null,
        p.words[1] ? h('span', { className: 'app-pf-seg__p' }, p.words[1]) : null);
    }));
  }

  /* The view's two tabs (10.1), in the look of the Inbox's: Holdings, at #portfolio, and
     Transactions, at #portfolio/transactions, `tab` the one selected, each opening through
     FairbandPage.show, which writes its address (controls.js). */
  function tabs(tab) {
    return h('div', { className: 'app-pf__tabs', role: 'tablist', 'aria-label': 'Portfolio' },
      TABS.map(function (t) {
        return h('button', {
          key: t[0], type: 'button', role: 'tab', className: 'control app-pf__tab',
          'aria-selected': t[0] === tab ? 'true' : 'false',
          onClick: function () { P.show('portfolio', t[0]); }
        }, t[1]);
      }));
  }

  /* A line's row (cells): the ticker a link to the company page, as the Inbox's is; a reversed
     row in ink-faint with the date of its reversal and no button; a split's sentence one cell
     over the columns from Shares to Note, with no button. */
  function lineRow(line) {
    var c = cells(line);
    var ticker = line.ticker ? h('a', {
      className: 'ticker app-link app-pf__ticker', href: P.companyHref({ ticker: line.ticker })
    }, c[2]) : c[2];
    if (line.kind === 'split') {
      return h('tr', { key: 'split ' + line.ticker + ' ' + line.date },
        h('td', { className: 'figure' }, c[0]), h('td', null), h('td', null, ticker),
        h('td', { className: 'body', colSpan: 6 }, c[3]), h('td', null));
    }
    return h('tr', {
      key: line.id, 'data-id': line.id, className: line.reversedOn ? 'app-pf__reversed' : null
    },
      h('td', { className: 'figure' }, c[0]),
      h('td', { className: 'body' }, c[1]),
      h('td', null, ticker),
      c.slice(3, 8).map(function (text, i) {
        return h('td', { key: i, className: 'figure fb-num' }, text);
      }),
      h('td', { className: 'body' }, c[8]),
      h('td', { className: 'caption' }, line.reversedOn ? c[9] : h(F.Button, {
        size: 'sm', variant: 'quiet', className: 'app-pf__reverse',
        onClick: function () { ask(line); }
      }, 'Reverse')));
  }

  /* The list of transactions (11.2), on the Transactions tab in the table's place: a plain table
     as the Inbox's, newest first as the server answers, or with no line one sentence; a failed
     read's sentence in its place; a refused reversal's sentence under it, in caution. Nothing
     draws before the first read lands. */
  function list() {
    var lines = state.lines;
    return h('div', { className: 'app-pf__list' },
      state.listError ? h('p', { className: 'body app-note' }, state.listError) : null,
      lines && lines.length === 0 ? h('p', { className: 'body app-note' }, 'No transaction yet.')
        : null,
      lines && lines.length ? h('table', { className: 'fb-table' },
        h('thead', null, h('tr', null,
          HEADS.map(function (head) {
            return h('th', {
              key: head, className: FIGURES.indexOf(head) === -1 ? 'label' : 'label fb-num'
            }, head);
          }),
          h('th', { key: 'reverse' }))),
        h('tbody', null, lines.map(lineRow))) : null,
      state.refused ? h('p', { className: 'caption app-pf__error' }, state.refused) : null);
  }

  /* The panel: the head, a failed read's sentence, the tabs, and on the Transactions tab the
     list; Reverse's dialog over the page while it is open, and last Record a transaction's
     (portfolio_form.js, the controller's ruling R15). Nothing draws before the book or its
     failure is in. The head's figures are the view's on the book and the Screen's rows the page
     holds, at their live prices, and wait for both. */
  function View() {
    /* Focus moves where the last change asked, once the view has drawn. */
    React.useEffect(function () {
      if (!state.focus) return;
      var el = panel.querySelector(state.focus);
      state.focus = null;
      if (el) el.focus();
    });
    var book = state.book;
    if (!book && !state.error) return null;
    var rows = P.rows();
    var held = book && rows ? rowsOf(book, rows) : null;
    var t = held ? totals(held, book.totals.cash) : null;
    var tab = P.portfolioTab === 'transactions' ? 'transactions' : 'holdings';
    return h(React.Fragment, null,
      book ? head(book, t ? { totals: t, parts: parts(held, t) } : null) : null,
      state.error ? h('p', { className: 'body app-note' }, state.error) : null,
      tabs(tab),
      tab === 'transactions' ? list() : null,
      state.reversing ? dialog(state.reversing) : null,
      P.portfolioForm ? P.portfolioForm.view() : null);
  }

  /* The panel drawn while it shows, its class app-pf--list on the Transactions tab, where it
     fills the page and scrolls with the list (the portfolio plan's ruling 4). */
  function draw() {
    if (panel.hidden) return;
    panel.classList.toggle('app-pf--list', P.portfolioTab === 'transactions');
    root.render(h(View));
  }

  /* The view reads the portfolio each time it opens and as its tab turns (controls.js, show),
     and at a run's end while it shows (followRuns), and draws at once on the tab the address
     names with what it holds. It points no holding as it shows: a row that left under the
     pointer, a ticker's link followed, gave no leave, and would stay marked. The rows of a
     holding, their order, the figures, the view, the list's cells and the reads are here for the
     table (held), Record a transaction (held, keep and draw, by which it draws its dialog in this
     panel) and the tests. */
  P.onShow.portfolio = function () {
    P.point(null);
    load();
    draw();
  };
  P.portfolio = {
    rowsOf: rowsOf, order: order, held: held, view: view, load: load, keep: keep,
    totals: totals, parts: parts, facts: facts, cells: cells, draw: draw
  };

  /* The panel draws again after each draw of the screen, so the head follows the rows, the
     live prices and the row under the pointer; the Watchlists view's redraw, set before this
     script, still runs, and the company page's, set after it, runs it first. */
  var before = P.onRender;
  P.onRender = function () {
    if (before) before();
    draw();
  };
})();
