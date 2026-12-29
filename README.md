# DCF Valuation Tool
Enter a company ticker -> the tool fetches revenue, EBIT margin, shares, debt, cash and beta from Yahoo Finance, builds a 5-year FCF forecast, discounts it at WACC (CAPM from beta, or your own), and gives implied share price by Perpetuity Growth and Exit Multiple vs current price.

## Run
```bash
pip install -r requirements.txt
python dcf_tool.py AAPL          # command line
python dcf_tool.py RELIANCE.NS   # Indian stocks need .NS suffix
streamlit run app.py             # web version with sliders
```
## How it works
Revenue growth -> EBIT (historical margin) -> NOPAT -> +D&A -Capex -Change in WC = Free Cash Flow -> discount at WACC -> + Terminal Value -> Enterprise Value -> - Net Debt -> Equity Value -> / Shares = Implied Price.

Assumptions are adjustable (growth, WACC, terminal growth). Educational tool only, not investment advice - always sanity-check margins, growth and WACC for the specific company.
