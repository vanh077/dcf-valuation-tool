import streamlit as st
from dcf_tool import fetch_company, dcf
st.title("DCF Valuation Tool")
st.caption("Enter a company ticker and get the whole valuation. Educational tool, not investment advice.")
ticker = st.text_input("Ticker (e.g. AAPL, MSFT, RELIANCE.NS, TCS.NS)", "AAPL")
growth = st.slider("Revenue growth %", 0, 30, 8) / 100
wacc_in = st.slider("WACC % (0 = auto from beta)", 0, 20, 0) / 100
tg = st.slider("Terminal growth %", 0, 6, 3) / 100
if st.button("Run Valuation"):
    try:
        c = fetch_company(ticker)
        v = dcf(c, growth=growth, wacc=(wacc_in or None), terminal_growth=tg)
        st.subheader(f"{c['name']} ({c['ticker']})")
        st.write(f"WACC: {v['wacc']:.2%} | EBIT margin: {c['ebit_margin']:.1%}")
        st.table([{k: (round(x) if isinstance(x, float) else x) for k, x in r.items()} for r in v["rows"]])
        st.metric("Implied price (PGM)", f"{v['price_pgm']:,.2f}" if v["price_pgm"] else "-")
        st.metric("Implied price (Exit Multiple)", f"{v['price_exit']:,.2f}" if v["price_exit"] else "-")
        st.metric("Current price", f"{v['current_price']:,.2f}" if v["current_price"] else "-")
    except Exception as e:
        st.error(str(e))
