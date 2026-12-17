"""The slide fields of a report (spec 2026-12-17 slides view, 10 and 11): one JSON document of the
version ``fairband-slides/1``, a key a slide, whose text an agent writes into fixed fields and the
Slides view draws, thirteen slides in the order of ``SLIDES``.

``read_fields`` checks the document's form. A document that is not an object, that is of another
version, that holds the key ``segments`` (reserved for the quarter by segment, part 2) or a key the
fields do not name, at any depth, is refused with one sentence (``Refused``, the route's 400). Every
other failure is one finding, ``wrong form``, at the field's path (``bull.points[2].text``; the
slide's key alone for a missing slide or a rule across its fields), all of them in one answer: a
list's count is a finding beside its items' own.

The limits are section 10's. A text is stripped, not empty and no longer than its limit; a list
holds its count of items. A "figure" holds one number as a report's cite writes one and nothing
else, read by the report check's own reading (``check._parsed``) after a currency's code before the
number is taken off (``EUR 1,200 million``, ``−SEK 1,500``; a code stands before a plain amount
alone) and ``points`` is read as ``percentage points``. A "range" is two figures joined by `` to ``,
the unit on each or on the second alone (``$2,310 to $2,340 million``). The bull, the bear and the
thesis titles open with "The bull case: ", "The bear case: " and "The thesis: " before a statement
(section 9), the limit of 125 counting the opening. The rules across fields: a
quarter's row gives ``estimate`` and ``surprise`` together or neither, the price slide ``needs``
and ``assumes``; The business slide holds 7 lines in all at most and the outlook 6 rows; on The
business slide ``total``, each group's ``revenue`` and each line's are amounts of one currency,
``$``, one code or none, for the shares; a wait's ``date`` is a day, ``YYYY-MM-DD``, or a month,
``YYYY-MM``. A rule across fields runs once the fields under it pass. A kill criterion's ``id`` is
an integer here; whether it is one of the report's is the number check's.
"""

import re
from collections.abc import Mapping
from datetime import date
from typing import Annotated, Any, ClassVar, Literal, Self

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
from pydantic_core import ErrorDetails, InitErrorDetails, PydanticCustomError

# The report check's reading of one number, used as it is so a slide's figure and a report's cite
# read alike.
from fairband.reports.check import Finding, _Cite, _parsed

VERSION = "fairband-slides/1"
# The deck's order.
SLIDES: tuple[str, ...] = (
    "call",
    "business",
    "moat",
    "financials",
    "quarter",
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
    "outlook": "Outlook and reaction",
    "claims": "Management's claims",
    "bull": "The bull case",
    "bear": "The bear case",
    "thesis": "The thesis",
    "valuation": "Valuation",
    "price": "Price against value",
    "risks": "Risks and kill criteria",
}
# The slides a document may leave out: a company that gives no outlook, a call with no claims.
OPTIONAL = frozenset({"outlook", "claims"})
# The report template's five sources of a moat.
MOAT_SOURCES = ("brand", "switching_costs", "network_effect", "cost_advantages", "efficient_scale")
WRONG_FORM = "wrong form"
# The key of part 2's slide, the quarter by segment, refused until then.
_RESERVED = "segments"

# A currency's code before a figure's number, a sign or a parenthesis before the code or not.
_CODE = re.compile(r"(?P<lead>\(?[−+-]?)(?P<code>[A-Z]{3}) (?P<number>.+)")
_POINTS = re.compile(r"(?<![A-Za-z])points?$")
_PERCENTAGE_POINTS = re.compile(r"percentage\s+points?$")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_MONTH = re.compile(r"\d{4}-(?:0[1-9]|1[0-2])")
# The words of a figure field's failure and of a field's that takes a range.
_ONE_FIGURE = "one figure as a report cites one, such as $12.50, 9.0%, 1.20x or EUR 1,200 million"
_FIGURE_OR_RANGE = (
    "one figure as a report cites one, or two joined by 'to' with the unit on each or on the"
    " second alone, such as $2,310 to $2,340 million"
)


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


def _currency(amount: str) -> str | None:
    """The currency of an amount: its code, ``$`` or ``""`` for none; ``None`` for a figure that is
    not an amount (a percentage, a multiple, years) or a text that is no figure."""
    read = _figure(amount)
    if read is None or read[1].suffix not in ("$", ""):
        return None
    return read[0] or read[1].suffix


def _text(most: int) -> AfterValidator:
    """A text stripped, not empty and of ``most`` characters at most."""

    def check(text: str) -> str:
        text = text.strip()
        if not text:
            raise PydanticCustomError("text_empty", "the text is empty")
        if len(text) > most:
            detail = f"at most {most} characters: {len(text)} written"
            raise PydanticCustomError("text_too_long", detail)
        return text

    return AfterValidator(check)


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


# A field of one figure; of one figure or a range; a day or a month; a strength, 1, 2 or 3.
Figure = Annotated[str, AfterValidator(_one_figure)]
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
    reasons_for: Annotated[list[Annotated[str, _text(150)]], _count(3, 3)]
    main_risks: Annotated[list[Annotated[str, _text(150)]], _count(3, 3)]
    needs: Annotated[str, _text(150)] | None = None


