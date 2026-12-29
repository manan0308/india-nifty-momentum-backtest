# India Nifty Momentum Backtest Data

A reproducible, point-in-time Indian-equity dataset and the pipeline used to
build it. The repository is deliberately limited to data engineering,
methodology, provenance and validation. Strategy research lives in the separate
`momentum-strats` repository.

The current frozen generation covers **1994-11-03 through 2026-08-07** and
contains 11,054,059 daily equity rows. It binds prices, causal liquidity
universes, company identity, corporate-action risk, trading sessions, index
series and sector classifications into one immutable, content-hashed snapshot.

> Research software only. This is not investment advice, an official NSE/Nifty
> product, or a claim that every historical data ambiguity has been eliminated.

## What is included

- Source code for rebuilding, refreshing, validating and atomically publishing
  the dataset.
- The exact generation manifest, schemas and SHA-256 hashes.
- Point-in-time liquidity universes: Top 500 from May 1995, Top 750 from July
  2004 and Top 1,000 from January 2007.
- Stable company/entity identity across supported ticker changes.
- A reviewed corporate-action layer and an explicit quarantine policy for
  unresolved events.
- A generation-bound equity-session calendar.
- Official Nifty 500 membership where the archive is available from
  2013-04-30.
- Full methodology, provenance, audit history and known limitations.

Top 500/750/1,000 are **causal liquidity-ranked research universes**, not claims
of official historical Nifty index membership. Unsupported Top 1,500 data is
not included.

## Dataset release

The complete generation is packaged outside normal Git history because two
Parquet files exceed GitHub's 100 MB per-file limit.

```bash
python3 scripts/install_dataset.py
```

That command downloads the versioned release, checks its archive SHA-256,
validates every file against the generation manifest, and creates local
compatibility links under `data/db/`.

Current generation:

- ID: `20260812T115652.406683Z-cc4c723088b1`
- Generation manifest SHA-256:
  `20fad9f7322a63a7fa3dda212eb2486ba2e22282546b22d632f4bd8aecb236cf`
- Release archive SHA-256:
  `591266df45d814b40ecd4cfcfc563d58620fca76a939fa956017f2296fa7695c`

Market-data redistribution may require exchange or vendor permission. The code,
documentation and manifests can be published independently; do not publish the
release asset unless you have confirmed the applicable data rights. See
[`KNOWN_LIMITATIONS.md`](KNOWN_LIMITATIONS.md).

## Look up historical Nifty 500 constituents

With Python 3.12 and the verified dataset installed as above, you only need
PyArrow for the membership query. The installer needs a version of tar with
Zstandard support.

```bash
python3 -m pip install pyarrow==22.0.0
python3 scripts/constituents.py --on 2018-12-31 > members.csv
python3 scripts/constituents.py --html work/overlap.html
python3 -m unittest discover -s scripts -p test_constituents.py
```

Open `work/overlap.html` to compare the overlap between any two month-end
lists. The offline explorer includes aggregate counts only. The CSV query reads
the 1,837 membership intervals in the pinned release. It includes entry dates,
excludes exit dates and rejects dates outside 30 April 2013 to 7 August 2026.
These are calendar-date lookups. Counts can differ from 500. The chart matches
symbols, so ticker changes can appear as departures or additions even if the
underlying company stayed in the index.

## Build the Nifty 500 web explorer

The [browser app](explorer/) supports calendar-date lookups, a searchable
constituent table, two-date comparisons and CSV downloads. It covers
30 April 2013 through 7 August 2026. The public build contains only counts
at interval boundaries and overlaps between those states.

Use Node.js 20 or newer and the verified dataset described above.

```sh
cd explorer
npm ci
npm test
npm run build
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Open [localhost](http://127.0.0.1:8080/) or copy the contents of
`explorer/dist/` to an HTTPS directory with a trailing slash. Allow the
same-origin worker `reader.js`. To use an existing membership file and
choose the output directory, run the following command from `explorer/`.

```sh
npm run build -- --input /path/to/nifty500_membership.parquet --output dist
```

Counts and change history work immediately. To see symbols, choose a local
copy of `nifty500_membership.parquet` (30 KB) or the
[August release archive](https://github.com/manan0308/india-nifty-momentum-backtest/releases/tag/data-20260812)
(642 MB). The browser reads that file locally. For an archive it scans until
it reaches the membership file. The worker checks the **membership file**
against the published SHA-256 hash. Use the Python installer for full archive
verification. If streaming fails, extract the archive using tar with Zstandard
support and select the Parquet file from the generation directory.

A date-specific export contains the membership start date and excludes
future departures. A comparison export shows both endpoint dates and the
status of each symbol. Downloads include all filtered matches across pages.
Compare the list available on a historical decision date against a later
one to measure which symbols a present-day screen would have omitted or
included prematurely. A shared symbol can have left and rejoined between
those dates. A changed ticker can appear on both sides of a replacement.
Use only data you are authorised to access and keep source data outside
the public web directory.

## Repository map

```text
data/94-26 backtest data/pipeline/  raw-bhavcopy and canonical builders
data/tools/                         refresh, validation and publication tools
data/pit_patches/                   reviewed point-in-time repair inputs
data/db/                            generation pointer and public manifests
backtest/                           generation-aware loading helpers
docs/provenance/                    source, audit and generation records
dataset/                            release metadata and schemas
scripts/install_dataset.py          verified dataset installer
```

## Methodology

Read these in order:

1. [`METHODOLOGY.md`](METHODOLOGY.md)
2. [`DATASET_CARD.md`](DATASET_CARD.md)
3. [`KNOWN_LIMITATIONS.md`](KNOWN_LIMITATIONS.md)
4. [`docs/provenance/all_market_adjusted/CURRENT_GENERATION.md`](docs/provenance/all_market_adjusted/CURRENT_GENERATION.md)
5. [`docs/provenance/corporate_action_risk/POLICY.md`](docs/provenance/corporate_action_risk/POLICY.md)

## Rebuilding

The frozen release is the quickest reproducible starting point. A full rebuild
also requires the historical source files described in the provenance records;
those inputs are not silently downloaded or redistributed by this repository.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python data/tools/publish_data_generation.py --verify-only
```

No license is granted for third-party market data. Ownership and permitted use
remain with the relevant exchanges and data providers.
