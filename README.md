# Simple SMA Trend-Following Backtest

> **Disclaimer:** This project is for research and educational purposes only.  
> It is **not** financial advice and must **not** be used directly for live trading.

## 1. Idea in One Sentence

Take a very simple long-only moving-average crossover strategy,  
make the backtest less fake (no lookahead, trading at next open, fees, train/test split),  
and see how it behaves on NVDA and a few other large-cap names.

---

## 2. Strategy Description

**Universe:**  
- Main asset: `NVDA` (2020-01-01 → 2025-01-01)  
- Additional tickers for out-of-sample sanity check: `AAPL, MSFT, AMD, META, TSLA`

**Data:**

- Source: `yfinance`
- Adjusted for splits/dividends (`auto_adjust=True`)
- Used columns: `Open`, `Close`

**Signal Logic (SMA crossover):**

- Compute two simple moving averages on the **Close** price:
  - Short SMA: `Short_SMA` (e.g. 50-day)
  - Long SMA: `Long_SMA` (e.g. 100-day)
- Daily signal:
  - `Signal = 1` if `Short_SMA > Long_SMA` → long
  - `Signal = 0` otherwise → flat

**Execution Logic:**

- Signals are generated on **day t close**.
- Orders are executed on **day t+1 open**:
  - No lookahead bias.
- Long-only, all-in / all-out:
  - If we are flat and `Signal` flips to 1 → buy as many shares as possible.
  - If we are long and `Signal` flips to 0 → sell everything.

**Transaction Costs:**

- Per-trade fee rate: `fee_rate = 0.001` (0.1% of trade notional)  
  applied on both buys and sells.

**Mark-to-Market:**

