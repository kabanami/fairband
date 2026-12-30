/**
 * Fairband components (window.Fairband).
 *
 * Every component is presentational: it takes data and renders it. None of
 * them fetch, compute, sort or format a date into something other than what
 * the engine produced. Pass dates as ISO strings and numbers as numbers.
 */

/** Damodaran's six life-cycle phases, 1 = Start-up through 6 = Decline. */
export type Phase = 1 | 2 | 3 | 4 | 5 | 6;

/**
 * Who made a write. Sits on overrides, proposals, trades and policy edits —
 * never on a computed number, because the engine writes every value.
 */
export type Principal = 'owner' | 'agent' | 'system';

/**
 * Which inputs went into a computed number. `mechanical` = the system's own
 * inputs only; `reviewed` = one or more overrides are inside. It follows the
 * inputs in *this* number, not whether anyone ever touched the company.
 */
export type Basis = 'mechanical' | 'reviewed';

/** Where today sits relative to the value's validity window. */
export type Freshness = 'current' | 'aging' | 'expired';

/**
 * fairband: the price against the value at belief, in five bands (classifier-designation spec
 * 7.1). The engine's word, carried on the row; a component never derives it.
 */
export type Designation = 'well-below' | 'below' | 'near' | 'above' | 'well-above';

/**
 * fairband: the agent's stance, the word a published report takes: the brand book's three zone
 * words and avoid, the policy's `stance_words` (spec 2026-11-06 Tier 2, 13.1 and 18.1).
 */
export type AgentStance = 'buy' | 'hold' | 'trim' | 'avoid';

export interface MarkProps {
  /** Edge length in px. Square. Default 24. Below 20 the three bands fuse. */
  size?: number;
  /** `ink` draws it in one ink, for a ground the three colours cannot sit on. */
  tone?: 'colour' | 'ink';
  /** Accessible name. Pass `null` when a wordmark beside it already says it. */
  label?: string | null;
  className?: string;
}

export interface RunProgressProps {
  /** Size of the universe this run covers. 0 renders nothing. */
  total: number;
  /** Companies valued so far. */
  done: number;
  /** Companies the run could not value. */
  failed?: number;
  /** Pending is derived: total - done - failed. Never passed in. */
  /** A short lowercase verb phrase; `valuing` by default. */
  stage?: string;
  /** Makes the failed count a button. Wire it to showing those companies. */
  onShowFailed?: () => void;
  /** The header form: a fixed-width track and `2,841 of 4,112`. */
  compact?: boolean;
  className?: string;
}

/** What AppHeader needs to show a run in place of the engine stamp. */
export interface AppHeaderRun {
  total: number;
  done: number;
  failed?: number;
  stage?: string;
  onShowFailed?: () => void;
}

export interface AppHeaderView {
  id: string;
  label: string;
  /** A waiting count, e.g. proposals in the inbox. Omit or 0 renders nothing. */
  count?: number;
}

export interface AppHeaderProps {
  views?: AppHeaderView[];
  /** The `id` of the current view. */
  view?: string;
  onViewChange?: (id: string) => void;
  /** ISO timestamp of the last engine run. Rendered `29 Oct 2026, 03:12`. */
  engineRanAt?: string;
  /** A run in progress. Replaces `engineRanAt` while it is set, because the
      stamp describes the last finished run. */
  run?: AppHeaderRun;
  /** Overrides the wordmark. There is no reason to. */
  name?: string;
  /** Extra controls, placed left of the engine stamp. */
  children?: unknown;
  className?: string;
}

export interface ButtonProps {
  variant?: 'primary' | 'secondary' | 'quiet' | 'danger';
  size?: 'sm' | 'md';
  disabled?: boolean;
  type?: 'button' | 'submit' | 'reset';
  onClick?: (event: unknown) => void;
  /** fairband: a menu's toggle passes whether its menu is open; it reaches the button. */
  'aria-expanded'?: 'true' | 'false';
  /** fairband: a toggle passes whether it is on (spec 2026-11-06 Tier 2, 18.4). */
  'aria-pressed'?: 'true' | 'false';
  /** fairband: the control's name in full, where its text is short (Top ↑ is "Back to top"). */
  'aria-label'?: string;
  /**
   * fairband: given, the button is a link (`<a href>`) in the button's look, as Company page goes
   * to the company page (spec 2026-11-06 Tier 2, 18.2; spec 2026-11-16 company page, 11 and 13);
   * `type`, `disabled` and `onClick` are then not used.
   */
  href?: string;
  className?: string;
  children?: unknown;
}

export interface PhaseBadgeProps {
  /** fairband: `null` when the engine could not classify the company; renders an em dash. */
  phase: Phase | null;
  /** A shorter synonym only — never a different taxonomy. */
  label?: string;
  showLabel?: boolean;
  size?: 'sm' | 'md';
}

export interface PrincipalChipProps {
  principal: Principal;
  /** The agent's role: the model identifier it connected under, e.g. `claude-opus-5`. */
  actor?: string;
  /** The author's reason, verbatim. Shown as the chip's title. */
  reason?: string;
  /** ISO date or timestamp; rendered as `3 Dec 2026` with ISO in `datetime`. */
  at?: string;
  /** Gives the chip the prov-input-quiet ground, for a report header. */
  weight?: 'strong';
  /** Drops the border and ground, for a table cell. */
  compact?: boolean;
}

export interface BasisChipProps {
  basis: Basis;
  compact?: boolean;
  /** Drops the ƒ where the surrounding context already carries one. */
  showGlyph?: boolean;
}

export interface ValueCellProps {
  /** A number; formatted as money. With `format: 'plain'`, an already-formatted string. */
  value: number | string;
  format?: 'money' | 'plain';
  basis: Basis;
  freshness?: Freshness;
  /** `strong` uses figure-lg, for the single headline number on a detail view. */
  emphasis?: 'normal' | 'strong';
  align?: 'left' | 'right';
  /** Hide the basis word where a column header already names it. */
  showBasis?: boolean;
  asOf?: string;
  observedAt?: string;
  enteredAt?: string;
  showDates?: boolean;
}

export interface Override {
  /** The MCP tag that was overridden. */
  tag: string;
  /** Already-formatted: these may be percentages, multiples or money. */
  from: string;
  to: string;
  /** This override's contribution to the reviewed value, in the same unit as `mechanical`. */
  delta: number;
  principal: Principal;
  actor?: string;
  reason?: string;
}

