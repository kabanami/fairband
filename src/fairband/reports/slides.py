"""The slide fields of a report (spec 2026-12-17 slides view, 10 and 11): one JSON document of the
version ``fairband-slides/1``, a key a slide, whose text an agent writes into fixed fields and the
Slides view draws, up to fourteen slides in the order of ``SLIDES``. The sixth, the quarter by
segment (``segments``, spec 2026-12-19 slides segments, 7), is a map of the company's lines, each
a row of a filing's sheets named by its labels, whose figures the server reads.

``read_fields`` checks the document's form. A document that is not an object, that is of another
version or that holds a key the fields do not name, at any depth, is refused with one sentence
(``Refused``, the route's 400). Every other failure is one finding, ``wrong form``, at the field's
path (``bull.points[2].text``; the slide's key alone for a missing slide or a rule across its
fields), all of them in one answer: a list's count is a finding beside its items' own.

The limits are section 10's, and the quarter by segment's those of its design's section 7. A text
is stripped, not empty and no longer than its limit, and so is a label (``_label``); a list holds
its count of items. A "figure" holds one number as a report's cite writes one and nothing
else, read by the report check's own reading (``check._parsed``) after a currency's code before the
number is taken off (``EUR 1,200 million``, ``−SEK 1,500``; a code stands before a plain amount
alone) and ``points`` is read as ``percentage points``. A "range" is two figures joined by `` to ``,
the unit on each or on the second alone (``$2,310 to $2,340 million``). The bull, the bear and the
thesis titles open with "The bull case: ", "The bear case: " and "The thesis: " before a statement
(section 9), the limit of 125 counting the opening. A line's ``growth``, the outlook's ``move`` and
``move_note``, the thesis's ``to_buy`` and the price slide's ``growth_of`` may be left out, for a
report that holds no growth for a line, gives no move on the next trading day or already says buy.
An outlook row's ``before``, the earlier outlook, a range or a figure of 24 characters at most, and
its ``against``, the gap to the analysts' average, may be left out too; ``against`` is a figure in
percent or in percentage points, never an amount, a multiple or a plain number. A row's ``heads``
in the quarter by segment, left out, is an empty list: the row under any head or none. The rules
across fields: a quarter's row gives ``estimate`` and ``surprise`` together or neither, the
outlook ``move`` and ``move_note``, the price slide ``needs`` and ``assumes``, and ``growth_of``
(``earnings`` or ``revenue``) with them alone; an outlook row whose step is First given gives no
``before``, at the row's path; a group of the quarter by segment gives ``profit`` with ``revenue``
alone and ``margin`` with ``profit`` alone, at the group's path; The business slide holds 7 lines
in all at most and the outlook 6 rows; The business slide holds 13 rows at most (``ROWS``), a
group counting 2, a line 1, the note 1 and the facts, one or more, 2 (``ROW_WEIGHTS``), and the
quarter by segment ``SEGMENT_ROWS``, a group's band counting 1, a line 1 and the notes, one or
two, 1, at ``segments.groups``, what each body holds under a two-line title; on The
business slide ``total``, each group's ``revenue`` and each line's are amounts of one currency,
``$``, one code or none, for the shares; a wait's ``date`` is a day, ``YYYY-MM-DD``, or a month,
``YYYY-MM``. A rule across fields runs once the fields under it pass, the business slide's rows
before its currency. A kill criterion's ``id`` is an integer here; whether it is one of the report's
is the number check's.

``check_deck`` checks the deck's numbers (section 11). A field of words gives the quantities the
report check finds in a plain part (``check.quantities``), each with a ``+`` written directly
before it as its sign, a figure field its figure and a range its two (``figures_of``); a choice of
words (a step, a position), a strength, a wait's date, a kill criterion's id and a label give none
(``texts``): a label of the quarter by segment, a name, a row, a head or a sheet's words, may hold
a number no report cites ("Suite 365"), while its title and its notes are read as words. A number
passes where it is the same figure as one of these: a cite the report published, and for a
valuation review one of the full report it reuses, as the sections hold it, no
reference read again (``published``); a cite of the document's own ``cites``, each checked first by
the report's cite check as it is, under the heading "Risks and kill criteria", and stored with its
source; or a figure the server writes on the deck, as text. Else it is a finding, ``a number the
report does not hold``, at the field's path and the number (``call.thesis: $131``). A document with
cites on a report whose snapshot is no longer the company's latest, or one that reprices it, is
refused with one sentence, since the report's cite check reads a reference on the latest alone. The
report's kill criteria are the ones the risks slide may show (``slides_page.slide_criteria``):
those it recorded or cites, and the company's others recorded at or before it and not retired by
then. A kill criterion's id that is none of them is a finding of form, and so is a document that
names no kill criterion in ``criteria`` for a report with more than the slide's ``KILL_ROWS``: the
slide then shows the ones the document names. A criterion the slide shows, all the report's up to
``KILL_ROWS`` and the ones the document names beyond, whose own text runs past a row's ``EVENT``
characters and that has no ``event`` is a finding of form too, at its entry where the document
names it, else at ``risks.criteria``; and so are more inputs on the valuation slide than the room
its bridge leaves (``inputs_room``), which lists the bridge's changes two to a row under its two
values.

``same_figure`` is section 11's rule 1, both texts read as a figure is above: the same suffix, or a
plain number against a multiple or years ("15.3 times" against ``15.26x``), so a ``$`` matches a
``$`` alone; written no finer than the cite, its scale over its decimals (``$18.4 billion`` against
``$18,448 million``, not the reverse); the cite's number rounded to the written decimals in the
written scale; and a written sign, ``+`` among them, the cite's sign, while a number with none is
compared by its size ("cut by 0.7%"). Two codes are compared where both texts carry one. The report
names a figure's currency in its text before the cite and writes the number alone in the cite
(``method.md`` 16.3), so ``published`` gives a plain amount that follows a code in its part's text
that code before its number, ``SEK 1,500,000,000``. A deck's figure that carries a code is then
held by a figure in that currency, or by a plain amount with no code where the code is the
reporting currency of the report's snapshot (``engine.types.money_of``, as the report's chart
tables read it) and that currency is not USD: the report may name the currency by its sign (``€``)
and a document's cite carries no code. So ``EUR 1,200 million`` is not held by an amount in SEK,
nor ``EPS 1.20`` or ``FCF 150`` by a plain amount, nor ``EUR 15.3`` by a multiple; and on a company
that reports in dollars a code needs a figure with that code. A figure with no code is compared by
its number, as the report's words carry its currency. ``holds`` is that condition, the check's own,
for every reader that matches a deck's figure, and ``deck_currency`` the reporting currency it
reads a code against, read once for all of them. The read's footnotes order the figures a number
stands on by three more tests (``slides_page``): ``same_unit_word``, whether the two are written in
points both or in percent both; ``same_rounding``, whether the number is written at the figure's
own rounding, not one that rounds it; and ``same_signing``, whether both carry a sign or neither
does. ``amount_of`` reads a revenue of The business slide, the form check's and the shares' one
reading of it.
"""

