#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
quant_trading_simulation.py

Simple SMA crossover backtest with:
- Train/Test split and SMA grid search (on 2020–2022)
- Out-of-sample test (2023–2025)
- Buy & Hold benchmark
- Trade-level log for NVDA
- Cross-sectional test on multiple tickers (same SMA params)

DISCLAIMER:
This code is for research / educational purposes only.
It is NOT financial advice and is NOT suitable for live trading.
Use at your own risk.
"""

import yfinance as yf
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ============================
# CONFIG
# ============================

CONFIG = {
    "base_ticker": "NVDA",
    "start_date": "2020-01-01",
    "end_date": "2025-01-01",
    "initial_capital": 100_000,
    "fee_rate": 0.001,  # 0.1% per trade
    "split_date": "2023-01-01",
    "short_list": [20, 50, 100],
    "long_list": [100, 150, 200, 250],
    "other_tickers": ["AAPL", "MSFT", "AMD", "META", "TSLA"],
}


def download_data(ticker, start_date, end_date):
    """
    Download OHLC data from Yahoo Finance.

    Uses auto_adjust=True so prices are adjusted for splits/dividends.
    Returns only 'Open' and 'Close' columns.
    """
    data = yf.download(ticker, start=start_date, end=end_date, auto_adjust=True)
    return data[["Open", "Close"]]


def calculate_moving_averages(data, short_window=50, long_window=200):
    """
    Add short and long simple moving averages (SMA) on the Close price.
    """
    data = data.copy()
    data["Short_SMA"] = (
        data["Close"].rolling(window=short_window, min_periods=1).mean()
    )
    data["Long_SMA"] = (
        data["Close"].rolling(window=long_window, min_periods=1).mean()
    )
    return data


def generate_signals(data):
    """
    Generate trading signals based on SMA crossover.

    Signal = 1 if Short_SMA > Long_SMA (long)
    Signal = 0 otherwise (flat)
    """
    data = data.copy()
    data["Signal"] = np.where(data["Short_SMA"] > data["Long_SMA"], 1, 0)
    data["Position"] = data["Signal"].diff()
    return data


def backtest_strategy(
    data,
    initial_capital=100_000,
    fee_rate=0.001,
    return_trades=False,
):
    """
    Backtest a long-only strategy using daily data.

    - Signal is generated on close.
    - Trade is executed at NEXT day's open (no lookahead bias).
    - Portfolio is marked-to-market at each day's close.
    - fee_rate is applied on each buy/sell as a proportional commission.

    If return_trades=True, returns a trade log DataFrame as well.

    Returns:
        data_with_equity, final_value, (optionally trades_df)
    """
    data = data.copy()
    # Shift the signal by 1 day so trades occur at next open
    data["TradeSignal"] = data["Signal"].shift(1).fillna(0)

    opens = np.asarray(data["Open"], dtype=float).ravel()
    closes = np.asarray(data["Close"], dtype=float).ravel()
    signals = np.asarray(data["TradeSignal"], dtype=int).ravel()
    dates = data.index.to_list()

    cash = float(initial_capital)
    shares = 0
    portfolio_values = []
    trades = []

    for dt, open_price, close_price, signal in zip(dates, opens, closes, signals):
        # BUY
        if signal == 1 and shares == 0:
            shares_to_buy = int(cash // open_price)
            if shares_to_buy > 0:
                trade_value = shares_to_buy * open_price
                fee = trade_value * fee_rate
                cash -= trade_value + fee
                shares += shares_to_buy

                if return_trades:
                    trades.append(
                        {
                            "date": dt,
                            "side": "BUY",
                            "price": open_price,
                            "shares": shares_to_buy,
                            "fee": fee,
                            "cash_after": cash,
                        }
                    )

        # SELL
        elif signal == 0 and shares > 0:
            trade_value = shares * open_price
            fee = trade_value * fee_rate
            cash += trade_value - fee

            if return_trades:
                trades.append(
                    {
                        "date": dt,
                        "side": "SELL",
                            "price": open_price,
                            "shares": shares,
                            "fee": fee,
                            "cash_after": cash,
                        }
                    )

            shares = 0

        portfolio_value = cash + shares * close_price
        portfolio_values.append(float(portfolio_value))

    data["Portfolio"] = portfolio_values
    final_value = portfolio_values[-1]

    if return_trades:
        trades_df = pd.DataFrame(trades)
        return data, final_value, trades_df
    else:
        return data, final_value


def add_buy_and_hold(data, initial_capital=100_000):
    """
    Simulate a naive buy & hold strategy:
    - Buy at the first day's close and never sell.
    """
    data = data.copy()
    closes = np.asarray(data["Close"], dtype=float).ravel()
    first_price = float(closes[0])

    shares_bh = int(initial_capital // first_price)
    cash_bh = initial_capital - shares_bh * first_price
    data["BuyHold"] = cash_bh + shares_bh * data["Close"].astype(float)
    return data


def plot_results(data, ticker, initial_capital):
    """
    Plot:
    - price + SMAs
    - strategy portfolio vs buy & hold
    """
    fig, (ax1, ax2) = plt.subplots(
        2,
        1,
        figsize=(14, 10),
        sharex=True,
        gridspec_kw={"height_ratios": [2, 1]},
    )

    # Price + SMAs
    ax1.plot(data.index, data["Close"], label="Close Price", linewidth=1.5)
    ax1.plot(data.index, data["Short_SMA"], label="Short SMA", alpha=0.8)
    ax1.plot(data.index, data["Long_SMA"], label="Long SMA", alpha=0.8)
    ax1.set_title(f"{ticker} - Price and Moving Averages")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Portfolio vs B&H
    ax2.plot(
        data.index,
        data["Portfolio"],
        label="Strategy Portfolio",
        linewidth=2,
    )
    ax2.plot(
        data.index,
        data["BuyHold"],
        label="Buy & Hold",
        linestyle="--",
    )
    ax2.axhline(
        y=initial_capital,
        color="gray",
        linestyle=":",
        label="Initial Capital",
    )
    ax2.set_title("Portfolio Value Over Time")
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()


def compute_stats(equity, initial_capital):
    """
    Compute basic performance and risk statistics for an equity curve.

    Returns:
        total_ret, cagr, max_dd, sharpe, vol
    where:
        total_ret: total return (fraction)
        cagr: compounded annual growth rate (fraction)
        max_dd: maximum drawdown (fraction, negative)
        sharpe: annualized Sharpe ratio (daily returns, 252 days)
        vol: annualized volatility (fraction)
    """
    equity = pd.to_numeric(equity, errors="coerce").dropna()
    if len(equity) == 0:
        return 0.0, 0.0, 0.0, np.nan, 0.0

    total_ret = equity.iloc[-1] / initial_capital - 1

    # CAGR
    days = (equity.index[-1] - equity.index[0]).days
    years = days / 365.25 if days > 0 else 1.0
    cagr = (equity.iloc[-1] / initial_capital) ** (1 / years) - 1

    # max drawdown
    roll_max = equity.cummax()
    drawdown = equity / roll_max - 1
    max_dd = drawdown.min()

    # daily returns + Sharpe
    daily_ret = equity.pct_change().dropna()
    if daily_ret.std() == 0:
        vol = 0.0
        sharpe = np.nan
    else:
        vol = np.sqrt(252) * daily_ret.std()
        sharpe = np.sqrt(252) * daily_ret.mean() / daily_ret.std()

    return total_ret, cagr, max_dd, sharpe, vol


def trade_stats(data):
    """
    Approximate number of trades using TradeSignal transitions.
    (long-only: number of entries ~ number of trades)
    """
    entries = (data["TradeSignal"].shift(1) == 0) & (data["TradeSignal"] == 1)
    n_trades = int(entries.sum())
    return n_trades


# ========= GRID SEARCH / TRAIN-TEST =========


def run_strategy_on_slice(
    data_slice,
    short_window,
    long_window,
    initial_capital=100_000,
    fee_rate=0.001,
):
    """
    Run the SMA strategy on a given time slice and return stats.
    """
    d = calculate_moving_averages(data_slice, short_window, long_window)
    d = generate_signals(d)
    d_bt, final_val = backtest_strategy(d, initial_capital, fee_rate=fee_rate)
    total, cagr, maxdd, sharpe, vol = compute_stats(d_bt["Portfolio"], initial_capital)
    return {
        "final_value": final_val,
        "total": total,
        "cagr": cagr,
        "maxdd": maxdd,
        "sharpe": sharpe,
        "vol": vol,
    }


def grid_search_sma(
    data,
    short_list,
    long_list,
    split_date,
    initial_capital=100_000,
    fee_rate=0.001,
):
    """
    Run a simple grid search over SMA windows on the TRAIN period.

    TRAIN = data up to split_date (inclusive).
    Picks the combination with highest Sharpe ratio on train.
    """
    train = data.loc[:split_date].copy()

    results = []
    best_cfg = None
    best_sharpe = -np.inf

    for s in short_list:
        for l in long_list:
            if s >= l:
                # skip weird combinations like short >= long
                continue
            res = run_strategy_on_slice(train, s, l, initial_capital, fee_rate)
            row = {
                "short": s,
                "long": l,
                "sharpe": res["sharpe"],
                "cagr": res["cagr"],
                "total": res["total"],
                "maxdd": res["maxdd"],
            }
            results.append(row)

            if res["sharpe"] > best_sharpe:
                best_sharpe = res["sharpe"]
                best_cfg = (s, l)

    results_df = pd.DataFrame(results).sort_values(by="sharpe", ascending=False)
    return best_cfg, results_df


def backtest_on_other_tickers(
    tickers,
    best_short,
    best_long,
    start_date,
    end_date,
    initial_capital=100_000,
    fee_rate=0.001,
):
    """
    Apply the SMA parameters learned on NVDA to other tickers.

    Returns a DataFrame with stats for:
    - strategy vs buy & hold for each ticker.
    """
    rows = []

    for t in tickers:
        print(f"\nRunning backtest for {t} ...")
        d = download_data(t, start_date, end_date)
        d = calculate_moving_averages(d, best_short, best_long)
        d = generate_signals(d)
        d_bt, final_val = backtest_strategy(d, initial_capital, fee_rate=fee_rate)
        d_bt = add_buy_and_hold(d_bt, initial_capital)

        s_total, s_cagr, s_maxdd, s_sharpe, s_vol = compute_stats(
            d_bt["Portfolio"], initial_capital
        )
        b_total, b_cagr, b_maxdd, b_sharpe, b_vol = compute_stats(
            d_bt["BuyHold"], initial_capital
        )

        rows.append(
            {
                "ticker": t,
                "short": best_short,
                "long": best_long,
                "str_final": final_val,
                "str_total_%": s_total * 100,
                "str_cagr_%": s_cagr * 100,
                "str_maxdd_%": s_maxdd * 100,
                "str_sharpe": s_sharpe,
                "str_vol_%": s_vol * 100,
                "bh_final": d_bt["BuyHold"].iloc[-1],
                "bh_total_%": b_total * 100,
                "bh_cagr_%": b_cagr * 100,
                "bh_maxdd_%": b_maxdd * 100,
                "bh_sharpe": b_sharpe,
                "bh_vol_%": b_vol * 100,
            }
        )

    return pd.DataFrame(rows)


def main():
    # --- read config ---
    base_ticker = CONFIG["base_ticker"]
    start_date = CONFIG["start_date"]
    end_date = CONFIG["end_date"]
    initial_capital = CONFIG["initial_capital"]
    fee_rate = CONFIG["fee_rate"]
    split_date = CONFIG["split_date"]
    short_list = CONFIG["short_list"]
    long_list = CONFIG["long_list"]
    other_tickers = CONFIG["other_tickers"]

    print(f"Downloading data for {base_ticker} ...")
    data = download_data(base_ticker, start_date, end_date)

    # --- 1) GRID SEARCH: TRAIN 2020–2022 ---
    best_cfg, results_df = grid_search_sma(
        data,
        short_list,
        long_list,
        split_date,
        initial_capital=initial_capital,
        fee_rate=fee_rate,
    )

    print("\n=== GRID SEARCH RESULTS (TRAIN 2020–2022, top 5) ===")
    print(results_df.head())

    best_short, best_long = best_cfg
    print(f"\nSelected SMA params: short={best_short}, long={best_long}")

    # --- 2) TRAIN RESULTS (2020–2022) ---
    train_data = data.loc[:split_date].copy()
    train_data = calculate_moving_averages(train_data, best_short, best_long)
    train_data = generate_signals(train_data)
    train_bt, _ = backtest_strategy(
        train_data, initial_capital, fee_rate=fee_rate
    )
    train_total, train_cagr, train_maxdd, train_sharpe, train_vol = compute_stats(
        train_bt["Portfolio"], initial_capital
    )

    print("\n=== TRAIN RESULTS (2020–2022) ===")
    print(f"Total Return : {train_total * 100:6.2f}%")
    print(f"CAGR         : {train_cagr * 100:6.2f}%")
    print(f"Max Drawdown : {train_maxdd * 100:6.2f}%")
    print(f"Sharpe       : {train_sharpe:5.2f}")
    print(f"Volatility   : {train_vol * 100:6.2f}%")

    # --- 3) TEST RESULTS (2023–2025) ---
    test_data = data.loc[split_date:].copy()
    test_data = calculate_moving_averages(test_data, best_short, best_long)
    test_data = generate_signals(test_data)
    test_bt, _ = backtest_strategy(
        test_data, initial_capital, fee_rate=fee_rate
    )
    test_total, test_cagr, test_maxdd, test_sharpe, test_vol = compute_stats(
        test_bt["Portfolio"], initial_capital
    )

    print("\n=== TEST RESULTS (2023–2025) ===")
    print(f"Total Return : {test_total * 100:6.2f}%")
    print(f"CAGR         : {test_cagr * 100:6.2f}%")
    print(f"Max Drawdown : {test_maxdd * 100:6.2f}%")
    print(f"Sharpe       : {test_sharpe:5.2f}")
    print(f"Volatility   : {test_vol * 100:6.2f}%")

    # --- 4) FULL PERIOD BACKTEST (NVDA 2020–2025) + TRADE LOG ---
    data_full = data.copy()
    data_full = calculate_moving_averages(data_full, best_short, best_long)
    data_full = generate_signals(data_full)
    data_full, final_value, trades_df = backtest_strategy(
        data_full,
        initial_capital,
        fee_rate=fee_rate,
        return_trades=True,
    )
    data_full = add_buy_and_hold(data_full, initial_capital)
    bh_final = data_full["BuyHold"].iloc[-1]

    str_total, str_cagr, str_maxdd, str_sharpe, str_vol = compute_stats(
        data_full["Portfolio"], initial_capital
    )
    bh_total, bh_cagr, bh_maxdd, bh_sharpe, bh_vol = compute_stats(
        data_full["BuyHold"], initial_capital
    )
    n_trades = trade_stats(data_full)

    print(f"\n=== FULL PERIOD RESULTS ({base_ticker} 2020–2025) ===")
    print(f"Initial Capital    : ${initial_capital:,.2f}")
    print(f"Strategy Final     : ${final_value:,.2f}")
    print(f"Buy & Hold Final   : ${bh_final:,.2f}")

    print("\n=== STRATEGY METRICS ===")
    print(f"Total Return : {str_total * 100:6.2f}%")
    print(f"CAGR         : {str_cagr * 100:6.2f}%")
    print(f"Max Drawdown : {str_maxdd * 100:6.2f}%")
    print(f"Sharpe       : {str_sharpe:5.2f}")
    print(f"Volatility   : {str_vol * 100:6.2f}%")
    print(f"Trades       : {n_trades}")

    print("\n=== BUY & HOLD METRICS ===")
    print(f"Total Return : {bh_total * 100:6.2f}%")
    print(f"CAGR         : {bh_cagr * 100:6.2f}%")
    print(f"Max Drawdown : {bh_maxdd * 100:6.2f}%")
    print(f"Sharpe       : {bh_sharpe:5.2f}")
    print(f"Volatility   : {bh_vol * 100:6.2f}%")

    print("\n=== FIRST FEW TRADES (NVDA) ===")
    print(trades_df.head())

    # Optional: export trade log
    # trades_df.to_csv("nvda_trades_2020_2025.csv", index=False)

    # --- 5) OTHER TICKERS WITH SAME SMA PARAMS ---
    multi_df = backtest_on_other_tickers(
        other_tickers,
        best_short,
        best_long,
        start_date,
        end_date,
        initial_capital=initial_capital,
        fee_rate=fee_rate,
    )

    print("\n=== OTHER TICKERS (SAME SMA PARAMS) ===")
    print(multi_df.to_string(index=False, float_format=lambda x: f"{x:6.2f}"))

    # NVDA plot
    plot_results(data_full, base_ticker, initial_capital)


if __name__ == "__main__":
    main()