export interface ValueBridgeProps {
  mechanical: number;
  reviewed: number;
  /** In the order they apply. Reordering them would misstate which input did what. */
  overrides: Override[];
  note?: string;
  /**
   * fairband: `false` sets the reviewed sum in `figure`, under a page's one headline figure
   * (CompanyReport's one hero; spec 2026-11-06 Tier 2, 18.4). Absent, it is `figure-lg`.
   */
  hero?: boolean;
}

export interface BandMeterProps {
  /** The fair band, per share. */
  low: number;
  high: number;
  /**
   * The market price, per share. fairband: no word is derived from it, and the head draws none
   * (spec 2026-11-27 automatic refresh, 4.6 point 6).
   */
  price: number;
  /**
   * The point estimate inside the band. Defaults to the band's midpoint. fairband: it sets the
   * scale, 0.45 to 1.55 times it, widened only so that each level keeps a tenth of it clear of
   * either end; at or below zero the scale spans every point with 12% of padding (spec 2026-11-23
   * refresh experience, 4.7).
   */
  fairValue?: number;
  /** The thresholds that bound the buy and trim zones. */
  buyLevel?: number;
  trimLevel?: number;
  width?: number;
  /** `false` hides the three threshold labels below the track. */
  showScale?: boolean;
  caption?: string;
  /**
   * fairband: the reviewed value a share, a second marker on the track in ink, and "reviewed
   * $283.00" after the caption; no word is derived from it (spec 2026-11-06 Tier 2, 18.2). Like
   * the price, it never sets the scale of a value above zero and is pinned at an end beyond it,
   * with no break mark of its own; for a value at or below zero, the price and it are among the
   * points the scale spans (spec 2026-11-23 refresh experience, 4.7). `null` or absent draws
   * none.
   */
  reviewedValue?: number | null;
  /**
   * fairband: the head's gap text, price ÷ value and the value's name in one form ("0.82 × the
   * reviewed value"); `''` draws none; absent keeps the derived "17.8% below fair value" (spec
   * 2026-11-06 Tier 2, 18.2 item 2, plan 4).
   */
  gap?: string;
  /**
   * fairband: `false` sets the head's price in `figure`, under a page's one headline figure
   * (CompanyReport's one hero; spec 2026-11-06 Tier 2, 18.4). Absent, it is `figure-lg`.
   */
  hero?: boolean;
  /**
   * fairband: the title of the fair value's marker on the track (`fb-band__fairmark`), the hover
   * of the mechanical value it stands for, `warningsHover(words, note)` (spec 2026-11-19 7.5).
   * Absent, the marker has none.
   */
  fairTitle?: string;
  /**
   * fairband: the title of the caption (`fb-band__caption`), the hover of the mechanical value it
   * names on a reviewed row, "mechanical $196.50", `warningsHover(words, note)`
   * (spec 2026-11-19 7.5). Absent, the caption has none.
   */
  captionTitle?: string;
  /**
   * fairband: `true` takes the all-zero decimals off the band's two labels and the head's price,
   * $108.00 as $108, a figure with any other decimal kept ($12.50); the caption and the markers'
   * titles keep theirs. Absent, every figure is as before (spec 2026-12-17 slides view, 9).
   */
  tidy?: boolean;
}

export interface ValidityWindowProps {
  asOf: string;
  observedAt: string;
  enteredAt: string;
  validFrom: string;
  validUntil: string;
  /** The engine's clock, never the browser's. Defaults to `enteredAt`. */
  today?: string;
  tag?: string;
  /**
   * fairband: the fraction of the window after which the value reads aging, the effective
   * `aging_fraction` setting (spec 2026-11-04 8.2); 0.6667 by default. The state is judged on
   * whole days, as the screen's Freshness column is.
   */
  agingFraction?: number;
}

export interface TaggedInputProps {
  label: string;
  /** The stable MCP tag, e.g. `growth.rev_cagr_5y`. Agents address this string. */
  tag: string;
  value: string | number;
  unit?: string;
  /** Required before the change can be saved. */
  reason?: string;
  /** Defaults to `owner`. */
  principal?: Principal;
  actor?: string;
  locked?: boolean;
  onChange?: (event: unknown) => void;
}

/** An agent writes three kinds of record; only a proposal waits for the Owner. */
export type OverrideState =
  | 'applied'
  | 'refused-locked'
  | 'refused-evidence'
  | 'refused-unit'
  | 'refused-not-input'
  | 'conflict-stale'
  /** fairband: the store's two other states (spec 2026-11-06 Tier 2, 18.3). */
  | 'refused-route'
  | 'dropped';

/** `lasting` stays until an updated valuation is asked for; `period-tied` ends with its period. */
export type Lifetime = 'lasting' | 'period-tied';

export interface EvidenceItem {
  /** A source document, a finding, a base rate, or a URL the server stores as text. */
  kind: 'document' | 'finding' | 'base rate' | 'url' | string;
  ref: string;
  note?: string;
}

export interface OverrideRecordProps {
  /** The input's tagged path, e.g. `wacc.erp`. One input per record. */
  tag: string;
  /** Already formatted: these may be percentages, multiples or money. */
  from: string;
  to: string;
  lifetime?: Lifetime;
  /** The period or data point a period-tied override ends with. */
  period?: string;
  reason?: string;
  /** Required on an override, unlike on a note. */
  evidence?: EvidenceItem[];
  principal?: Principal;
  actor?: string;
  /** Default `applied`. The server has already decided by the time this renders. */
  state?: OverrideState;
  /** On anything but `applied`: the rule that stopped it, in terms the agent can act on. */
  message?: string;
  revisionFrom?: string;
  revisionTo?: string;
  /** On `applied`: the effect on the value, per share. */
  effect?: number;
  reviewed?: number;
  validUntil?: string;
  /**
   * fairband: on `applied` with no `effect`, the sentence the Result row shows instead of an
   * empty figure, as for an override outside a valued review (spec 2026-11-06 Tier 2, 18.3).
   */
  resultNote?: string;
}