import re
import sqlite3
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace
from datetime import date
from typing import Annotated, Any, ClassVar, Literal, Self, get_args, get_origin

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    StrictInt,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
    field_validator,
    model_validator,
)
from pydantic.fields import FieldInfo
from pydantic_core import ErrorDetails, InitErrorDetails, PydanticCustomError

from fairband.engine.types import money_of
from fairband.policy import Policy
from fairband.policy.tax import TaxTable

# The report check's reading of one number and its rounding test, used as they are so a slide's
# figure and a report's cite read alike.
from fairband.reports.check import (
    HEADINGS,
    Finding,
    _Cite,
    _parsed,
    _within,
    check_sections,
    quantities_at,
)
from fairband.reports.refs import Resolver, same_snapshot
from fairband.store.reports import ReportRow
from fairband.store.snapshots import snapshot_row

VERSION = "fairband-slides/1"
# The deck's order.
SLIDES: tuple[str, ...] = (
    "call",
    "business",
    "moat",
    "financials",
    "quarter",
    "segments",
    "outlook",
    "claims",
    "bull",
    "bear",
    "thesis",
    "valuation",
    "price",
    "risks",
)
NAMES: dict[str, str] = {
    "call": "The call",
    "business": "The business",
    "moat": "Moat and phase",
    "financials": "Financial record",
    "quarter": "The last quarter",
    "segments": "The quarter by segment",
    "outlook": "Outlook and reaction",
    "claims": "Management's claims",
    "bull": "The bull case",
    "bear": "The bear case",
    "thesis": "The thesis",
    "valuation": "Valuation",
    "price": "Price against value",
    "risks": "Risks and kill criteria",
}
# The slides a document may leave out: a company with no quarterly report or no revenue by line,
# one that gives no outlook, a call with no claims.
OPTIONAL = frozenset({"segments", "outlook", "claims"})
# The report template's five sources of a moat.
MOAT_SOURCES = ("brand", "switching_costs", "network_effect", "cost_advantages", "efficient_scale")
WRONG_FORM = "wrong form"
NOT_THE_REPORTS = "a number the report does not hold"
_NOT_HELD = (
    "write a figure the report cites, at its rounding or a coarser one, or name its reference in"
    " cites"
)

# A currency's code before a figure's number, a sign or a parenthesis before the code or not.
_CODE = re.compile(r"(?P<lead>\(?[−+-]?)(?P<code>[A-Z]{3}) (?P<number>.+)")
_POINTS = re.compile(r"(?<![A-Za-z])points?$")
_PERCENTAGE_POINTS = re.compile(r"percentage\s+points?$")
# A figure written in percentage points: ``points``, ``pp`` or ``percentage points`` after its
# number, a closing parenthesis after them or not.
_IN_POINTS = re.compile(r"\d\s*(?:pp|(?:percentage\s+)?points?)\s*\)?$")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_MONTH = re.compile(r"\d{4}-(?:0[1-9]|1[0-2])")
# A currency's code that ends a report's text, the currency of the cite after it.
_CODE_BEFORE = re.compile(r"(?<![A-Za-z])(?P<code>[A-Z]{3}) ?$")
# A figure's text around its one number: a sign, a parenthesis and the currency before it, the
# scale word and the suffix after it.
_AROUND = re.compile(r"(?P<lead>\D*)(?P<number>\d[\d,]*(?:\.\d+)?)(?P<tail>\D*)")
# The currency before a figure's number: ``$`` or a code.
_MONEY = re.compile(r"\$|[A-Z]{3} ")
# A character after which a ``+`` before a quantity of words is no sign: a letter, a digit, a
# point, a comma, a slash or a currency's sign, as the report check reads a minus (``R&D+12.5%``,
# ``3+6.25%``). The page reads it the same (``company_research_slides.js``, ``cited``).
_NO_SIGN_AFTER = re.compile(r"[A-Za-z0-9_.,/$€£¥]")
# The suffixes of a cite a plain number written matches beside its own: "15.3 times", "10 years".
_PLAIN = frozenset({"x", "years"})
# The words of a figure field's failure and of a field's that takes a range.
_ONE_FIGURE = "one figure as a report cites one, such as $12.50, 9.0%, 1.20x or EUR 1,200 million"
_FIGURE_OR_RANGE = (
    "one figure as a report cites one, or two joined by 'to' with the unit on each or on the"
    " second alone, such as $2,310 to $2,340 million"
)
# The words of an outlook's gap to the analysts' average in another unit, and of an earlier
# outlook on a row first given.
_GAP = "the gap to the analysts' average in percent or in points, such as −2.5% or +0.4 points"
_FIRST_GIVEN = "First given has no earlier outlook: leave out before"


class Refused(ValueError):
    """A document the check does not read, in one sentence: the route's 400."""


def _figure(text: str) -> tuple[str, _Cite] | None:
    """One figure read: its currency's code, ``""`` for none, and its number as the report's check
    reads a cite; ``None`` for a text that is not one figure (module docstring)."""
    code, number = "", text.strip()
    coded = _CODE.fullmatch(number)
    if coded is not None:
        code, number = coded["code"], coded["lead"] + coded["number"]
    if not _PERCENTAGE_POINTS.search(number):
        number = _POINTS.sub("percentage points", number)
    read = _parsed(number)
    if read is None or (code and read.suffix):  # a code stands before a plain amount alone
        return None
    return code, read


