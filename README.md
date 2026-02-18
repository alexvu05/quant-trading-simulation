Simple SMA Trend-Following Backtest

Disclaimer: This project is for research and educational purposes only.
It is not financial advice and must not be used directly for live trading.

1. Idea in One Sentence

Take a very simple long-only moving-average crossover strategy,
make the backtest less fake (no lookahead, trading at next open, fees, train/test split),
and see how it behaves on NVDA and a few other large-cap names.

2. Strategy Description

Universe:

Main asset: NVDA (2020-01-01 → 2025-01-01)

Additional tickers for out-of-sample sanity check: AAPL, MSFT, AMD, META, TSLA

Data:

Source: yfinance

Adjusted for splits/dividends (auto_adjust=True)

Used columns: Open, Close

Signal Logic (SMA crossover):

Compute two simple moving averages on the Close price:

Short SMA: Short_SMA (e.g. 50-day)

Long SMA: Long_SMA (e.g. 100-day)

Daily signal:

Signal = 1 if Short_SMA > Long_SMA → long

Signal = 0 otherwise → flat

Execution Logic:

Signals are generated on day t close.

Orders are executed on day t+1 open:

No lookahead bias.

Long-only, all-in / all-out:

If we are flat and Signal flips to 1 → buy as many shares as possible.

If we are long and Signal flips to 0 → sell everything.

Transaction Costs:

Per-trade fee rate: fee_rate = 0.001 (0.1% of trade notional)
applied on both buys and sells.

Mark-to-Market:

At each day:

portfolio_value = cash + shares * close_price

Equity curve is computed from these daily portfolio values.

3. Risk & Performance Metrics

For any equity curve, the script computes:

Total Return
Total = V_final / V_0 − 1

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

short = 50, long = 100 → Sharpe 1.43, CAGR 63.12%, Total return 332.42%, MaxDD −34.27%
short = 50, long = 150 → Sharpe 1.42, CAGR 63.54%, Total return 335.77%, MaxDD −36.01%
short = 50, long = 200 → Sharpe 1.37, CAGR 63.14%, Total return 332.58%, MaxDD −36.29%
short = 50, long = 250 → Sharpe 1.18, CAGR 52.35%, Total return 252.46%, MaxDD −49.21%
short = 100, long = 150 → Sharpe 0.88, CAGR 30.39%, Total return 121.22%, MaxDD −44.33%

Chosen parameters:

short = 50

long = 100

5. NVDA Results

Initial capital: 100,000 USD
Fee rate: 0.1% per trade

5.1 Train (2020–2022) – NVDA

Total Return: 332.42%

CAGR: 63.12%

Max Drawdown: −34.27%

Sharpe: 1.43

Volatility: 39.64%

5.2 Test (2023–2025) – NVDA

Same SMA(50, 100), no re-tuning.

Total Return: 354.61%

CAGR: 113.77%

Max Drawdown: −27.05%

Sharpe: 1.88

Volatility: 46.13%

5.3 Full Period (2020–2025) – Strategy vs Buy & Hold

Initial capital: 100,000 USD

Strategy (SMA 50/100, long-only):

Final Value: 3,500,651 USD

Total Return: 3,400.65%

CAGR: 103.72%

Max Drawdown: −34.27%

Sharpe: 1.84

Volatility: 44.03%

Number of trades: 5

Buy & Hold on NVDA:

Final Value: 2,248,333 USD

Total Return: 2,148.33%

CAGR: 86.45%

Max Drawdown: −66.33%

Sharpe: 1.43

Volatility: 53.88%

The strategy basically catches the big NVDA trend while cutting the worst drawdowns roughly in half vs buy-and-hold, at the cost of only a few regime switches.

6. Trade Log Example

The code also records each trade (date, side, price, size, fee, cash after trade).
The first few trades on NVDA look like:

2020-03-17 – BUY – price ≈ 5.00 – shares ≈ 19,985 – fee ≈ 100 – cash_after ≈ −99

2021-02-03 – SELL – price ≈ 13.60 – shares ≈ 19,985 – fee ≈ 272 – cash_after ≈ 271k

2021-02-09 – BUY – price ≈ 14.30 – shares ≈ 18,976 – fee ≈ 271 – cash_after ≈ −257

2022-02-23 – SELL – price ≈ 23.76 – shares ≈ 18,976 – fee ≈ 451 – cash_after ≈ 450k

2022-12-23 – BUY – price ≈ 15.18 – shares ≈ 29,648 – fee ≈ 450 – cash_after ≈ −445

So the whole 5-year period is handled with only 5 trades.

7. Out-of-Sample Check on Other Stocks

To see if the parameters are completely NVDA-curve-fitted or at least somewhat reasonable,
we run the same SMA(50, 100) strategy on other large caps over the same 2020–2025 window.

Initial capital again: 100,000 USD per ticker.

Strategy vs Buy & Hold (2020–2025)

(All returns are vs initial capital.)

AAPL

Strategy final: 219,717 USD (119.72% total, 17.06% CAGR, MaxDD −24.43%, Sharpe 0.81, Vol 22.49%)

Buy & Hold final: 343,841 USD (243.84% total, 28.04% CAGR, MaxDD −31.41%, Sharpe 0.94, Vol 31.66%)

MSFT

Strategy final: 258,626 USD (158.63% total, 20.95% CAGR, MaxDD −28.73%, Sharpe 0.98, Vol 21.96%)

Buy & Hold final: 274,170 USD (174.17% total, 22.37% CAGR, MaxDD −37.13%, Sharpe 0.82, Vol 30.47%)

AMD

Strategy final: 303,254 USD (203.25% total, 24.86% CAGR, MaxDD −39.70%, Sharpe 0.78, Vol 37.43%)

Buy & Hold final: 245,961 USD (145.96% total, 19.74% CAGR, MaxDD −65.44%, Sharpe 0.61, Vol 52.45%)

META

Strategy final: 417,144 USD (317.14% total, 33.09% CAGR, MaxDD −21.32%, Sharpe 1.19, Vol 27.00%)

Buy & Hold final: 279,937 USD (179.94% total, 22.88% CAGR, MaxDD −76.68%, Sharpe 0.69, Vol 44.84%)

TSLA

Strategy final: 1,358,754 USD (1,258.75% total, 68.57% CAGR, MaxDD −55.69%, Sharpe 1.27, Vol 51.49%)

Buy & Hold final: 1,407,794 USD (1,307.79% total, 69.77% CAGR, MaxDD −73.63%, Sharpe 1.12, Vol 67.18%)

Rough takeaways:

On AAPL/MSFT: buy-and-hold wins on return, but SMA reduces drawdown and volatility a bit.

On AMD/META: SMA both improves return and massively improves drawdown vs B&H (especially META).

On TSLA: both are insane, SMA is slightly less explosive but also less catastrophic in drawdown.

So the SMA(50, 100) combo is not universally optimal, but it’s not completely random either.

8. Implementation Notes

Main dependencies:

yfinance

numpy

pandas

matplotlib

Install:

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