/**
 * A plain string, or a number that traces to a stored fact or an engine metric, with the period
 * it claims when it names one.
 *
 * fairband: a section's parts are read as the agent wrote them, the shape the reader renders as
 * blocks (spec 2026-11-06 Tier 2, 13.1 and 18.4): a plain part may hold line breaks; a blank line
 * starts a paragraph; a line that opens with `- ` or `• ` is a bullet and one that opens with
 * `1. ` (one or two digits, `.` or `)`, then white space) a numbered item; lines that open with
 * `|` are a table, the `|---|` row under its header row; `**bold**` sets bold. A cite is inline in
 * any of them, a table's cell included. Nothing else is rendered: no heading mark, link, nested
 * list or image.
 */
export type ReportPart = string | { cite: string; ref: string; period?: string };

export interface ReportSection {
  heading?: string;
  /** fairband: rendered as paragraphs, lists, tables and bold, as `ReportPart` says (13.1). */
  parts: ReportPart[];
}

/**
 * fairband: one piece of a section's text, a run of plain text with no line break or a cite
 * (spec 2026-11-17 research tab, 9). A line, an item and a cell are each a list of pieces.
 */
export type ReportPiece = ReportPart;

/**
 * fairband: one block of a section's text as `reportText.read` gives it
 * (spec 2026-11-17 research tab, 9): a paragraph's `items` are its lines; a list's its items, a
 * numbered list's from `start`; a table's its rows of cells, under its `head` rows (none without
 * a `|---|` row).
 */
export type ReportBlock =
  | { kind: 'p'; items: ReportPiece[][] }
  | { kind: 'ul'; items: ReportPiece[][] }
  | { kind: 'ol'; items: ReportPiece[][]; start: number }
  | { kind: 'table'; items: ReportPiece[][][]; head: ReportPiece[][][] };

export interface ReportFinding {
  /** Section, paragraph and citation index — the agent has to find the one number. */
  where: string;
  /** The server's words: unresolved reference · wrong unit · wrong period · wrong snapshot · a number with no reference · a derived figure the engine has not emitted. */
  what: string;
  detail?: string;
}

export interface ReportReaderProps {
  mode?: 'valuation review' | 'full report';
  state?: 'published' | 'rejected';
  revision?: string;
  /**
   * fairband: absent, a published report draws no cites line; the report page passed them
   * (spec 2026-11-06 Tier 2, 18.2 and 18.4). Given, the line says what the report rests
   * on in the reader's words, each date in words and no record's id: "On the data of 4 Nov 2026 ·
   * priced that day · valid until 27 Jan 2027 · reuses the full report of 3 Nov 2026"
   * (spec 2026-11-15 7). Each date is an ISO date.
   */
  cites?: {
    /** The date of the data the report's valuation rests on. */
    dataDate?: string;
    /** The price's date: "priced that day" when it is `dataDate`; absent or `null`, none. */
    priceDate?: string | null;
    /** The last day the report's value is valid; absent or `null`, none. */
    validUntil?: string | null;
    /** The date of the full report a valuation review reuses. */
    reusesFullReportOf?: string;
  };
  /**
   * fairband: each section's text as blocks, `<p>`, `<ul>` or `<ol start>`, and a table in a
   * scroller with its header row, bold and the cites inline in any of them (spec 2026-11-06
   * Tier 2, 13.1 and 18.4).
   */
  sections?: ReportSection[];
  /**
   * fairband: each cite's footnote number by its ref (ref → n), as the report's references
   * number them: a cited number keeps its dotted underline and its ref in the title and is
   * followed by `[n]` as a superscript; a ref the map lacks has none (spec 2026-11-06 Tier 2,
   * 13.1 and 18.4).
   */
  footnotes?: Record<string, number>;
  /**
   * fairband: the charts the caller draws for a section, by the section's heading: each sits
   * under its heading, above the section's sentences (spec 2026-11-06 Tier 2, 18.4).
   */
  charts?: Record<string, unknown>;
  /** On `rejected`. The published report is unchanged either way. */
  findings?: ReportFinding[];
  appendixes?: boolean;
}

export interface ProposalCardProps {
  kind: 'trade' | 'policy change' | 'thesis revision';
  principal?: Principal;
  actor?: string;
  reason?: string;
  evidence?: EvidenceItem[];
  /** The exact change as the server will apply it. Shown, never summarised. */
  payload?: Record<string, unknown> | Array<[string, unknown]>;
  targetRevision?: string;
  at?: string;
  state?: 'pending' | 'stale' | 'confirmed' | 'rejected';
  /** On `stale`: the revision the target moved to. A new proposal is needed. */
  currentRevision?: string;
  by?: string;
  /** On `confirmed`: the resulting record. */
  record?: string;
  /** On `rejected`: the Owner's reason. */
  rejectionReason?: string;
  onConfirm?: () => void;
  onReject?: () => void;
}

export interface ConfirmDialogProps {
  title?: string;
  payload?: Record<string, unknown> | Array<[string, unknown]>;
  targetRevision?: string;
  /** `stale` disables the confirm rather than closing the dialog. */
  state?: 'open' | 'stale' | 'confirming' | 'done';
  onConfirm?: () => void;
  onReject?: () => void;
  onCancel?: () => void;
  onReload?: () => void;
  /** fairband: the Confirm button's variant, `primary` by default; `danger` where the confirmed
   * write is a delete. Without `targetRevision` the dialog shows no revision line, and without
   * `onReject` no Reject. */
  confirmVariant?: 'primary' | 'danger';
  /** fairband: the sentence under the title, in place of "This cannot be undone." for a write
   * the reader can undo, as a setting is by Reset (spec 2026-11-04 8.5). */
  note?: string;
}