class ProductLine(_Fields):
    """A line of a revenue group: its revenue, its growth and what drives it."""

    name: Annotated[str, _text(32)]
    revenue: Figure
    growth: Figure
    driver: Annotated[str, _text(90)]


class RevenueGroup(_Fields):
    name: Annotated[str, _text(30)]
    revenue: Figure
    line: Annotated[str, _text(60)] | None = None
    items: Annotated[list[ProductLine], _count(1, 4)]


class Fact(_Fields):
    """A figure and its label: a fact of the business, a figure the moat rating sets."""

    figure: Figure
    label: Annotated[str, _text(80)]


class Note(_Fields):
    name: Annotated[str, _text(20)]
    text: Annotated[str, _text(180)]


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


class Moat(_Slide):
    sources: MoatSources
    decision: Annotated[str, _text(220)]
    sets: Annotated[list[Fact], _count(0, 3)] = []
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


class OutlookRow(_Fields):
    name: Annotated[str, _text(24)]
    range: FigureOrRange
    step: Literal["Raised", "Held", "Cut", "First given"]
    note: Annotated[str, _text(22)] | None = None
    against: Figure | None = None


class OutlookGroup(_Fields):
    name: Annotated[str, _text(32)]
    rows: Annotated[list[OutlookRow], _count(1, 4)]


class Outlook(_Slide):
    groups: Annotated[list[OutlookGroup], _count(1, 2)]
    feeds: Annotated[str, _text(130)] | None = None
    move: Figure
    move_note: Annotated[str, _text(100)]
    positives: Annotated[list[Annotated[str, _text(70)]], _count(0, 3)] = []
    negatives: Annotated[list[Annotated[str, _text(70)]], _count(0, 3)] = []

    @field_validator("groups")
    @classmethod
    def _six_rows(cls, groups: list[OutlookGroup]) -> list[OutlookGroup]:
        rows = sum(len(g.rows) for g in groups)
        if rows > 6:
            raise PydanticCustomError("rows", f"6 rows at most: {rows}")
        return groups


class Claim(_Fields):
    """A claim of management's, the report's position on it and the strength of the evidence."""

    position: Literal["Accepted", "Held open", "Rejected"]
    strength: Strength
    claim: Annotated[str, _text(90)]
    shows: Annotated[str, _text(110)]
    test: Annotated[str, _text(80)]


class Claims(_Slide):
    frame: Annotated[str, _text(180)] | None = None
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
    label: Annotated[str, _text(70)]


class Wait(_Fields):
    """A dated event the view waits for."""

    date: DayOrMonth
    what: Annotated[str, _text(80)]


class Thesis(_Stated):
    opening: ClassVar[str] = "The thesis:"
    model: Annotated[list[ModelRow], _count(2, 5)]
    waits: Annotated[list[Wait], _count(0, 2)] = []
    to_buy: Annotated[str, _text(90)]
    proved_wrong: Annotated[str, _text(90)]


class ValueInput(_Fields):
    """An input of the value by name and figure."""

    name: Annotated[str, _text(52)]
    figure: Figure


class AtMoat(_Fields):
    """The value at another moat rating."""

    figure: Figure
    label: Annotated[str, _text(40)]


class Valuation(_Slide):
    inputs: Annotated[list[ValueInput], _count(2, 5)]
    bridge_note: Annotated[str, _text(100)] | None = None
    grid_note: Annotated[str, _text(105)] | None = None
    moats: Annotated[list[AtMoat], _count(0, 2)] = []


class Price(_Slide):
    """The yearly earnings growth the price needs against the growth the value assumes, and the
    past year's figures."""

    needs: Figure | None = None
    assumes: Figure | None = None
    year: Annotated[list[Proof], _count(0, 5)] = []

    @model_validator(mode="after")
    def _needs_with_assumes(self) -> Self:
        if (self.needs is None) != (self.assumes is None):
            detail = "needs and assumes are given together or not at all"
            raise PydanticCustomError("together", detail)
        return self


class Risk(_Fields):
    head: Annotated[str, _text(32)]
    text: Annotated[str, _text(125)]


class Criterion(_Fields):
    """A kill criterion of the report by its id: a short form of its event and its latest
    reading."""

    id: StrictInt
    event: Annotated[str, _text(85)] | None = None
    latest: Figure | None = None
    latest_label: Annotated[str, _text(24)] | None = None


class Risks(_Slide):
    risks: Annotated[list[Risk], _count(2, 4)]
    criteria: list[Criterion] = []


class Deck(_Fields):
    """The slides' fields read, a slide a key in the deck's order; ``outlook`` and ``claims``
    ``None`` when left out."""

    call: Call
    business: Business
    moat: Moat
    financials: Financials
    quarter: Quarter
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
    another version, or holds the reserved key or a key the fields do not name (module
    docstring)."""
    if not isinstance(fields, Mapping):
        raise Refused("the fields are not a JSON object")
    if fields.get("version") != VERSION:
        raise Refused(f"the fields are not of the version {VERSION}")
    if _RESERVED in fields:
        raise Refused(f"the key {_RESERVED} is reserved for the quarter by segment")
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