def _range(text: str) -> tuple[tuple[str, _Cite], tuple[str, _Cite]] | None:
    """A range's two figures, ``None`` for a text that is not two figures joined by `` to ``, the
    unit on each or on the second alone."""
    low, to, high = text.strip().partition(" to ")
    if not to:
        return None
    first, second = _figure(low), _figure(high)
    if first is None or second is None or _unit(first) not in (("", ""), _unit(second)):
        return None
    return first, second


def _unit(figure: tuple[str, _Cite]) -> tuple[str, str]:
    """A figure's currency code and its suffix."""
    code, read = figure
    return code, read.suffix


def amount_of(text: str) -> tuple[str, float] | None:
    """An amount as The business slide's revenues are read, for their shares: its currency, a code,
    ``$`` or ``""`` for none, and its number in units, a scale word read (``$0.05 billion`` is
    50,000,000); ``None`` for a figure that is not an amount (a percentage, a multiple, years) or a
    text that is no figure."""
    read = _figure(text)
    if read is None or read[1].suffix not in ("$", ""):
        return None
    return read[0] or read[1].suffix, read[1].number


def _currency(amount: str) -> str | None:
    """The currency of an amount (``amount_of``); ``None`` for a text that is not one."""
    read = amount_of(amount)
    return None if read is None else read[0]


def _text(most: int) -> AfterValidator:
    """A text stripped, not empty and of ``most`` characters at most."""

    def check(text: str) -> str:
        return _stripped(text, most)

    return AfterValidator(check)


def _stripped(text: str, most: int) -> str:
    """``text`` stripped, failing where it is empty or longer than ``most`` characters."""
    text = text.strip()
    if not text:
        raise PydanticCustomError("text_empty", "the text is empty")
    if len(text) > most:
        detail = f"at most {most} characters: {len(text)} written"
        raise PydanticCustomError("text_too_long", detail)
    return text


class _Label:
    """The check of a label (``_label``): a text as ``_text`` reads one. A class, so ``_read_as``
    knows a label by its check."""

    def __init__(self, most: int) -> None:
        self.most = most

    def __call__(self, text: str) -> str:
        return _stripped(text, self.most)


def _label(most: int) -> AfterValidator:
    """A label, stripped, not empty and of ``most`` characters at most: a row's label, a head's or
    words of a sheet's title as a filing's sheets write them, or the name the quarter by segment
    gives a group or a line. The number check reads no number in it (``_read_as``): a label may
    hold one that no report cites ("Suite 365")."""
    return AfterValidator(_Label(most))


def _count(low: int, high: int) -> WrapValidator:
    """A list of ``low`` to ``high`` items. A wrong count is a failure beside its items' own, so
    one answer holds both."""
    counts = f"{low} exactly" if low == high else f"{low} to {high}"

    def check(items: Any, handler: ValidatorFunctionWrapHandler) -> Any:
        wrong = None
        if isinstance(items, list) and not low <= len(items) <= high:
            wrong = PydanticCustomError("count", f"{counts}: {len(items)} written")
        try:
            read = handler(items)
        except ValidationError as error:
            if wrong is None:
                raise
            found = [_again(e) for e in error.errors()]
            found.append(InitErrorDetails(type=wrong, loc=(), input=items))
            raise ValidationError.from_exception_data(error.title, found) from None
        if wrong is not None:
            raise wrong
        return read

    return WrapValidator(check)


def _again(error: ErrorDetails) -> InitErrorDetails:
    """An item's failure raised again beside its list's count, its kind and its words kept."""
    kind = PydanticCustomError(error["type"], error["msg"])
    return InitErrorDetails(type=kind, loc=error["loc"], input=error["input"])


def _one_figure(text: str) -> str:
    text = text.strip()
    if _figure(text) is None:
        raise PydanticCustomError("figure", _ONE_FIGURE)
    return text


def _figure_or_range(text: str) -> str:
    text = text.strip()
    if _figure(text) is None and _range(text) is None:
        raise PydanticCustomError("figure_or_range", _FIGURE_OR_RANGE)
    return text


def _in_percent(text: str) -> str:
    """A figure (``_one_figure`` before it) in percent or in percentage points, which the report
    check reads as one suffix, ``%``."""
    read = _figure(text)
    if read is None or read[1].suffix != "%":
        raise PydanticCustomError("gap", _GAP)
    return text


def _day_or_month(text: str) -> str:
    text = text.strip()
    if _MONTH.fullmatch(text):
        return text
    if _DAY.fullmatch(text):
        try:
            date.fromisoformat(text)
        except ValueError:
            pass  # 2027-02-30
        else:
            return text
    raise PydanticCustomError("date", "a day, YYYY-MM-DD, or a month, YYYY-MM")


def _strength(value: int) -> int:
    if value not in (1, 2, 3):
        raise PydanticCustomError("strength", "1, 2 or 3")
    return value


# A field of one figure; of one figure in percent or in points; of one figure or a range; a day or
# a month; a strength, 1, 2 or 3.
Figure = Annotated[str, AfterValidator(_one_figure)]
Percent = Annotated[str, AfterValidator(_one_figure), AfterValidator(_in_percent)]
FigureOrRange = Annotated[str, AfterValidator(_figure_or_range)]
DayOrMonth = Annotated[str, AfterValidator(_day_or_month)]
Strength = Annotated[StrictInt, AfterValidator(_strength)]


class _Fields(BaseModel):
    """A part of the document: a key it does not name is refused."""

    model_config = ConfigDict(extra="forbid")


class _Slide(_Fields):
    """A slide: its title, the statement, one or two sentences."""

    title: Annotated[str, _text(125)]