export interface ScreenRow {
  ticker: string;
  name: string;
  /** fairband: `null` when the engine could not classify the company. */
  phase: Phase | null;
  /**
   * fairband: the fair band, the fair value and the buy and trim levels follow the reviewed value
   * where `reviewed` is filled: the current review's, or on a refused row the secondary
   * valuation's standing in; else they are the engine's. `mechanical` keeps the engine's value
   * (spec 2026-11-06 Tier 2, 18.1, plan 3).
   */
  fairLow: number;
  fairHigh: number;
  fairValue?: number;
  /** fairband: `null` on a refusal that `reviewed` does not fill. */
  buyLevel?: number | null;
  trimLevel?: number | null;
  price: number;
  /**
   * fairband: the day's change in percent, `0.82` for `+0.82%`, of the live quote or of the
   * stored quote whose price is the row's; `null` where there is none, and the Day cell then
   * shows an em dash (spec 2026-11-27 automatic refresh, 4.6 point 4).
   */
  dayChange?: number | null;
  /** Computed from the system's own inputs only. */
  mechanical: number;
  /**
   * Computed with the overrides inside. `null` when there are none.
   * fairband: the current review's value on the row's snapshot, or one that snapshot reprices;
   * else, where the route refused, the newest secondary valuation's value a share there, the
   * fallback standing in where neither the route nor the review gives a value; `null` otherwise
   * (spec 2026-11-06 Tier 2, 11 and 18.1). Where it is filled, the row's band, levels, price ÷ value and designation
   * are its record's (18.1, plan 3).
   */
  reviewed: number | null;
  /** How many overrides are inside the reviewed value. */
  overrides?: number;
  /** fairband: an ISO timestamp; the Entered cell shows its date, the full ISO in `datetime`. */
  enteredAt?: string;
  freshness?: Freshness;
  selected?: boolean;
  /** Derived, like every value: price x shares at the last run. */
  cap?: CapSize;
  /** One of SECTORS. A fact about the company, not a judgement. fairband: `null` when unknown. */
  sector?: string | null;
  /** fairband: the industry, the level under the sector; `null` when unknown (B-32). */
  industry?: string | null;
  /**
   * fairband: the extra columns (spec 6.3). Fractions (`impliedGrowth`, `expectedReturn`, the
   * changes, `fromHigh52w`, `fromLow52w`, `drawdown`) render as percentages; dates are ISO.
   * `null` renders an em dash. `fromHigh52w` and `fromLow52w` are the price against the 52-week
   * high and low, price ÷ level − 1 (the founder, 2026-12-04).
   */
  capBand?: string | null;
  marketCap?: number | null;
  moat?: string | null;
  impliedGrowth?: number | null;
  expectedReturn?: number | null;
  epv?: number | null;
  peReported?: number | null;
  peForward?: number | null;
  high52w?: number | null;
  low52w?: number | null;
  fromHigh52w?: number | null;
  fromLow52w?: number | null;
  change1y?: number | null;
  change3y?: number | null;
  change5y?: number | null;
  drawdown?: number | null;
  /**
   * fairband: the Quality rank (spec 2026-12-27 quality rank, 10): `quality`, the exact rank from
   * above 0 to 100, 100 best, which the Quality cell draws as a bar of five segments, its whole
   * number `formatRank(quality)`; `qualityParts`, the five part ranks the bar's name and tooltip
   * read; and `qualityNote`, the reason a company with a record has no rank, the title of the
   * cell's em dash. The first two are `null` without a rank, all three without a record.
   */
  quality?: number | null;
  qualityParts?: {
    returns: number;
    stability: number;
    cashConversion: number;
    dilution: number;
    safety: number;
  } | null;
  qualityNote?: string | null;
  /**
   * fairband: the plain words of the row's quality warnings, the snapshot's and never a review's,
   * in the order of its flags; `[]` on a placeholder. Given `mechanicalNote`, the Mechanical cell
   * of a row with a value names them in its title (`warningsHover`). `marked` puts the warnings
   * mark before the figure: true where the row has a mechanical value, no reviewed value and the
   * policy's count of warnings or more (spec 2026-11-19 7.5). The Flags and the Warnings columns
   * have gone, so no column reads the row's flags or their count.
   */
  warnings?: string[];
  marked?: boolean;
  /**
   * fairband: the ids of the watchlists the company is on; the Watchlists column names them from
   * the `watchlists` prop. `watched` fills the mark: true when the company is on one or more
   * (spec 2026-11-04 9.4).
   */
  watchlists?: number[];
  watched?: boolean;
  /** The refusal reason; `null` when the engine gave a value, and the cell is then empty. */
  refusal?: string | null;
  priceDate?: string | null;
  dataDate?: string;
  validUntil?: string;
  /**
   * fairband: a growth row's target margin and the margin its price needs, fractions rendered as
   * percentages; a row refused for its target margin has `impliedMargin` alone.
   */
  targetMargin?: number | null;
  impliedMargin?: number | null;
  /**
   * fairband: a Start-up row's year-10 revenue the price needs, in dollars, and the years its
   * cash covers the trailing burn (`null` when not burning); a Decline row's synthetic rating
   * ("—" with no net debt), its ten-year default probability π and the decline rate its price
   * implies, fractions rendered as percentages, its Altman Z″ and its Piotroski F ("6 of 9").
   * `null` on every other row.
   */
  requiredRevenue?: number | null;
  burnCover?: number | null;
  rating?: string | null;
  distressProbability?: number | null;
  altmanZ?: number | null;
  piotroskiF?: string | null;
  impliedDeclineRate?: number | null;
  /**
   * fairband: price ÷ value and its word, at the reviewed value where `reviewed` is filled and at
   * the latest price (spec 2026-11-06 Tier 2, 18.1, plan 3); `null` on a refusal that `reviewed`
   * does not fill, a placeholder and a snapshot valued before the designation, and the Price vs
   * value cell then shows an em dash.
   * fairband: the cell shows price ÷ value, `0.85x`, two decimals always, the word its hover (spec
   * 2026-11-27 automatic refresh, 4.6 point 5).
   */
  priceToValue?: number | null;
  designation?: Designation | null;
  /**
   * fairband: the four edges the row's word was read on, as multiples of the value, in band
   * order; `null` where the row has no value to read a word on. No column draws it: a live price
   * is read against it (spec 2026-11-27 automatic refresh, 4.2).
   */
  edges?: number[] | null;
  /**
   * fairband: the agent's stance, the word of the company's latest published report; `null`
   * without a report, and the Stance cell then shows an em dash. The word takes `ink-faint`, its
   * title saying so, when `covered.expired` (spec 2026-11-06 Tier 2, 18.1).
   */
  agentStance?: AgentStance | null;
  /**
   * fairband: the coverage mark's record: the latest published report's time (ISO), its actor
   * (the principal for a report that names none) and whether the validity window of the snapshot
   * it rests on has expired; `null` without a report, and the Ticker cell then draws no mark
   * (spec 2026-11-06 Tier 2, 18.1).
   */
  covered?: { at: string; actor: string; expired: boolean } | null;
  /**
   * fairband: the figures a run changed on the row, by their keys, each `true` (spec 2026-11-23
   * refresh experience, 4.2): the cell of each changed column takes the class `fb-changed`, a
   * tint that fades in 1.2 seconds; the Fair band's cell takes it for `fairLow` or `fairHigh`.
   * `priceMove` is the price's direction where it moved between two numbers, `1` up and `-1`
   * down: ▲ or ▼ before the price. The page sets both as the rows a run's end read land and
   * takes them off once the tint and the arrow have gone.
   * fairband: the arrow carries `fb-up` or `fb-down` where `priceMove` is set, so it takes the
   * move's colour; the page sets both at a price update too (spec 2026-11-27 automatic refresh,
   * 4.6 point 3).
   * fairband: the price's cell takes no tint, neither a colour nor the grey, even where
   * `changed.price` is set: its arrow alone marks a price that moved, at full strength for 2.5
   * seconds, then fading in 0.5, so it stays 3 seconds (spec 2026-11-27 automatic refresh, 4.6
   * point 3; the founder, 2026-11-28).
   */
  changed?: { [key: string]: true };
  priceMove?: 1 | -1;
  /**
   * fairband: `true` where the row's price is live, the page's last answer of the live prices
   * having quoted the company; absent else. The page alone sets it. The Price and the Day cell
   * then carry `fb-live`, which paints the grey box behind their figures, and the arrow stands 4px
   * before the box (spec 2026-11-27 automatic refresh, 4.6 point 11; the founder, 2026-11-28).
   */
  livePrice?: true;
  /**
   * fairband: a holding's figures from the owner's transactions, the portfolio's seven columns,
   * drawn under `scope: 'portfolio'` alone (spec 2026-12-09 portfolio, 10.3): the shares held,
   * up to six decimals; the average cost a share, with its cents; the cost basis and the market
   * value in whole dollars; the gain in whole dollars with its sign; the gain and the weight,
   * fractions rendered as percentages to one decimal, the gain with its sign. `null` renders an
   * em dash.
   */
  shares?: number | null;
  cost?: number | null;
  costBasis?: number | null;
  marketValue?: number | null;
  gainValue?: number | null;
  gain?: number | null;
  weight?: number | null;
  /**
   * fairband: `true` on a holding whose company left the Screen: the Price cell shows its stored
   * price in caution, its title "Price of 3 Nov 2026: the company is no longer on the Screen",
   * the date `priceDate`'s (spec 2026-12-09 portfolio, 10.5).
   */
  offScreen?: boolean;
  /**
   * fairband: `true` on the row under the pointer, or the row of the strip's part under it: the
   * row takes `is-pointed`, the hover's ground (spec 2026-12-09 portfolio, 10.4).
   */
  pointed?: boolean;
  /** Rows may carry anything else the caller filters or sorts on; the
      component reads only the fields above. */
  [key: string]: unknown;
}

