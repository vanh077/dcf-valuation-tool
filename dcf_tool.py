"""DCF Valuation Tool - enter a ticker, get the whole valuation.
Data: Yahoo Finance via yfinance. Educational tool, not investment advice.
Run CLI:  python dcf_tool.py AAPL
Run web:  streamlit run app.py
"""
import sys

def fetch_company(ticker):
    import yfinance as yf
    t = yf.Ticker(ticker)
    info = t.info or {}
    fin = t.financials
    def row(name):
        try:
            return float(fin.loc[name].iloc[0])
        except Exception:
            return None
    revenue = row("Total Revenue") or info.get("totalRevenue")
    ebit = row("Operating Income") or row("EBIT")
    if revenue is None:
        raise ValueError(f"No financial data found for '{ticker}'. Check the ticker (e.g. AAPL, MSFT, RELIANCE.NS, TCS.NS).")
    ebit_margin = (ebit / revenue) if (ebit and revenue) else 0.15
    return {
        "ticker": ticker.upper(),
        "name": info.get("longName") or info.get("shortName") or ticker.upper(),
        "price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "revenue": revenue,
        "ebit_margin": max(min(ebit_margin, 0.6), -0.2),
        "shares": info.get("sharesOutstanding"),
        "total_debt": info.get("totalDebt") or 0,
        "total_cash": info.get("totalCash") or 0,
        "beta": info.get("beta") or 1.0,
    }

def dcf(company, growth=0.08, tax_rate=0.25, da_pct=0.03, capex_pct=0.04,
        wc_pct=0.01, wacc=None, terminal_growth=0.03, years=5, exit_multiple=15):
    if wacc is None:  # CAPM: Rf 4% + beta * ERP 5.5%, blended roughly
        wacc = 0.04 + company["beta"] * 0.055
        wacc = max(min(wacc, 0.16), 0.06)
    rev, rows = company["revenue"], []
    for y in range(1, years + 1):
        rev = rev * (1 + growth)
        ebit = rev * company["ebit_margin"]
        nopat = ebit * (1 - tax_rate)
        fcf = nopat + rev * da_pct - rev * capex_pct - rev * wc_pct
        pv = fcf / (1 + wacc) ** y
        rows.append({"year": y, "revenue": rev, "ebit": ebit, "fcf": fcf, "pv_fcf": pv})
    pv_fcf = sum(r["pv_fcf"] for r in rows)
    tv_pgm = rows[-1]["fcf"] * (1 + terminal_growth) / (wacc - terminal_growth)
    pv_tv = tv_pgm / (1 + wacc) ** years
    ev = pv_fcf + pv_tv
    net_debt = company["total_debt"] - company["total_cash"]
    equity = ev - net_debt
    price_pgm = equity / company["shares"] if company["shares"] else None
    ebitda_last = rows[-1]["ebit"] + rows[-1]["revenue"] * da_pct
    ev_exit = pv_fcf + (ebitda_last * exit_multiple) / (1 + wacc) ** years
    price_exit = (ev_exit - net_debt) / company["shares"] if company["shares"] else None
    return {"wacc": wacc, "rows": rows, "pv_fcf": pv_fcf, "pv_tv": pv_tv,
            "enterprise_value": ev, "net_debt": net_debt, "equity_value": equity,
            "price_pgm": price_pgm, "price_exit": price_exit,
            "current_price": company["price"]}

def report(ticker, **kw):
    c = fetch_company(ticker); v = dcf(c, **kw)
    print(f"\n{c['name']} ({c['ticker']})")
    print(f"Revenue: {c['revenue']:,.0f} | EBIT margin: {c['ebit_margin']:.1%} | Beta: {c['beta']}")
    print(f"WACC used: {v['wacc']:.2%}")
    for r in v["rows"]:
        print(f"Y{r['year']}: Revenue {r['revenue']:,.0f} | FCF {r['fcf']:,.0f} | PV {r['pv_fcf']:,.0f}")
    print(f"Enterprise Value: {v['enterprise_value']:,.0f}")
    print(f"Equity Value: {v['equity_value']:,.0f}")
    if v["price_pgm"]:
        print(f"Implied price (Perpetuity Growth): {v['price_pgm']:,.2f}")
        print(f"Implied price (Exit Multiple):    {v['price_exit']:,.2f}")
    if v["current_price"]:
        print(f"Current price: {v['current_price']:,.2f}")
        if v["price_pgm"]:
            print(f"Upside/(downside) vs current: {v['price_pgm']/v['current_price']-1:.1%}")
    return c, v

if __name__ == "__main__":
    report(sys.argv[1] if len(sys.argv) > 1 else "AAPL")

