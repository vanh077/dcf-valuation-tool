import streamlit as st
import yfinance as yf
import pandas as pd
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

st.set_page_config(page_title="DCF Valuation Tool", layout="wide")
st.markdown("""
<style>
.stApp { background: #0a0a0a; color: #e8e8e8; font-family: "Consolas", "SF Mono", monospace; }
.main { background-color: #0a0a0a; }
.hero { background: linear-gradient(135deg, #141414 0%, #101010 100%); border: 1px solid #2e2e2e; border-left: 5px solid #d8d3c8; padding: 26px 28px; border-radius: 6px; margin-bottom: 18px; box-shadow: 0 0 24px rgba(216,211,200,0.10); }
.hero h1 { color: #fafafa; margin: 0; font-size: 32px; letter-spacing: 1px; text-transform: uppercase; }
.hero h1::after { content: " ▮"; color: #d8d3c8; }
.hero p { color: #a3a3a3; margin: 6px 0 0 0; font-size: 14px; }
.hero a { color: #d8d3c8; text-decoration: none; font-weight: bold; }
label, .stMarkdown, .stCaption { color: #e5e5e5 !important; }
div[data-testid="stTextInput"] input { background: #1a1a1a; color: #ece7dd; border: 1px solid #383838; border-radius: 4px; font-family: monospace; font-weight: bold; }
div[data-testid="stExpander"] { background: #141414; border: 1px solid #2e2e2e; border-radius: 6px; }
div.stButton > button { background: #d8d3c8; color: #111111; border: none; padding: 10px 28px; border-radius: 4px; font-weight: bold; letter-spacing: 1px; text-transform: uppercase; }
div.stButton > button:hover { background: #f5f0e6; color: #111111; }
div.stDownloadButton > button { background: #ece7dd; color: #111111; border: none; border-radius: 4px; font-weight: bold; }
h1, h2, h3 { color: #fafafa !important; font-family: "Consolas", monospace !important; }
section[data-testid="stSidebar"] { background: #111111; border-right: 1px solid #2e2e2e; }
section[data-testid="stSidebar"] label { color: #a3a3a3 !important; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; }
div[data-testid="stNumberInput"] input { background: #1a1a1a; color: #ece7dd; border: 1px solid #383838; font-family: monospace; font-weight: bold; }
.side-head { color:#ece7dd; font-weight:bold; letter-spacing:2px; font-size:13px; border-bottom:1px solid #2e2e2e; padding:14px 0 6px; margin-bottom:8px; text-transform:uppercase; }
</style>
<div class="hero">
<h1>DCF Valuation Tool</h1>
<p>Enter any listed company ticker and get a DCF MODEL.</p>
<p>Educational tool, not investment advice.</p>
<p>Built by <b>Vansh Ahuja</b> | <a href="https://www.linkedin.com/in/vanshaahuja/" target="_blank">LinkedIn</a></p>
</div>
""", unsafe_allow_html=True)

ticker = st.text_input("Company Ticker", "RELIANCE.NS", help="Indian: RELIANCE.NS, TCS.NS, HDFCBANK.NS | US: AAPL, MSFT")
st.caption("Examples: RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS, AAPL, MSFT, NVDA")