/** The four buckets above the universe's size floor. */
export type CapSize = 'mega' | 'large' | 'mid' | 'small';
/**
 * fairband: a band of the Quality filter, the count of segments a rank fills in the Quality
 * column's bar (`qualitySegments`): 5 is the ranks 81 to 100 and 1 the ranks 0 to 20 (B-484).
 */
export type QualityBand = 1 | 2 | 3 | 4 | 5;

/**
 * What the Filters menu holds. Empty arrays and false flags mean no narrowing;
 * a non-empty array is a whitelist. The component never applies any of it —
 * it reports changes and the caller filters `rows`.
 */
export interface ScreenFilters {
  /** fairband: the price-vs-value words; a row without one matches none. */
  designation: Designation[];
  /**
   * fairband: the agent's stance words; a row without a published report matches none (spec
   * 2026-11-06 Tier 2, 18.1).
   */
  stance: AgentStance[];
  phase: Phase[];
  /** fairband: the Quality bands; a row with no rank matches none (B-484). */
  quality: QualityBand[];
  cap: CapSize[];
  /** Sector names, as they appear in SECTORS. */
  sector: string[];
  /** fairband: industry names, as `industries` lists them; a row without one matches none. */
  industry: string[];
  /** Hide companies whose reviewed value is null. */
  reviewedOnly: boolean;
  /** Hide companies whose value is past its validity window. */
  hideExpired: boolean;
  /** fairband: watchlist ids; a row on any of them matches (spec 2026-11-04 9.4). */
  watchlist: number[];
}