class _Stated(_Slide):
    """A slide whose title opens with its own words, a colon and one space before the statement
    (section 9): the bull case, the bear case, the thesis."""

    opening: ClassVar[str]

    @field_validator("title")
    @classmethod
    def _opens(cls, title: str) -> str:
        prefix = f"{cls.opening} "
        statement = title[len(prefix) :]
        if not title.startswith(prefix) or not statement or statement[0].isspace():
            raise PydanticCustomError("opening", f'the title opens with "{cls.opening}"')
        return title


class Call(_Slide):
    thesis: Annotated[str, _text(320)]
    reasons_for: Annotated[list[Annotated[str, _text(110)]], _count(3, 3)]
    main_risks: Annotated[list[Annotated[str, _text(110)]], _count(3, 3)]
    needs: Annotated[str, _text(150)] | None = None


class ProductLine(_Fields):
    """A line of a revenue group: its revenue, its growth where the report holds one, and what
    drives it."""

    name: Annotated[str, _text(32)]
    revenue: Figure
    growth: Figure | None = None
    driver: Annotated[str, _text(85)]


class RevenueGroup(_Fields):
    name: Annotated[str, _text(30)]
    revenue: Figure
    line: Annotated[str, _text(60)] | None = None
    items: Annotated[list[ProductLine], _count(1, 4)]


class Fact(_Fields):
    """A fact of the business, a figure and its label in two lines at most."""

    figure: Figure
    label: Annotated[str, _text(75)]


class Note(_Fields):
    name: Annotated[str, _text(20)]
    text: Annotated[str, _text(145)]


# The rows of The business slide's budget (section 10): a group's band, a line, the note, the facts.
ROWS = 13
# The rows of kill criteria the risks slide holds under a two-line title. A report with more names
# in the deck's ``criteria`` the ones the slide shows (``check_deck``).
KILL_ROWS = 6
# The characters a row of the risks slide holds of a kill criterion's event, and of its own text
# where the deck gives no event (``check_deck``).
EVENT = 85
# The inputs the valuation slide holds under its bridge, by the rows of the list of its changes,
# two to a row, as the Slides view measures it with the bridge's longest labels and widest figures
# (spec 2026-12-17 slides view, 10): five under none, the walk of one change or a list of one or
# two rows (up to four changes), four under three or four rows (five to eight changes), three under
# five or six (nine to twelve) and two under seven or eight (thirteen to sixteen). From nine rows
# on even the two the slide needs at least run past its room.
INPUTS_ROOM = (5, 5, 5, 4, 4, 3, 3, 2, 2)
FEWEST_INPUTS = 2
ROW_WEIGHTS = {"group": 2, "line": 1, "note": 1, "facts": 2}
# The rows of the quarter by segment's budget (spec 2026-12-19 slides segments, 7): a line takes a
# row, a group's band a row, and the notes, one or two, a row together. The Slides view measured
# the six maps of ten rows, each group with its revenue and its margin, under a two-line title
# with every text at its limit (``tests/reports/test_slides.py``, ``SEGMENT_MAPS``): each fits the
# body with 8px to spare or more at 1366 and 1920px wide.
SEGMENT_ROWS = 10


class Business(_Slide):
    """A fiscal year's revenue by product line in one to three groups."""

    period: Annotated[str, _text(20)]
    total: Figure
    groups: Annotated[list[RevenueGroup], _count(1, 3)]
    facts: Annotated[list[Fact], _count(0, 3)] = []
    note: Note | None = None

    @field_validator("groups")
    @classmethod
    def _seven_lines(cls, groups: list[RevenueGroup]) -> list[RevenueGroup]:
        lines = sum(len(g.items) for g in groups)
        if lines > 7:
            raise PydanticCustomError("lines", f"7 lines at most: {lines}")
        return groups

    @model_validator(mode="after")
    def _thirteen_rows(self) -> Self:
        w = ROW_WEIGHTS
        rows = w["group"] * len(self.groups) + w["line"] * sum(len(g.items) for g in self.groups)
        rows += (w["note"] if self.note else 0) + (w["facts"] if self.facts else 0)
        if rows > ROWS:
            weights = f"a group takes {w['group']}, a line {w['line']}, the note {w['note']}"
            detail = f"{ROWS} rows at most: {rows} ({weights}, the facts {w['facts']})"
            raise PydanticCustomError("rows", detail)
        return self

    @model_validator(mode="after")
    def _one_currency(self) -> Self:
        revenues = [self.total, *(g.revenue for g in self.groups)]
        revenues += [line.revenue for g in self.groups for line in g.items]
        currencies = {_currency(r) for r in revenues}
        if None in currencies or len(currencies) > 1:
            raise PydanticCustomError("currency", "the revenues are amounts of one currency")
        return self


class MoatSource(_Fields):
    strength: Strength
    text: Annotated[str, _text(150)]


class MoatSources(_Fields):
    """The five sources of a moat, each given (``MOAT_SOURCES``)."""

    brand: MoatSource
    switching_costs: MoatSource
    network_effect: MoatSource
    cost_advantages: MoatSource
    efficient_scale: MoatSource


class MoatSet(_Fields):
    """A figure the moat rating sets in the value and its label, on one line."""

    figure: Figure
    label: Annotated[str, _text(30)]


class Moat(_Slide):
    sources: MoatSources
    decision: Annotated[str, _text(220)]
    sets: Annotated[list[MoatSet], _count(0, 3)] = []
    phase: Annotated[str, _text(180)]


class Financials(_Slide):
    """The title alone: the slide's body is the records'."""


class QuarterRow(_Fields):
    """A row of the quarter against expectations."""

    name: Annotated[str, _text(20)]
    now: Figure
    before: Figure
    change: Figure | None = None
    estimate: Figure | None = None
    surprise: Figure | None = None

    @model_validator(mode="after")
    def _estimate_with_surprise(self) -> Self:
        if (self.estimate is None) != (self.surprise is None):
            detail = "estimate and surprise are given together or not at all"
            raise PydanticCustomError("together", detail)
        return self


class Quarter(_Slide):
    period: Annotated[str, _text(70)]
    rows: Annotated[list[QuarterRow], _count(2, 5)]


