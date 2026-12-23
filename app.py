"""Options Strategy Payoff Analyzer - Streamlit dashboard.

Run with:   streamlit run app.py

All maths lives in ``calculations/`` and all drawing in ``visualizations/``;
this file only collects inputs, calls those functions and shows the results.
"""
import numpy as np
import pandas as pd
import streamlit as st

from calculations import (
    STRATEGY_NAMES, STRATEGY_SPECS, ValidationError, build_strategy, calculate_metrics,
    format_amount, format_breakevens, format_max_loss, format_max_profit, format_net_premium,
    format_zero_zones, pnl_table, premium_warnings, risk_reward_text, scale_metrics,
    validate_lot_inputs, validate_price_range,
)
from visualizations import plot_comparison, plot_payoff

st.set_page_config(page_title="Options Strategy Payoff Analyzer", page_icon="📈", layout="wide")


# --------------------------------------------------------------------------- input helpers
def read_strategy_inputs(prefix: str, strategy_name: str) -> dict:
    """Draw one number box per input the strategy needs and return {field: value}.

    Widget keys include the strategy name so that switching strategy shows fresh
    defaults instead of leftovers from the previous one.
    """
    values = {}
    for field in STRATEGY_SPECS[strategy_name].fields:
        is_strike = field.kind == "strike"
        values[field.key] = st.number_input(
            field.label,
            min_value=0.01 if is_strike else 0.0,
            value=float(field.default),
            step=1.0 if is_strike else 0.05,
            format="%.2f",
            key=f"{prefix}_{strategy_name}_{field.key}",
        )
    return values


def build_or_stop(name: str, inputs: dict, label: str):
    """Build a strategy; on invalid input show a clear message and stop the page."""
    try:
        return build_strategy(name, **inputs)
    except ValidationError as err:
        st.error(f"{label}: {err}")
        st.stop()


def metrics_row(strategy, multiplier: int):
    """Return the per-unit metrics and the same metrics scaled to real money."""
    per_unit = calculate_metrics(strategy)
    return per_unit, scale_metrics(per_unit, multiplier)


# --------------------------------------------------------------------------- sidebar
st.sidebar.title("Inputs")
currency = st.sidebar.selectbox("Currency symbol", ["₹", "$", "€", "£", ""], index=0,
                                key="currency")
strategy_name = st.sidebar.selectbox("Strategy", STRATEGY_NAMES, key="strategy_a")
underlying = st.sidebar.number_input("Current underlying price", min_value=0.01, value=100.0,
                                     step=1.0, format="%.2f", key="underlying")

st.sidebar.subheader(f"{strategy_name} inputs")
with st.sidebar:
    inputs_a = read_strategy_inputs("a", strategy_name)

st.sidebar.subheader("Position size")
lot_size = st.sidebar.number_input("Lot size (units per lot)", min_value=1, value=100, step=1,
                                   key="lot_size")
lots = st.sidebar.number_input("Number of lots", min_value=1, value=1, step=1, key="lots")

st.sidebar.subheader("Graph range")
price_min = st.sidebar.number_input("Minimum expiry price", min_value=0.0, value=50.0, step=5.0,
                                    format="%.2f", key="price_min")
price_max = st.sidebar.number_input("Maximum expiry price", min_value=0.01, value=150.0, step=5.0,
                                    format="%.2f", key="price_max")

# Validate the shared inputs once; stop with a friendly message if something is wrong.
try:
    lot_size, lots = validate_lot_inputs(lot_size, lots)
    price_min, price_max = validate_price_range(price_min, price_max)
except ValidationError as err:
    st.error(str(err))
    st.stop()
multiplier = lot_size * lots

strategy = build_or_stop(strategy_name, inputs_a, strategy_name)
per_unit, metrics = metrics_row(strategy, multiplier)

# --------------------------------------------------------------------------- main page
st.title("Options Strategy Payoff Analyzer")
st.caption("Profit and loss at expiry for common option strategies. European options held to "
           "expiry; brokerage, taxes and margin are ignored.")

tab_payoff, tab_compare, tab_info = st.tabs(["Payoff analysis", "Compare strategies",
                                             "Formulas & assumptions"])