export interface ScreenTableProps {
  /** Already filtered and sorted. The component does neither. */
  rows: ScreenRow[];
  /**
   * Visible column keys. Defaults to DEFAULT_COLUMNS; ticker and price always show.
   * fairband: ordered; the table renders in this order and a header drop calls `onColumnsChange`
   * with the new order. Given `onColumnsChange`, each header cell is draggable; the dragged
   * column takes the target's index. A locked column the list leaves out still shows, ticker
   * first and price last; unknown keys are left out. The chooser lists the columns in this
   * order, then the rest in catalog order.
   */
  columns?: string[];
  /** Makes the chooser live. Without it the chooser renders inert. */
  onColumnsChange?: (columns: string[]) => void;
  /** `false` hides the bar with the footnote and the chooser. */
  chooser?: boolean;
  dense?: boolean;
  /**
   * For the header indicator only; sorting happens in the engine. fairband: between two reads
   * the page orders the rows itself for the seven columns that follow a live price, `price`,
   * `dayChange`, `designation`, `peReported`, `peForward`, `fromHigh52w` and `fromLow52w`, by the
   * engine's rule: a row with no figure last in either direction, equal figures in ticker order
   * (spec 2026-11-27 automatic refresh, 4.6 point 8; the founder, 2026-12-04). The component
   * still sorts nothing.
   */
  sort?: { column: string; direction: 'asc' | 'desc' };
  /**
   * fairband: called with a column key when its header is clicked, or focused and given Enter or
   * Space. The consumer asks the engine for the new order; the component sorts nothing. Without
   * it the headers are inert. Each header cell carries its key in `data-key`.
   */
  onSort?: (column: string) => void;
  /**
   * fairband: called with the row when it is clicked, or focused and given Enter or Space. Given
   * it, each row takes `tabindex="0"` and stays a native row; without it the rows are inert. A
   * row with `selected` carries `aria-current="true"`.
   */
  onOpen?: (row: ScreenRow) => void;
  /**
   * fairband: called with the row when its watchlist mark is clicked, or focused and given Enter
   * or Space; the row does not open. Given it, the Ticker cell leads with the mark, filled when
   * the row is `watched`; without it there is no mark (spec 2026-11-04 9.4).
   */
  onWatch?: (row: ScreenRow) => void;
  /**
   * fairband: the address of the row's company page. Given it, the ticker's text in the Ticker
   * cell is a link to it, whose click, or Enter on it, stops at the link and never opens the row;
   * without it the ticker is the cell's text (spec 2026-11-16 company page, 12). Given it, the
   * company's name in the Company cell is a link to the same address, out of the Tab order, on a
   * row that has a name (the founder, 2026-11-24).
   */
  companyHref?: (row: ScreenRow) => string;
  /**
   * fairband: the user's watchlists, whose names the Filters menu's WATCHLISTS section, the
   * watchlist chip and the Watchlists column read. Without it the menu has no such section.
   */
  watchlists?: { id: number; name: string }[];
  /**
   * fairband: `false` leaves the WATCHLISTS section, and the rule before it, out of the Filters
   * menu, as on the watchlist page, whose selector chooses the list (spec 2026-11-22 7.1); the
   * watchlist chip and the Watchlists column still read `watchlists`.
   */
  listFilter?: boolean;
  /**
   * fairband: the note on a mechanical value (spec 2026-11-19 7.5). Given it, the Mechanical
   * column's head has the note as its title, and a Mechanical cell with a value has
   * `warningsHover(row.warnings || [], note)` as its title, the `WarningMark` before the figure
   * where the row is `marked`; a cell with no value, an em dash, has neither. Without it the cell
   * is the figure alone. A column may carry a title for its head; the Mechanical column alone
   * does.
   */
  mechanicalNote?: string;
  /** Free text, shown in the FIND field. Supplying `onQueryChange` is what
      makes the field appear at all. */
  query?: string;
  onQueryChange?: (query: string) => void;
  /** Current filter state. Supplying `onFiltersChange` is what makes the
      Filters menu appear. */
  filters?: ScreenFilters;
  onFiltersChange?: (filters: ScreenFilters) => void;
  /** Overrides the eleven GICS sectors in the menu. There is rarely a reason. */
  sectors?: string[];
  /**
   * fairband: the industries the menu's INDUSTRY section lists, those of the chosen sectors as
   * the caller finds them; an empty list draws one line that asks for a sector, and without the
   * prop there is no section (B-32).
   */
  industries?: string[];
  /** Size of the unfiltered universe. With it the bar says `41 of 4,112`
      and offers Clear; without it the bar falls back to `footnote`. */
  total?: number;
  /** Free text for the count slot. Ignored when `total` is given. */
  footnote?: string;
  /**
   * fairband: the view that draws the table. A catalog column may carry a scope: the table draws
   * it, and the Columns menu offers it, only under that scope. The Screen and a watchlist pass
   * none; the portfolio passes `'portfolio'`, which draws and offers its seven columns beside
   * every other, and whose menu's reset returns `PORTFOLIO_COLUMNS` and reads "Reset to the
   * default fourteen" (spec 2026-12-09 portfolio, 10.3).
   */
  scope?: 'portfolio';
  /**
   * fairband: called with the row when the pointer enters it, and with `null` when it leaves; the
   * portfolio marks the row's part of its strip by it (spec 2026-12-09 portfolio, 10.4). Without
   * it the table hears neither.
   */
  onPoint?: (row: ScreenRow | null) => void;
}

/**
 * fairband: the plain words of the warnings a mark stands for, in the row's order (spec
 * 2026-11-19 7.5).
 */
export interface WarningMarkProps {
  words: string[];
}

/* ---------------------------------------------------------------- charts */

export interface BandPoint {
  period: string;
  price: number;
  /**
   * fairband: `null` both where no band is in force, before the first snapshot or on a refused
   * one: the period draws the price alone (spec 2026-11-06 Tier 2, 18.4).
   */
  fairLow: number | null;
  fairHigh: number | null;
  freshness?: Freshness;
}

export interface BandHistoryProps {
  series: BandPoint[];
  title?: string;
  subtitle?: string;
  basis?: Basis;
  height?: number;
  width?: number;
  tableView?: boolean;
  /**
   * fairband: `true` takes the all-zero decimals off the price's end label and the axis's ticks,
   * $100.00 as $100 and 1.0K as 1K, a figure with any other decimal kept; the tooltip and the
   * table twin keep theirs. Absent, every figure is as before (spec 2026-12-17 slides view, 9).
   */
  tidy?: boolean;
}

export interface BarPoint {
  period: string;
  value: number;
  freshness?: Freshness;
  /** fairband: a bar that is not a fiscal year: the trailing twelve months, or an estimate. */
  kind?: 'trailing' | 'estimate';
  /** fairband: the period in words, for the table twin and the tooltip; the period when absent. */
  label?: string;
  /**
   * fairband: a second measure's value at the bar, the operating margin over revenue on a slide,
   * the one exception to one measure per chart: drawn as a line over the bars on a linear scale
   * of its own with no axis, its zero on the bars' baseline, each point's figure in a small box; a
   * point below zero stands under the baseline, which rises at most two fifths of the plot (spec
   * 2026-12-17 slides view, 14). A series with a bar below zero draws no line.
   */
  line?: number;
}

export interface HistoryBarsProps {
  /** One measure per chart. Two measures are two charts, never two y-axes. */
  series: BarPoint[];
  title: string;
  unit?: string;
  format?: (value: number) => string;
  /**
   * fairband: a measure whose lower values are the better ones (net debt over EBITDA, the share
   * count's change): crossing zero, chart-pos is below it and chart-neg above (spec 2026-11-06
   * Tier 2, 18.4).
   */
  inverse?: boolean;
  /** fairband: what the bars run by, for the accessible name; 'fiscal year' when absent. */
  by?: string;
  /**
   * fairband: a figure on each bar, for a slide, which has no hover, its minus the sign U+2212
   * where `format` wrote a hyphen; the chart then draws no grid and no axis of values, the last bar
   * that is not an estimate takes the heavier figure, and the period axis centres each label
   * under its bar and names every bar where the labels fit (spec 2026-12-17 slides view, 14).
   */
  values?: boolean;
  /** fairband: the bars' name in the legend a point's `line` brings; the title when absent. */
  name?: string;
  /** fairband: the line's name, in its legend and over its column in the table twin. */
  lineName?: string;
  /** fairband: the format of the line's figures, compact when absent; a hyphen reads U+2212. */
  lineFormat?: (value: number) => string;
  basis?: Basis;
  height?: number;
  width?: number;
  tableView?: boolean;
}