class SegmentRow(_Fields):
    """Where a row stands in a filing's sheets (spec 2026-12-19 slides segments, 7), each part a
    label: the row's label as the sheet writes it; the heads it stands under, as the quarterly
    report writes one and as the annual report does where that differs, any head or none where
    left out; and words of the sheet's title, for a head and a row that stand in two sheets with
    two figures."""

    row: Annotated[str, _label(120)]
    heads: Annotated[list[Annotated[str, _label(200)]], _count(0, 3)] = []
    sheet: Annotated[str, _label(80)] | None = None


class SegmentLine(SegmentRow):
    """A line of the quarter by segment: its name and its row; ``changed`` where the line is new,
    or a business moved into or out of it, within the last five quarters."""

    name: Annotated[str, _label(32)]
    changed: Literal[True] | None = None


class SegmentGroup(_Fields):
    """A group of lines: its name, the rows of its own revenue and its profit where the map gives
    them, and the margin the profit makes, operating where left out."""

    name: Annotated[str, _label(30)]
    revenue: SegmentRow | None = None
    profit: SegmentRow | None = None
    margin: Literal["operating", "gross", "pre-tax"] | None = None
    lines: Annotated[list[SegmentLine], _count(1, 9)]

    @model_validator(mode="after")
    def _profit_with_revenue(self) -> Self:
        if self.profit is not None and self.revenue is None:
            raise PydanticCustomError("together", "profit is given with revenue")
        if self.margin is not None and self.profit is None:
            raise PydanticCustomError("together", "margin is given with profit")
        return self


class Segments(_Slide):
    """The quarter by segment: a map of the company's lines in one to three groups, whose figures
    the server reads from the filings' sheets; ``intersegment`` where the lines hold sales between
    segments and add to more than the company's revenue; up to two notes under the table."""

    groups: Annotated[list[SegmentGroup], _count(1, 3)]
    intersegment: Literal[True] | None = None
    notes: Annotated[list[Note], _count(0, 2)] = []

    @model_validator(mode="after")
    def _ten_rows(self) -> Self:
        """The budget of ``SEGMENT_ROWS``, at ``groups``: the notes it counts stand after them."""
        rows = len(self.groups) + sum(len(g.lines) for g in self.groups) + (1 if self.notes else 0)
        if rows > SEGMENT_ROWS:
            detail = f"{SEGMENT_ROWS} rows at most: {rows} (a group takes 1, a line 1, the notes 1)"
            over = PydanticCustomError("rows", detail)
            raise ValidationError.from_exception_data(
                "Segments", [InitErrorDetails(type=over, loc=("groups",), input=self.groups)]
            )
        return self


class OutlookRow(_Fields):
    """A measure of management's outlook for a period, its basis in its name: the outlook now, its
    step against the earlier outlook of the same measure for the same period, that earlier outlook
    where the writer holds it, and the gap of the outlook, its midpoint for a range, to the
    analysts' average, in percent or in points. A row takes no free words."""

    name: Annotated[str, _text(24)]
    range: FigureOrRange
    step: Literal["Raised", "Held", "Cut", "First given"]
    # 24 characters: "was" and the earlier outlook stand on the step's line in the worst case
    before: Annotated[str, _text(24), AfterValidator(_figure_or_range)] | None = None
    against: Percent | None = None

    @model_validator(mode="after")
    def _no_earlier_outlook_first_given(self) -> Self:
        if self.step == "First given" and self.before is not None:
            raise PydanticCustomError("first_given", _FIRST_GIVEN)
        return self


class OutlookGroup(_Fields):
    name: Annotated[str, _text(32)]
    rows: Annotated[list[OutlookRow], _count(1, 4)]


class Outlook(_Slide):
    groups: Annotated[list[OutlookGroup], _count(1, 2)]
    feeds: Annotated[str, _text(130)] | None = None
    move: Figure | None = None
    move_note: Annotated[str, _text(100)] | None = None
    positives: Annotated[list[Annotated[str, _text(40)]], _count(0, 3)] = []
    negatives: Annotated[list[Annotated[str, _text(40)]], _count(0, 3)] = []

    @field_validator("groups")
    @classmethod
    def _six_rows(cls, groups: list[OutlookGroup]) -> list[OutlookGroup]:
        rows = sum(len(g.rows) for g in groups)
        if rows > 6:
            raise PydanticCustomError("rows", f"6 rows at most: {rows}")
        return groups

    @model_validator(mode="after")
    def _move_with_its_note(self) -> Self:
        if (self.move is None) != (self.move_note is None):
            detail = "move and move_note are given together or not at all"
            raise PydanticCustomError("together", detail)
        return self


class Claim(_Fields):
    """A claim of management's, the report's position on it and the strength of the evidence."""

    position: Literal["Accepted", "Held open", "Rejected"]
    strength: Strength
    claim: Annotated[str, _text(80)]
    shows: Annotated[str, _text(95)]
    test: Annotated[str, _text(80)]


class Claims(_Slide):
    frame: Annotated[str, _text(130)] | None = None
    rows: Annotated[list[Claim], _count(1, 5)]


class Proof(_Fields):
    """A figure or a range and its label: a proof of a point, a figure of the past year."""

    figure: FigureOrRange
    label: Annotated[str, _text(40)]


class Point(_Fields):
    """A point of the bull or the bear case."""

    head: Annotated[str, _text(50)]
    text: Annotated[str, _text(175)]
    proof: Annotated[list[Proof], _count(0, 2)] = []


class Bull(_Stated):
    opening: ClassVar[str] = "The bull case:"
    points: Annotated[list[Point], _count(2, 4)]


class Bear(_Stated):
    opening: ClassVar[str] = "The bear case:"
    points: Annotated[list[Point], _count(2, 5)]


class ModelRow(_Fields):
    """A judgment, what the model takes from it and the figure in the model with its label."""

    judgment: Annotated[str, _text(45)]
    takes: Annotated[str, _text(115)]
    figure: Figure
    label: Annotated[str, _text(65)]


class Wait(_Fields):
    """A dated event the view waits for."""

    date: DayOrMonth
    what: Annotated[str, _text(80)]


