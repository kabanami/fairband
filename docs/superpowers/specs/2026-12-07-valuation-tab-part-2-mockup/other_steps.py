"""THROWAWAY: the steps of the three routes on revenue, as the mockup read them from a result's
intermediates. Not product code: no test holds it, and nothing imports it.

To run the mockup, append this file's body to ``src/fairband/engine/steps.py`` of a scratch copy
of main at 9fedb0a (its imports are that module's), and see ``README.md`` for the two other
changes."""

# ----------------------------------------------------------------------------------------------
# THROWAWAY (the Valuation tab's part 2, the mockup that works): the steps of the other three
# routes, read from the result's intermediates. Not product code: no test holds it.


def other_steps(result: ValuationResult, policy: Policy) -> dict | None:  # type: ignore[type-arg]
    im = result.intermediates
    differential = im["inflation_differential"] if rated(result) else 0.0
    local = in_currency(policy_of(result, policy), differential)
    if "revenue_path" in im and "fcff_by_year" in im:
        return _revenue_steps(result, local)
    if "runoff_path" in im and "fcff_by_year" in im:
        return _decline_steps(result, local)
    if "requirement" in im:
        return _start_up_steps(result, local)
    return None


def _money(result: ValuationResult) -> dict:  # type: ignore[type-arg]
    fx_rate, currency = money_of(result)
    return {"currency": currency, "fx_rate": fx_rate}


def _count(im: dict) -> dict:  # type: ignore[type-arg]
    committed = im.get("shares_committed", 0.0)
    return {
        "diluted_shares": im["shares"] - committed,
        "committed_shares": committed,
        "outside": im.get("outside_value_per_share", 0.0),
    }


def _taxed(ebits: list[float], rate: float) -> list[dict]:  # type: ignore[type-arg]
    """Each year's carried loss before it, and its tax (method 5a.6)."""
    out, carried = [], 0.0
    for ebit in ebits:
        before = carried
        if ebit < 0:
            carried += -ebit
            tax = 0.0
        else:
            tax = max(0.0, ebit - carried) * rate
            carried = max(0.0, carried - ebit)
        out.append({"carried": before, "tax": tax})
    return out


def _wide_rule(im: dict, local: Policy) -> dict:  # type: ignore[type-arg]
    wide = im.get("moat") == "Wide"
    return {
        "moat": im.get("moat"),
        "wide_spread": local.wide_terminal_roic_spread if wide else None,
    }


def _revenue_steps(result: ValuationResult, local: Policy) -> dict:  # type: ignore[type-arg]
    im = result.intermediates
    r, g_t = local.required_return, local.terminal_growth
    path = im["revenue_path"]
    revenue = im["revenue_by_year"]
    n = len(revenue)
    h_years, f_years = path["high_growth_years"], path["fade_years"]
    rates = im["growth_rates"]
    held = im["path"]["held"]
    ebit, nopat = im["ebit_by_year"], im["nopat_by_year"]
    reinvestment, fcff = im["reinvestment_by_year"], im["fcff_by_year"]
    margins = im["margin_path"]["by_year"]
    taxed = _taxed(ebit, im["tax_rate"])
    years = []
    for t in range(1, n + 1):
        i = t - 1
        if t == 1:
            source = "first"
        elif t <= 3:
            source = "held" if held[t - 2] else "analysts"
        elif t <= h_years:
            source = "hold"
        else:
            source = "fade"
        years.append(
            {
                "year": t,
                "growth": rates[i],
                "growth_source": source,
                "revenue": revenue[i],
                "margin": margins[i],
                "ebit": ebit[i],
                "carried": taxed[i]["carried"],
                "tax": im["tax_by_year"][i],
                "nopat": nopat[i],
                "reinvestment": reinvestment[i],
                "fcff": fcff[i],
                "value_today": fcff[i] / (1 + r) ** t,
            }
        )
    judged_hold = _cited(result, "path.hold", "JUDGMENT")
    hold_source = "input" if judged_hold is not None else "cap" if path["hold"] is not None else "year-3"
    years_today = sum(y["value_today"] for y in years)
    terminal_today = im["terminal_value"] / (1 + r) ** n
    count = _count(im)
    fx_rate, _ = money_of(result)
    value_in_currency = im["value_per_share"] + count["outside"]
    return {
        "route": "revenue-growth",
        **_money(result),
        "hurdle_rate": r,
        "terminal_growth": g_t,
        "runway": n,
        "revenue0": path["revenue0"],
        "ntm_revenue": path["ntm_revenue"],
        "hold_years": h_years,
        "fade_years": f_years,
        "held_rate": rates[3] if n > 3 else None,
        "hold_source": hold_source,
        "cap": im["path"].get("cap"),
        "sales_class": im["path"].get("sales_class"),
        "margin_start": im["margin_path"]["start"],
        "target_margin": im["margin_path"]["target"],
        "convergence_year": local.margin_convergence_year,
        "ramp": im["margin_path"]["ramp"],
        "operating_income0": im["margin_start"] * path["revenue0"],
        "tax_rate": im["tax_rate"],
        "sales_to_capital": im["sales_to_capital"]["value"],
        "sales_to_capital_used": im["sales_to_capital"]["used"],
        **_wide_rule(im, local),
        "terminal_return": im["terminal_roic"],
        "return_on_new_capital": im.get("return_on_new_capital"),
        "years": years,
        "terminal_nopat": im["terminal_nopat"],
        "terminal_value": im["terminal_value"],
        "terminal_today": terminal_today,
        "years_today": years_today,
        "firm_value": im["firm_value"],
        "debt": im["debt"],
        "minority": im.get("minority_interest", 0.0),
        "cash": im["cash"],
        "equity": im["equity"],
        **count,
        "value_in_currency": value_in_currency,
        "value": value_in_currency / fx_rate,
        "valued": result.value is not None,
    }


