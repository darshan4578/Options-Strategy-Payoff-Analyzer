# Options Strategy Payoff Analyzer

An interactive Python tool that shows the **profit and loss at expiry** of five common option
strategies, calculates **maximum profit, maximum loss and breakeven prices exactly**, and lets you
compare two strategies on one chart.

![Bull call spread payoff chart](docs/images/bull_call_spread.png)

## 1. Project overview

Options traders think in payoff diagrams. This project turns the textbook formulas into a small,
well-tested Python package plus a Streamlit dashboard. You pick a strategy, type in strikes,
premiums and position size, and the dashboard shows the net premium, max profit, max loss,
breakevens and the P&L graph, updating as you change any input.

The code is deliberately readable: maths in `calculations/`, drawing in `visualizations/`, the
dashboard in `app.py`, and 150+ pytest tests.

## 2. Objectives

- Show clearly the difference between **payoff** (value of the options at expiry) and **net P&L**
  (payoff minus the premium paid, or plus the premium received).
- Calculate max profit, max loss and breakevens **mathematically**, not by reading them off a graph.
- Report **unlimited** profit or loss honestly: it is shown as "Unlimited", never as a big number.
- Reject invalid inputs with clear messages.
- Be clean enough to read and extend as a beginner project.

## 3. Features

- Five strategies, each with its own sidebar inputs.
- Metric cards: net premium (debit or credit), max profit, max loss, breakeven(s), risk/reward.
- Interactive dashboard: every input change redraws the chart and the numbers.
- P&L chart with a zero line, green profit zone, red loss zone, breakeven markers, strike guides
  and a current-price line.
- Lot size and number of lots, so the numbers are real money, not just per unit.
- **Compare two strategies** on the same price range, with both curves and a summary table.
- Payoff-versus-net-P&L table with CSV download.
- Input validation (see section 12) and sensible warnings for unrealistic premiums.
- Currency symbol selector (default ₹).

## 4. Supported strategies

| Strategy | Legs | View |
|---|---|---|
| Long Call | Buy 1 call | Bullish |
| Long Put | Buy 1 put | Bearish |
| Bull Call Spread | Buy call at lower strike, sell call at higher strike | Moderately bullish |
| Bear Put Spread | Buy put at higher strike, sell put at lower strike | Moderately bearish |
| Long Straddle | Buy call and put at the same strike | Big move, either direction |

## 5. Formulas

S = underlying price at expiry, K = strike.

```
Call payoff            = max(S - K, 0)
Put payoff             = max(K - S, 0)
Strategy payoff        = sum over legs of  (+1 if bought, -1 if sold) x leg payoff
Net premium (debit)    = sum over legs of  (+1 if bought, -1 if sold) x premium
Net P&L                = Strategy payoff - Net premium
Money amounts          = per-unit amount x lot size x number of lots
```

A positive net premium is a **debit** (you pay); a negative one is a **credit** (you receive).

| Strategy | Max profit | Max loss | Breakeven(s) |
|---|---|---|---|
| Long Call | Unlimited | Premium paid | K + premium |
| Long Put | K − premium (price falls to 0) | Premium paid | K − premium |
| Bull Call Spread | Strike gap − net debit | Net debit | Lower strike + net debit |
| Bear Put Spread | Strike gap − net debit | Net debit | Higher strike − net debit |
| Long Straddle | Unlimited | Total premium | K − total premium and K + total premium |

**How max profit, max loss and breakevens are found.** A combination of options has a P&L that is a
straight line between strikes and only bends *at* a strike. So the code checks the P&L at S = 0 and
at every strike, and looks at the slope above the highest strike (long calls minus short calls).
A positive slope means unlimited profit, a negative slope means unlimited loss. Breakevens come from
solving "P&L = 0" on each straight segment. No price grid is involved, so results are exact
(and the tests cross-check them against a brute-force grid on random strategies).

## 6. Tech stack

Python 3.10+, NumPy, pandas, Matplotlib (charts), Streamlit (dashboard), pytest (tests).

## 7. Installation

```bash
git clone <your-repo-url>
cd options-strategy-payoff-analyzer
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 8. How to run

```bash
streamlit run app.py
```

Your browser opens the dashboard. Pick a strategy in the sidebar, enter strikes and premiums, and
use the **Compare strategies** tab to put a second strategy on the same chart.

Using the maths without the dashboard:

```python
from calculations import bull_call_spread, calculate_metrics, strategy_pnl

