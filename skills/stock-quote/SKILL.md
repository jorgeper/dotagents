---
name: stock-quote
description: Look up the latest price of a stock and report it in plain text - price, change in dollars and percent, previous close, day range, pre-market/after-hours moves, the week so far with daily closes, market status and source link. Use when the person asks for a stock price or "how is MSFT doing". Defaults to Microsoft (MSFT) but takes any ticker.
---

# Stock quote

Report the latest price of one stock. The ticker is the one the person names; if none, use **MSFT**.
All times are **US Pacific**. Regular session is 6:30am–1:00pm PT, pre-market 1:00–6:30am,
after-hours 1:00–5:00pm, Monday–Friday except NYSE holidays (and 10:00am close on early-close days).

## 1. Work out the market state

From the current Pacific time and date, decide which applies:

- **pre-market** – a trading day, before 6:30am.
- **live** – a trading day, 6:30am to the close.
- **after-hours** – a trading day, after the close until 5:00pm.
- **closed** – later, overnight, weekends and NYSE holidays. Report the **last close**, and say when
  the market next opens (e.g. "Monday 6:30am", skipping holidays).

Confirm against the data in step 2 (the timestamp of the last regular-session bar and the
`currentTradingPeriod` field); if the data says a day you thought was open had no session, it is a holiday.

## 2. Get the numbers

Primary source: Yahoo Finance's chart endpoint (no sign-in needed; send a browser User-Agent):

```powershell
# daily bars for the last month: closes, day high/low, previous close
curl.exe -s -A "Mozilla/5.0" "https://query1.finance.yahoo.com/v8/finance/chart/<TICKER>?range=1mo&interval=1d"
# latest trading day in 5-minute bars, including pre-market and after-hours
curl.exe -s -A "Mozilla/5.0" "https://query1.finance.yahoo.com/v8/finance/chart/<TICKER>?range=1d&interval=5m&includePrePost=true"
```

From these take:

- `meta.regularMarketPrice` and `meta.regularMarketTime` – latest regular-session price and time.
- Previous close – the close of the trading day before the latest one (from the daily bars;
  `meta.chartPreviousClose` is the close before the whole range, not the day before).
- Day range – the latest daily bar's low and high.
- Extended-hours price – the last non-null `close` in the 5-minute bars whose timestamp falls in
  `currentTradingPeriod.pre` or `.post`.
- The week so far – daily closes from Monday of the current week (or of the last trading week if
  closed for the weekend), oldest first, plus the previous week's last close.

Convert Unix timestamps to Pacific time before reasoning about them.

If the endpoint fails, use web search/fetch on `https://finance.yahoo.com/quote/<TICKER>/` and
`.../history/`.

**Cross-check** the price and previous close against a second source (web search for the
ticker's quote or historical data – e.g. Morningstar, Nasdaq, Google Finance, MarketWatch). If they
agree, cite Yahoo. If they disagree, find out why (stale page, extended hours mixed in, different
timestamp), use the most recent correctly-timed figure, and say briefly that sources differed.

## 3. Compute

- Change = price − previous close, in dollars and percent (2 decimals, sign shown).
- Extended-hours move = extended price − regular close, in dollars and percent.
- If headlines or a source quote a bigger/smaller move that includes after-hours or pre-market
  trading, say so (e.g. "some headlines say it fell 4.4%, but that includes the after-hours drop").
- Week so far = latest close (or live price) vs. the previous week's last close, in dollars and
  percent. Monday's close may be used as the reference when that reads more naturally; say which.

## 4. Report

A short plain-text message, no headings or tables, a few short paragraphs:

1. Ticker, state and price: "MSFT closed Friday at $450.00, down $17.11 (−3.66%) from Thursday's
   $467.11." / "MSFT is trading at … (live, 10:12am PT)" / "MSFT is at … pre-market". Then the
   day's range.
2. Pre-market or after-hours move when relevant, and any note on headline numbers that mix it in.
3. The week so far, with the change and the daily closes oldest first on one line, so a small
   trend line can be drawn from them, e.g. "Week's closes: 487.20, 475.46, 476.54, 467.11, 450.00".
4. When the market is closed, when it next opens (Pacific).
5. "Source: Yahoo Finance – https://finance.yahoo.com/quote/<TICKER>/" (and the second source
   if it was needed).
