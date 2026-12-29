import streamlit as st
import yfinance as yf
import pandas as pd
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

st.set_page_config(page_title="DCF Valuation Tool", layout="wide")
st.markdown("""
<style>
.main { background-color: #0e1117; }
.hero { background: linear-gradient(135deg, #1f3864, #2e75b6); padding: 28px; border-radius: 14px; margin-bottom: 18px; }
.hero h1 { color: white; margin: 0; font-size: 34px; }
.hero p { color: #d9e2f3; margin: 6px 0 0 0; font-size: 15px; }
.hero a { color: #ffd966; text-decoration: none; font-weight: bold; }
div.stButton > button { background: #2e75b6; color: white; border: none; padding: 10px 28px; border-radius: 8px; font-weight: bold; }
div.stButton > button:hover { background: #1f3864; color: white; }
</style>
<div class="hero">
<h1>DCF Valuation Tool</h1>
<p>Enter any listed company ticker and get a full DCF model - Assumptions, Income Statement, Cash Flow, Valuation &amp; downloadable Excel.</p>
<p>Built by <b>Vansh Ahuja</b> | <a href="https://www.linkedin.com/in/vanshaahuja/" target="_blank">LinkedIn</a></p>
</div>
""", unsafe_allow_html=True)

ticker = st.text_input("Company Ticker", "RELIANCE.NS", help="Indian: RELIANCE.NS, TCS.NS, HDFCBANK.NS | US: AAPL, MSFT")
st.caption("Examples: RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS, AAPL, MSFT, NVDA")

