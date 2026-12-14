# Public Sector Account Intelligence

A GitHub-only account dashboard for **David Thirakul’s Canadian public-sector territory**: SAAQ, Santé Québec and its integrated institutions, MCN, Government of NL, and NL Health Services.

Includes the eleven requested views, account-wide filters, evidence-based procurement classification, review backups, original-award analysis, labelled renewal dates and strategic facts separated from SAP hypotheses. No fictional contracts or opportunities populate the dashboard.

## Hosting and privacy

Source repository: `https://github.com/sarahghafoor/david-thirakul-territory`. The repository is currently private. GitHub Pages serves the static dashboard; GitHub Actions refreshes shared data. Deployment defaults to private and verifies that the actual Pages visibility matches the repository variable `PAGES_VISIBILITY`.

Private Pages access requires an eligible GitHub Enterprise Cloud organization. Public hosting is available by making this repository public, selecting `PAGES_VISIBILITY=public`, and enabling GitHub Actions as the Pages source. These changes expose the code, published datasets and generated account hypotheses; manual browser reviews remain local. No other hosting provider is used.

GitHub Pages provides no application API. Manual decisions persist in the browser’s IndexedDB, separated from shared data and preserved across automated refreshes. Export/import backups transfer decisions to another browser or device. Reviews are never committed to the repository. Clearing browser storage removes local decisions; keep a backup.

## Actual data and classification

`data/snapshot.json` contains government procurement and coverage manifests. `data/intelligence.json` contains seven verified strategic signals across all five accounts, CanadaBuys results and discoveries awaiting verification. `data/verified-signals.json` stores the researched evidence set.

SEAO legacy/migrated copies are reconciled using the OCDS process, notice UUID, actual supplier, original award date, currency and value. Original URLs and alias identifiers are retained. Titles alone never deduplicate contracts. The initial backfill consolidated 2,179 migration duplicates into 8,715 distinct candidate records.

Only confirmed/likely relevant records enter qualifying views. Broad IT, unspecified licensing, general AI and uncertain clinical use cases require review. Laboratory construction and unrelated clinical AI are excluded. Advisory, staffing and unclear purchases remain separate from software totals and renewal signals. Explicit amendment disclosures never add to original-award totals. The specified SAAQ Gartner engagement is Gartner advisory, not an SAP software purchase.

Awards are disclosed contractual commitments, not annual spending or payments. The software-only KPI includes original CAD licensing awards; spending analysis separately includes support, implementation and mixed deliverables. Referenced publishers are research leads, not a verified installed base. Government budgets and cost baselines are never SAP revenue.

## Local preview

Python 3.9+ and Node 22+:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/serve.py --port 8000
```

Open `http://127.0.0.1:8000`. The loopback server builds and serves the same static files as GitHub Pages.

```sh
node --test tests/*.test.mjs
.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
.venv/bin/python scripts/build.py
```

There are no frontend npm dependencies. Optional browser acceptance checks use Playwright and installed Chrome through `scripts/browser_check.py`. Adjust its browser path for your OS. Screenshots are saved under `artifacts/`.

## Architecture and refreshes

```mermaid
flowchart LR
  Official[Official sources] --> Jobs[GitHub Actions ingestion]
  Jobs --> Validate[Schema and checksum validation]
  Validate --> Git[Versioned GitHub datasets]
  Git --> Build[Validated Pages build]
  Build --> Access[GitHub private Pages access]
  Access --> Dashboard[JavaScript dashboard]
  Dashboard --> Reviews[Browser IndexedDB reviews]
  Reviews --> Backup[Export and import backups]
```

`scripts/refresh.py` normalizes awards, preserves valid history on source failures, classifies records and deduplicates revisions. `scripts/build.py` validates checksums before creating a Pages artifact. Failed refreshes/builds leave the prior deployed version available. `public/schema.mjs` validates data in the browser too. Review IDs and migrated aliases keep manual decisions effective after new snapshots.

```sh
.venv/bin/python scripts/refresh.py procurement
.venv/bin/python scripts/refresh.py procurement --incremental
.venv/bin/python scripts/refresh.py intelligence
.venv/bin/python scripts/briefing.py
```

The independent workflows target Monday 06:00 and daily 07:30 America/Toronto. Dual UTC schedules and a timezone guard cover daylight saving. GitHub may delay scheduled starts. Jobs commit only their own validated datasets, then the Pages workflow publishes the updated artifact. Monday briefings appear in workflow summaries and the repository. No messaging service is used.

New strategic links remain research candidates until their facts, dates, scope and scoring have been verified. Daily checks retain prior verified evidence when sources fail or change. Open notices require a published open status and future deadline; broad IT is opt-in.

## Coverage limitations

- SEAO monthly JSON begins March 2021; January–February 2021 coverage is not fully recovered.
- NL PPA reports do not cover all provincial procurement. Some yearly pages fail and table extraction can miss fields. PDF URL and page provenance are retained.
- CanadaBuys was successfully retrieved. Zero account matches means zero verified matches in that feed at the check time.
- MERX is restricted; Biddingo and NL supplier resources have no connected usable feed; the HealthPRO route is unavailable. These sources remain incomplete.
- Exact publication days and many contract terms are undisclosed. Unknown values remain null; optional extensions are not assumed exercised.

See `RUNBOOK.md` for Pages configuration, reviews, source maintenance and recovery.