/** fairband: a multiple's value at a period; `null` is a gap in the line (18.4). */
export interface MultiplePoint {
  period: string;
  value: number | null;
}

/**
 * fairband: a multiple's history against its own average (spec 2026-11-06 Tier 2, 18.4 and 13.7),
 * in BandHistory's marks: a line in chart-1, the average a chart-context reference line labelled
 * at its right end, the last value labelled at the line's end; the table twin behind `tableView`.
 */
export interface MultipleHistoryProps {
  series: MultiplePoint[];
  /** The reference line's figure: the series' average. */
  average: number;
  /** The reference line's words, over its figure at the line's right end; `average` absent. */
  averageLabel?: string;
  title: string;
  subtitle?: string;
  /** Written after a figure in the labels, the tooltip and the table; `x` absent. */
  unit?: string;
  basis?: Basis;
  height?: number;
  width?: number;
  tableView?: boolean;
  /**
   * fairband: `true` takes the all-zero decimals off every figure the chart writes with its unit,
   * the last value's and the average's labels, the tooltip's and the table twin's, 25.0x as 25x,
   * a figure with any other decimal kept. Absent, every figure is as before (spec 2026-12-17
   * slides view, 9).
   */
  tidy?: boolean;
}

export interface SpreadPoint {
  period: string;
  roic: number;
  wacc: number;
  freshness?: Freshness;
}

export interface SpreadChartProps {
  series: SpreadPoint[];
  title?: string;
  subtitle?: string;
  /**
   * fairband: the hurdle's name in the legend, the tooltip and the table twin; `WACC` absent. The
   * Research tab's is "Hurdle rate", the policy's required return (spec 2026-11-06 Tier 2, 18.4).
   */
  hurdleLabel?: string;
  basis?: Basis;
  height?: number;
  width?: number;
  tableView?: boolean;
  /**
   * fairband: `true` takes the all-zero decimals off the two end labels, ROIC's and the hurdle's,
   * 9.0% as 9%, a figure with any other decimal kept (17.8%); the tooltip and the table twin keep
   * theirs. Absent, the labels are as before (spec 2026-12-17 slides view, 9).
   */
  tidy?: boolean;
}

export interface SensitivityGridProps {
  rows: string[];
  cols: string[];
  /**
   * cells[row][col] = value per share at that pair of assumptions. fairband: `null` where the
   * engine valued none: no fill and an em dash (spec 2026-11-06 Tier 2, 18.4).
   */
  cells: (number | null)[][];
  /** Today's price. Cells are coloured by distance from this, not by magnitude. */
  price: number;
  current?: { row: number; col: number };
  rowLabel?: string;
  colLabel?: string;
  basis?: Basis;
  title?: string;
  subtitle?: string;
  /**
   * fairband: `true` takes the all-zero decimals off each cell's figure and the subtitle's price,
   * $120.00 as $120, a figure with any other decimal kept ($104.50); the cells' titles keep
   * theirs. Absent, every figure is as before (spec 2026-12-17 slides view, 9).
   */
  tidy?: boolean;
}

export declare function AppHeader(props: AppHeaderProps): unknown;
export declare function Mark(props: MarkProps): unknown;
export declare function RunProgress(props: RunProgressProps): unknown;
export declare function Button(props: ButtonProps): unknown;
export declare function PhaseBadge(props: PhaseBadgeProps): unknown;
export declare function PrincipalChip(props: PrincipalChipProps): unknown;
export declare function BasisChip(props: BasisChipProps): unknown;
export declare function ValueCell(props: ValueCellProps): unknown;
export declare function ValueBridge(props: ValueBridgeProps): unknown;
/**
 * fairband: the scale comes from `fairValue`, never from the price (spec 2026-11-23 refresh
 * experience, 4.7). A price inside it is drawn to scale, but never nearer an end than 7px, so
 * its dot stays on the meter (`left: clamp(7px, X%, calc(100% - 7px))`); a price beyond an end
 * is pinned 7px in from that end (`fb-band__price-mark--pinned`) behind one break mark on the
 * track (`fb-band__break fb-band__break--low` or `--high`), its title and the head keeping the
 * true price; the reviewed value's marker takes the same two rules, with no break mark. The tier
 * says where the price lies against the band (`fb-band__tier--under`, `--in` or `--over`), and
 * its two labels (`fb-band__tier-label--low` and `--high`) sit outside their ticks, each with
 * `--tick`, `--price`, `--len` and `--other` (the other label's length in ch) for bundle.css.
 */
export declare function BandMeter(props: BandMeterProps): unknown;
export declare function ValidityWindow(props: ValidityWindowProps): unknown;
export declare function TaggedInput(props: TaggedInputProps): unknown;
export declare function OverrideRecord(props: OverrideRecordProps): unknown;
export declare function ReportReader(props: ReportReaderProps): unknown;
/**
 * fairband: the hover of a mechanical value (spec 2026-11-19 7.5): the count of the warnings and
 * their words joined by `; `, then the note, "3 warnings: heavy capital spending; negative free
 * cash flow; new shares issued. " and the note; "1 warning: one-time items. " and the note for
 * one; the note alone for none.
 */
export declare function warningsHover(words: string[], note: string): string;
/**
 * fairband: the warnings mark (spec 2026-11-19 7.5 and 9), `<span class="fb-warnmark"
 * role="img">•</span>`: the bullet U+2022 of the mono face, enlarged by `.fb-warnmark` (form A of
 * the look) in the ink of the value it stands before. Its `aria-label` is the hover's first
 * sentence, "3 warnings: heavy capital spending; negative free cash flow; new shares issued."; it
 * has no title of its own, since the value it stands in carries the hover. A mark, not a control.
 */
export declare function WarningMark(props: WarningMarkProps): unknown;
/**
 * fairband: the reader of a section's text in the two steps `ReportReader` takes, for a page that
 * lays a section's blocks out itself (spec 2026-11-17 research tab, 9): `read` gives the parts'
 * blocks, as `ReportPart` says; `draw` gives one block's element, under `key` when given, each
 * cite with its footnote number from `footnotes` (ref → n), as `ReportReaderProps.footnotes`.
 */