def _decline_steps(result: ValuationResult, local: Policy) -> dict:  # type: ignore[type-arg]
    im = result.intermediates
    r = local.required_return
    path = im["runoff_path"]
    revenue = im["revenue_by_year"]
    n = len(revenue)
    k = path["consensus_years"]
    rates = im["growth_rates"]
    on_trend = path["ntm_revenue"] is None
    steps = path["steps"]  # years 2 to K as found, None for a held one in years 2 and 3
    ebit, nopat = im["ebit_by_year"], im["nopat_by_year"]
    taxed = _taxed(ebit, im["tax_rate"])
    years = []
    for t in range(1, n + 1):
        i = t - 1
        if t > k:
            source = "fade"
        elif on_trend:
            source = "trend"
        elif t == 1:
            source = "first"
        else:
            source = "held" if steps[t - 2] is None else "analysts"
        years.append(
            {
                "year": t,
                "growth": rates[i],
                "growth_source": source,
                "revenue": revenue[i],
                "ebit": ebit[i],
                "carried": taxed[i]["carried"],
                "tax": im["tax_by_year"][i],
                "nopat": nopat[i],
                "reinvestment": im["reinvestment_by_year"][i],
                "release": im["release_by_year"][i],
                "fcff": im["fcff_by_year"][i],
                "value_today": im["fcff_by_year"][i] / (1 + r) ** t,
            }
        )
    years_today = sum(y["value_today"] for y in years)
    terminal_today = im["terminal_value"] / (1 + r) ** n
    count = _count(im)
    shares = im["shares"]
    fx_rate, _ = money_of(result)
    value_in_currency = im["value_per_share"] + count["outside"]
    rating = im["rating"]
    floor = im.get("ncav_per_share")
    return {
        "route": "decline",
        **_money(result),
        "hurdle_rate": r,
        "runway": n,
        "revenue0": path["revenue0"],
        "ntm_revenue": path["ntm_revenue"],
        "consensus_years": k,
        "decline_rate": path["d"],
        "on_trend": on_trend,
        "margin": im["margin"]["value"],
        "margin_used": im["margin"]["used"],
        "margin_years": len(im["margin"].get("margins") or []),
        "tax_rate": im["tax_rate"],
        "sales_to_capital": im["sales_to_capital"]["value"],
        "sales_to_capital_used": im["sales_to_capital"]["used"],
        "recovery": im["runoff_recovery"],
        "years": years,
        "terminal_nopat": im["terminal_value"] * r,
        "terminal_value": im["terminal_value"],
        "terminal_today": terminal_today,
        "years_today": years_today,
        "firm_value": im["firm_value"],
        "debt": im["debt"],
        "minority": im.get("minority_interest", 0.0),
        "cash": im["cash"],
        "equity": im["equity"],
        "going_concern": im["going_concern_per_share"],
        "ncav": im.get("ncav"),
        "current_assets": _cited(result, "floor_current_assets", "DATA"),
        "total_liabilities": _cited(result, "floor_total_liabilities", "DATA"),
        "floor": floor,
        "floored": im["floored_per_share"],
        "floor_applies": floor is not None and floor > 0 and floor > im["going_concern_per_share"],
        "rating": rating.get("rating"),
        "coverage": rating.get("coverage"),
        "rating_ebit": rating.get("ebit"),
        "interest": rating.get("interest"),
        "pi": rating.get("pi"),
        "rating_note": rating.get("note"),
        "distress_fraction": im["distress_sale_fraction"],
        "distress_proceeds": im["distress_proceeds"],
        "distress": im["distress_per_share"],
        "shares": shares,
        **count,
        "value_in_currency": value_in_currency,
        "value": value_in_currency / fx_rate,
        "valued": result.value is not None,
    }


