# Known limitations

- **Redistribution rights:** NSE's current data policy covers historical and
  end-of-day market data and generally restricts redistribution except under the
  relevant agreement. Confirm your rights before publishing the dataset archive.
- **Absolute return:** dividends are intentionally ignored. Results are not
  total-return results.
- **Frozen endpoint:** the published generation ends on 2026-08-07 and is not a
  live feed.
- **Official membership:** exact official Nifty 500 membership begins
  2013-04-30. Top 500/750/1,000 are separately constructed causal liquidity
  universes.
- **Sector history:** exact official sector history is bounded to 2013-04-30
  through 2022-04-29. Fallback sector rows are explicitly non-causal.
- **Corporate actions:** reviewed repairs are canonical, but candidate events
  remain in the risk ledger. Unknown delisting settlements are not invented.
- **Identity:** the entity map improves rename continuity but cannot prove every
  historical issuer relationship before high-quality identifiers were present.
- **Daily bars:** daily OHLC cannot establish the exact sequence of intraday stop
  and target touches in every ambiguous bar.
- **No fundamentals:** the canonical universe is price/liquidity based and does
  not reconstruct point-in-time financial statements.
- **No untouched strategy holdout:** dataset construction can be validated, but
  previously inspected strategy periods cannot be relabelled as untouched.
- **No warranty:** historical data can contain exchange, vendor or transcription
  errors. Use the supplied hashes and audit ledgers; do not treat the data as an
  authoritative exchange product.
