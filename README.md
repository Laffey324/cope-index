# COPE Index

GoldenWater Data · Independent crude oil policy and event risk research by Zhuoqing Li

This Streamlit application separates analyst assessments from market observations and news. A page refresh never changes the date of a review. The historical notes are the author's archived commentary and have not been fact-checked. They are not current market guidance.

## Local launch on macOS

Use Python 3.12. From this directory run the following commands.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
streamlit run app.py
```

For a network-free review after installation, run `COPE_OFFLINE=1 streamlit run app.py`. The tests include simulated timeouts, so timeout logs are expected.

## Deployment and rollback

Start on a separate Git branch. Copy this folder's contents to the repository root, including .streamlit/config.toml and archive/original.py.txt. Use app.py as the entry file and Python 3.12. Check the preview against the original site before merging. Restore the previous commit to roll back. The archived file is the supplied paste, not a verified byte-for-byte copy of GitHub. No API keys are needed.

## Maintain the index

In reviews.json append a new object for each dated review. Copy the structure, replace the date with the actual UTC review date, and record sources and reasoning in basis and each note. Use exactly four integer scores from 1 to 10. Keep prior records intact. The app rejects duplicate dates, future dates and invalid scores. It marks reviews older than seven days, inferred dates and superseded entries as historical. Seven days is a display convention, not a market threshold. The CSV contains only recorded assessments. No time series is reconstructed from present-day judgments.

The original dashboard used separate thresholds in the header and factor guide. This version applies the factor guide to the exact mean. A rating of 1–3 denotes limited supply impact, 4–6 meaningful disruption with alternatives, 7–9 a major disruption with limited substitutes, and 10 an extreme shock. Each factor has 25% weight. No automated trading recommendation or predictive accuracy is implied.

## Data conventions

Yahoo Finance futures symbols BZ=F and CL=F are requested from January 2000 where available. Dates retain the provider's local calendar day. Unadjusted daily closes can be provisional. Contract rolls can affect differences. Spread = Brent minus WTI on shared dates only. Changes compare consecutive available observations. Four days is a staleness flag, not an exchange calendar. Google News RSS items require a dated Google News link within the last seven days at fetch time. Results may vary and either feed can fail. Refresh feeds clears the shared Streamlit feed caches. The app does not persist quotes or articles. Check provider permissions before redistributing data.

## Phase 2 research features

- Fundamentals uses EIA WCESTUS1 in thousands of barrels divided by 1,000. The weekly difference requires a seven-day interval. The moving mean uses 13 observations. EIA RCLC1–4 downloads are optional historical files, cached for a day. The curve uses the last shared observation on or before the selected date. Endpoint slope does not guarantee monotonicity. CSV uploads use Date,M1,M2,M3,M4 in USD/bbl. No uploaded data is saved by this code.
- Quant research offers 10, 20 and 60 observation volatility windows. Annualized volatility uses the sample standard deviation of log returns multiplied by sqrt(252). The lookback selects the last 63, 126, 252 or 504 valid returns. On aligned observations, OLS regresses the selected oil log return on concurrent DXY and VIX log returns with a constant. The generated Markdown brief requires all four markets. There are no significance tests or predictive claims.
- Event study uses matched observation numbers relative to session zero. A non-trading reference date rolls forward by up to four days. Relative performance is measured against the preceding shared close. Incomplete windows are labeled. No market adjustment or attribution is implied.
- The study does not reconstruct missing historical analyst decisions or run a trading backtest. Actual use requires prospective timestamped scores, point-in-time availability and held-out outcomes.
- Refresh feeds also resets the inventory and historical curve caches. If a source fails, the overview and unrelated sections remain available. Never commit secrets.
