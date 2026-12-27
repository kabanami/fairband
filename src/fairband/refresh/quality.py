"""The Quality rank in the refresh (spec 2026-12-27 quality rank, 9): a company's record, read at
its valuation, and the ranking of the latest universe's companies, which the stage ``quality``
makes.

``quality_years`` gives one ``QualityYear`` a fiscal year of ``annual_lines``' answer, oldest
first, a year with no statement too: the record's windows read the last three and the last ten
entries as the last three and ten fiscal years (``engine.quality``). Each line is read by its FMP
name, ``None`` where the year's statement lacks it or the year lacks the statement; ``balance``
says whether the year has an annual balance sheet.

``company_record`` reads the company (``engine.quality.read_company``) from the inputs the value
step built, its kept years those of the ten-year ROIC (``method.md`` 4.5: the last ten, also where
they are fewer than five) and its inflation differential, and from its annual lines.

``rank_universe`` ranks the records of the latest universe's companies, each once, through its
main ticker (``latest_companies``), on the policy's required return, each company's group its
universe row's industry and sector, and saves the ranking with those main tickers as the universe:
every record it reads is ranked or given a reason, and the row of a company the universe no longer
holds is deleted (``store.quality.save_ranking``). The guard (spec 9): without ``always`` it ranks
only where a ranking of ``QUALITY_VERSION`` is on file, so a ranking never rests on the few
companies of a scoped refresh, as the deciles' rule has it (``method.md`` 3.3). Before any
universe it ranks nothing. The reads and the write are one transaction, the caller's when there is
one.
"""

import sqlite3
from collections.abc import Mapping
from datetime import datetime

from fairband.engine.quality import QualityYear, Record, rank_population, read_company
from fairband.engine.roic import aggregate_roic
from fairband.engine.route import CompanyInputs
from fairband.policy import Policy
from fairband.refresh.inputs_statements import annual_lines
from fairband.store.companies import latest_companies
from fairband.store.db import transaction
from fairband.store.quality import ranking_in_force, records, save_ranking

type Lines = Mapping[str, float | None]  # a statement's lines by FMP name

_INCOME = "income-annual"
_CASH = "cashflow-annual"
_BALANCE = "balance-annual"
_NONE: Lines = {}


def quality_years(lines: Mapping[int, Mapping[str, Lines]]) -> tuple[QualityYear, ...]:
    """Each fiscal year of ``lines``, ``annual_lines``' answer, as a ``QualityYear``, oldest
    first."""
    years = []
    for year in sorted(lines):
        statements = lines[year]
        income = statements.get(_INCOME, _NONE)
        cash = statements.get(_CASH, _NONE)
        sheet = statements.get(_BALANCE, _NONE)
        years.append(
            QualityYear(
                year=year,
                gross_profit=income.get("grossProfit"),
                total_assets=sheet.get("totalAssets"),
                cfo=cash.get("netCashProvidedByOperatingActivities"),
                capex=cash.get("capitalExpenditure"),
                stock_pay=cash.get("stockBasedCompensation"),
                net_income=income.get("netIncome"),
                shares_diluted=income.get("weightedAverageShsOutDil"),
                short_term_debt=sheet.get("shortTermDebt"),
                long_term_debt=sheet.get("longTermDebt"),
                balance=_BALANCE in statements,
            )
        )
    return tuple(years)


def company_record(conn: sqlite3.Connection, symbol: str, inputs: CompanyInputs) -> Record:
    """The record of ``symbol``'s company from ``inputs``, which the value step built for it, and
    from its annual lines."""
    return read_company(
        aggregate_roic(inputs.capital_years).by_year,
        quality_years(annual_lines(conn, symbol)),
        inputs.inflation_differential,
    )


def rank_universe(
    conn: sqlite3.Connection, policy: Policy, refresh_id: int, at: datetime, *, always: bool
) -> int | None:
    """Rank the latest universe's companies and save the ranking, made by the refresh
    ``refresh_id`` at ``at`` (module docstring); its id. ``None``, with nothing written, where
    ``always`` is false and no ranking is on file, or where the latest universe holds no
    company."""
    with transaction(conn, immediate=True):
        if not always and ranking_in_force(conn) is None:
            return None
        companies = latest_companies(conn, mains_only=True)
        if not companies:
            return None
        universe = [company.symbol for company in companies]
        groups = {c.symbol: (c.industry or "", c.sector or "") for c in companies}
        ranking = rank_population(records(conn, universe), groups, policy.required_return)
        return save_ranking(conn, ranking, universe, refresh_id, at)
