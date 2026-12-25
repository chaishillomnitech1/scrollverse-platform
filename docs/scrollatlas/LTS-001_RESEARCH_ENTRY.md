# LTS-001 — ScrollAtlas Research Entry

**Status:** PROTOTYPE_REVIEW  
**Live execution authority:** NONE  
**Scope:** deterministic six-seat offline quantitative research replay.

LTS-001 is not a competition result, investment recommendation, brokerage integration, or live strategy. Synthetic replay data is explicitly labeled. A supplied CSV must contain exactly 1,200 aligned sessions for SPY, QQQ, IWM, DIA, EFA, TLT, GLD, and XLE, strict ISO dates, ascending order, unique symbol/date pairs, and valid OHLC relationships.

## Reproducible commands

- make lts-audit generates the report without sealing.
- make lts-replay generates the report and appends a hash-linked event to the repository-local Offline Continuity Engine ledger.
- make lts-replay PRICES=path/to/prices.csv uses a validated dataset.

Runtime artifacts are written under logs/ and are not committed by default. The event ledger records the report SHA-256 and previous event hash.

## Frozen seats

T1: Close > SMA50 > SMA200. T2: Close > prior 20-session High (price-only; no volume filter). T3: Low < prior 10-session Low and Close > that prior low. T4: Ret10 > 0 and Ret3 > 0. T5: Close < 0.97*SMA20 and Close > SMA200. T6: exclude SPY; Ret20 > 0 and Ret20 > SPY Ret20.

## Evidence boundary

The app route is /research/lts-001. Built-in rows are illustrative and visibly labeled. This change does not automatically load a local JSON report into the browser, connect a live market feed, or grant capital authority. The repository-local continuity ledger is a new local adapter, not a claim of integration with an external pre-existing continuity service.
