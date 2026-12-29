# Nifty 500 membership history

**[Open Nifty 500 history](https://www.mananagarwal.in/ai-tinkering/nifty-history/)** · [All apps](https://www.mananagarwal.in/apps/)

Find out which symbols belonged to the Nifty 500 on a past date and compare the list with another date. The explorer covers **30 April 2013 through 7 August 2026**. Counts and comparisons work immediately. Individual symbols require a local copy of the membership file.

## Try a comparison

1. Set **Earlier date** to **30 July 2020** and **As of** to **31 July 2020**. Both dates have 501 symbols. The lists share 500, with one addition and one departure. Choose **History CSV** for the full history of recorded counts and changes.
2. To see symbols, press **Choose file** and open `nifty500_membership.parquet` (30 KB) or the `.tar.zst` asset from the [August 2026 release](https://github.com/manan0308/india-nifty-momentum-backtest/releases/tag/data-20260812) (642 MB). On a phone, use the smaller file if available.
3. Select **Added** and search for `SBICARD`. Clear the search, select **Dropped**, and look for `VEDL`. Choose **As of** for the full later list. **Download CSV** includes every matching row across all pages.

The browser reads the selected file locally and checks the membership file against its published SHA-256 hash. No account or upload is required. **Clear file** or reload the page to remove loaded symbols from the app. Downloaded CSVs remain on your device.

If a large archive fails to open, extract it using tar with Zstandard support. In the extracted folder, find the Parquet file under `data/db/generations/` in the directory named for the release. The Python installer below can also verify and extract the entire archive.

## Read the results

- **Point-in-time membership** includes each entry date and excludes its exit date. Calendar days can fall on non-trading days. Corporate actions and temporary securities can lift the count above 500.
- **Overlap** divides the number of shared symbols by the size of the earlier list. A rename can look like a replacement. A stock may have left and rejoined between the two dates.
- **Look-ahead and survivorship bias** arise when a historical screen uses later information and leaves out companies that disappeared. For a historical decision, start with the members on that date, then check what financial information and prices were available at the time.
- **Scope** is a frozen research reconstruction. It cannot establish every announcement time or tradable price. The counts measure membership changes. This is an independent research tool and does not provide investment advice.

Use data you are authorised to access. Exchange and vendor rights may restrict redistribution. Keep raw data outside any public web directory. See [known limitations](KNOWN_LIMITATIONS.md).

## Run the web app locally

Clone the repository and use Node.js 20 or newer. For a local build, provide the verified membership Parquet file from the release.

```sh
git clone https://github.com/manan0308/india-nifty-momentum-backtest.git
cd india-nifty-momentum-backtest/explorer
npm ci
npm test
npm run build -- --input /path/to/nifty500_membership.parquet
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Replace `/path/to/nifty500_membership.parquet` with the actual file path. After the full dataset installation below, plain `npm run build` uses `../data/db/nifty500_membership.parquet` automatically. The last command uses Python 3 to serve [the local app](http://127.0.0.1:8080/). Rebuild after editing [the web source](explorer/).

Copy the contents of `explorer/dist/` to an HTTPS directory with a trailing slash. Allow the same-origin worker `reader.js`. The public build includes aggregate counts and pairwise overlaps for 165 recorded membership states. It excludes the underlying symbol lists.

## Install and query the full dataset

Run these commands from the repository root. The installer needs Python 3.12 and tar with Zstandard support. It downloads the pinned release, checks the archive and generation manifests, validates every listed file, and creates links under `data/db/`. To use an existing archive, pass `--archive /path/to/file.tar.zst` to the installer.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python scripts/install_dataset.py
python -m pip install pyarrow==27.0.0
mkdir -p work
python scripts/constituents.py --on 2018-12-31 > work/members.csv
python scripts/constituents.py --html work/overlap.html
python -m unittest discover -s scripts -p test_constituents.py
```

Open `work/overlap.html` to compare month-end counts offline. The CSV query reads 1,837 membership intervals. It returns complete intervals, including later exit dates and reasons when available. Keep these future fields out of historical signals. The web app’s single-date CSV omits future departures.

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
