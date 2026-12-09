/* Record a transaction (spec 2026-12-09 portfolio, 11.1), loaded after portfolio.js: a dialog
   over the page in two steps. The form first: rows of a label and a field, as the Settings
   page's, the kind a select and the rows under it the kind's own; the ticker's field lists up to
   eight matches under it, by the header's finder's own matching (finder.js), from the Screen's
   rows, or for a sale and a dividend from the holdings'; Opening positions takes a block of
   lines, a holding a line, as a spreadsheet or a broker gives it (parse). Continue sends
   nothing: it shows the design system's ConfirmDialog in the form's place, with the transaction
   as the server will store it (the plan's ruling 14), and makes the request's key, kept until
   the dialog closes, so a Confirm pressed again sends the same key and the server records the
   request once (8.6, "One request is one write"). Confirm posts it, one write at a time; a
   refusal shows the form again with what was typed and the sentence under it; a write whose
   answer did not come keeps the confirmation and its key (the controller's ruling R16), and
   then the request is sent again as it is or not at all: Cancel closes the dialog and the view
   reads the portfolio again (ruling R17); a write taken closes the dialog and hands the
   answer's portfolio to the view (FairbandPage.portfolio keep). The panel has one React root,
   portfolio.js's, whose view draws this dialog last (view) and which this script draws through
   (the controller's ruling R15). The parse, the rows of each kind, the request, the payload,
   the dates, the answer's outcome, what Cancel does and what the button does are pure functions
   on FairbandPage.portfolioForm for the tests, which read them in node. */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var P = FairbandPage;

  /* The six kinds, in the select's order, each its value and its word. */
  var KINDS = [['buy', 'Buy'], ['sell', 'Sell'], ['dividend', 'Dividend'], ['deposit', 'Deposit'],
    ['withdrawal', 'Withdrawal'], ['opening', 'Opening positions']];
  /* The rows under Kind for each kind, in the form's order (11.1). */
  var TRADE = ['ticker', 'shares', 'price', 'fee', 'date', 'note'];
  var CASH = ['amount', 'date', 'note'];
  var FIELDS = {
    buy: TRADE, sell: TRADE, dividend: ['ticker', 'amount', 'date', 'note'], deposit: CASH,
    withdrawal: CASH, opening: ['holdings', 'cash', 'date']
  };
  /* Each row's label, and the hint under the field of those that have one. */
  var LABELS = {
    ticker: 'Ticker', shares: 'Shares', price: 'Price', fee: 'Fee', amount: 'Amount',
    date: 'Date', note: 'Note', holdings: 'Holdings', cash: 'Cash'
  };
  var HINTS = {
    price: 'a share', fee: 'optional', note: 'optional', cash: 'optional',
    holdings: 'one line a holding: ticker, shares, average cost'
  };
  /* The fields that hold a number: a decimal keyboard, and `$`, `,` and spaces taken out. */
  var NUMBERS = ['shares', 'price', 'fee', 'amount', 'cash'];
  /* A row's fields in the order the confirmation shows them. */
  var SHOWN = ['ticker', 'shares', 'price', 'fee', 'amount', 'date', 'note'];
  /* A number as the server reads one: digits with one point and an optional sign. */
  var NUMBER = /^[+-]?(\d+(\.\d*)?|\.\d+)$/;
  var NO_LINE = 'enter one line a holding at least';
  var AGAIN = '. Confirm sends the same request again; it is recorded once.';
  var NOTE = 'A transaction is never changed. To correct one, reverse it.';
  /* The holdings' rows the ticker's matches read for a sale and a dividend, in any order: the
     finder ranks what it finds itself. */
  var BY_TICKER = { column: 'ticker', direction: 'asc' };

  /* The dialog: open; the kind and what each field holds, as typed; the step shown, 'form' or
     'confirm'; the request's rows and its key, made by the first Continue and kept until the
     dialog closes; a post in flight; the form's sentence under it, the page's own or a refusal;
     the sentence under the confirmation where an answer did not come; whether the ticker's
     matches show and the one marked; and a selector that takes focus once the dialog has drawn. */
  var state = { open: false };

  /* ------------------------------------------------------------------ the form's helpers */

  /* The rows under Kind for `kind`, by name: a copy. */
  function fields(kind) {
    return (FIELDS[kind] || []).slice();
  }

  /* `text` as a number part reads: `$`, `,` and every space taken out. */
  function figure(text) {
    return String(text).replace(/[$,\s]/g, '');
  }

  /* The opening positions in `text`, { lines, error }: its lines counted from 1, blank ones
     skipped; a line with a tab split on tabs, else on runs of commas and white space; each line
     { line, ticker, shares, price }, its ticker upper-cased and its two numbers with `$`, `,` and
     spaces taken out. The first line that is not blank is a header, and skipped, where neither
     its second nor its third part reads as a number. The first line of another form than three
     parts, or whose ticker an earlier line has, is the error, and no line is kept; with no line,
     the error says to enter one. */
  function parse(text) {
    var lines = [];
    var seen = Object.create(null);
    var first = true;
    var all = String(text || '').split(/\r\n|\r|\n/);
    for (var i = 0; i < all.length; i++) {
      var line = all[i].trim();
      if (!line) continue;
      var parts = (line.indexOf('\t') !== -1 ? line.split('\t') : line.split(/[\s,]+/))
        .map(function (part) { return part.trim(); });
      if (first) {
        first = false;
        if (!NUMBER.test(figure(parts[1] || '')) && !NUMBER.test(figure(parts[2] || ''))) continue;
      }
      var at = i + 1;
      if (parts.length !== 3) {
        return { lines: [], error: 'line ' + at + ': a line is a ticker, its shares and its ' +
          'average cost' };
      }
      var ticker = parts[0].toUpperCase();
      if (seen[ticker]) {
        return { lines: [], error: 'line ' + at + ': ' + ticker + ' is on line ' + seen[ticker] +
          ' too: enter one line a holding' };
      }
      seen[ticker] = at;
      lines.push({ line: at, ticker: ticker, shares: figure(parts[1]), price: figure(parts[2]) });
    }
    return lines.length ? { lines: lines, error: null } : { lines: [], error: NO_LINE };
  }

  /* What field `name` sends of `text`: the text trimmed, a number's with `$`, `,` and spaces
     taken out; empty where it is blank. */
  function entered(name, text) {
    var trimmed = String(text == null ? '' : text).trim();
    return NUMBERS.indexOf(name) === -1 ? trimmed : figure(trimmed);
  }

  /* The request's rows for `kind` from `values`, the form's text by field: each of the kind's
     fields as entered, a blank one left out, which the server reads as absent (the controller's
     ruling R8), and a field of another kind the form still holds left out too. The date is sent
     always, empty where it is blank: every row carries one, and the server refuses an empty one
     in words. Opening positions gives the Cash row first, { kind, date, amount }, where Cash is
     not blank, then a row a line of the holdings, with its line (the plan's ruling 9). */
  function request(kind, values) {
    var date = entered('date', values.date);
    if (kind === 'opening') {
      var cash = entered('cash', values.cash);
      var rows = cash ? [{ kind: 'opening', date: date, amount: cash }] : [];
      return rows.concat(parse(values.holdings).lines.map(function (l) {
        return {
          kind: 'opening', date: date, ticker: l.ticker, shares: l.shares, price: l.price,
          line: l.line
        };
      }));
    }
    var row = { kind: kind, date: date };
    fields(kind).forEach(function (name) {
      var text = entered(name, values[name]);
      if (name !== 'date' && text) row[name] = text;
    });
    return [row];
  }

  /* The confirmation's pairs for `rows`, a request's, each field as the server will store it,
     the ticker upper-cased: a transaction's kind, then its fields in the form's order; opening
     positions' date, their cash where a row is cash, and one pair a line, 'line 1', 'GOOG 180 at
     151.20'. */
  function payload(rows) {
    var first = rows[0];
    if (first.kind !== 'opening') {
      return [['kind', first.kind]].concat(SHOWN.filter(function (k) { return first[k] != null; })
        .map(function (k) { return [k, k === 'ticker' ? first[k].toUpperCase() : first[k]]; }));
    }
    var pairs = [['date', first.date]];
    rows.forEach(function (r) {
      pairs.push(r.ticker == null ? ['cash', r.amount]
        : ['line ' + r.line, r.ticker.toUpperCase() + ' ' + r.shares + ' at ' + r.price]);
    });
    return pairs;
  }

  /* A date as the form writes it, 2027-01-05, each part padded. */
  function stamp(year, month, day) {
    return pad(year, 4) + '-' + pad(month, 2) + '-' + pad(day, 2);
  }

  function pad(n, width) {
    var text = String(n);
    while (text.length < width) text = '0' + text;
    return text;
  }

  /* The date of `now` on the computer's own clock, the form's default, which the server takes as
     today (8.6; the plan's ruling 10): never the UTC date. */
  function today(now) {
    return stamp(now.getFullYear(), now.getMonth() + 1, now.getDate());
  }

  /* What an answer to the post does: `r`, { ok, status, body }, or none where no answer came and
     `err` says why. Taken: { book }, the answer's portfolio. Refused, a status under 500:
     { refused }, its sentence led by Not recorded. None, 500 and above, or a success whose body
     is not JSON or holds no portfolio: the write's fate is not known, { lost }, the sentence that
     says Confirm sends the same request again (the controller's ruling R16). */
  function outcome(r, err) {
    if (!r) return { lost: 'Not recorded yet: ' + err.message + AGAIN };
    if (r.ok && r.body && r.body.portfolio) return { book: r.body.portfolio };
    if (r.ok) {
      return { lost: 'Not recorded yet: the server answered ' + r.status + ' with no portfolio' +
        AGAIN };
    }
    if (r.status >= 500) {
      return { lost: 'Not recorded yet: the server answered ' + r.status + AGAIN };
    }
    return { refused: P.refusal('Not recorded', r) };
  }

  /* What Cancel or Escape does on `step`, 'form' or 'confirm', with `lost` the sentence of an
     answer that did not come, or none: 'form', the form again with what was typed, on a
     confirmation whose request's fate is known (none sent yet, or a refusal answered); else
     'close', the dialog closed. A request whose fate is not known may stand under its key, so
     it is sent again as it is or not at all, never changed under that key (the controller's
     ruling R17). */
  function cancels(step, lost) {
    return step === 'confirm' && !lost ? 'form' : 'close';
  }

  /* ------------------------------------------------------------------ the steps */

  /* The panel drawn again, and this dialog with it (portfolio.js). */
  function draw() {
    if (P.portfolio) P.portfolio.draw();
  }

  /* The dialog's state once its button is pressed on `kind` at `now`, from `held`, the state
     before: the form on `kind`, every field empty but the date, the day of `now`, and the Kind
     select to take the focus; or `held` itself while the dialog is open or a write is in flight.
     The button can take the focus under the backdrop, and a request whose answer did not come
     must keep its key and its step, the form what was typed (8.6, "One request is one write"). */
  function opens(held, kind, now) {
    if (held.pending || held.open) return held;
    return {
      open: true, kind: kind, values: { date: today(now) }, step: 'form', rows: null,
      key: null, pending: false, error: null, lost: null, matches: false, active: 0,
      focus: '#app-pf-form-kind'
    };
  }

  /* The button: the form opens (opens) and draws; pressed while the dialog is open or a write is
     in flight, nothing changes and nothing draws. */
  function open(kind) {
    var next = opens(state, kind, new Date());
    if (next === state) return;
    state = next;
    draw();
  }

  /* Cancel on the form, or a Cancel or an Escape that closes (cancel): the dialog closes, its key
     with it, unless a write is in flight; the button that opened it takes the focus back as it
     goes (Dialog). */
  function close() {
    if (state.pending) return;
    state.open = false;
    state.key = null;
    draw();
  }

  /* Continue: nothing is sent. A block of opening positions the page cannot read stands under the
     form, led by Not recorded (the plan's ruling 9); a block left blank beside a Cash passes, as
     cash alone. Else the confirmation shows in the form's place with the request's rows, and the
     request's key is made where none is held yet, so a Confirm pressed again sends the same key,
     and so does one after a refusal or a Cancel back to the form, under which nothing stands.
     Focus goes to its Cancel. */
  function ask() {
    var values = state.values;
    if (state.kind === 'opening') {
      var parsed = parse(values.holdings);
      if (parsed.error && !(parsed.error === NO_LINE && entered('cash', values.cash))) {
        state.error = 'Not recorded: ' + parsed.error + '.';
        draw();
        return;
      }
    }
    state.rows = request(state.kind, values);
    if (!state.key) {
      state.key = 'pf-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 10);
    }
    state.step = 'confirm';
    state.error = null;
    state.lost = null;
    state.matches = false;
    state.focus = '.app-dialog .fb-btn--quiet';
    draw();
  }

  /* The confirmation's Cancel, or Escape on the dialog, while no write is in flight (cancels):
     the form again, with what was typed, and focus on Continue; or the dialog closed, and where
     a request's fate is not known the portfolio, and on the Transactions tab the list, read
     again (FairbandPage.portfolio load), as after a refused reversal, so the view shows what the
     server holds. */
  function cancel() {
    if (state.pending) return;
    if (cancels(state.step, state.lost) === 'form') {
      state.step = 'form';
      state.focus = '.app-pf-form__foot .fb-btn--primary';
      draw();
      return;
    }
    var unknown = !!state.lost;
    close();
    if (unknown) P.portfolio.load();
  }

  /* Confirm: one write at a time, the confirmation reading confirming meanwhile. Taken, the
     dialog closes and the answer's portfolio is the book (FairbandPage.portfolio keep, which
     reads the list again on the Transactions tab and draws). Refused, the form shows again with
     the sentence under it, and focus goes to Continue. With no answer, 500 and above, or a
     success with no portfolio (outcome), the confirmation stays with its key, its rows and the
     sentence under it, and focus goes to Confirm, which sends them again; its Cancel then closes
     the dialog (cancel). A fault of the page's own code in the answer's handling ends the write
     in flight and draws, so the dialog is never left confirming. */
  function record() {
    if (state.pending) return;
    state.pending = true;
    state.lost = null;
    draw();
    P.api.post('/api/portfolio/transactions', { key: state.key, rows: state.rows })
      .then(function (r) { return outcome(r); }, function (err) { return outcome(null, err); })
      .then(function (done) {
        state.pending = false;
        if (done.book) {
          close();
          P.portfolio.keep(done.book);
          return;
        }
        if (done.lost) {
          state.lost = done.lost;
          state.focus = '.app-dialog .fb-btn--primary';
        } else {
          state.step = 'form';
          state.error = done.refused;
          state.focus = '.app-pf-form__foot .fb-btn--primary';
        }
        draw();
      })
      .catch(function () {
        state.pending = false;
        draw();
      });
  }

  /* ------------------------------------------------------------------ the view */

  /* What field `name` holds and its change, which keeps the text and draws. */
  function bind(name) {
    return {
      id: 'app-pf-form-' + name, value: state.values[name] || '',
      onChange: function (event) {
        state.values[name] = event.target.value;
        draw();
      }
    };
  }

  /* The rows the ticker's matches come from: the Screen's, or for a sale and a dividend the
     holdings' (portfolio.js); none while they are not in. */
  function source() {
    var rows = P.rows();
    if (state.kind !== 'sell' && state.kind !== 'dividend') return rows;
    return P.portfolio.held(rows, BY_TICKER, null);
  }

  /* The ticker's field and, while it has the focus and its text finds a company, up to eight
     matches under it in the finder's list (finder.js), the marked one selected. The arrow keys
     move the mark, turning round at the ends; Enter takes the marked company; Escape closes the
     list, and is the field's alone, so the dialog stays. A press on a match takes it and leaves
     the focus in the field. A blur closes the list and keeps the text. */
  function ticker() {
    var found = state.matches ? P.finder.matches(source(), state.values.ticker) : [];
    var active = Math.min(state.active, Math.max(found.length - 1, 0));
    function pick(row) {
      state.values.ticker = row.ticker;
      state.matches = false;
      draw();
    }
    function shows(open) {
      state.matches = open;
      state.active = 0;
      draw();
    }
    var field = Object.assign(bind('ticker'), {
      type: 'text', className: 'control app-field app-pf-form__field', role: 'combobox',
      autoComplete: 'off', spellCheck: false, 'aria-autocomplete': 'list',
      'aria-expanded': found.length ? 'true' : 'false',
      'aria-controls': found.length ? 'app-finder-list' : null,
      'aria-activedescendant': found.length ? 'app-finder-opt-' + active : null,
      onChange: function (event) {
        state.values.ticker = event.target.value;
        shows(!!event.target.value.trim());
      },
      onFocus: function () { if (String(state.values.ticker || '').trim()) shows(true); },
      onBlur: function () { if (state.matches) shows(false); },
      onKeyDown: function (event) {
        /* a key of a text being composed is the text's own */
        if (event.nativeEvent && event.nativeEvent.isComposing) return;
        var does = found.length ? P.finder.step(found.length, active, event.key) : null;
        if (!does) return;
        event.preventDefault();
        if (does.close) shows(false);
        else if (does.go !== undefined) pick(found[does.go]);
        else {
          state.active = does.active;
          draw();
        }
      }
    });
    return h('div', { className: 'app-pf-form__ticker' },
      h('input', field), found.length ? P.finder.list(found, active, pick) : null);
  }

  /* Field `name`'s control: the ticker's with its matches; a text area of six rows for the
     holdings; else a text field, a number's with the decimal keyboard. Each in the Settings
     fields' look, mono but the note's. */
  function control(name) {
    if (name === 'ticker') return ticker();
    var props = bind(name);
    if (name === 'holdings') {
      return h('textarea', Object.assign(props, {
        rows: 6, className: 'control app-field app-pf-form__field app-pf-form__wide',
        spellCheck: false
      }));
    }
    var number = NUMBERS.indexOf(name) !== -1 ? { inputMode: 'decimal' } : null;
    var note = name === 'note';
    return h('input', Object.assign(props, number, {
      type: 'text', autoComplete: 'off', spellCheck: note,
      className: 'control app-field ' + (note ? 'app-pf-form__wide' : 'app-pf-form__field')
    }));
  }

  /* A row of the form: its label, its control and its hint under the control. */
  function row(name, label, field, hint) {
    return h('div', { key: name, className: 'app-pf-form__row' },
      h('label', { className: 'body', htmlFor: 'app-pf-form-' + name }, label),
      field,
      hint ? h('span', { className: 'caption' }, hint) : null);
  }

  /* The form (11.1): its title, Kind and the kind's rows, Cancel and Continue at its foot, and the
     form's sentence under them, in caution. Continue is its submit, as Enter in a field is. */
  function form() {
    return h('form', {
      className: 'app-pf-form',
      onSubmit: function (event) {
        event.preventDefault();
        ask();
      }
    },
      h('h4', { className: 'title' }, 'Record a transaction'),
      row('kind', 'Kind', h('select', {
        id: 'app-pf-form-kind', className: 'control app-field', value: state.kind,
        onChange: function (event) {
          state.kind = event.target.value;
          state.error = null;
          state.matches = false;
          draw();
        }
      }, KINDS.map(function (k) { return h('option', { key: k[0], value: k[0] }, k[1]); })), null),
      fields(state.kind).map(function (name) {
        return row(name, LABELS[name], control(name), HINTS[name] || null);
      }),
      h('div', { className: 'app-pf-form__foot' },
        h(F.Button, { variant: 'quiet', size: 'sm', onClick: close }, 'Cancel'),
        h(F.Button, { variant: 'primary', size: 'sm', type: 'submit' }, 'Continue')),
      state.error ? h('p', { className: 'caption app-pf-form__error' }, state.error) : null);
  }

  /* The confirmation in the form's place (the plan's ruling 14): the request as its payload,
     confirming while the write is in flight, and the sentence of an answer that did not come
     under it. */
  function confirmation() {
    var opening = state.rows[0].kind === 'opening';
    return h('div', { className: 'app-pf-form__confirm' },
      h(F.ConfirmDialog, {
        title: opening ? 'Record these opening positions' : 'Record this transaction',
        note: NOTE,
        payload: payload(state.rows),
        state: state.pending ? 'confirming' : 'open',
        onConfirm: record,
        onCancel: cancel
      }),
      state.lost ? h('p', { className: 'caption app-pf-form__error' }, state.lost) : null);
  }

  /* The dialog over the page, the form or the confirmation in its place. Escape is the dialog's
     alone, while a write is in flight too, so an open drawer under it stays (app.js), and does
     what Cancel does (cancel): on the form it closes the dialog; on the confirmation it shows the
     form again, or closes the dialog where the request's fate is not known; an Escape a field
     has taken, the ticker's list's, is the field's. Focus moves where the last step asked once
     the dialog has drawn, and as the dialog closes it goes back to the button that opened it. */
  function Dialog() {
    React.useEffect(function () {
      if (!state.focus) return;
      var el = document.querySelector(state.focus);
      state.focus = null;
      if (el) el.focus();
    });
    React.useEffect(function () {
      return function () {
        var button = document.querySelector('#portfolio .app-pf__record');
        if (button) button.focus();
      };
    }, []);
    return h('div', {
      className: 'app-dialog app-pf-dialog',
      onKeyDown: function (event) {
        if (event.key !== 'Escape' || event.isDefaultPrevented()) return;
        event.preventDefault();
        cancel();
      }
    }, state.step === 'confirm' ? confirmation() : form());
  }

  /* The dialog's element, which portfolio.js's view draws last, or null while it is closed. */
  function view() {
    return state.open ? h(Dialog) : null;
  }

  /* What portfolio.js's button and view use, and the tests. */
  P.portfolioForm = {
    open: open, view: view, KINDS: KINDS, fields: fields, parse: parse, request: request,
    payload: payload, stamp: stamp, today: today, outcome: outcome, cancels: cancels, opens: opens
  };
})();