class Thesis(_Stated):
    opening: ClassVar[str] = "The thesis:"
    model: Annotated[list[ModelRow], _count(2, 5)]
    waits: Annotated[list[Wait], _count(0, 2)] = []
    to_buy: Annotated[str, _text(90)] | None = None
    proved_wrong: Annotated[str, _text(90)]


class ValueInput(_Fields):
    """An input of the value by name and figure."""

    name: Annotated[str, _text(52)]
    figure: Figure


class AtMoat(_Fields):
    """The value at another moat rating."""

    figure: Figure
    label: Annotated[str, _text(30)]


class Valuation(_Slide):
    inputs: Annotated[list[ValueInput], _count(FEWEST_INPUTS, INPUTS_ROOM[0])]
    bridge_note: Annotated[str, _text(85)] | None = None
    grid_note: Annotated[str, _text(70)] | None = None
    moats: Annotated[list[AtMoat], _count(0, 2)] = []


class Price(_Slide):
    """The yearly growth the price needs against the growth the value assumes, of earnings or, on
    a company the report values on revenue, of revenue (``growth_of``, earnings where left out),
    and the past year's figures."""

    needs: Figure | None = None
    assumes: Figure | None = None
    growth_of: Literal["earnings", "revenue"] | None = None
    year: Annotated[list[Proof], _count(0, 5)] = []

    @model_validator(mode="after")
    def _needs_with_assumes(self) -> Self:
        if (self.needs is None) != (self.assumes is None):
            detail = "needs and assumes are given together or not at all"
            raise PydanticCustomError("together", detail)
        if self.growth_of is not None and self.needs is None:
            detail = "growth_of is given with needs and assumes"
            raise PydanticCustomError("together", detail)
        return self


class Risk(_Fields):
    head: Annotated[str, _text(32)]
    text: Annotated[str, _text(125)]


class Criterion(_Fields):
    """A kill criterion of the report by its id: a short form of its event and its latest
    reading."""

    id: StrictInt
    event: Annotated[str, _text(EVENT)] | None = None
    latest: Figure | None = None
    latest_label: Annotated[str, _text(24)] | None = None


class Risks(_Slide):
    risks: Annotated[list[Risk], _count(2, 4)]
    criteria: Annotated[list[Criterion], _count(0, KILL_ROWS)] = []


class Deck(_Fields):
    """The slides' fields read, a slide a key in the deck's order; ``segments``, ``outlook`` and
    ``claims`` ``None`` when left out."""

    call: Call
    business: Business
    moat: Moat
    financials: Financials
    quarter: Quarter
    segments: Segments | None = None
    outlook: Outlook | None = None
    claims: Claims | None = None
    bull: Bull
    bear: Bear
    thesis: Thesis
    valuation: Valuation
    price: Price
    risks: Risks


def read_fields(fields: Mapping[str, object]) -> tuple[Deck | None, list[Finding]]:
    """The deck the fields hold and no finding, or ``None`` and every failure of form, each one
    finding at the field's path. Raises ``Refused`` for a document that is not an object, is of
    another version, or holds a key the fields do not name (module docstring)."""
    if not isinstance(fields, Mapping):
        raise Refused("the fields are not a JSON object")
    if fields.get("version") != VERSION:
        raise Refused(f"the fields are not of the version {VERSION}")
    slides = {key: value for key, value in fields.items() if key != "version"}
    try:
        return Deck.model_validate(slides), []
    except ValidationError as error:
        failures = error.errors()
    unknown = next((f for f in failures if f["type"] == "extra_forbidden"), None)
    if unknown is not None:
        raise Refused(f"unknown key {_path(unknown['loc'])}")
    return None, [Finding(_path(f["loc"]), WRONG_FORM, _detail(f)) for f in failures]


def _path(loc: tuple[int | str, ...]) -> str:
    """A field's path as a finding writes it, ``bull.points[2].text``."""
    steps = (f"[{step}]" if isinstance(step, int) else f".{step}" for step in loc)
    return "".join(steps).removeprefix(".")


def _detail(failure: ErrorDetails) -> str:
    if failure["type"] == "missing" and len(failure["loc"]) == 1:
        return "the slide is required"
    return failure["msg"]


def check_deck(
    conn: sqlite3.Connection,
    report: ReportRow,
    reused: ReportRow | None,
    deck: Deck,
    cites: Sequence[Mapping[str, object]],
    server: Sequence[str],
    criteria: Mapping[int, str],
    changes: int,
    latest_id: int,
    policy: Policy,
    tax: TaxTable | None,
) -> tuple[list[Finding], list[dict[str, Any]]]:
    """Every failure of the deck's numbers against ``report`` (module docstring), and the
    document's ``cites`` each with its ``source``. ``reused`` is the full report a valuation review
    reuses, ``server`` the figures the server writes on the deck as text, ``criteria`` the texts of
    the report's kill criteria by id (module docstring), ``changes`` the count of the changes the
    valuation slide's bridge draws, ``latest_id`` the company's latest snapshot; ``policy`` is the
    effective one and ``tax`` the statements' table. The reporting currency is that of the
    report's snapshot. Raises
    ``Refused`` for a document with cites on a report whose snapshot is no longer the company's
    latest."""
    if cites and not same_snapshot(conn, report.snapshot_id, latest_id):
        raise Refused(
            f"the report rests on snapshot {report.snapshot_id} and the company's latest is"
            f" snapshot {latest_id}: a deck of this report holds no cites"
        )
    found, stored = _checked_cites(conn, report.symbol, latest_id, cites, policy, tax)
    currency = deck_currency(conn, report)
    cited = [*published(report.sections), *published(reused.sections if reused else ()), *cites]
    candidates = [_figure(str(c.get("cite", ""))) for c in cited] + [_figure(s) for s in server]
    held = [c for c in candidates if c is not None]
    for path, text, whole in texts(deck):
        for quantity in figures_of(text, whole):
            written = _figure(quantity)
            if written is None or not any(_holds(written, f, currency) for f in held):
                found.append(Finding(f"{path}: {quantity}", NOT_THE_REPORTS, _NOT_HELD))
    for i, criterion in enumerate(deck.risks.criteria):
        if criterion.id not in criteria:
            detail = f"{criterion.id} is no kill criterion of this report"
            found.append(Finding(f"risks.criteria[{i}].id", WRONG_FORM, detail))
    if len(criteria) > KILL_ROWS and not deck.risks.criteria:
        detail = (
            f"the report has {len(criteria)} kill criteria and the slide has room for"
            f" {KILL_ROWS}: name in criteria the ones it shows"
        )
        found.append(Finding("risks.criteria", WRONG_FORM, detail))
    found += _long_criteria(deck.risks.criteria, criteria)
    room = inputs_room(changes)
    if len(deck.valuation.inputs) > room:
        detail = (
            f"the report's bridge has {changes} changes and the slide has room for {room} inputs"
        )
        found.append(Finding("valuation.inputs", WRONG_FORM, detail))
    return found, stored