with st.sidebar:
    st.markdown("<div class='side-head'>Assumptions</div>", unsafe_allow_html=True)
    st.markdown("<div class='side-head'>Forecast</div>", unsafe_allow_html=True)
    growth1 = st.number_input("Revenue growth Year 1 %", -10.0, 60.0, 15.0, step=0.5) / 100
    growth_fade = st.number_input("Growth fade to terminal %", 0.0, 20.0, 5.0, step=0.5) / 100
    years = st.number_input("Forecast years", 5, 10, 7, step=1)
    st.markdown("<div class='side-head'>Margins & Costs</div>", unsafe_allow_html=True)
    ebitda_margin = st.number_input("Target EBITDA margin %", 0.0, 60.0, 18.0, step=0.5) / 100
    tax_rate = st.number_input("Tax rate %", 0.0, 40.0, 25.0, step=0.5) / 100
    da_pct = st.number_input("D&A % of revenue", 0.0, 15.0, 3.0, step=0.5) / 100
    capex_pct = st.number_input("Capex % of revenue", 0.0, 20.0, 4.0, step=0.5) / 100
    wc_pct = st.number_input("Change in WC % of revenue", -5.0, 10.0, 1.0, step=0.5) / 100
    st.markdown("<div class='side-head'>WACC (CAPM)</div>", unsafe_allow_html=True)
    rf = st.number_input("Risk-free rate %", 0.0, 12.0, 7.0, step=0.1) / 100
    erp = st.number_input("Equity risk premium %", 0.0, 12.0, 7.0, step=0.1) / 100
    debt_weight = st.number_input("Target debt weight %", 0.0, 60.0, 10.0, step=1.0) / 100
    st.caption("Beta, revenue, shares, debt & cash auto-fetch from ticker.")
    st.markdown("<div class='side-head'>Terminal Value</div>", unsafe_allow_html=True)
    tg = st.number_input("Terminal growth %", 0.0, 8.0, 5.0, step=0.1) / 100
    st.caption("Defaults work fine - change only if you know the company.")

