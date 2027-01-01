# Dataset card

## Membership update

The [2026 reconstruction](dataset/NIFTY500_2026.md) covers 30 April 2013
through 31 December 2026 with 1,879 dated intervals. The query tool applies
14 effective changes to the frozen membership file. The dated intervals and
the final 500 symbol and ISIN pairs have separate checksums. The price,
sector and calendar files retain the original release dates.

## Frozen generation

| Field | Value |
|---|---|
| Generation | `20260812T115652.406683Z-cc4c723088b1` |
| Created | 2026-08-12 UTC |
| Coverage | 1994-11-03 to 2026-08-07 |
| Daily equity rows | 11,054,059 |
| Equity sessions | 7,856 |
| Price panel | 331,347,767 bytes |
| Unadjusted audit panel | 305,297,592 bytes |
| Generation manifest | `20fad9f7322a63a7fa3dda212eb2486ba2e22282546b22d632f4bd8aecb236cf` |

## Assets

- `all_market_adjusted.parquet`: canonical back-adjusted daily OHLCV.
- `all_market_pit.parquet`: unadjusted audit/reference tape; not the default
  momentum input.
- `all_market_universes.parquet`: dated Top 500/750/1,000 liquidity bands.
- `all_market_entities.csv`: dated ticker/ISIN/entity lineage.
- `all_market_ca_risk_events.csv`: reviewed and candidate corporate-action risk.
- `equity_sessions.parquet`: generation-bound trading calendar.
- `indices.parquet`: normalized index and defensive-asset histories.
- `nifty500_membership.parquet`: base membership history before the 2026 corrections.
- `nifty500_sector_intervals.parquet`: exact official sector intervals.
- `sector_classification_intervals.parquet`: combined sector layer with causal
  quality flags.
- AMFI market-cap classifications and supporting manifests.

Exact sizes, columns, row counts and hashes are in
`data/db/generations/20260812T115652.406683Z-cc4c723088b1/manifest.json`.

## Intended use

Daily, absolute-return research and reproducible backtesting of Indian-equity
strategies. The dataset is not intended for live quotes, order routing,
intraday simulation, tax calculations or dividend-inclusive total-return claims.