# ----------------------------------------------------------------- tab 1: one strategy
with tab_payoff:
    st.subheader(strategy.name)
    st.caption(STRATEGY_SPECS[strategy_name].summary)

    label, text = format_net_premium(metrics.net_premium, currency)
    cards = st.columns(5)
    cards[0].metric(label, text)
    cards[1].metric("Maximum profit", format_max_profit(metrics, currency))
    cards[2].metric("Maximum loss", format_max_loss(metrics, currency))
    cards[3].metric("Breakeven price(s)", format_breakevens(metrics.breakevens, currency))
    cards[4].metric("Risk / reward", risk_reward_text(metrics))

    st.caption(f"Money amounts are for {lots} lot(s) × lot size {lot_size} = {multiplier} units. "
               "Net P&L already includes the premium paid or received.")

    for note in premium_warnings(strategy):
        st.warning(note)
    if metrics.zero_pnl_zones:
        st.info("With these premiums the P&L is exactly zero for prices from "
                + format_zero_zones(metrics.zero_pnl_zones, currency) + ".")
    if not metrics.breakevens and not metrics.zero_pnl_zones:
        st.info("This position has no breakeven price: at expiry it never crosses zero profit.")

    st.pyplot(plot_payoff(strategy, price_min, price_max, multiplier=multiplier,
                          current_price=underlying, currency=currency), clear_figure=True)

    with st.expander("Position legs"):
        legs = pd.DataFrame([
            {"Action": leg.action, "Option": leg.option_type.title(), "Strike": leg.strike,
             "Premium (per unit)": leg.premium}
            for leg in strategy.legs
        ])
        st.dataframe(legs, hide_index=True)

    with st.expander("Payoff vs net P&L table"):
        st.caption("Payoff = value of the options at expiry (premium NOT included). "
                   "Net P&L = payoff minus the net premium paid.")
        table_prices = np.unique(np.concatenate([
            np.linspace(price_min, price_max, 21), list(strategy.strikes), list(metrics.breakevens),
        ]))
        table_prices = table_prices[(table_prices >= price_min) & (table_prices <= price_max)]
        table = pnl_table(strategy, table_prices, multiplier).round(2)
        st.dataframe(table, hide_index=True)
        st.download_button("Download table as CSV", table.to_csv(index=False).encode("utf-8"),
                           file_name=f"{strategy_name.lower().replace(' ', '_')}_pnl.csv",
                           mime="text/csv")

# ----------------------------------------------------------------- tab 2: comparison
with tab_compare:
    st.subheader("Compare two strategies")
    st.caption(f"Strategy A is the one chosen in the sidebar ({strategy_name}). Pick strategy B "
               "below. Both use the same lot size, number of lots and price range.")
    default_b = 0 if STRATEGY_NAMES[0] != strategy_name else 1
    name_b = st.selectbox("Strategy B", STRATEGY_NAMES, index=default_b, key="strategy_b")
    st.markdown(f"**{name_b} inputs**")
    cols_b = st.columns(2)
    with cols_b[0]:
        inputs_b = read_strategy_inputs("b", name_b)
    strategy_b = build_or_stop(name_b, inputs_b, f"Strategy B ({name_b})")
    _, metrics_b = metrics_row(strategy_b, multiplier)

    st.pyplot(plot_comparison(strategy, strategy_b, price_min, price_max, multiplier, multiplier,
                              currency=currency), clear_figure=True)

    def summary(tag, strat, m):
        net_label, net_text = format_net_premium(m.net_premium, currency)
        return {
            "Strategy": f"{tag}: {strat.name}",
            "Net premium": f"{net_text} ({'debit' if m.net_premium > 0 else 'credit' if m.net_premium < 0 else 'zero'})",
            "Max profit": format_max_profit(m, currency),
            "Max loss": format_max_loss(m, currency),
            "Breakeven(s)": format_breakevens(m.breakevens, currency),
        }

    st.dataframe(pd.DataFrame([summary("A", strategy, metrics), summary("B", strategy_b, metrics_b)]),
                 hide_index=True)

# ----------------------------------------------------------------- tab 3: reference
with tab_info:
    st.subheader("Formulas")
    st.markdown(
        """
- **Call payoff** = max(S − K, 0)
- **Put payoff** = max(K − S, 0)
- **Strategy payoff** = sum of the payoffs of every leg (sold options count negatively)
- **Net premium** = premiums paid − premiums received (positive = debit, negative = credit)
- **Net P&L** = strategy payoff − net premium

*S is the underlying price at expiry, K the strike price.*

| Strategy | Max profit | Max loss | Breakeven |
|---|---|---|---|
| Long Call | Unlimited | Premium | K + premium |
| Long Put | K − premium | Premium | K − premium |
| Bull Call Spread | Strike gap − net debit | Net debit | Lower strike + net debit |
| Bear Put Spread | Strike gap − net debit | Net debit | Higher strike − net debit |
| Long Straddle | Unlimited | Total premium | K ± total premium |
"""
    )
    st.subheader("Assumptions and limits")
    st.markdown(
        """
- European options held until expiry; no early exercise.
- Brokerage, taxes, fees, margin and slippage are ignored.
- The graph shows the payoff **at expiry only**. It is not a Black–Scholes price and does not
  show profit before expiry.
- Educational tool, not a live trading system or financial advice.
"""
    )