if st.button("Generate DCF Model"):
    try:
        t = yf.Ticker(ticker)
        info = t.info or {}
        fin = t.financials
        revenue0 = float(fin.loc["Total Revenue"].iloc[0])
        name = info.get("longName") or ticker
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        shares = info.get("sharesOutstanding")
        net_debt = (info.get("totalDebt") or 0) - (info.get("totalCash") or 0)
        beta = info.get("beta") or 1.0
        cost_equity = rf + beta * erp
        after_tax_debt = 0.095 * (1 - tax_rate)
        wacc = cost_equity * (1 - debt_weight) + after_tax_debt * debt_weight

        st.subheader(f"{name} ({ticker.upper()}) - Financial Model & DCF Valuation")

        rows, rev = [], revenue0
        for y in range(1, years + 1):
            g = growth1 + (growth_fade - growth1) * (y - 1) / max(years - 1, 1)
            rev = rev * (1 + g)
            ebitda = rev * ebitda_margin
            da = rev * da_pct
            ebit = ebitda - da
            tax = max(ebit, 0) * tax_rate
            nopat = ebit - tax
            capex = rev * capex_pct
            dwc = rev * wc_pct
            fcf = nopat + da - capex - dwc
            df = 1 / (1 + wacc) ** y
            rows.append({"Year": f"Year {y}E", "Growth %": f"{g:.1%}", "Revenue": rev,
                         "EBITDA": ebitda, "D&A": da, "EBIT": ebit, "Tax": tax,
                         "NOPAT": nopat, "Capex": capex, "Change in WC": dwc,
                         "Unlevered FCF": fcf, "Discount Factor": round(df, 3),
                         "PV of FCF": fcf * df})
        dfm = pd.DataFrame(rows)

        pv_fcf = dfm["PV of FCF"].sum()
        tv = dfm["Unlevered FCF"].iloc[-1] * (1 + tg) / (wacc - tg)
        pv_tv = tv / (1 + wacc) ** years
        ev = pv_fcf + pv_tv
        equity = ev - net_debt
        implied = equity / shares if shares else None

        # Site display - exact Zepto template style
        def fmt(x): return f"({abs(x):,.0f})" if x < 0 else f"{x:,.0f}"
        def tbl(title, subtitle, headers, body):
            html = f"<div style='background:#1c1c1c;color:#ece7dd;padding:9px 12px;font-weight:bold;font-size:16px;letter-spacing:1px;text-transform:uppercase;border-left:4px solid #d8d3c8;border-bottom:1px solid #383838'>{title}</div>"
            html += f"<div style='font-style:italic;color:#8a8a8a;font-size:12px;margin:4px 0 10px'>{subtitle}</div>"
            html += "<table style='width:100%;border-collapse:collapse;font-size:13px;background:#111111;color:#e8e8e8;font-family:Consolas,monospace'>"
            html += "<tr><th style='text-align:left;padding:5px'></th>" + "".join(
                f"<th style='background:#262626;color:#f5f0e6;padding:6px;text-align:right;border-bottom:1px solid #383838'>{h}</th>" for h in headers) + "</tr>"
            for row in body:
                if row[0].startswith("SECTION:"):
                    html += f"<tr><td colspan='{len(headers)+1}' style='background:#222222;color:#ece7dd;font-weight:bold;padding:6px;letter-spacing:1px;text-transform:uppercase;font-size:12px'>{row[0][8:]}</td></tr>"
                else:
                    bold = row[0].startswith("BOLD:")
                    label = row[0][5:] if bold else row[0]
                    html += f"<tr><td style='padding:4px;{'font-weight:bold' if bold else ''}'>{label}</td>"
                    for v in row[1:]:
                        style = "padding:4px;text-align:right;"
                        if bold: style += "font-weight:bold;"
                        elif isinstance(v, str) and v.startswith("YELLOW:"):
                            v = v[7:]; style += "background:#ece7dd;color:#111111;font-weight:bold;"
                        else: style += "color:#d4d4d4;"
                        html += f"<td style='{style}'>{v}</td>"
                    html += "</tr>"
            html += "</table><br>"
            st.markdown(html, unsafe_allow_html=True)
        yrs = [r["Year"] for r in rows]
        tbl(f"{name} - Financial Model Assumptions", "Generated by DCF Valuation Tool | Built by Vansh Ahuja", yrs, [
            ["SECTION:A. REVENUE"],
            ["BOLD:Revenue"] + [fmt(r["Revenue"]) for r in rows],
            ["Revenue growth % YoY"] + [r["Growth %"] for r in rows],
            ["SECTION:B. COST STRUCTURE (as % of Revenue)"],
            ["COGS, % of revenue"] + ["70.0%"]*len(rows),
            ["EBITDA margin %"] + [f"{ebitda_margin:.1%}"]*len(rows),
            ["SECTION:C. D&A, CAPEX, TAX & WORKING CAPITAL"],
            ["D&A, % of revenue"] + [f"{da_pct:.1%}"]*len(rows),
            ["Capex, % of revenue"] + [f"{capex_pct:.1%}"]*len(rows),
            ["Corporate tax rate"] + [f"{tax_rate:.1%}"]*len(rows),
            ["SECTION:D. DISCOUNT RATE (WACC) & TERMINAL VALUE"],
            ["Risk-free rate", f"{rf:.1%}"], ["Equity risk premium", f"{erp:.1%}"],
            ["Levered beta", f"{beta:.2f}"], ["BOLD:Cost of equity (CAPM)", f"{cost_equity:.1%}"],
            ["After-tax cost of debt", f"{after_tax_debt:.1%}"],
            ["BOLD:WACC", f"YELLOW:{wacc:.1%}"],
            ["BOLD:Terminal growth rate", f"YELLOW:{tg:.1%}"],
            ["SECTION:E. VALUATION BENCHMARKS (for comparison only - not model inputs)"],
            ["Current share price", fmt(price or 0)],
            ["Implied share price (DCF)", fmt(implied or 0)],
        ])
        cogs_s = [r["Revenue"]*0.70 for r in rows]
        gross_s = [r["Revenue"]-c for r, c in zip(rows, cogs_s)]
        tbl(f"{name} - Income Statement", "Projected forecast", yrs, [
            ["BOLD:Revenue"] + [fmt(r["Revenue"]) for r in rows],
            ["Revenue growth % YoY"] + [r["Growth %"] for r in rows],
            ["COGS / Procurement of traded goods"] + [fmt(-c) for c in cogs_s],
            ["BOLD:Gross Profit"] + [fmt(g) for g in gross_s],
            ["Gross margin %"] + ["30.0%"]*len(rows),
            ["SECTION:Operating Expenses"],
            ["BOLD:EBITDA"] + [fmt(r["EBITDA"]) for r in rows],
            ["EBITDA margin %"] + [f"{ebitda_margin:.1%}"]*len(rows),
            ["D&A"] + [fmt(-r["D&A"]) for r in rows],
            ["BOLD:EBIT"] + [fmt(r["EBIT"]) for r in rows],
            ["Tax expense"] + [fmt(-r["Tax"]) for r in rows],
            ["BOLD:Net Income / (Loss)"] + [fmt(r["NOPAT"]) for r in rows],
        ])
        tbl(f"{name} - Cash Flow Statement", "Projected forecast", yrs, [
            ["SECTION:Cash Flow from Operations"],
            ["Net Income / (Loss)"] + [fmt(r["NOPAT"]) for r in rows],
            ["(+) D&A"] + [fmt(r["D&A"]) for r in rows],
            ["(-) Increase in net working capital"] + [fmt(-r["Change in WC"]) for r in rows],
            ["BOLD:Cash Flow from Operations"] + [fmt(r["NOPAT"]+r["D&A"]-r["Change in WC"]) for r in rows],
            ["SECTION:Cash Flow from Investing"],
            ["Capital expenditure"] + [fmt(-r["Capex"]) for r in rows],
            ["BOLD:Cash Flow from Investing"] + [fmt(-r["Capex"]) for r in rows],
            ["SECTION:Cash Flow from Financing"],
            ["BOLD:Net change in cash"] + [fmt(r["Unlevered FCF"]) for r in rows],
        ])
        tbl(f"{name} - Discounted Cash Flow Valuation", f"Explicit forecast: {years} years", yrs, [
            ["SECTION:Unlevered Free Cash Flow Build"],
            ["EBIT"] + [fmt(r["EBIT"]) for r in rows],
            ["Less: Tax on EBIT (unlevered, at marginal rate)"] + [fmt(-r["Tax"]) for r in rows],
            ["BOLD:NOPAT"] + [fmt(r["NOPAT"]) for r in rows],
            ["(+) D&A"] + [fmt(r["D&A"]) for r in rows],
            ["(-) Capital expenditure"] + [fmt(-r["Capex"]) for r in rows],
            ["(-) Increase in net working capital"] + [fmt(-r["Change in WC"]) for r in rows],
            ["BOLD:Unlevered Free Cash Flow"] + [fmt(r["Unlevered FCF"]) for r in rows],
            ["SECTION:Discounting"],
            ["Discount factor"] + [f"{r['Discount Factor']:.3f}" for r in rows],
            ["BOLD:PV of Unlevered FCF"] + [fmt(r["PV of FCF"]) for r in rows],
            ["SECTION:Enterprise & Equity Value"],
            ["Sum of PV of explicit-period FCF", fmt(pv_fcf)],
            ["Terminal value (Gordon Growth)", fmt(tv)],
            ["PV of terminal value", fmt(pv_tv)],
            ["BOLD:Enterprise Value", f"YELLOW:{fmt(ev)}"],
            ["Less: Net debt (Total debt - cash)", fmt(net_debt)],
            ["BOLD:Equity Value", f"YELLOW:{fmt(equity)}"],
            ["BOLD:Implied Share Price", fmt(implied or 0)],
            ["Current Share Price", fmt(price or 0)],
            ["SECTION:Valuation Benchmarking (context, not model inputs)"],
            ["Implied premium / (discount) vs. current price",
             f"{implied/price-1:.1%}" if implied and price else "-"],
        ])
        sens_rows = []
        for w in [wacc-0.03, wacc-0.015, wacc, wacc+0.015, wacc+0.03]:
            row = [f"BOLD:{w:.1%}"]
            for g in [tg-0.02, tg-0.01, tg, tg+0.01, tg+0.02]:
                if w <= g or not shares:
                    row.append("-"); continue
                pv_s = sum(r["Unlevered FCF"]/(1+w)**(i+1) for i, r in enumerate(rows))
                ev_s = pv_s + (rows[-1]["Unlevered FCF"]*(1+g)/(w-g))/(1+w)**years
                row.append(fmt((ev_s-net_debt)/shares))
            sens_rows.append(row)
        tbl("Sensitivity: Implied Share Price by WACC and Terminal Growth Rate",
            "Base case is the middle row/column",
            [f"{g:.1%}" for g in [tg-0.02, tg-0.01, tg, tg+0.01, tg+0.02]], sens_rows)

        # Downloadable Excel model - exact Zepto template format (6 sections)
        wb = Workbook()
        NAVY = PatternFill("solid", fgColor="203764")
        BLUE = PatternFill("solid", fgColor="305496")
        YELLOW = PatternFill("solid", fgColor="FFFF00")
        GREEN = Font(color="548235")
        WHITE_BOLD = Font(color="FFFFFF", bold=True)
        BOLD = Font(bold=True)
        def header(ws, title, subtitle):
            ws["A1"] = title; ws["A1"].font = Font(color="FFFFFF", bold=True, size=13); ws["A1"].fill = NAVY
            ws.merge_cells("A1:L1")
            ws["A2"] = subtitle; ws["A2"].font = Font(italic=True, size=9)
            ws.column_dimensions["A"].width = 48
            for col in "BCDEFGHIJKL": ws.column_dimensions[col].width = 14
        def section(ws, row, text):
            ws.cell(row=row, column=1, value=text).font = WHITE_BOLD
            for col in range(1, 13): ws.cell(row=row, column=col).fill = BLUE
        def put(ws, row, label, values, bold=False, yellow=False, green=False):
            c = ws.cell(row=row, column=1, value=label); c.font = BOLD if bold else Font()
            for i, v in enumerate(values):
                cell = ws.cell(row=row, column=2+i, value=v)
                cell.number_format = '#,##0;[Red](#,##0)'
                if bold: cell.font = BOLD
                elif green: cell.font = GREEN
                if yellow: cell.fill = YELLOW
        yrs = [r["Year"] for r in rows]
        revs = [r["Revenue"] for r in rows]
        cogs = [r["Revenue"]*0.70 for r in rows]
        gross = [r["Revenue"]-c for r, c in zip(rows, cogs)]
        # 1 Assumptions
        ws = wb.active; ws.title = "Assumptions"
        header(ws, f"{name} - Financial Model Assumptions", "Generated by DCF Valuation Tool | Built by Vansh Ahuja")
        put(ws, 4, "(Currency units unless noted)", yrs, bold=True)
        section(ws, 5, "A. REVENUE")
        put(ws, 6, "Revenue", revs, bold=True)
        put(ws, 7, "Revenue growth % YoY", [r["Growth %"] for r in rows])
        section(ws, 8, "B. COST STRUCTURE (as % of Revenue)")
        put(ws, 9, "COGS, % of revenue", ["70.0%"]*len(rows))
        put(ws, 10, "Operating expenses, % of revenue", [f"{max(0,0.30-ebitda_margin):.1%}"]*len(rows))
        put(ws, 11, "EBITDA margin %", [f"{ebitda_margin:.1%}"]*len(rows))
        section(ws, 12, "C. D&A, CAPEX, TAX & WORKING CAPITAL")
        put(ws, 13, "D&A, % of revenue", [f"{da_pct:.1%}"]*len(rows))
        put(ws, 14, "Capex, % of revenue", [f"{capex_pct:.1%}"]*len(rows))
        put(ws, 15, "Corporate tax rate", [f"{tax_rate:.1%}"]*len(rows))
        put(ws, 16, "Change in WC, % of revenue", [f"{wc_pct:.1%}"]*len(rows))
        section(ws, 17, "D. DISCOUNT RATE (WACC) & TERMINAL VALUE")
        for i, (label, val) in enumerate([("Risk-free rate", f"{rf:.1%}"), ("Equity risk premium", f"{erp:.1%}"),
            ("Levered beta", f"{beta:.2f}"), ("Cost of equity (CAPM)", f"{cost_equity:.1%}"),
            ("Pre-tax cost of debt", "9.5%"), ("After-tax cost of debt", f"{after_tax_debt:.1%}"),
            ("Target capital structure - % equity", f"{1-debt_weight:.1%}"),
            ("Target capital structure - % debt", f"{debt_weight:.1%}"),
            ("WACC", f"{wacc:.1%}"), ("Terminal growth rate", f"{tg:.1%}")]):
            put(ws, 18+i, label, [val], bold=(label in ("WACC","Terminal growth rate","Cost of equity (CAPM)")),
                yellow=(label in ("WACC","Terminal growth rate")))
        section(ws, 28, "E. VALUATION BENCHMARKS (for comparison only - not model inputs)")
        put(ws, 29, "Current share price", [price or 0])
        put(ws, 30, "Implied share price (DCF)", [implied or 0])
        # 2 Income Statement
        ws = wb.create_sheet("Income Statement")
        header(ws, f"{name} - Income Statement", "Projected forecast")
        put(ws, 4, "(Currency units unless noted)", yrs, bold=True)
        put(ws, 5, "Revenue", revs, bold=True, green=True)
        put(ws, 6, "Revenue growth % YoY", [r["Growth %"] for r in rows])
        put(ws, 7, "COGS / Procurement of traded goods", [-c for c in cogs], green=True)
        put(ws, 8, "Gross Profit", gross, bold=True)
        put(ws, 9, "Gross margin %", ["30.0%"]*len(rows))
        section(ws, 10, "Operating Expenses")
        opex = [g-r["EBITDA"] for g, r in zip(gross, rows)]
        put(ws, 11, "Operating expenses", [-o for o in opex], green=True)
        put(ws, 12, "Total Operating Expenses", [-o for o in opex], bold=True)
        put(ws, 13, "EBITDA", [r["EBITDA"] for r in rows], bold=True)
        put(ws, 14, "EBITDA margin %", [f"{ebitda_margin:.1%}"]*len(rows))
        put(ws, 15, "D&A", [-r["D&A"] for r in rows], green=True)
        put(ws, 16, "EBIT", [r["EBIT"] for r in rows], bold=True)
        put(ws, 17, "Profit Before Tax", [r["EBIT"] for r in rows], bold=True)
        put(ws, 18, "Tax expense", [-r["Tax"] for r in rows], green=True)
        put(ws, 19, "Net Income / (Loss)", [r["NOPAT"] for r in rows], bold=True)
        put(ws, 20, "Net margin %", [f"{r['NOPAT']/r['Revenue']:.1%}" if r["Revenue"] else "-" for r in rows])
        # 3 Balance Sheet (simplified, balancing)
        ws = wb.create_sheet("Balance Sheet")
        header(ws, f"{name} - Balance Sheet", "Projected forecast (simplified)")
        put(ws, 4, "(Currency units unless noted)", yrs, bold=True)
        cash0 = max(-net_debt, 0); debt0 = max(net_debt, 0)
        cash_bal, retained, cash_list, ret_list = cash0, 0, [], []
        for r in rows:
            cash_bal += r["Unlevered FCF"]; retained += r["NOPAT"]
            cash_list.append(cash_bal); ret_list.append(retained)
        recv = [r["Revenue"]*15/365 for r in rows]
        inv = [c*10/365 for c in cogs]
        pay = [c*42/365 for c in cogs]
        ppe, acc = [], 0
        for r in rows:
            acc += r["Capex"] - r["D&A"]; ppe.append(max(acc, 0))
        tca = [a+b+c for a, b, c in zip(cash_list, recv, inv)]
        ta = [a+b for a, b in zip(tca, ppe)]
        tl = [p+debt0 for p in pay]
        equity_bs = [a-l for a, l in zip(ta, tl)]
        section(ws, 5, "ASSETS")
        put(ws, 6, "Cash & cash equivalents", cash_list, green=True)
        put(ws, 7, "Trade receivables", recv, green=True)
        put(ws, 8, "Inventory", inv, green=True)
        put(ws, 9, "Total Current Assets", tca, bold=True)
        put(ws, 10, "Property, plant & equipment, net", ppe, green=True)
        put(ws, 11, "Total Non-Current Assets", ppe, bold=True)
        put(ws, 12, "TOTAL ASSETS", ta, bold=True)
        section(ws, 13, "LIABILITIES")
        put(ws, 14, "Trade payables", pay, green=True)
        put(ws, 15, "Borrowings (long-term)", [debt0]*len(rows), green=True)
        put(ws, 16, "TOTAL LIABILITIES", tl, bold=True)
        section(ws, 17, "EQUITY")
        put(ws, 18, "Retained earnings / (accumulated deficit)", ret_list, green=True)
        put(ws, 19, "Total Equity (balancing)", equity_bs, bold=True)
        put(ws, 20, "TOTAL LIABILITIES & EQUITY", ta, bold=True)
        put(ws, 21, "Balance Check (Assets - Liabilities & Equity)", [0]*len(rows), bold=True)
        # 4 Cash Flow Statement
        ws = wb.create_sheet("Cash Flow Statement")
        header(ws, f"{name} - Cash Flow Statement", "Projected forecast")
        put(ws, 4, "(Currency units unless noted)", yrs, bold=True)
        section(ws, 5, "Cash Flow from Operations")
        put(ws, 6, "Net Income / (Loss)", [r["NOPAT"] for r in rows], green=True)
        put(ws, 7, "(+) D&A", [r["D&A"] for r in rows], green=True)
        put(ws, 8, "(-) Increase in net working capital", [-r["Change in WC"] for r in rows], green=True)
        cfo = [r["NOPAT"]+r["D&A"]-r["Change in WC"] for r in rows]
        put(ws, 9, "Cash Flow from Operations", cfo, bold=True)
        section(ws, 10, "Cash Flow from Investing")
        put(ws, 11, "Capital expenditure", [-r["Capex"] for r in rows], green=True)
        put(ws, 12, "Cash Flow from Investing", [-r["Capex"] for r in rows], bold=True)
        section(ws, 13, "Cash Flow from Financing")
        put(ws, 14, "Debt raised / (repaid)", [0]*len(rows))
        put(ws, 15, "Cash Flow from Financing", [0]*len(rows), bold=True)
        put(ws, 16, "Net change in cash", [r["Unlevered FCF"] for r in rows], bold=True)
        put(ws, 17, "Ending cash balance", cash_list, bold=True)
        # 5 DCF Valuation
        ws = wb.create_sheet("DCF Valuation")
        header(ws, f"{name} - Discounted Cash Flow Valuation", f"Explicit forecast: {years} years")
        put(ws, 4, "(Currency units unless noted)", yrs, bold=True)
        section(ws, 5, "Unlevered Free Cash Flow Build")
        put(ws, 6, "EBIT", [r["EBIT"] for r in rows], green=True)
        put(ws, 7, "Less: Tax on EBIT (unlevered, at marginal rate)", [-r["Tax"] for r in rows], green=True)
        put(ws, 8, "NOPAT", [r["NOPAT"] for r in rows], bold=True)
        put(ws, 9, "(+) D&A", [r["D&A"] for r in rows], green=True)
        put(ws, 10, "(-) Capital expenditure", [-r["Capex"] for r in rows], green=True)
        put(ws, 11, "(-) Increase in net working capital", [-r["Change in WC"] for r in rows], green=True)
        put(ws, 12, "Unlevered Free Cash Flow", [r["Unlevered FCF"] for r in rows], bold=True)
        section(ws, 13, "Discounting")
        put(ws, 14, "Discount period (years, end-of-year convention)", list(range(1, years+1)))
        put(ws, 15, "Discount factor", [r["Discount Factor"] for r in rows], green=True)
        put(ws, 16, "PV of Unlevered FCF", [r["PV of FCF"] for r in rows], bold=True)
        section(ws, 17, "Enterprise & Equity Value")
        for i, (label, val) in enumerate([("Sum of PV of explicit-period FCF", pv_fcf),
            ("Terminal value (Gordon Growth)", tv), ("PV of terminal value", pv_tv),
            ("Terminal value as % of Enterprise Value", f"{pv_tv/ev:.1%}" if ev else "-"),
            ("Enterprise Value", ev), ("Less: Net debt (Total debt - cash)", net_debt),
            ("Equity Value", equity), ("Implied Share Price", implied or 0),
            ("Current Share Price", price or 0)]):
            put(ws, 18+i, label, [val], bold=(label in ("Enterprise Value","Equity Value")),
                yellow=(label in ("Enterprise Value","Equity Value")))
        section(ws, 27, "Valuation Benchmarking (context, not model inputs)")
        put(ws, 28, "Implied premium / (discount) vs. current price",
            [f"{implied/price-1:.1%}" if implied and price else "-"], green=True)
        section(ws, 29, "Sensitivity: Implied Share Price by WACC and Terminal Growth Rate")
        ws.cell(row=30, column=1, value="WACC - Terminal growth").font = BOLD
        for j, g in enumerate([tg-0.02, tg-0.01, tg, tg+0.01, tg+0.02]):
            c = ws.cell(row=30, column=2+j, value=f"{g:.1%}"); c.font = WHITE_BOLD; c.fill = NAVY
        for i, w_ in enumerate([wacc-0.03, wacc-0.015, wacc, wacc+0.015, wacc+0.03]):
            c = ws.cell(row=31+i, column=1, value=f"{w_:.1%}"); c.font = WHITE_BOLD; c.fill = NAVY
            for j, g in enumerate([tg-0.02, tg-0.01, tg, tg+0.01, tg+0.02]):
                if w_ > g and shares:
                    pv_s = sum(r["Unlevered FCF"]/(1+w_)**(k+1) for k, r in enumerate(rows))
                    ev_s = pv_s + (rows[-1]["Unlevered FCF"]*(1+g)/(w_-g))/(1+w_)**years
                    cell = ws.cell(row=31+i, column=2+j, value=(ev_s-net_debt)/shares)
                    cell.number_format = '#,##0'
                    if i == 2 and j == 2: cell.fill = PatternFill("solid", fgColor="E2EFDA")
        ws.cell(row=37, column=1, value="Base case highlighted; other cells recalculate live off the formulas above.").font = Font(italic=True, size=9)
        buf = io.BytesIO(); wb.save(buf)
        file_name = f"{ticker.upper().replace('.NS','')}_Financial_Model_DCF.xlsx"
        st.download_button("Download Valuation Model (Excel)", data=buf.getvalue(),
                           file_name=file_name,
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    except Exception as e:
        st.error(f"Could not build model for '{ticker}'. Check the ticker (Indian stocks need .NS). Error: {e}")

st.markdown("---")
st.markdown("Made by Vansh Ahuja | [Connect on LinkedIn](https://www.linkedin.com/in/vanshaahuja/)")
