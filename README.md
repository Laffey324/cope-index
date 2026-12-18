# COPE Index 3.0
**GoldenWater Data · Zhuoqing Li**  
[Dashboard](https://cope-index.streamlit.app/) · [Research note](COPE_Hedge_Study.pdf) · [Methods](METHODS.md)

## How much WTI offsets Brent risk?

A historical producer case compares four hedges for 100,000 barrels of Brent exposure. The fit uses 489 price changes from 2021–22. The comparison uses 245 later observations in 2023. The fitted ratio is frozen before the evaluation period.

| Hedge | P&L variance reduction | 95% historical expected shortfall |
|---|---:|---:|
| None | 0% | $396,385 |
| 60% | 71.40% | $228,831 |
| 100% | 84.10% | $175,692 |
| Fitted (96.73%) | 84.11% | $178,300 |

The fitted hedge narrowly minimized realized variance among these choices. The full hedge had lower average loss in its worst 13 intervals. One holdout year offers limited evidence about future tail losses.

## Explore
- **Market data and Fundamentals** compare daily futures, spreads, weekly US crude stocks and historical curves.
- **Hedge lab** switches between producer and buyer, compares hedge ratios, shocks each leg separately and exports results. The optional market feed compares two futures proxies and uses a different window.
- **Quant research and Event study** show rolling volatility, concurrent macro sensitivities and raw event moves.
- **Research archive** separates manual scores from prices. Drop one factor to inspect sensitivity. Archived scores have no demonstrated predictive power.

## Reproduce
Use Python 3.12 from the project directory.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
python -m streamlit run app.py
```

For a network-free demonstration after installation, run `COPE_OFFLINE=1 python -m streamlit run app.py` and open Hedge lab. Tests deliberately simulate network failures.

The included CSV contains paired changes in USD/bbl derived from EIA [Europe Brent spot](https://www.eia.gov/dnav/pet/hist/rbrted.htm) and [Cushing futures contract 1](https://www.eia.gov/dnav/pet/hist/rclc1d.htm). Run `python rebuild.py` in a separate copy to refresh it. Revisions can change the results. The PDF is a fixed snapshot.

Hedge ratio = covariance of dollar changes divided by hedge variance, bounded to [0,1]. Intervals span 1–5 calendar days. Rolls, asynchronous closes, fractional barrel equivalents and omitted trading costs limit interpretation. This study does not test the analyst score.

## Add an analyst review
Run `python record_review.py > draft.json`. Complete the basis, integer ratings, notes and source URLs. Distinguish shipping chokepoints from other regional disruptions to avoid counting the same evidence twice. Run `python record_review.py draft.json` once. Check the diff and publish reviews.json. The UTC timestamp records local creation, not independently verified availability. Keep drafts private.