export declare const reportText: {
  read(parts: ReportPart[]): ReportBlock[];
  draw(block: ReportBlock, footnotes: Record<string, number>, key?: string | number): unknown;
};
export declare function ProposalCard(props: ProposalCardProps): unknown;
export declare function ConfirmDialog(props: ConfirmDialogProps): unknown;
export declare function ScreenTable(props: ScreenTableProps): unknown;
export declare function BandHistory(props: BandHistoryProps): unknown;
/** fairband: the multiples history chart (spec 2026-11-06 Tier 2, 18.4). */
export declare function MultipleHistory(props: MultipleHistoryProps): unknown;
export declare function HistoryBars(props: HistoryBarsProps): unknown;
export declare function SpreadChart(props: SpreadChartProps): unknown;
export declare function SensitivityGrid(props: SensitivityGridProps): unknown;

/** Phase number to Damodaran's name for it. */
export declare const PHASES: Record<Phase, string>;
/** fairband: the five words by code, in band order. */
export declare const DESIGNATION: Record<Designation, string>;
/** fairband: the screen's default ten columns. */
export declare const DEFAULT_COLUMNS: string[];
/** fairband: every column's key, in catalog order. */
export declare const COLUMN_KEYS: string[];
/**
 * fairband: what each column holds, one or two short sentences for an equity investor, by the
 * column's key in catalog order. ScreenTable sets them as the title of the column's head, before
 * the Mechanical column's note where `mechanicalNote` is given, and of the column's row in the
 * Columns menu (the founder, 2026-12-08).
 */
export declare const COLUMN_HELP: Record<string, string>;
/**
 * fairband: the Quality rank's whole number, the exact rank rounded half up, `Math.floor(q + 0.5)`;
 * `null` for `null` (spec 2026-12-27 quality rank, 10).
 */
export declare function formatRank(q: number | null): number | null;
/**
 * fairband: the segments of the bar's five a rank fills, `Math.max(1, Math.ceil(formatRank(q) /
 * 20))`: 91 fills five, 80 four, 65 four and 7 one; `0` for `null`.
 */
export declare function qualitySegments(q: number | null): number;
/**
 * fairband: the rank's five parts, each `[JSON name, name]`, in the order the bar's name and the
 * tooltip read them: Returns, Stability, Cash conversion, Dilution, Safety.
 */
export declare const QUALITY_PARTS: [string, string][];
/** fairband: where a bar's tooltip stands in the window, as `qualityTipPlace` gives it. */
export interface QualityTipPlace {
  left: number;
  top: number;
  /** The tooltip stands above the bar, moved up by its own height. */
  above: boolean;
  /** The tooltip ends at the bar's right end, moved left by its own width. */
  end: boolean;
}
/**
 * fairband: where the tooltip of a bar whose box in the window is `rect` stands in a window of
 * `win`'s inner size, so it stays inside: 4px under the box from its left end; above it where
 * less than 160px is left under the box, and from its right end where less than 200px is left
 * right of its left end. A box cut at the window's left or right edge sets the tooltip's edge 4px
 * inside the window.
 */
export declare function qualityTipPlace(
  rect: { left: number; right: number; top: number; bottom: number },
  win: { width: number; height: number }
): QualityTipPlace;
export interface QualityTipProps {
  quality: number;
  parts: ScreenRow['qualityParts'];
  at: QualityTipPlace;
}
/**
 * fairband: the tooltip of a bar, `<div class="fb-quality__tip" role="tooltip">`, fixed at `at`:
 * the word Quality and the whole number, a hairline, then the five parts, each its name and its
 * whole number; the head alone where `parts` is missing.
 */
export declare function QualityTip(props: QualityTipProps): unknown;
export interface QualityBarProps {
  quality: number;
  parts: ScreenRow['qualityParts'];
}
/**
 * fairband: the Quality cell's bar, `<span class="fb-quality" role="img">` named "Quality 73 of
 * 100. Returns 98, Stability 20, Cash conversion 42, Dilution 85, Safety 65.", or "Quality 73 of
 * 100." alone where `parts` is missing, five segments, the first `qualitySegments(quality)`
 * filled; it draws its `QualityTip` while the pointer is on it, and a scroll closes it.
 */
export declare function QualityBar(props: QualityBarProps): unknown;
/** The four cap buckets, each with its word and the range it covers. */
export declare const CAPS: { id: CapSize; word: string; note: string }[];
/**
 * fairband: the Quality filter's five bands, best first, each its id and the whole numbers it
 * holds, `81–100` (B-484).
 */
export declare const QUALITY_BANDS: { id: QualityBand; word: string }[];
/** The eleven GICS sectors, in GICS order. */
export declare const SECTORS: string[];
/** A ScreenFilters with nothing narrowed. Use it as the initial state. */
export declare const EMPTY_FILTERS: ScreenFilters;
/** ISO in, `3 Dec 2026` out — or `3 Dec 2026, 09:40` when the string carries a time. */
export declare function formatDate(iso: string): string;
/** Number in, `$121.30` out. */
export declare function formatMoney(value: number): string;
/** fairband: a fraction in, `4.4%` out: one decimal, U+2212 for a minus, an em dash for null. */
export declare function formatPercent(value: number | null): string;
/**
 * fairband: the portfolio's default fourteen columns, which the reset of its Columns menu returns
 * (spec 2026-12-09 portfolio, 10.3).
 */
export declare const PORTFOLIO_COLUMNS: string[];
/**
 * fairband: whole dollars, grouped, `$36,288`; `−$1,831` below zero; an em dash for null (spec
 * 2026-12-09 portfolio, 10.3).
 */
export declare function formatWholeMoney(value: number | null): string;
/**
 * fairband: whole dollars with their sign, `+$20,938`, `−$1,831`, and `$0` for anything that
 * rounds to 0; an em dash for null (spec 2026-12-09 portfolio, 10.3).
 */
export declare function formatSignedWholeMoney(value: number | null): string;
/**
 * fairband: a fraction in, a percentage with its sign out, one decimal, `+57.7%`, `−19.9%`, and
 * `0.0%` for anything that reads 0.0; an em dash for null (spec 2026-12-09 portfolio, 10.3).
 */
export declare function formatSignedPercent(value: number | null): string;
/**
 * fairband: a count of shares to six decimals at most, the zeros after its last digit dropped
 * and its whole part grouped, `1,200`, `33.333333`, `0.5`; an em dash for null (spec 2026-12-09
 * portfolio, 10.3).
 */
export declare function formatShares(value: number | null): string;
