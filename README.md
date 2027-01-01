# Nifty 500 membership history

I wanted to know which stocks I could actually have picked on each backtest date. This project reconstructs Nifty 500 membership from **30 April 2013 through 31 December 2026**. You can export a single day as CSV or use all 1,879 dated intervals in your own backtest.

## Why point-in-time membership matters

On 30 December 2026, HEGAM belonged to the index. [DHOOTTRANS replaced it on 31 December](https://www.niftyindices.com/Press_Release/ind_prs11122026.pdf). Running a screen just one day earlier using the year-end list would include the wrong stock and miss a valid candidate. Over years, using today's list can quietly exclude companies that disappeared and include later winners long before they qualified. That introduces survivorship bias and look-ahead bias.

Rebuild the list for **each decision date**. An interval includes its entry date and excludes its exit date. Keep future exits and reasons out of your signals. Check the prices and disclosures you could have seen when you made the decision. Temporary demerger placeholders can lift the count above 500 and cannot be traded.

## Export the data

Run from the repository root with Python 3.12 and tar with Zstandard support. The installer verifies the [642 MB August release](https://github.com/manan0308/india-nifty-momentum-backtest/releases/tag/data-20260812) and its manifests. The query applies the [2026 NSE changes](dataset/NIFTY500_2026.md) in memory. It leaves the installed files unchanged.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install pyarrow==27.0.0
python scripts/install_dataset.py
mkdir -p work
python scripts/constituents.py --on 2026-12-31 > work/nifty500_20261231.csv
python scripts/constituents.py --parquet work/nifty500_membership_20261231.parquet
python scripts/constituents.py --html work/overlap.html
python -m unittest discover -s scripts -p test_constituents.py
```

If you already have the original 30 KB `nifty500_membership.parquet` or the verified December export, skip the installer and add `--input /path/to/file.parquet` to each query. To reuse a downloaded August archive, run the installer with `--archive /path/to/file.tar.zst`.

- The **CSV** contains the day's symbols, ISINs and current interval start dates. The year-end export has 500 rows.
- The **Parquet** includes all historical intervals and future exit information. Choose a fresh output path. The exporter checks the file against the reviewed checksum before saving. Use the pinned PyArrow version above to reproduce it. Earlier ISINs can be incomplete and ticker changes can start a fresh interval for the same business.
- The **HTML** compares month-end counts and overlap offline. Overlap measures shared symbols as a fraction of the earlier list. The endpoints alone can hide an exit and re-entry.

The [dated event ledger](dataset/nifty500_2026.json) and [verification notes](dataset/NIFTY500_2026.md) document the source notices, corrections to the August base and checks against NSE bhavcopies. The extension covers membership only. The wider price panel ends on 7 August 2026.

## Optional local comparison tool

After exporting the Parquet file, run these commands using Node.js 20 or newer.

```sh
cd explorer
npm ci
npm test
npm run build -- --input ../work/nifty500_membership_20261231.parquet
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Open [the local comparison](http://127.0.0.1:8080/), choose 30 and 31 December 2026, then select the Parquet file to see the individual symbols. The browser checks the file locally. You should see 499 shared symbols, one addition and one departure. Return to the repository root before running the pipeline commands.

Use data you are authorised to access. Keep raw files outside public web directories and review the [known limitations](KNOWN_LIMITATIONS.md).

## Dataset and pipeline

The wider Indian-equity dataset spans **3 November 1994 through 7 August 2026**, with 11,054,059 daily equity rows. It includes adjusted and unadjusted prices, ticker history, corporate-action risk, trading sessions, index series and sector classifications. The liquidity-ranked research universes begin in May 1995 for the Top 500, July 2004 for the Top 750 and January 2007 for the Top 1,000. These rankings are separate from historical Nifty 500 membership.

| Resource | Purpose |
| --- | --- |
| [Dataset card](DATASET_CARD.md) and [methodology](METHODOLOGY.md) | Coverage, assumptions and construction |
| [Release metadata](dataset/RELEASE.json) and [manifest](dataset/manifest.json) | Version, schema, sizes and checksums |
| [Source records](docs/provenance/) and [current generation](docs/provenance/all_market_adjusted/CURRENT_GENERATION.md) | Inputs, audit history and reconstruction notes |
| [Corporate-action policy](docs/provenance/corporate_action_risk/POLICY.md) and [reviewed patches](data/pit_patches/) | Corrections and unresolved risks |
| [Historical builders](data/94-26%20backtest%20data/pipeline/) and [data tools](data/tools/) | Build, refresh, validate and publish a generation |
| [Loaders](backtest/) and [installer](scripts/install_dataset.py) | Read and install verified data |
| [Strategy research](https://github.com/manan0308/momentum-strats) | Separate research repository |

For the full pipeline, activate the Python environment above, install the pinned dependencies and verify your local generation. The browser app does not need these Python packages. The [original research environment](https://github.com/manan0308/india-nifty-momentum-backtest/blob/26fbe6142c31d686b36ce8b69f7ff3b0d9e1ff7a/requirements.txt) is preserved for historical comparison. It contains older packages with known advisories and dependencies for strategy code that is separate from this project. A complete rebuild also requires the historical inputs listed in the source records.

```sh
python -m pip install -r requirements.txt
python data/tools/publish_data_generation.py --verify-only
```

To check the loaders and refresh tools with the full generation installed, generate the four local ETF compatibility files and run these tests. The export writes under `data/overlays/`. The source check reports literal Dhan settings in Python files by path and line number. It does not inspect Git history.

```sh
python data/tools/export_asset_compatibility.py
python -m pytest -q scripts/test_constituents.py data/tools/test_data_generations.py data/tools/test_refresh_safety.py data/tools/test_build_sector_classifications.py
python scripts/secret_scan.py
```

The pinned generation ID is `20260812T115652.406683Z-cc4c723088b1`. The [release file](dataset/RELEASE.json) records the generation manifest and archive SHA-256 digests. No third-party market-data licence is granted by this repository.
