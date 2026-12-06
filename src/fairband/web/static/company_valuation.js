/* The company page's Valuation tab (spec 2026-12-05 valuation tab, 6.1 to 6.3 and 6.6), loaded
   after company_research_records.js: two columns, at the left the Inputs panel, a row for each
   input of the route in force with Fairband's figure, a field holding the figure in force, who
   set it and Reset; at the right the Value panel, which stays in view while the left column
   scrolls: the reviewed figure of the calculation with its state in words, the levels, the
   bridge from the mechanical value, and Save and Discard. One column under 1,248px, the Value
   panel first; the columns' widths hang on the window alone (index.html's rules; ruling R13).
   The tab draws the page's read of /page/valuation as it lands. A change of a field asks the
   trial route for the figures with the owner's changes, which writes nothing: as the field loses
   focus, on Enter, on a choice in a select and 300 ms after the last key. Each request takes a
   number and only the newest answer is drawn; while one is out the old figures stay, faint.
   Save sends the changes with the snapshot and the overrides the figures stood on, after the
   trial out lands; its answer is the tab as the store then stands, and the page reads the
   company again, so the head, the Overview and the Screen's row show the new review.
   The script holds no name of an input and no formula: the names, the lines, the groups, the
   units, the limits and the words are the answer's, and every figure is the server's. Its state
   lives in a closure keyed by the ticker the page read the tab under, the detail's, read with the
   answer: a linked ticker's own, whose answers name the main ticker. The trial and Save go to the
   routes under that ticker, so every answer the tab draws carries its price and Price ÷ value
   (ruling R10), and a linked ticker's page and its main ticker's are two pages. The unsaved
   changes live while the page is open, across its tabs and its new reads, and go as the page
   leaves the ticker, for another ticker, another company or another view (6.6): the page's hook
   of leaving (companyPage.onLeave) drops them with what is out, and the page's answer under
   another ticker starts the state again. */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var P = FairbandPage;
  var C = P.companyPage;

  /* The wait after the last key before the trial goes (6.6). */
  var KEYS_MS = 300;
  /* The sentence under a field whose text reads as no figure of its unit. */
  var NOT_A_NUMBER = 'Enter a number.';
  /* The count of the rare rows behind their line, in words. */
  var COUNTS = ['No', 'One', 'Two', 'Three', 'Four', 'Five'];
  /* A figure a field reads: one sign, a mark ($ or a currency's code), the digits, thousands in
     groups of three, the decimals and the unit's suffix (%, M or x). */
  var NUMBER = /^([+-]?)(\$|[A-Z]{3} ?)?([+-]?)(\d{1,3}(?:,\d{3})+|\d+)?(\.\d+)?\s*(%|[mMxX])?$/;
  var CODE = /^[A-Z]{3}$/;
  var CODE_A_SHARE = /^([A-Z]{3}) a share$/;
  /* The longest run of a reason the bridge draws with no place to break (breakable). */
  var RUN = 24;

  /* The tab's state, for the page and the tests: the ticker the page read it under (the
     detail's, a linked ticker's own; ruling R10), null after the page left; the owner's changes
     not saved, `draft`; the newest answer drawn, `shown`, the read's before any
     trial; the number of the trial out, null with none; the sentence above the buttons,
     { text, caution }; the year the formulas show and whether the table of the years is open
     (the formulas panel's); the page's read, which Discard draws again; whether the rare rows'
     line is open; the reason fields open, by tag; whether a Save's write is out; and whether a
     Save waits on the trial out. */
  var valuation = {
    symbol: null, draft: emptyDraft(), shown: null, out: null, status: null, year: 4, open: true,
    read: null, more: false, reasons: {}, saving: false, waiting: false
  };
  var latest = 0; /* the number of the newest trial asked for */
  var era = 0; /* the state's turn, moved on as it starts again, so what is out lands on nothing */
  var timer = null; /* the trial due KEYS_MS after the last key */
  var sent = figuresOf({ set: [], reset: [] }); /* the changes of the answer shown or out */
  var handed = null; /* the answer the page last drew the tab on: another is a new read */

  /* A draft with no change: no moat class, no set and no reset. */
  function emptyDraft() { return { moat: null, sets: {}, resets: [] }; }

  /* The draft with each of its parts, a test's `{}` among them. */
  function filled(draft) {
    var d = draft || {};
    return { moat: d.moat || null, sets: d.sets || {}, resets: d.resets || [] };
  }

  /* --------------------------------------------------------------------------- the figures */

  /* The currency's code of a money unit, `USD a share` or `EUR`, null for any other unit. */
  function codeOf(unit) {
    var share = CODE_A_SHARE.exec(unit || '');
    if (share) return share[1];
    return CODE.test(unit || '') ? unit : null;
  }

  /* Whether the unit counts in millions on the tab: a share count and a total of money. */
  function inMillions(unit) { return unit === 'shares' || CODE.test(unit || ''); }

  /* A field's text read in its unit (Review Focus 1): `{ value }`, `{ empty: true }` for no text,
     or `{ error: 'Enter a number.' }`. A ratio is in percent, its % optional; a share count and a
     total in millions, the M optional; money with its mark, $ for US dollars, or its code, or
     none; a multiple with its x or none. One sign, − or -, before the figure or its mark. */
  function valuationField(text, unit) {
    var t = String(text == null ? '' : text).trim().replace(/−/g, '-');
    if (t === '') return { empty: true };
    var m = NUMBER.exec(t);
    var bad = { error: NOT_A_NUMBER };
    if (!m || (!m[4] && !m[5]) || (m[1] && m[3])) return bad;
    var mark = m[2] ? m[2].trim() : null;
    var code = codeOf(unit);
    if (mark && (!code || mark !== (code === 'USD' ? '$' : code))) return bad;
    var suffix = m[6] ? m[6].toLowerCase() : null;
    if ((suffix === '%' && unit !== 'ratio') || (suffix === 'm' && !inMillions(unit)) ||
      (suffix === 'x' && unit !== 'multiple')) return bad;
    var shift = unit === 'ratio' ? -2 : inMillions(unit) ? 6 : 0;
    var n = shifted((m[4] || '0').replace(/,/g, ''), (m[5] || '.').slice(1), shift);
    if (m[1] === '-' || m[3] === '-') n = -n;
    return { value: n };
  }

  /* The number of the digits `whole` and `part`, its decimals, times ten to `shift`, read from
     the digits with the point moved, so a percent and a count in millions are the number typed
     with no remainder of a division: "1.1" percent is 0.011, not 0.011000000000000001. */
  function shifted(whole, part, shift) {
    var digits = whole + part;
    var point = whole.length + shift;
    while (point < 1) { digits = '0' + digits; point++; }
    while (point > digits.length) digits += '0';
    return Number(digits.slice(0, point) + '.' + (digits.slice(point) || '0'));
  }

  /* A figure in its unit as a field and the Fairband column show it: a word as it is, a share
     count and a total in millions, with a decimal where they are not whole (12,368M, $22,786M,
     EUR 412.5M), any other as the page's inputs read it (inputFigure: 9.0%, $13.82, EUR 31.40,
     1.38x). Empty for none. */
  function figure(v, unit) {
    if (v === null || v === undefined) return '';
    if (typeof v === 'string') return v;
    if (!inMillions(unit)) return P.inputFigure(v, unit);
    var m = v / 1e6;
    var code = codeOf(unit);
    var mark = !code ? '' : code === 'USD' ? '$' : code + ' ';
    return (m < 0 ? '−' : '') + mark + C.decimal(Math.abs(m), Number.isInteger(m) ? 0 : 1) + 'M';
  }

  /* A field's limits in words, its hover: "Takes 4.0% to 20.0%"; none for a word. */
  function rangeWords(range, unit) {
    if (!range) return undefined;
    var low = figure(range.low, unit);
    if (range.high == null) {
      return range.lowOpen ? 'Takes more than ' + low : 'Takes ' + low + ' or more';
    }
    return 'Takes ' + (range.lowOpen ? 'above ' : '') + low + ' to ' + figure(range.high, unit);
  }

  /* A figure that never breaks between a currency's code and its digits, in the bridge's narrow
     column and the formulas panel's lines: EUR 14.68 on one line. */
  function unbroken(text) { return text.replace(/ /g, '\u00a0'); }

  /* An amount in US dollars to cents, as the page writes money: $1507.85. */
  function usd(x) { return C.money({ value: x, currency: 'USD' }); }

  /* A reason's first sentence, 150 characters at most, cut at a word with an ellipsis; empty for
     none (6.3: the whole reason is the chip's). */
  function brief(text) {
    if (!text) return '';
    var end = text.search(/[.!?](\s|$)/);
    var first = end < 0 ? text : text.slice(0, end + 1);
    return first.length > 150 ? first.slice(0, 147).replace(/\s+\S*$/, '') + '…' : first;
  }

  /* A text with places to break in each run of it with no space longer than RUN, a source's
     address or a token: a zero-width space after each / . - _ ? & =, and every RUN characters of
     a stretch with none of them, so the bridge's narrow column wraps it and never widens (ruling
     R13). The words read as they were; a run of RUN or fewer is left as it is. Characters are
     counted and cut as code points, so an emoji, two UTF-16 units, is never split in two. */
  function breakable(text) {
    return text.replace(new RegExp('\\S{' + (RUN + 1) + ',}', 'gu'), function (run) {
      return run.replace(/[\/.\-_?&=]/g, '$&\u200b').split('\u200b').map(function (part) {
        var points = Array.from(part);
        var pieces = [];
        for (var at = 0; at < points.length; at += RUN) {
          pieces.push(points.slice(at, at + RUN).join(''));
        }
        return pieces.join('\u200b');
      }).join('\u200b');
    });
  }

  /* --------------------------------------------------------------------------- the changes */

  /* The row of `tag` in `answer`, null for none. */
  function rowOf(answer, tag) {
    if (!answer) return null;
    for (var i = 0; i < answer.inputs.length; i++) {
      if (answer.inputs[i].tag === tag) return answer.inputs[i];
    }
    return null;
  }

  /* Whether `value` is the store's figure in force of `tag` in `base`, the read: the figure
     itself, or the figure as its field shows it, so a field left as it was shown is no change. */
  function same(base, tag, value) {
    var r = rowOf(base, tag);
    if (!r) return false;
    if (value === r.inForce) return true;
    if (typeof value !== 'number' || typeof r.inForce !== 'number') return false;
    return valuationField(figure(r.inForce, r.unit), r.unit).value === value;
  }

  /* Whether the store holds an override on `tag`, so an empty field or Reset ends it. */
  function holds(tag) {
    var r = rowOf(valuation.read, tag);
    return !!(r && r.override);
  }

  /* The draft's tags with a set, in the rows' order: the answer shown's, then the read's. */
  function inOrder(d, base) {
    var order = [];
    [valuation.shown, base].forEach(function (answer) {
      (answer ? answer.inputs : []).forEach(function (r) {
        if (order.indexOf(r.tag) === -1) order.push(r.tag);
      });
    });
    var tags = Object.keys(d.sets);
    function rank(tag) {
      var at = order.indexOf(tag);
      return at === -1 ? order.length + tags.indexOf(tag) : at;
    }
    return tags.sort(function (a, b) { return rank(a) - rank(b); });
  }

  /* The changes of the draft, the body of a trial and of Save (5.7): the moat class where it is
     changed, each set that reads as a figure and is not the store's, with its reason where it
     has one, and the resets. */
  function changes(draft, base) {
    var d = filled(draft);
    var set = [];
    inOrder(d, base).forEach(function (tag) {
      var entry = d.sets[tag];
      if (entry.value === undefined || entry.value === null || same(base, tag, entry.value)) {
        return;
      }
      var item = { tag: tag, value: entry.value };
      var reason = String(entry.reason || '').trim();
      if (reason) item.reason = reason;
      set.push(item);
    });
    var body = {};
    if (d.moat) body.moat = d.moat;
    body.set = set;
    body.reset = d.resets.slice();
    return body;
  }

  /* The figures a body asks for, its reasons left out: a reason changes no figure, so a new one
     asks for no trial. */
  function figuresOf(body) {
    return JSON.stringify({
      moat: body.moat || null,
      set: body.set.map(function (s) { return [s.tag, s.value]; }),
      reset: body.reset
    });
  }

  /* Whether the draft holds a change to send (6.3's "not saved"; ruling R4). */
  function unsaved(draft, base) {
    var body = changes(draft, base);
    return !!body.moat || body.set.length > 0 || body.reset.length > 0;
  }

  /* The sentence under a field whose text reads as no figure, null for none. */
  function misread(entry) {
    if (!entry || entry.value !== undefined) return null;
    return String(entry.text).trim() === '' ? null : NOT_A_NUMBER;
  }

  /* Whether the draft changes the row `r` (6.2; "not saved" is the page's own draft): the moat
     class chosen, or a field whose text reads as no figure or as a figure other than the
     store's, the trial's refusal of it or not. */
  function drafted(r, d) {
    if (r.tag === 'moat') return !!d.moat;
    var entry = d.sets[r.tag];
    if (!entry) return false;
    if (entry.value === undefined || entry.value === null) return !!misread(entry);
    return !same(valuation.read, r.tag, entry.value);
  }

  /* Whether any field of the draft reads as no figure: Save waits for the owner to mend it. */
  function anyMisread(d) {
    return Object.keys(d.sets).some(function (tag) { return !!misread(d.sets[tag]); });
  }

  /* ---------------------------------------------------------------------------- the requests */

  /* The address of the valuation under `symbol`, the page's ticker, Save's; the trial's is under
     it. Under a linked ticker the server answers at that ticker's price (ruling R10). */
  function path(symbol) { return '/api/companies/' + encodeURIComponent(symbol) + '/valuation'; }

  /* The trial of the draft (5.7), where its figures are not those of the answer shown or out, or
     with `force`, on a new read. With no change the read is the answer: nothing is asked and a
     trial out is dropped. Its answer is drawn where it is the newest asked for and the state has
     not started again since (era); a Save that waited on it goes then. */
  function trial(force) {
    var v = valuation;
    if (timer !== null) { clearTimeout(timer); timer = null; }
    var body = changes(v.draft, v.read);
    var key = figuresOf(body);
    if (!force && key === sent) return;
    sent = key;
    if (!unsaved(v.draft, v.read)) {
      latest++;
      v.out = null;
      v.shown = v.read;
      if (v.waiting) { v.waiting = false; save(); }
      return;
    }
    var request = ++latest;
    var turn = era;
    v.out = request;
    P.api.post(path(v.symbol) + '/trial', body).then(function (r) {
      if (request !== latest || turn !== era) return;
      v.out = null;
      if (r.ok) {
        v.shown = r.body;
        if (v.waiting) { v.waiting = false; save(); }
      } else {
        v.waiting = false;
        v.status = { text: P.refusalDetail(r), caution: true };
      }
      C.redraw();
    }, function (err) {
      if (request !== latest || turn !== era) return;
      v.out = null;
      v.waiting = false;
      v.status = { text: 'The figures did not load: ' + err.message + '.', caution: true };
      C.redraw();
    });
  }

  /* The trial due KEYS_MS after the last key, the one due before it dropped. */
  function due() {
    if (timer !== null) clearTimeout(timer);
    timer = setTimeout(function () {
      timer = null;
      trial(false);
      C.redraw();
    }, KEYS_MS);
  }

  /* Save (5.7): pressed while a trial is out or due, it waits for that trial's answer; then it
     sends the changes without the inputs the stage change leaves out, with the snapshot of the
     answer shown and the overrides it stood on, which the server holds against the store's (the
     final review's I-1). A second press while either is out sends nothing. Its 200 clears the
     draft, draws the store's answer, says what the Screen's Reviewed column shows, at today's
     exchange rate where a moat change of a company in another currency moved the figure from the
     one shown, and has the page read the company again, and the Screen its rows and the drawer
     the page's ticker where it shows it, as the moat box's write does (6.6): a Save of overrides
     alone records no run for the page to follow. A refusal shows the server's sentence, in the
     caution colour, and keeps the draft; a 409, a new snapshot or an override written or dropped
     since the answer shown, has the page read the tab again, whose new read runs a trial of the
     draft (drawValuation). A write that lands after the page left the company (era) lands on
     nothing: no sentence and no read of the page, which shows another. */
  function save() {
    var v = valuation;
    if (v.saving || (v.waiting && v.out !== null)) return;
    if (timer !== null || figuresOf(changes(v.draft, v.read)) !== sent) trial(false);
    if (v.out !== null) {
      v.waiting = true;
      C.redraw();
      return;
    }
    var before = v.shown;
    var moat = !!v.draft.moat;
    var gone = before.leftOut.map(function (l) { return l.tag; });
    var body = changes(v.draft, v.read);
    body.set = body.set.filter(function (s) { return gone.indexOf(s.tag) === -1; });
    body.reset = body.reset.filter(function (tag) { return gone.indexOf(tag) === -1; });
    body.snapshot = before.snapshot.id;
    body.overrides = before.snapshot.overrides;
    var turn = era;
    v.saving = true;
    v.status = null;
    C.redraw();
    P.api.put(path(v.symbol), body).then(function (r) {
      if (turn !== era) return;
      v.saving = false;
      if (r.ok) {
        saved(r.body, before, moat);
        C.redraw();
        P.onShow.company();
        P.reload();
        P.reloadDetail(v.symbol);
        return;
      }
      v.status = { text: P.refusalDetail(r), caution: true };
      C.redraw();
      if (r.status === 409) P.onShow.company();
    }, function (err) {
      if (turn !== era) return;
      v.saving = false;
      v.status = { text: 'Not saved: ' + err.message + '.', caution: true };
      C.redraw();
    });
  }

  /* Save's answer drawn and kept as the read, the store as it now stands, which Discard draws
     and a change is read against until the page's own read lands: the draft cleared, a trial out
     dropped, and the sentence of what the Screen's Reviewed column now shows (6.3, 5.7). */
  function saved(answer, before, moat) {
    var v = valuation;
    var held = answer.held;
    var text = 'Saved. The Screen\'s Reviewed column is empty.';
    if (held && held.value != null) {
      var foreign = before.snapshot.currency !== 'USD';
      var moved = foreign && moat && usd(held.value) !== usd(before.value.reviewed);
      text = (moved ? 'Saved at today\'s exchange rate. ' : 'Saved. ') +
        'The Screen\'s Reviewed column shows ' + usd(held.value) + '.';
    }
    v.draft = emptyDraft();
    v.reasons = {};
    latest++;
    v.out = null;
    v.shown = v.read = answer;
    sent = figuresOf({ set: [], reset: [] });
    v.status = { text: text, caution: false };
  }

  /* Discard: the draft cleared and the read drawn again, a trial out dropped. */
  function discard() {
    var v = valuation;
    if (timer !== null) { clearTimeout(timer); timer = null; }
    latest++;
    v.draft = emptyDraft();
    v.reasons = {};
    v.out = null;
    v.waiting = false;
    v.status = null;
    v.shown = v.read;
    sent = figuresOf({ set: [], reset: [] });
    C.redraw();
  }

  /* ------------------------------------------------------------------------------- the acts */

  /* A key in a row's field: the draft holds the text and what it reads as; an empty field on a
     row the store holds an override on ends it (`reset`). The trial goes KEYS_MS after the last
     key. */
  function typed(r, text) {
    var v = valuation;
    var d = v.draft;
    var found = valuationField(text, r.unit);
    var old = d.sets[r.tag];
    d.sets[r.tag] = { text: text, value: found.value, reason: old ? old.reason : '' };
    without(d.resets, r.tag);
    if (found.empty && holds(r.tag)) d.resets.push(r.tag);
    v.status = null;
    due();
    C.redraw();
  }

  /* A field loses focus, or takes Enter: an empty field and one back at the store's figure leave
     the draft, a text that reads as no figure stays with its sentence, and the trial goes. */
  function settled(tag) {
    var v = valuation;
    var entry = v.draft.sets[tag];
    if (entry && (String(entry.text).trim() === '' ||
      (entry.value !== undefined && same(v.read, tag, entry.value)))) {
      delete v.draft.sets[tag];
      delete v.reasons[tag];
    }
    trial(false);
    C.redraw();
  }

  /* A choice in a row's select: the store's word is no change; the trial goes at once. */
  function chosen(r, word) {
    var v = valuation;
    var d = v.draft;
    if (r.tag === 'moat') {
      d.moat = same(v.read, 'moat', word) ? null : word;
    } else {
      var old = d.sets[r.tag];
      without(d.resets, r.tag);
      if (same(v.read, r.tag, word)) {
        delete d.sets[r.tag];
        delete v.reasons[r.tag];
      } else {
        d.sets[r.tag] = { text: word, value: word, reason: old ? old.reason : '' };
      }
    }
    v.status = null;
    trial(false);
    C.redraw();
  }

  /* Reset: the row back at Fairband's figure. The draft's change goes, and the store's override,
     where one stands, ends (`reset`); an unsaved change alone sends nothing for the row. */
  function resetRow(r) {
    var v = valuation;
    var d = v.draft;
    delete d.sets[r.tag];
    delete v.reasons[r.tag];
    if (holds(r.tag) && d.resets.indexOf(r.tag) === -1) d.resets.push(r.tag);
    v.status = null;
    trial(false);
    C.redraw();
  }

  /* The reason of a row's change, which Save stores and no trial reads. */
  function reasoned(tag, text) {
    var entry = valuation.draft.sets[tag];
    if (!entry) return;
    entry.reason = text;
    valuation.status = null;
    C.redraw();
  }

  /* `list` without `tag`, in place. */
  function without(list, tag) {
    var at = list.indexOf(tag);
    if (at !== -1) list.splice(at, 1);
  }

  /* ---------------------------------------------------------------------- the Inputs panel */

  /* The field's text of a row: the owner's typing; else the moat class or the word chosen; else
     Fairband's figure for an input reset; else the store's figure where the answer shown holds a
     change the draft dropped since; else the figure in force. */
  function fieldText(r, d) {
    var entry = d.sets[r.tag];
    if (entry) return entry.text;
    if (r.tag === 'moat' && d.moat) return d.moat;
    if (d.resets.indexOf(r.tag) !== -1) return figure(r.fairband, r.unit);
    if (r.unsaved) {
      var stored = rowOf(valuation.read, r.tag);
      return figure(stored ? stored.inForce : r.fairband, r.unit);
    }
    return figure(r.inForce, r.unit);
  }

  /* Whether the fields and Reset are off: while Save waits on the trial out or its write is
     out, so no change reaches the draft that Save sends. */
  function locked() { return valuation.saving || valuation.waiting; }

  /* A row's field: a select of its words, or a text field with its limits on its hover, labelled
     by the row's name and described by its line, `line` its id (none where the row has none).
     Both are off while Save waits or writes (locked). */
  function field(r, id, d, line) {
    var text = fieldText(r, d);
    var off = locked();
    if (r.words) {
      var options = r.words.map(function (w) { return h('option', { key: w, value: w }, w); });
      if (!text) options.unshift(h('option', { key: '', value: '' }, '—'));
      return h('select', {
        id: id, className: 'control app-valuation__field', value: text, disabled: off,
        'aria-describedby': line, onChange: function (ev) { chosen(r, ev.target.value); }
      }, options);
    }
    return h('input', {
      id: id, type: 'text', inputMode: 'decimal', className: 'figure app-valuation__field',
      value: text, placeholder: '—', title: rangeWords(r.range, r.unit), disabled: off,
      'aria-describedby': line, onChange: function (ev) { typed(r, ev.target.value); },
      onBlur: function () { settled(r.tag); },
      onKeyDown: function (ev) {
        if (ev.key !== 'Enter') return;
        ev.preventDefault();
        settled(r.tag);
      }
    });
  }

  /* The owner's compact chip and "not saved", for a change the store does not hold. */
  function notSaved() {
    return [h(F.PrincipalChip, { key: 'chip', principal: 'owner', compact: true }),
      h('span', { key: 'not', className: 'caption' }, 'not saved')];
  }

  /* Who set a row's figure in force: a change of the draft, `mine`, with "Add a reason" while
     its field is closed (none for the moat class, saved without one); the chip of the stored
     override, its author, its day and its reason on the hover; the moat class's author where an
     owner or an agent set it; or, for the input that follows the hurdle rate, those words. */
  function setBy(r, shown, d, mine) {
    if (r.tag === 'moat') {
      if (mine) return notSaved();
      var m = shown.moat;
      if (m.source !== 'owner' && m.source !== 'agent') return null;
      return h(F.PrincipalChip, {
        principal: m.source, actor: m.actor, at: m.judgedOn, reason: m.reason
      });
    }
    if (mine) {
      var open = !valuation.reasons[r.tag];
      return notSaved().concat(open ? h('button', {
        key: 'reason', type: 'button', className: 'caption app-valuation__link',
        onClick: function () { valuation.reasons[r.tag] = true; C.redraw(); }
      }, 'Add a reason') : []);
    }
    if (r.follows) return h('span', { className: 'caption' }, 'follows the hurdle rate');
    var o = r.override;
    if (!o) return null;
    return h(F.PrincipalChip, {
      principal: o.principal, actor: o.actor, at: String(P.localIso(o.at)).slice(0, 10),
      reason: o.reason
    });
  }

  /* One input's row (6.2): its name, labelling its field, with its line under it, describing
     the field; Fairband's figure; the field with the figure in force, in the accent where an
     override, stored or of the draft, stands on it; who set it; Reset. A row the draft changes
     reads the owner and "not saved" whether the trial refused its value or not. Under it the
     sentence of a refused value or of a text that reads as no figure, in the caution colour, and
     the field of the change's reason where it is open. The row's hover is the input's tag. */
  function row(r, shown, d) {
    var id = 'valuation-' + r.tag;
    var line = r.line ? id + '-line' : undefined;
    var entry = d.sets[r.tag];
    var moat = r.tag === 'moat';
    var mine = drafted(r, d);
    var changed = mine || (!moat && !r.follows && r.override != null);
    var refused = shown.refused.filter(function (x) { return x.tag === r.tag; })[0];
    var sentence = misread(entry) || (refused ? refused.sentence : null);
    var reason = !moat && mine && valuation.reasons[r.tag];
    return h('div', {
      key: r.tag, className: 'app-valuation__row' + (changed ? ' is-changed' : ''), title: r.tag
    },
      h('div', { className: 'body app-valuation__label' },
        h('label', { htmlFor: id }, r.name),
        line ? h('span', { id: line, className: 'caption' }, r.line) : null),
      h('div', { className: 'figure app-valuation__base' }, figure(r.fairband, r.unit) || '—'),
      h('div', { className: 'app-valuation__in' }, field(r, id, d, line)),
      h('div', { className: 'app-valuation__who' }, setBy(r, shown, d, mine)),
      h('div', { className: 'app-valuation__end' }, changed && !moat ? h('button', {
        type: 'button', className: 'caption app-valuation__link', disabled: locked(),
        title: 'Return to Fairband\'s figure', onClick: function () { resetRow(r); }
      }, 'Reset') : null),
      sentence ? h('p', { className: 'caption app-valuation__refusal' }, sentence) : null,
      reason ? h('div', { className: 'app-valuation__sub' }, h('input', {
        type: 'text', className: 'body app-valuation__field app-valuation__reason',
        placeholder: 'Reason or source, optional', 'aria-label': 'Reason for ' + r.name,
        value: entry.reason || '', disabled: locked(),
        onChange: function (ev) { reasoned(r.tag, ev.target.value); }
      })) : null);
  }

  /* The line the rare rows of a group stand behind (6.2), closed at first, a press opening it;
     open and plain where one of them holds an override, stored or unsaved, or a change of the
     draft. `{ open, line }`. */
  function rareLine(rare, d) {
    var count = rare.length;
    var words = (COUNTS[count] || String(count)) + ' more correction' + (count === 1 ? '' : 's') +
      ' of the earnings';
    var changed = rare.some(function (r) {
      return r.override != null || drafted(r, d) || !!d.sets[r.tag] ||
        d.resets.indexOf(r.tag) !== -1;
    });
    if (changed) {
      return { open: true, line: h('p', { key: 'more', className: 'caption app-valuation__more' },
        words) };
    }
    var open = valuation.more;
    return { open: open, line: h('p', { key: 'more', className: 'caption app-valuation__more' },
      h('button', {
        type: 'button', className: 'caption app-valuation__link',
        'aria-expanded': open ? 'true' : 'false',
        onClick: function () { valuation.more = !valuation.more; C.redraw(); }
      }, (open ? '▾ ' : '▸ ') + words)) };
  }

  /* The lines above the rows: what the system ended since the review the company holds was made,
     each with its value, its day and its reason; the inputs the stage change leaves out. */
  function notices(shown) {
    var lines = [];
    if (shown.ended.length) {
      lines.push(h('p', { key: 'ended', className: 'caption app-valuation__ended' },
        'Ended since the review was made: ' + shown.ended.map(function (e) {
          return e.name + ' (' + figure(e.value, e.unit) + '), ' + C.day(P.localIso(e.at)) +
            ': ' + e.reason;
        }).join('; ') + '.'));
    }
    if (shown.leftOut.length) {
      lines.push(h('p', { key: 'left', className: 'caption app-valuation__leftout' },
        'Ends with the stage change: ' + shown.leftOut.map(function (l) {
          return l.name;
        }).join(', ') + '.'));
    }
    return lines;
  }

  /* The Inputs panel (6.2) of `shown` with `draft`: the route in force in its head; the lines
     above the rows; the head of the columns; each group's title in caption, upper case, then its
     rows, a group's rare rows behind their line. An unclassified company has the Stage row
     alone, and the sentence "Set the stage first." */
  function valuationInputs(shown, draft) {
    var d = filled(draft);
    var name = shown.stage.routeName;
    var rows = [h('div', { key: 'head', className: 'caption app-valuation__headrow' },
      h('span', null, 'Input'), h('span', null, 'Fairband'), h('span', null, 'In force'),
      h('span', null, 'Set by'), h('span', null))];
    var groups = [];
    shown.inputs.forEach(function (r) {
      var last = groups[groups.length - 1];
      if (!last || last.title !== r.group) groups.push(last = { title: r.group, rows: [] });
      last.rows.push(r);
    });
    groups.forEach(function (g) {
      rows.push(h('p', { key: 'group:' + g.title, className: 'caption app-valuation__group' },
        g.title));
      var rare = g.rows.filter(function (r) { return r.rare; });
      g.rows.forEach(function (r) { if (!r.rare) rows.push(row(r, shown, d)); });
      if (!rare.length) return;
      var more = rareLine(rare, d);
      rows.push(more.line);
      if (more.open) rare.forEach(function (r) { rows.push(row(r, shown, d)); });
    });
    return C.panel('Inputs',
      name ? h('p', { className: 'caption app-company__note' }, name + ' route') : null,
      h('div', { className: 'app-valuation__rows' }, notices(shown), rows,
        shown.stage.route ? null
          : h('p', { className: 'body app-valuation__note' }, 'Set the stage first.')));
  }

  /* ------------------------------------------------------------------------ the Value panel */

  /* The Value panel (6.3) of `shown` with `draft` and the sentence above the buttons, `status`:
     the price in its head; the reviewed figure with its state, "saved" where nothing is unsaved
     and the figure is the held review's, "on today's data, not saved" where it is not, "with
     your changes, not saved" where the draft holds a change, or the refusal's sentence in the
     figure's place; the four levels and price ÷ value with its word, their names in caption as
     the mockup has them; the bridge from the mechanical value, each line by the input's plain
     name, its reason's first sentence with places to break in a long run, a line whose step
     refused with no change, which the bridge draws as a dash, as the Research tab's records hand
     it one; the line of the Screen's Reviewed column where the figure is not the one it shows;
     then Save, off where nothing is unsaved and the figure is the held
     review's, or is refused with no review held, and Discard, off with nothing in the draft.
     While a trial or Save's write is out the figures wait, faint. */
  function valuationValue(shown, draft, status) {
    var d = filled(draft);
    var v = valuation;
    var base = v.read || shown;
    var value = shown.value;
    var held = shown.held;
    var mine = unsaved(d, base);
    var same = !!(held && held.same);
    /* A refused figure where no review is held: the Screen's Reviewed column is empty and a
       Save leaves it so, as the held review's own figure would. */
    var none = value.reviewed == null && (!held || held.value == null);
    var price = shown.snapshot;
    var head = h('p', { className: 'caption app-company__note' },
      'price ' + usd(price.price) + ', close ' + C.day(price.priceDate));
    var hero = h('div', { key: 'hero', className: 'app-valuation__hero' },
      value.reviewed == null ? h('p', { className: 'body app-refusal' }, value.refusal)
        : h(F.ValueCell, { value: value.reviewed, basis: 'reviewed', emphasis: 'strong',
          align: 'left' }),
      h('p', { className: 'caption app-valuation__state' + (mine ? ' is-unsaved' : '') },
        mine ? 'with your changes, not saved' : same ? 'saved' : 'on today\'s data, not saved'));
    var figures = [hero];
    if (value.reviewed != null) {
      var l = value.levels;
      var ratio = C.decimal(value.priceToValue, 2) +
        (value.designation ? ', ' + F.DESIGNATION[value.designation] : '');
      figures.push(h('div', { key: 'levels', className: 'app-kv app-valuation__block' }, [
        ['Buy below', usd(l.buy)],
        ['Fair band', usd(l.fairLow) + ' to ' + usd(l.fairHigh)],
        ['Trim above', usd(l.trim)],
        ['Price ÷ value', ratio]
      ].map(function (pair) {
        return h('div', { key: pair[0], className: 'app-kv__row' },
          h('span', { className: 'caption app-kv__k' }, pair[0]),
          h('span', { className: 'figure app-kv__v' }, pair[1]));
      })), h('div', { key: 'bridge', className: 'app-valuation__block' },
        h(F.ValueBridge, {
          mechanical: value.mechanical, reviewed: value.reviewed, hero: false,
          overrides: shown.bridge.map(function (line) {
            var entry = line.overrideId == null ? d.sets[line.tag] : null;
            return {
              tag: line.name, from: unbroken(figure(line.old, line.unit)) || '—',
              to: unbroken(figure(line.new, line.unit)) || '—',
              delta: line.delta == null ? undefined : line.delta,
              principal: line.principal, actor: line.actor,
              reason: breakable(brief(entry ? entry.reason : line.reason))
            };
          })
        })));
    }
    var line = null;
    if (!held || held.value == null) line = 'The Screen\'s Reviewed column is empty.';
    else if (mine || !held.same) {
      line = 'The Screen\'s Reviewed column: ' + usd(held.value) + ', made ' +
        C.day(P.localIso(held.madeAt)) + '.';
    }
    var busy = v.saving || v.waiting;
    var any = !!d.moat || d.resets.length > 0 || Object.keys(d.sets).length > 0;
    return C.panel('Value a share', head, h('div', null,
      h('div', {
        className: 'app-valuation__figures' + (v.out !== null || v.saving ? ' is-waiting' : '')
      }, figures),
      line ? h('p', { className: 'caption app-valuation__held' }, line) : null,
      status ? h('p', {
        className: 'caption app-valuation__status' + (status.caution ? ' is-refused' : '')
      }, status.text) : null,
      h('div', { className: 'app-valuation__actions' },
        h(F.Button, {
          variant: 'primary', disabled: busy || anyMisread(d) || (!mine && (same || none)),
          onClick: save
        }, 'Save as the reviewed value'),
        h(F.Button, { variant: 'secondary', disabled: busy || !any, onClick: discard },
          'Discard changes'))));
  }

  /* ---------------------------------------------------------------------------- the tab */

  /* The state started again on `answer`, the first read under the ticker `page`, or on none as
     the page leaves the ticker (6.6, the page's hook of leaving): the draft and its reasons
     dropped, the trial due or out dropped, a Save that waits on it ended, the sentence gone, and
     the turn moved on (era), so a trial's answer or a Save's write out lands on nothing. */
  function begin(answer, page) {
    var v = valuation;
    if (timer !== null) { clearTimeout(timer); timer = null; }
    latest++;
    era++;
    handed = answer;
    v.symbol = answer ? page : null;
    v.draft = emptyDraft();
    v.shown = v.read = answer;
    v.out = null;
    v.status = null;
    v.year = 4;
    v.open = true;
    v.more = false;
    v.reasons = {};
    v.saving = false;
    v.waiting = false;
    sent = figuresOf({ set: [], reset: [] });
  }

  /* A year of the formulas panel picked (6.4), by its select or a row of its table: the tab's
     state, which the panel draws; nothing is asked. */
  function pick(year) {
    valuation.year = year;
    C.redraw();
  }

  /* The tab on the page's answer (6.1) and the detail it read under the same ticker, the page's,
     its result's symbol: an answer under another ticker, another company's or another ticker of
     the same company (ruling R10), or under the ticker after the page left it, starts the state
     again, year 4 picked and the table of the years open; a new read under the same ticker with
     changes unsaved runs their trial on the new data, the old figures shown meanwhile, and with
     none is drawn as it is; the answer drawn before, drawn again, keeps the state, Save's answer
     kept as the read among it. The picked year and the table's state stay across a trial, a new
     read and the company's tabs; a year above the runway of the answer drawn, after a change of
     the moat class, falls to its last year. Then the two columns, the formulas panel and the
     Warnings panel under the Inputs panel (6.4, 6.5), waiting, faint, with the Value panel's
     figures while a trial or Save's write is out. */
  function drawValuation(answer, detail) {
    var v = valuation;
    var page = detail.result.symbol;
    if (v.symbol !== page) {
      begin(answer, page);
    } else if (answer !== handed) {
      handed = answer;
      v.read = answer;
      if (unsaved(v.draft, answer)) {
        trial(true);
      } else {
        latest++;
        v.out = null;
        v.shown = answer;
        sent = figuresOf({ set: [], reset: [] });
      }
    }
    var shown = v.shown;
    if (shown.steps && v.year > shown.steps.runway) v.year = shown.steps.runway;
    var steps = C.valuationSteps(shown.steps, v.year, v.open, pick, shown.inputs);
    var warnings = C.valuationWarnings(shown.flags);
    return h('div', { className: 'app-valuation' },
      h('div', { className: 'app-valuation__main' }, valuationInputs(shown, v.draft),
        steps || warnings ? h('div', {
          className: 'app-valuation__how' + (v.out !== null || v.saving ? ' is-waiting' : '')
        }, steps, warnings) : null),
      h('div', { className: 'app-valuation__side' },
        valuationValue(shown, v.draft, v.status)));
  }

  C.draw.valuation = drawValuation;
  C.onLeave(function () { begin(null); });
  C.valuationInputs = valuationInputs;
  C.valuationValue = valuationValue;
  C.valuationField = valuationField;
  C.valuationFigure = figure;
  C.valuationUnbroken = unbroken;
  C.valuation = valuation;
})();