- At each day:
  ```text
  portfolio_value = cash + shares * close_price

    Equity curve is computed from these daily portfolio values.

3. Risk & Performance Metrics

For any equity curve, the script computes:

    Total Return
    Total=VfinalV0−1
    Total=V0​Vfinal​​−1

    CAGR (Annualized Growth)
    using calendar days between first and last observation.

    Max Drawdown
    based on rolling peak of the equity curve.

    Annualized Volatility

    Sharpe Ratio (excess return over 0, daily → annualized)

    Number of Trades (long-only entries)

4. Train / Test Setup on NVDA

    Backtest window: 2020-01-01 → 2025-01-01

    Train period: up to 2023-01-01 (roughly 2020–2022)

    Test period: from 2023-01-01 onward (roughly 2023–2024)

4.1. Hyperparameter Grid Search (Train Only)

We grid-search over:

    Short SMA: [20, 50, 100]

    Long SMA: [100, 150, 200, 250]
    with constraint short < long.

For each (short, long) pair we:

    Run the strategy on the train slice.

    Compute performance metrics.

    Select the configuration with the highest Sharpe on train.

Top 5 configs on NVDA (Train 2020–2022):
short	long	Sharpe	CAGR	Total Return	Max DD
50	100	1.43	63.12%	332.42%	−34.27%
50	150	1.42	63.54%	335.77%	−36.01%
50	200	1.37	63.14%	332.58%	−36.29%
50	250	1.18	52.35%	252.46%	−49.21%
100	150	0.88	30.39%	121.22%	−44.33%

Chosen parameters:

    short = 50

    long = 100

5. NVDA Results

Initial capital: 100,000 USD
Fee rate: 0.1% per trade
5.1 Train (2020–2022) – NVDA
Metric	Value
Total Return	332.42%
CAGR	63.12%
Max Drawdown	−34.27%
Sharpe	1.43
Volatility	39.64%
5.2 Test (2023–2025) – NVDA

Same SMA(50, 100), no re-tuning.
Metric	Value
Total Return	354.61%
CAGR	113.77%
Max Drawdown	−27.05%
Sharpe	1.88
Volatility	46.13%
5.3 Full Period (2020–2025) – Strategy vs Buy & Hold
	Strategy (SMA 50/100)	Buy & Hold
Final Value	3,500,651 USD	2,248,333 USD
Total Return	3,400.65%	2,148.33%
CAGR	103.72%	86.45%
Max Drawdown	−34.27%	−66.33%
Sharpe	1.84	1.43
Volatility	44.03%	53.88%
# of Trades	5	1 (initial buy)

The strategy basically catches the big NVDA trend while cutting the worst drawdowns roughly in half vs buy-and-hold, at the cost of only a few regime switches.
6. Trade Log Example

The code also records each trade (date, side, price, size, fee, cash after trade).
The first few trades on NVDA look like:
date	side	price	shares	fee	cash_after
2020-03-17	BUY	5.00	19,985	≈ 100	≈ −99
2021-02-03	SELL	13.60	19,985	≈ 272	≈ 271k
2021-02-09	BUY	14.30	18,976	≈ 271	≈ −257
2022-02-23	SELL	23.76	18,976	≈ 451	≈ 450k
2022-12-23	BUY	15.18	29,648	≈ 450	≈ −445

So the whole 5-year period is handled with only 5 trades.
7. Out-of-Sample Check on Other Stocks

To see if the parameters are completely NVDA-curve-fitted or at least somewhat reasonable,
we run the same SMA(50, 100) strategy on other large caps over the same 2020–2025 window.

Initial capital again: 100,000 USD.
Strategy vs Buy & Hold (2020–2025)

(All returns are vs initial capital.)
Ticker	Strategy Final	Strategy Total %	Strategy CAGR %	Strategy MaxDD %	Strategy Sharpe	Strategy Vol %	B&H Final	B&H Total %	B&H CAGR %	B&H MaxDD %	B&H Sharpe	B&H Vol %
AAPL	219,717	119.72%	17.06%	−24.43%	0.81	22.49%	343,841	243.84%	28.04%	−31.41%	0.94	31.66%
MSFT	258,626	158.63%	20.95%	−28.73%	0.98	21.96%	274,170	174.17%	22.37%	−37.13%	0.82	30.47%
AMD	303,254	203.25%	24.86%	−39.70%	0.78	37.43%	245,961	145.96%	19.74%	−65.44%	0.61	52.45%
META	417,144	317.14%	33.09%	−21.32%	1.19	27.00%	279,937	179.94%	22.88%	−76.68%	0.69	44.84%
TSLA	1,358,754	1,258.75%	68.57%	−55.69%	1.27	51.49%	1,407,794	1,307.79%	69.77%	−73.63%	1.12	67.18%

Rough takeaways:

    On AAPL/MSFT: buy-and-hold wins on return, but SMA reduces drawdown and volatility a bit.

    On AMD/META: SMA both improves return and massively improves drawdown vs B&H (especially META).

    On TSLA: both are insane, SMA is slightly less explosive but also less catastrophic in drawdown.

So the SMA(50, 100) combo is not universally optimal, but it’s not completely random either.
8. Implementation Notes

Main dependencies:

pip install yfinance numpy pandas matplotlib

Run:

python quant_trading_simulation.py

The script will:

    Download NVDA data.

    Run SMA grid search on 2020–2022.

    Evaluate train / test / full period on NVDA.

    Log all NVDA trades.

    Run the same SMA on AAPL, MSFT, AMD, META, TSLA.

    Print all metrics and show the NVDA equity curve plot.

9. Limitations & Next Steps

Obvious caveats:

    Single-name, single-factor strategy (pure trend), no risk parity, no portfolio construction.

    Grid-search on a small sample → overfitting is always a risk.

    Simple fee model; no slippage, no borrowing costs, no market impact.

    Only daily data; intraday noise and overnight gaps are ignored.

Possible next steps:

    Try other trend indicators (EMA, MACD, Donchian channels).

    Add regime filters (e.g., only trade when VIX is below/above threshold).

    Extend to a basket strategy with position sizing and portfolio-level risk limits.

    Do proper walk-forward validation / rolling re-optimization.