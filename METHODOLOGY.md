# Methodology

## Objective

Build one deterministic daily-data layer on which different strategies can be
tested without changing the historical universe, adjustment source, identity
rules or trading calendar from one run to another.

## Membership after the August release

The [2026 membership notes](dataset/NIFTY500_2026.md) describe the corrected
April to July events and the extension through 31 December. The query tool
verifies the base, replays the dated changes and checks the resulting history
and year-end identities. This leaves the price and sector inputs below unchanged.

## Construction flow

```text
historical bhavcopies and reference archives
    -> normalize schemas and sessions
    -> reconcile identities and ticker changes
    -> apply reviewed corporate actions
    -> calculate trailing-liquidity universe membership
    -> bind official membership and sector intervals
    -> validate cross-file invariants
    -> publish an immutable, hash-manifested generation
```

### 1. Source normalization

Daily equity files are normalized to one schema containing dates, ticker, ISIN,
OHLC, volume, turnover, delivery fields and flags. Rights issues and ETFs are
identified explicitly. Duplicate symbol/date rows and impossible OHLC envelopes
are rejected or quarantined rather than silently repaired.

### 2. Company identity

Portfolio identity is based on a dated entity lineage rather than ticker alone.
Supported ticker changes remain one company, preventing a rename from appearing
as a delisting followed by a new listing.

### 3. Corporate actions

The adjusted panel is the sole research price source. Reviewed split, bonus and
other accepted repairs are composed into that layer. Unresolved large moves are
retained in an audit ledger and can trigger a causal trading quarantine; the
pipeline does not invent adjustment factors or recovery prices.

### 4. Point-in-time universes

At each month end, securities are ranked using information available by that
date. The maintained research bands are Top 500, Top 750 and Top 1,000 by the
pipeline's trailing-liquidity rules. A band becomes usable only after it is
continuously full:

| Universe | Stable usable start |
|---|---:|
| Top 500 | 1995-05-31 |
| Top 750 | 2004-07-30 |
| Top 1,000 | 2007-01-31 |

These are research universes, not reconstructed official Nifty constituents.
Official Nifty 500 point-in-time membership is a separate asset beginning
2013-04-30.

### 5. Trading calendar

The calendar is derived from observed equity sessions and bound to the adjusted
price hash. Zero-equity Saturdays are excluded while genuine special weekend
sessions are retained.

### 6. Sectors and indices

Sector observations carry effective dates, publication dates, provenance and a
causality flag. Exact official Nifty 500 sector history is available for
2013-04-30 through 2022-04-29. Wider fallback classifications are labelled
non-causal and must not be presented as point-in-time evidence.

### 7. Atomic publication

Builders write to staging paths under a refresh lock. Parquet files are reopened
and checked before publication. A complete generation is copied into
`data/db/generations/<generation-id>/`, each file is hashed, and only then is
`current_generation.json` atomically advanced.

## Core validation invariants

- Prices and universes resolve from one generation.
- Every inventoried file matches its SHA-256.
- The price and PIT panels have matching date/symbol keys.
- Universe usability matches the documented stable dates.
- The session calendar attests the exact adjusted-price hash.
- Corporate-action and sector ledgers are part of the immutable generation.
- Interrupted refreshes leave the previous generation usable.

The implementation and detailed evidence are under `data/`, `backtest/` and
`docs/provenance/`.
