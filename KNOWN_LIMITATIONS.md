# Known limitations

- **Redistribution rights:** NSE's current data policy covers historical and
  end-of-day market data and generally restricts redistribution except under the
  relevant agreement. Confirm your rights before publishing the dataset archive.
- **Absolute return:** dividends are intentionally ignored. Results are not
  total-return results.
- **Frozen endpoint:** the published generation ends on 2026-08-07 and is not a
  live feed.
- **Membership history** covers 2013-04-30 to 2026-12-31 only when using the
  [2026 update](dataset/NIFTY500_2026.md). The base alone misses some temporary
  lines and a July replacement. Earlier ISINs can be missing or reflect later
  changes. Exchange identifier checks start on 2026-04-29. Membership alone
  cannot establish tradability or historical disclosure times. The Top 500,
  750 and 1,000 liquidity universes use separate selection rules.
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