with st.expander("Advanced assumptions (optional - defaults work fine)"):
    c1, c2, c3, c4 = st.columns(4)
    growth1 = c1.slider("Revenue growth Year 1 %", -10, 60, 15) / 100
    growth_fade = c2.slider("Growth fade to terminal %", 0, 20, 5) / 100
    ebitda_margin = c3.slider("Target EBITDA margin %", 0, 60, 18) / 100
    tax_rate = c4.slider("Tax rate %", 0, 40, 25) / 100
    c1, c2, c3, c4 = st.columns(4)
    da_pct = c1.slider("D&A % of revenue", 0, 15, 3) / 100
    capex_pct = c2.slider("Capex % of revenue", 0, 20, 4) / 100
    wc_pct = c3.slider("Change in WC % of revenue", -5, 10, 1) / 100
    years = c4.slider("Forecast years", 5, 10, 7)
    c1, c2, c3, c4 = st.columns(4)
    rf = c1.slider("Risk-free rate %", 0, 12, 7) / 100
    erp = c2.slider("Equity risk premium %", 0, 12, 7) / 100
    tg = c3.slider("Terminal growth %", 0, 8, 5) / 100
    debt_weight = c4.slider("Target debt weight %", 0, 60, 10) / 100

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
        st.markdown("#### A. Assumptions")
        st.table(pd.DataFrame([
            ["Base Revenue", f"{revenue0:,.0f}"], ["Beta", f"{beta:.2f}"],
            ["Risk-free rate", f"{rf:.1%}"], ["Equity risk premium", f"{erp:.1%}"],
            ["Cost of Equity (CAPM)", f"{cost_equity:.1%}"],
            ["After-tax cost of debt", f"{after_tax_debt:.1%}"],
            ["WACC", f"{wacc:.1%}"], ["Terminal growth rate", f"{tg:.1%}"],
        ], columns=["Item", "Value"]))
        st.markdown("#### B. Income Statement & Cash Flow Forecast")
        show = dfm.copy()
        for col in ["Revenue","EBITDA","D&A","EBIT","Tax","NOPAT","Capex","Change in WC","Unlevered FCF","PV of FCF"]:
            show[col] = show[col].map(lambda x: f"{x:,.0f}")
        st.dataframe(show, use_container_width=True)
        pv_fcf = dfm["PV of FCF"].sum()
        tv = dfm["Unlevered FCF"].iloc[-1] * (1 + tg) / (wacc - tg)
        pv_tv = tv / (1 + wacc) ** years
        ev = pv_fcf + pv_tv
        equity = ev - net_debt
        implied = equity / shares if shares else None
        st.markdown("#### C. Discounted Cash Flow Valuation")
        st.table(pd.DataFrame([
            ["Sum of PV of explicit-period FCF", f"{pv_fcf:,.0f}"],
            ["Terminal Value (Gordon Growth)", f"{tv:,.0f}"],
            ["PV of Terminal Value", f"{pv_tv:,.0f}"],
            ["Terminal Value as % of EV", f"{pv_tv/ev:.1%}" if ev else "-"],
            ["Enterprise Value", f"{ev:,.0f}"],
            ["Less: Net Debt (Debt - Cash)", f"{net_debt:,.0f}"],
            ["Equity Value", f"{equity:,.0f}"],
        ], columns=["Item", "Value"]))
        a, b, c = st.columns(3)
        a.metric("Implied Share Price", f"{implied:,.2f}" if implied else "-")
        b.metric("Current Price", f"{price:,.2f}" if price else "-")
        c.metric("Upside / (Downside)", f"{implied/price-1:.1%}" if implied and price else "-")
        st.markdown("#### D. Sensitivity: Implied Share Price by WACC and Terminal Growth")
        sens = []
        for w in [wacc-0.03, wacc-0.015, wacc, wacc+0.015, wacc+0.03]:
            row = {"WACC - Terminal growth": f"{w:.1%}"}
            for g in [tg-0.02, tg-0.01, tg, tg+0.01, tg+0.02]:
                if w <= g:
                    row[f"{g:.1%}"] = "-"; continue
                pv = sum(r["Unlevered FCF"]/(1+w)**(i+1) for i, r in enumerate(rows))
                tv_s = rows[-1]["Unlevered FCF"]*(1+g)/(w-g)
                ev_s = pv + tv_s/(1+w)**years
                row[f"{g:.1%}"] = f"{(ev_s-net_debt)/shares:,.0f}" if shares else "-"
            sens.append(row)
        st.dataframe(pd.DataFrame(sens), use_container_width=True)
        st.caption("Base case is the middle row/column. Change assumptions above and regenerate - the whole model recalculates.")

        # Downloadable Excel model - exact template format
        wb = Workbook()
        NAVY = PatternFill("solid", fgColor="1F3864")
        BLUE = PatternFill("solid", fgColor="2E75B6")
        YELLOW = PatternFill("solid", fgColor="FFFF00")
        WHITE_BOLD = Font(color="FFFFFF", bold=True)
        BOLD = Font(bold=True)
        def header(ws, title, subtitle):
            ws["A1"] = title; ws["A1"].font = Font(color="FFFFFF", bold=True, size=13); ws["A1"].fill = NAVY
            ws["A2"] = subtitle; ws["A2"].font = Font(italic=True, size=9)
            ws.column_dimensions["A"].width = 48
            for col in "BCDEFGHIJK": ws.column_dimensions[col].width = 15
        def section(ws, row, text):
            ws.cell(row=row, column=1, value=text).font = WHITE_BOLD
            for col in range(1, 12): ws.cell(row=row, column=col).fill = BLUE
        def put(ws, row, label, values, bold=False, yellow=False):
            c = ws.cell(row=row, column=1, value=label); c.font = BOLD if bold else Font()
            for i, v in enumerate(values):
                cell = ws.cell(row=row, column=2+i, value=v)
                cell.number_format = '#,##0'
                if bold: cell.font = BOLD
                if yellow: cell.fill = YELLOW
        yrs = [r["Year"] for r in rows]
        ws = wb.active; ws.title = "Assumptions"
        header(ws, f"{name} - Financial Model Assumptions", "Generated by DCF Valuation Tool | Built by Vansh Ahuja")
        put(ws, 4, "", yrs, bold=True)
        section(ws, 5, "A. REVENUE")
        put(ws, 6, "Revenue", [r["Revenue"] for r in rows], bold=True)
        put(ws, 7, "Revenue growth % YoY", [r["Growth %"] for r in rows])
        section(ws, 8, "B. COST STRUCTURE & MARGINS")
        put(ws, 9, "EBITDA", [r["EBITDA"] for r in rows])
        put(ws, 10, "EBITDA margin %", [f"{ebitda_margin:.1%}"]*len(rows))
        section(ws, 11, "C. D&A, CAPEX, TAX & WORKING CAPITAL")
        put(ws, 12, "D&A, % of revenue", [f"{da_pct:.1%}"]*len(rows))
        put(ws, 13, "Capex, % of revenue", [f"{capex_pct:.1%}"]*len(rows))
        put(ws, 14, "Corporate tax rate", [f"{tax_rate:.1%}"]*len(rows))
        section(ws, 15, "D. DISCOUNT RATE (WACC) & TERMINAL VALUE")
        for i, (label, val) in enumerate([("Risk-free rate", f"{rf:.1%}"), ("Equity risk premium", f"{erp:.1%}"),
            ("Levered beta", f"{beta:.2f}"), ("Cost of equity (CAPM)", f"{cost_equity:.1%}"),
            ("After-tax cost of debt", f"{after_tax_debt:.1%}"), ("WACC", f"{wacc:.1%}"),
            ("Terminal growth rate", f"{tg:.1%}")]):
            put(ws, 16+i, label, [val], bold=(label in ("WACC","Terminal growth rate")), yellow=(label in ("WACC","Terminal growth rate")))
        ws = wb.create_sheet("Income Statement")
        header(ws, f"{name} - Income Statement", "Projected forecast")
        put(ws, 4, "", yrs, bold=True)
        put(ws, 5, "Revenue", [r["Revenue"] for r in rows], bold=True)
        put(ws, 6, "EBITDA", [r["EBITDA"] for r in rows], bold=True)
        put(ws, 7, "D&A", [-r["D&A"] for r in rows])
        put(ws, 8, "EBIT", [r["EBIT"] for r in rows], bold=True)
        put(ws, 9, "Tax expense", [-r["Tax"] for r in rows])
        put(ws, 10, "Net Income / (Loss) (NOPAT basis)", [r["NOPAT"] for r in rows], bold=True)
        ws = wb.create_sheet("Cash Flow Statement")
        header(ws, f"{name} - Cash Flow Statement", "Projected forecast")
        put(ws, 4, "", yrs, bold=True)
        section(ws, 5, "Cash Flow from Operations")
        put(ws, 6, "NOPAT", [r["NOPAT"] for r in rows])
        put(ws, 7, "(+) D&A", [r["D&A"] for r in rows])
        put(ws, 8, "(-) Increase in net working capital", [-r["Change in WC"] for r in rows])
        section(ws, 9, "Cash Flow from Investing")
        put(ws, 10, "Capital expenditure", [-r["Capex"] for r in rows])
        put(ws, 11, "Unlevered Free Cash Flow", [r["Unlevered FCF"] for r in rows], bold=True)
        ws = wb.create_sheet("DCF Valuation")
        header(ws, f"{name} - Discounted Cash Flow Valuation", f"Explicit forecast: {years} years")
        put(ws, 4, "", yrs, bold=True)
        section(ws, 5, "Unlevered Free Cash Flow Build")
        put(ws, 6, "EBIT", [r["EBIT"] for r in rows])
        put(ws, 7, "Less: Tax on EBIT", [-r["Tax"] for r in rows])
        put(ws, 8, "NOPAT", [r["NOPAT"] for r in rows], bold=True)
        put(ws, 9, "(+) D&A", [r["D&A"] for r in rows])
        put(ws, 10, "(-) Capital expenditure", [-r["Capex"] for r in rows])
        put(ws, 11, "(-) Increase in net working capital", [-r["Change in WC"] for r in rows])
        put(ws, 12, "Unlevered Free Cash Flow", [r["Unlevered FCF"] for r in rows], bold=True)
        section(ws, 13, "Discounting")
        put(ws, 14, "Discount factor", [r["Discount Factor"] for r in rows])
        put(ws, 15, "PV of Unlevered FCF", [r["PV of FCF"] for r in rows], bold=True)
        section(ws, 16, "Enterprise & Equity Value")
        for i, (label, val) in enumerate([("Sum of PV of explicit-period FCF", pv_fcf),
            ("Terminal value (Gordon Growth)", tv), ("PV of terminal value", pv_tv),
            ("Enterprise Value", ev), ("Less: Net debt (Total debt - cash)", net_debt),
            ("Equity Value", equity), ("Implied Share Price", implied or 0),
            ("Current Share Price", price or 0)]):
            put(ws, 17+i, label, [val], bold=(label in ("Enterprise Value","Equity Value")), yellow=(label in ("Enterprise Value","Equity Value")))
        section(ws, 25, "Sensitivity: Implied Share Price by WACC and Terminal Growth Rate")
        ws.cell(row=26, column=1, value="WACC - Terminal growth").font = BOLD
        for j, g in enumerate([tg-0.02, tg-0.01, tg, tg+0.01, tg+0.02]):
            ws.cell(row=26, column=2+j, value=f"{g:.1%}").font = BOLD
        for i, w_ in enumerate([wacc-0.03, wacc-0.015, wacc, wacc+0.015, wacc+0.03]):
            ws.cell(row=27+i, column=1, value=f"{w_:.1%}").font = BOLD
            for j, g in enumerate([tg-0.02, tg-0.01, tg, tg+0.01, tg+0.02]):
                if w_ > g and shares:
                    pv_s = sum(r["Unlevered FCF"]/(1+w_)**(k+1) for k, r in enumerate(rows))
                    ev_s = pv_s + (rows[-1]["Unlevered FCF"]*(1+g)/(w_-g))/(1+w_)**years
                    cell = ws.cell(row=27+i, column=2+j, value=(ev_s-net_debt)/shares)
                    cell.number_format = '#,##0'
        buf = io.BytesIO(); wb.save(buf)
        file_name = f"{ticker.upper().replace('.NS','')}_Financial_Model_DCF.xlsx"
        st.download_button("Download Valuation Model (Excel)", data=buf.getvalue(),
                           file_name=file_name,
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as e:
        st.error(f"Could not build model for '{ticker}'. Check the ticker (Indian stocks need .NS). Error: {e}")

st.markdown("---")
st.markdown("Made by Vansh Ahuja | [Connect on LinkedIn](https://www.linkedin.com/in/vanshaahuja/)")
        st.error(f"Could not build model for '{ticker}'. Check the ticker (Indian stocks need .NS). Error: {e}")

st.markdown("---")
st.markdown("Made by Vansh Ahuja | [Connect on LinkedIn](https://www.linkedin.com/in/vanshaahuja/)")