def _start_up_steps(result: ValuationResult, local: Policy) -> dict:  # type: ignore[type-arg]
    im = result.intermediates
    r, g_t = local.required_return, local.terminal_growth
    req = im["requirement"]
    count = _count(im)
    base = {
        "route": "start-up",
        **_money(result),
        "hurdle_rate": r,
        "terminal_growth": g_t,
        "reason": req.get("reason"),
        "market_cap": im.get("market_cap"),
        "debt": im["debt"],
        "minority": im.get("minority_interest", 0.0),
        "cash": im["cash"],
        "cash_known": im.get("cash_known", True),
        "ev_price": req.get("ev_price"),
        "revenue0": req.get("revenue_0"),
        "operating_income0": req.get("operating_income_0"),
        "target_margin": (req.get("target_margin") or {}).get("value"),
        "sales_to_capital": (req.get("sales_to_capital") or {}).get("value"),
        "tax_rate": req.get("tax_rate"),
        **_wide_rule(im | {"moat": _moat_of(result)}, local),
        "terminal_return": req.get("terminal_roic"),
        "required_revenue": req.get("revenue_y10"),
        "return_on_new_capital": _return_at_target(req),
        "cash_floor": im.get("cash_floor"),
        "burn": im.get("burn"),
        "burn_cover_years": im.get("burn_cover_years"),
        "shares": im["shares"],
        **count,
        "runway": 10,
        "years": [],
    }
    path = req.get("path")
    if not path:
        return base
    n = len(path["revenue"])
    taxed = _taxed(path["ebit"], req["tax_rate"])
    years = [
        {
            "year": t,
            "revenue": path["revenue"][t - 1],
            "ebit": path["ebit"][t - 1],
            "carried": taxed[t - 1]["carried"],
            "tax": path["tax"][t - 1],
            "nopat": path["nopat"][t - 1],
            "reinvestment": path["reinvestment"][t - 1],
            "fcff": path["fcff"][t - 1],
            "value_today": path["fcff"][t - 1] / (1 + r) ** t,
        }
        for t in range(1, n + 1)
    ]
    ebit_n = path["ebit"][-1]
    terminal_nopat = ebit_n * (1 - req["tax_rate"]) if ebit_n > 0 else ebit_n
    years_today = sum(y["value_today"] for y in years)
    terminal_today = req["terminal_value"] / (1 + r) ** n
    return base | {
        "runway": n,
        "years": years,
        "terminal_nopat": terminal_nopat,
        "terminal_value": req["terminal_value"],
        "terminal_today": terminal_today,
        "years_today": years_today,
        "firm_value": years_today + terminal_today,
    }


def _moat_of(result: ValuationResult) -> str | None:
    found = next((x for x in result.inputs if x.name == "moat_class"), None)
    value = None if found is None else found.value
    return value if isinstance(value, str) else None


def _return_at_target(req: dict) -> float | None:  # type: ignore[type-arg]
    margin = (req.get("target_margin") or {}).get("value")
    ratio = (req.get("sales_to_capital") or {}).get("value")
    rate = req.get("tax_rate")
    if margin is None or ratio is None or rate is None:
        return None
    return float(margin * (1 - rate) * ratio)