strategy = bull_call_spread(long_strike=100, short_strike=110, long_premium=5, short_premium=2)
print(calculate_metrics(strategy))   # max profit 7, max loss 3, breakeven 103 (per unit)
print(strategy_pnl(strategy, 105))   # 2.0
```

## 9. Example screenshots

Charts below are produced by the project's own chart code (`visualizations/payoff_chart.py`) with
these inputs: underlying 100, graph range 50–150.

| Long Call (K 100, premium 5) | Long Put (K 100, premium 4.5) |
|---|---|
| ![](docs/images/long_call.png) | ![](docs/images/long_put.png) |

| Bear Put Spread (100/90, premiums 4.5/1.5) | Long Straddle (K 100, premiums 5/4.5) |
|---|---|
| ![](docs/images/bear_put_spread.png) | ![](docs/images/long_straddle.png) |

**Comparison: Bull Call Spread vs Long Call**

![Comparison](docs/images/comparison.png)

> **Dashboard screenshots (placeholder):** run `streamlit run app.py`, take a screenshot of the
> full dashboard, save it as `docs/images/dashboard.png`, and add it here:
> `![Dashboard](docs/images/dashboard.png)`

## 10. Sample calculations

All per unit; multiply by lot size × lots for money.

**Long Call, K = 100, premium = 5**
- Net debit 5. Breakeven 100 + 5 = **105**. Max loss **5**. Max profit **unlimited**.
- At S = 80: payoff 0, net P&L = 0 − 5 = **−5**. At S = 120: payoff 20, net P&L = 20 − 5 = **+15**.

**Bull Call Spread, buy 100 call at 5, sell 110 call at 2**
- Net debit 5 − 2 = 3. Strike gap 10. Max profit 10 − 3 = **7** (S ≥ 110). Max loss **3** (S ≤ 100).
- Breakeven 100 + 3 = **103**.
- At S = 105: payoff 5 − 0 = 5, net P&L = 5 − 3 = **+2**.

**Long Straddle, K = 100, call 5, put 4.5**
- Total premium 9.5. Max loss **9.5** (S = 100). Max profit **unlimited** (upside).
- Breakevens 100 − 9.5 = **90.5** and 100 + 9.5 = **109.5**.
- At S = 105: payoff 5, net P&L = 5 − 9.5 = **−4.5**. At S = 110: net P&L = 10 − 9.5 = **+0.5**.

**Same Bull Call Spread with 2 lots of 100:** net debit 3 × 200 = 600, max profit 7 × 200 = 1,400.

## 11. Testing

```bash
pytest -q
```

The suite (154 tests when this README was written) covers:

- payoff and net P&L for all five strategies across many prices, against independent textbook formulas;
- max profit, max loss and breakevens, including unlimited cases, no-breakeven cases and
  breakevens exactly on a strike;
- a brute-force cross-check of the exact results on 150 random option combinations;
- edge cases: price exactly at a strike, price exactly at a breakeven, price 0;
- every validation rule (invalid strikes, premiums, strike ordering, same-strike straddle,
  lot size, quantity, price range);
- the chart (the plotted line really equals net P&L, breakevens marked, "Unlimited profit" label);
- the dashboard's code path, run against a stand-in for Streamlit (`tests/streamlit_stub.py`).
  This checks the app's logic, not how Streamlit draws it.

## 12. Assumptions and limitations

- European options held until expiry; no early exercise.
- Brokerage, taxes, fees, margin, slippage and bid/ask spreads are ignored.
- The graph is the payoff **at expiry only**. It is **not** a Black–Scholes or other pricing
  model, and does not show the value of a position before expiry.
- Premiums are typed in by you; the tool does not fetch live prices.
- Educational tool, not a live trading system and not financial advice.

**Input rules:** strikes must be positive; premiums must not be negative; in a Bull Call Spread the
bought (long) call must have the lower strike; in a Bear Put Spread the bought (long) put must have
the higher strike; a Long Straddle uses one strike for both legs; lot size and number of lots must
be positive whole numbers; the graph's minimum price must be at least 0 and below its maximum.

## Project structure

```
app.py                         Streamlit dashboard
calculations/
    validation.py              all input rules
    strategies.py              the five strategies as lists of option legs
    payoff.py                  payoff, net premium, net P&L, price grid, table
    metrics.py                 exact max profit / max loss / breakevens
    formatting.py              text for the dashboard ("Unlimited", debit/credit ...)
visualizations/payoff_chart.py Matplotlib charts (single and comparison)
tests/                         pytest suite
docs/images/                   example charts
```

## License

MIT, see `LICENSE`.
