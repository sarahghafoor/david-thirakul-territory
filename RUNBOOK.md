# GitHub operations runbook

## Private publication

1. Keep the repository private. GitHub private Pages requires an eligible Enterprise organization configuration; a private personal repository alone is insufficient.
2. Enable GitHub Pages using GitHub Actions in repository Settings → Pages. Configure site visibility as private where the organization’s plan supports it.
3. Confirm `GET /repos/OWNER/REPO/pages` returns `public: false`. The deployment workflow enforces this check before uploading any dashboard artifact. Never remove the check to work around missing private access.
4. Trigger **Publish private GitHub Pages**. Record the actual deployment URL and verify it requires GitHub sign-in and authorized repository access.
5. Run **Validate application**, then trigger both refresh workflows. Check their validated commits and subsequent Pages deployments before considering production refreshes verified.

The repository URL is not a dashboard URL. Until a private Pages deployment succeeds, use the local preview or inspect source/data in GitHub. No external hosting account, application API credentials or frontend tokens are needed.

## Reviews

Open Needs review, inspect the original government notice/PDF and classification evidence, assign a purchase type and specific capabilities, and include/exclude with a rationale. Decisions persist in IndexedDB for the browser and site path. Export a review backup regularly and import it on another device. Reviews never enter GitHub data commits or automation jobs. Clearing browser storage removes them locally.

Stable IDs and migration aliases keep reviews effective after refreshes. Imports validate all decisions before a single transactional write. Invalid imports do not partially modify the review store. Publisher mentions do not change actual suppliers or establish an installed base.

## Procurement maintenance

`scripts/refresh.py` retrieves official CKAN monthly/weekly OCDS releases and discovers NL annual report PDFs. Original awards, revisions, amendments, terms and source URLs remain separate. `scripts/classify.py` contains bilingual capability/purchase rules; `scripts/deduplicate.py` reconciles verified migration copies. `pdfplumber` retains table-cell descriptions, reported suppliers and original PDF/page provenance. Unsupported layouts and erroneous source fields require review.

Buyer identity governs account mapping. MCN includes CSPQ and Infrastructures technologiques Québec. Santé Québec includes explicit CISSS/CIUSSS names and integrated institutions verified against `https://sante.quebec/a-propos/trouver-un-etablissement/`. NL Health Services includes Eastern, Central, Western, Labrador-Grenfell and NLCHI. Provincial departments remain Government of NL. Federal buyers are never assigned by delivery address. New aliases require official evidence.

```sh
.venv/bin/python scripts/refresh.py procurement
.venv/bin/python scripts/refresh.py procurement --incremental
.venv/bin/python scripts/reclassify.py
```

Full backfills periodically catch older revisions. Incremental jobs retain valid history from the latest repository snapshot. Reclassification does not modify browser reviews. Never delete source-backed history to repair a classifier.

## Strategic research and RFXs

`scripts/refresh.py intelligence` checks official sites, budgets, ministry publications, project dashboards and news, verifies existing scored evidence, refreshes CanadaBuys and reports supplemental-source access. Gates are not bypassed, and inaccessible feeds do not mean zero opportunities.

Discoveries await verification in Sources & coverage. To promote a candidate, verify its primary source and record facts, publication date or limitation, stage, value, milestones and evidence strength. Add a separate SAP hypothesis, products, stakeholder roles, conversation and action to `data/verified-signals.json` using a stable initiative ID. Do not use `scripts/seed_verified.py` to overwrite later research; it only reproduces the initial researched set.

Scoring bounds: fit 30, timing 25, funding 20, need 15, source 10. Explain each component. Budget amounts, deficit relief and cost baselines are not SAP revenue. Scores prioritize research, not winning probabilities.

Open RFXs require published open/active status and a future closing timestamp. The official open-only CSV provides status evidence; deadlines are independently checked. Buyer identity must match an account. Broad IT is opt-in; expired, cancelled, closed and unverified notices cannot appear open.

## Renewals and coverage

Published end dates take precedence, then commencement plus disclosed term. A term without commencement may produce a labelled award-date estimate. Complex/fractional terms require verification. Unknown terms produce no date. Optional extensions are never assumed exercised. Advisory, staffing, unclear purchases and amendment disclosures do not create renewal signals. Suggested engagement timing does not imply a competitive tender.

Successful zero-match reads differ from partial, incomplete, unavailable, stale and failed sources. Source-wide and account-scoped counts are labelled. January–February 2021 SEAO coverage, some NL annual reports, gated sources and missing contract fields remain explicit limitations.

## Automated updates and recovery

Schedules target Monday 06:00 and daily 07:30 Eastern, with daylight-saving guards. GitHub may delay starts. `scripts/commit_refresh.py` validates the complete build, stages only the relevant shared datasets, commits, rebases onto current `main` and pushes. Independent jobs update separate files. Pages runs after successful refresh workflows; its privacy gate must pass.

Failed source refreshes retain valid records; invalid checksums/builds are not deployed. Git history preserves earlier datasets and deployments. Correct a failed parser or source, rerun validation and refresh, and redeploy the validated result. Browser-loaded data is checksum-validated; an invalid update preserves previously loaded data in the current session. Do not bypass validation by deleting history or disabling private access.

Run Node tests, Python unittest discovery and `scripts/build.py`. Browser checks exercise all 66 account/tab combinations, the actual Gartner record, IndexedDB persistence, backup/import and responsive layout. Production acceptance additionally needs successful private Pages and refresh run URLs.