def inputs_room(changes: int) -> int:
    """The inputs the valuation slide has room for under a bridge of ``changes`` changes, by the
    rows of their list, half of them rounded up (``INPUTS_ROOM``)."""
    rows = -(-changes // 2)
    return INPUTS_ROOM[rows] if rows < len(INPUTS_ROOM) else FEWEST_INPUTS


def _long_criteria(named: Sequence[Criterion], criteria: Mapping[int, str]) -> list[Finding]:
    """A finding for each kill criterion the slide shows, all of ``criteria`` up to ``KILL_ROWS``
    and the ones ``named`` beyond, whose own text runs past a row's ``EVENT`` characters with no
    event to show in its place: at its first entry where it is named, else at
    ``risks.criteria``."""
    entries: dict[int, int] = {}
    for i, criterion in enumerate(named):
        entries.setdefault(criterion.id, i)
    shown = (
        sorted(criteria) if len(criteria) <= KILL_ROWS else [c for c in entries if c in criteria]
    )
    found = []
    for id_ in shown:
        text, entry = criteria[id_], entries.get(id_)
        if (entry is None or named[entry].event is None) and len(text) > EVENT:
            where = "risks.criteria" if entry is None else f"risks.criteria[{entry}]"
            detail = (
                f"kill criterion {id_}'s text has {len(text)} characters and a row has room for"
                f" {EVENT}: give it an event"
            )
            found.append(Finding(where, WRONG_FORM, detail))
    return found


def deck_currency(conn: sqlite3.Connection, report: ReportRow) -> str | None:
    """The reporting currency of the report's snapshot (``engine.types.money_of``), the
    ``currency`` against which ``holds`` reads a figure's code: the number check's, and that of
    every reader that makes its match again; ``None`` where the snapshot is not on file."""
    snapshot = snapshot_row(conn, report.snapshot_id)
    return None if snapshot is None else money_of(snapshot.result)[1]


def _checked_cites(
    conn: sqlite3.Connection,
    symbol: str,
    latest_id: int,
    cites: Sequence[Mapping[str, object]],
    policy: Policy,
    tax: TaxTable | None,
) -> tuple[list[Finding], list[dict[str, Any]]]:
    """The failures of the document's cites by the report's cite check as it is, in the section
    of the kill criteria so a ``kill:`` cite passes, each at ``cites[<i>]``, and the cites each
    with its source in words."""
    if not cites:
        return [], []
    section = {"heading": HEADINGS[10], "parts": list(cites)}
    found = []
    for finding in check_sections(conn, symbol, latest_id, [section], policy, tax):
        place, _, cite = finding.where.partition(": ")  # section 1, part <j>: <cite>
        part = int(place.rpartition(" ")[2])
        found.append(replace(finding, where=f"cites[{part - 1}]: {cite}"))
    resolver = Resolver(conn, symbol, policy, tax)
    stored = [dict(c) | {"source": resolver.describe(str(c.get("ref", "")))} for c in cites]
    return found, stored


def published(sections: Sequence[Mapping[str, object]]) -> list[Mapping[str, object]]:
    """Every cite part of a report's sections, in order, its ``cite`` the figure as the report
    states it: a plain amount after a currency's code that ends the part before it, in its
    section, written with that code before its number, ``SEK 1,500,000,000`` (module
    docstring)."""
    found: list[Mapping[str, object]] = []
    for section in sections:
        items = section.get("parts")
        before = ""
        for part in items if isinstance(items, list | tuple) else ():
            if isinstance(part, Mapping):
                found.append(_stated(part, before))
            before = part if isinstance(part, str) else ""
    return found


def _stated(part: Mapping[str, object], before: str) -> Mapping[str, object]:
    """A cite part with the code that ends the text ``before`` it before its number, where its
    cite is a plain amount; the part as it is otherwise."""
    cite = str(part.get("cite", ""))
    code = _CODE_BEFORE.search(before)
    read = _figure(cite)
    if code is None or read is None or read[0] or read[1].suffix:
        return part
    return {**part, "cite": f"{code['code']} {cite}"}


def texts(deck: Deck) -> Iterator[tuple[str, str, bool]]:
    """Each text of the deck in its order with its path, ``True`` for a figure or range field,
    taken whole, and ``False`` for words. A choice of words (a step, a position), a wait's date and
    a label (``_label``) are left out, and a strength and a kill criterion's id are whole numbers,
    no text."""
    yield from _texts(deck, (), whole=False)


def _texts(
    node: object, loc: tuple[int | str, ...], whole: bool
) -> Iterator[tuple[str, str, bool]]:
    if isinstance(node, BaseModel):
        for name, field in type(node).model_fields.items():
            read_as = _read_as(field)
            if read_as is not None:
                yield from _texts(getattr(node, name), (*loc, name), read_as)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            yield from _texts(item, (*loc, i), whole)
    elif isinstance(node, str):
        yield _path(loc), node, whole


def _read_as(field: FieldInfo) -> bool | None:
    """How ``texts`` reads a field: ``True`` whole, a figure or a range; ``False`` as words, or as
    the fields inside it; ``None`` for a field it leaves out, a choice of words, a date or a label,
    or a list of labels. A field that may be ``None`` carries its checks inside its type."""
    types = (field.annotation, *get_args(field.annotation))
    if any(get_origin(t) is Literal for t in types):
        return None
    metadata = [*field.metadata, *(m for t in types for m in getattr(t, "__metadata__", ()))]
    checks = {m.func for m in metadata if isinstance(m, AfterValidator)}
    if _day_or_month in checks or any(isinstance(c, _Label) for c in checks):
        return None
    return _one_figure in checks or _figure_or_range in checks


def figures_of(text: str, whole: bool) -> list[str]:
    """The figures of one text: a figure field's one; a range's two, the first written with the
    second's currency where it names none and the second's scale word and suffix where it has
    neither (``$2,310 to $2,340 million`` gives ``$2,310 million`` and ``$2,340 million``); or the
    quantities of words, by the report check's rule (``check.quantities``), each with a ``+``
    written directly before it as its sign (``_words``)."""
    if not whole:
        return _words(text)
    if _figure(text) is not None or _range(text) is None:
        return [text]
    low, _, high = text.strip().partition(" to ")
    return [_completed(low, high), high]


def _words(text: str) -> list[str]:
    """The quantities of a field of words (``check.quantities``), each with the ``+`` written
    directly before it, its sign, where that ``+`` follows no letter, digit, point, comma, slash
    or currency's sign (``_NO_SIGN_AFTER``): "grew +0.7%" gives ``+0.7%``, while a sum
    ("2.25% + 1.5%"), ``R&D+12.5%`` and "10+ years" give no sign."""
    found = []
    for at, quantity in quantities_at(text):
        before = text[at - 2 : at - 1] if at >= 2 else ""
        if text[at - 1 : at] == "+" and not _NO_SIGN_AFTER.match(before):
            quantity = "+" + quantity
        found.append(quantity)
    return found


def _completed(first: str, second: str) -> str:
    """A range's first figure with the second's currency and its scale word and suffix, each where
    the first has none."""
    own, other = _AROUND.fullmatch(first), _AROUND.fullmatch(second)
    if own is None or other is None:
        return first
    lead, tail = own["lead"], own["tail"]
    if not _MONEY.search(lead):  # after a sign or a parenthesis
        lead += "".join(_MONEY.findall(other["lead"]))
    if not tail.removesuffix(")").strip():
        tail = other["tail"].removesuffix(")") + tail
    return lead + own["number"] + tail


def same_figure(written: str, cite: str) -> bool:
    """Whether the number ``written`` on a slide is the figure ``cite``, at the cite's rounding or
    a coarser one (module docstring); ``False`` where either text is not one figure."""
    first, second = _figure(written), _figure(cite)
    return first is not None and second is not None and _same(first, second)


def same_rounding(written: str, figure: str) -> bool:
    """Whether the number ``written`` on a slide is written at the rounding of ``figure``, no
    coarser: the same last place, its scale over its decimals (``$128`` of ``$128``, not of
    ``$127.68``; ``$18.4 billion`` of ``$18.4 billion``, not of ``$18,448 million``). The read's
    footnote takes a cite at the number's own rounding before one it rounds (``slides_page``);
    whether the number stands on ``figure`` at all is ``holds``'. ``False`` where either text is
    not one figure."""
    first, second = _figure(written), _figure(figure)
    if first is None or second is None:
        return False
    w, c = first[1], second[1]
    return bool(w.scale * 10**c.decimals == c.scale * 10**w.decimals)  # the same last place


def same_unit_word(written: str, figure: str) -> bool:
    """Whether the number ``written`` on a slide and ``figure`` are written in the same of the two
    unit words the number check reads as one, percentage points (``points``, ``pp``,
    ``percentage points``) and percent (``%``), as the report's own check does: a change in
    points stands on a percent of the same number. The read's footnote takes a cite in the
    number's own word first (``slides_page``). ``True`` for any other unit."""
    return bool(_IN_POINTS.search(written.strip())) == bool(_IN_POINTS.search(figure.strip()))


def same_signing(written: str, figure: str) -> bool:
    """Whether the number ``written`` on a slide and ``figure`` both carry a sign, ``+``, a minus
    or parentheses, or neither: a signed change stands on an unsigned fact of the same digits too,
    and the read's footnote takes a cite signed as the number is before one that is not
    (``slides_page``). ``False`` where either text is not one figure."""
    first, second = _figure(written), _figure(figure)
    return first is not None and second is not None and first[1].signed == second[1].signed


def _same(written: tuple[str, _Cite], cite: tuple[str, _Cite]) -> bool:
    (written_code, w), (cite_code, c) = written, cite
    if written_code and cite_code and written_code != cite_code:
        return False
    if w.suffix != c.suffix and (w.suffix or c.suffix not in _PLAIN):
        return False
    if w.scale * 10**c.decimals < c.scale * 10**w.decimals:  # finer than the cite
        return False
    if w.signed and (w.number < 0) != (c.number < 0):
        return False
    number, target = (w.number, c.number) if w.signed else (abs(w.number), abs(c.number))
    return _within(number / w.scale, target / w.scale, w.decimals)


def holds(written: str, figure: str, currency: str | None = None) -> bool:
    """The number check's own condition, which ``check_deck`` applies and every reader that matches
    a deck's figure applies with it: whether the number ``written`` on a slide stands on
    ``figure``, a cite of the report as ``published`` gives it, a cite of the document or a figure
    the server writes. It is the same figure (``same_figure``) and, where ``written`` carries a
    code, ``figure`` carries that code too, or is a plain amount with none and the code is
    ``currency``, the reporting currency of the report's snapshot, ``None`` or ``USD`` for a
    company that reports in dollars (module docstring). ``False`` where either text is not one
    figure."""
    first, second = _figure(written), _figure(figure)
    return first is not None and second is not None and _holds(first, second, currency)


def _holds(written: tuple[str, _Cite], figure: tuple[str, _Cite], currency: str | None) -> bool:
    """``holds`` on two figures read."""
    code, (figure_code, read) = written[0], figure
    if not _same(written, figure):
        return False
    if not code or code == figure_code:
        return True
    plain_amount = not figure_code and not read.suffix
    return plain_amount and code == currency and currency != "USD"
