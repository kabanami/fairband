/* The Automatic updates block of the Settings view (spec 2026-11-27 automatic refresh, 4.5),
   loaded after agents.js and before settings.js, which draws it after the valuation settings and
   before the Agents section and loads it as the view opens. One form from GET /api/schedule, the
   values of schedule.json in the config folder, in the file's order: the switch Automatic
   updates, which stops every automatic call to FMP, the Seconds between price updates, the Days
   between full refreshes and the Time of day of the full refresh. Each row is laid out as a
   valuation setting's: the label, the server's line of help and the default at the left; at the
   right Reset while the value is not the default, the control with its unit, the range, and a
   refused save's sentence. The control follows the type of the field's default: the page's own
   checkbox for a true or false, a number field for a number, a text field for a text, the time.
   A change is saved as it is made, with no Save: a tick of the box, a field's change, Reset; each
   by PUT /api/schedule with that one name, after the saves made before it. A refusal's sentence
   stands under the field, which shows again what the server holds. The block redraws through the
   Settings view's render, which settings.js hands to load and section. */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var P = FairbandPage;
  var ROUTE = '/api/schedule';
  /* a number field's unit, a word as settings.js's */
  var UNITS = { price_seconds: ' seconds', full_days: ' days' };
  var WHOLE = /^\d+$/;
  var AGAIN = 'Reload the page to try again.';

  var state = {
    form: null, /* the form as GET /api/schedule serves it, or as the last save answered it */
    failed: null, /* why the form did not load */
    pending: {}, /* by name, { value } of the newest save in flight, shown until it answers */
    text: {}, /* by name, a field's text as typed and not yet saved */
    error: {} /* by name, a refused save's sentence */
  };
  var latest = 0;
  var writes = Promise.resolve(); /* the saves, one after another in the order made */

  /* ----------------------------------------------------------------- the load */

  /* The form; a value in flight, a typed text and a refused save's sentence stay. */
  function load(redraw) {
    var request = ++latest;
    P.getJson(ROUTE).then(function (form) {
      if (request !== latest) return;
      state.form = form;
      state.failed = null;
      redraw();
    }).catch(function (err) {
      if (request !== latest) return;
      state.failed = 'The Automatic updates section did not load: ' + err.message + '. ' + AGAIN;
      redraw();
    });
  }

  /* ------------------------------------------------------- values and words */

  /* The value a field's control shows: the newest one in flight, else the server's. */
  function shown(held, field) {
    return field.name in held.pending ? held.pending[field.name].value : field.value;
  }

  /* A value as its default's caption says it: on or off for the switch, the figure else. */
  function word(value) {
    if (value === true) return 'on';
    if (value === false) return 'off';
    return String(value);
  }

  /* ------------------------------------------------------------ the writes */

  /* A change saved as it is made: its one name and value put after every save made before it
     has answered, so a quick second change never lands before the first; the value shows while
     its save is in flight. Taken, the form is the answer and the prices are asked for at once
     (FairbandPage.prices), so the header and the rows follow the switch and the interval now,
     not at the next ask. Refused, the server's "<name>: <rule>" stands under the field, or
     "Not saved: <the server's sentence>." where it names none, as the valuation settings say it
     (FairbandPage.refusal), and a save that fails on the network is "Not saved: <the error>.";
     either way the field shows again what the server holds. A failure is said only while its
     save is the field's newest: one that a later save of the field overtook never shows, since
     the field shows the later save's answer. */
  function save(held, field, value, redraw) {
    var changes = {};
    var mine = { value: value };
    changes[field.name] = value;
    held.pending[field.name] = mine;
    delete held.error[field.name];
    redraw();
    writes = writes.then(function () {
      return P.api.put(ROUTE, { changes: changes });
    }).then(function (r) {
      if (r.ok) {
        latest++; /* a load begun before the save would answer with the old form */
        held.form = r.body;
        if (P.prices) P.prices.ask();
      } else if (held.pending[field.name] === mine) {
        var detail = P.refusalDetail(r);
        held.error[field.name] = detail.indexOf(field.name + ': ') === 0 ? detail
          : P.refusal('Not saved', r);
      }
    }, function (err) {
      if (held.pending[field.name] === mine) {
        held.error[field.name] = 'Not saved: ' + err.message + '.';
      }
    }).then(function () {
      if (held.pending[field.name] === mine) delete held.pending[field.name];
      redraw();
    });
  }

  /* A field's change, as the field is left or Enter is pressed: the text as typed is saved, the
     spaces at its ends taken off; in a number field a whole number as its figure, and any other
     text as it stands, a time's always, even one that reads as a whole number, so the server's
     rule refuses a wrong one in its own words. A text that reads as the value shown is no
     change. */
  function commit(held, field, redraw) {
    if (!(field.name in held.text)) return;
    var typed = held.text[field.name].trim();
    var number = typeof field.default === 'number';
    delete held.text[field.name];
    if (typed === String(shown(held, field))) redraw();
    else save(held, field, number && WHOLE.test(typed) ? Number(typed) : typed, redraw);
  }

  /* Reset: the default saved at once. Focus goes to the row's control, since Reset goes as the
     value becomes the default. */
  function reset(held, field, id, redraw) {
    delete held.text[field.name];
    save(held, field, field.default, redraw);
    var control = document.getElementById(id);
    if (control) control.focus();
  }

  /* ------------------------------------------------------------------ the view */

  /* The unit after a row's control, in the slot settings.js keeps as wide in every row, so the
     controls' right edges line up down the page; empty where the row has no unit. */
  function end(unit) {
    return h('span', { key: 'end', className: 'control app-set__unit app-set__end' }, unit);
  }

  /* A row's control, its help and a refused save's sentence tied to it, with the unit's slot
     after it, chosen by the type of the field's default: the page's own checkbox for the switch,
     ticked as the value shown; else a text field, which holds the text as typed and saves it at
     its change, with the numeric keyboard for a number and none for a text, the time, whose
     colon that keyboard lacks. The field takes the number fields' style either way, so the
     fields' right edges line up. */
  function control(held, field, id, error, redraw) {
    var described = id + '-help' + (error ? ' ' + id + '-error' : '');
    var invalid = error ? 'true' : null;
    if (typeof field.default === 'boolean') {
      return h('span', { className: 'app-set__part' },
        h('label', { className: 'control app-set__check' },
          h('input', {
            type: 'checkbox', id: id, 'aria-describedby': described, 'aria-invalid': invalid,
            checked: shown(held, field) === true,
            onChange: function (event) { save(held, field, event.target.checked, redraw); }
          })),
        end(''));
    }
    var typed = held.text[field.name];
    var number = typeof field.default === 'number';
    return h('span', { className: 'app-set__part' },
      h('input', {
        type: 'text', inputMode: number ? 'numeric' : null, autoComplete: 'off', spellCheck: false,
        id: id, className: 'control app-field app-set__num', 'aria-describedby': described,
        'aria-invalid': invalid,
        value: typed !== undefined ? typed : String(shown(held, field)),
        onChange: function (event) {
          held.text[field.name] = event.target.value;
          delete held.error[field.name];
          redraw();
        },
        onBlur: function () { commit(held, field, redraw); },
        onKeyDown: function (event) {
          if (event.key === 'Enter') commit(held, field, redraw);
        }
      }),
      end(UNITS[field.name] || ''));
  }

  /* A field's row, laid out as a valuation setting's: the label, the server's line of help and
     the default at the left; at the right Reset while the value shown is not the default, the
     control, the range where the field has one, and a refused save's sentence. */
  function row(held, field, redraw) {
    var id = 'automatic-' + field.name;
    var error = held.error[field.name] || null;
    return h('div', { key: field.name, className: 'app-set__row', 'data-automatic': field.name },
      h('div', { className: 'app-set__text' },
        h('label', { className: 'body app-set__label', htmlFor: id }, field.label),
        h('p', { id: id + '-help', className: 'caption app-set__what' }, field.help),
        h('p', { className: 'caption app-set__meta' }, 'default ' + word(field.default))),
      h('div', { className: 'app-set__edit' },
        h('div', { className: 'app-set__fields' },
          shown(held, field) !== field.default ? h(F.Button, {
            size: 'sm', className: 'app-set__reset',
            onClick: function () { reset(held, field, id, redraw); }
          }, 'Reset') : null,
          control(held, field, id, error, redraw)),
        field.range ? h('p', { className: 'caption app-set__range' }, field.range) : null,
        error ? h('p', { id: id + '-error', className: 'caption app-set__error' }, error) : null));
  }

  /* The block for `held`, a state as the block keeps its own: nothing before the form has
     loaded or failed to; else the heading, why the form did not load, the sentence of a
     schedule.json the server cannot use, once, above the rows, and a row for each field. */
  function block(held, redraw) {
    var form = held.form;
    if (!form && !held.failed) return null;
    return h('section', {
      className: 'app-set app-automatic', 'aria-labelledby': 'set-group-automatic'
    },
      h('h2', { id: 'set-group-automatic', className: 'title app-set__head' },
        'Automatic updates'),
      held.failed ? h('p', { className: 'caption app-set__error' }, held.failed) : null,
      form && form.fileError ? h('p', { className: 'caption app-status--caution' },
        form.fileError) : null,
      form ? form.fields.map(function (field) { return row(held, field, redraw); }) : null);
  }

  /* The block as the Settings view draws it, over the block's own state. */
  function section(redraw) {
    return block(state, redraw);
  }

  P.automatic = { load: load, section: section, block: block };
})();
