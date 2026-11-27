# Krüger Family Atlas on GitHub Pages + Redivis: plan

Status, 2026-11-27: **Phase 1 is done** (data uploaded to the unreleased `next` version and verified). Not released.
**Phase 2 is done** (`atlas/index.html` loads from Redivis behind sign-in), tested signed in, in Chrome.
Phase 3 not started.

Goal: the atlas runs as a static site on GitHub Pages. The family data is not in the repo: the page loads it at
runtime from the private Redivis dataset `ianmathews91.genealogy:9xa0` using redivis-js, and visitors sign in to
Redivis to see it.

## Decisions (2026-11-27)

- Dataset stays **private**: visitors sign in with a Redivis account the dataset is shared with.
- **Full scans** are stored on Redivis.
- The 24 **proposed people** are included (the page labels them and has a toggle).
- The **Lipno index** (39,377 rows) is included as `lipno_index`.
- GitHub repo: the user will follow up (name, owner, visibility still open).
- Later, not now: uploading new data from the app, and bringing in new scans held for pre-processing.

## The app: `Genealogy/atlas/`

A Node project (`package.json`, redivis-js 0.4.2 pinned, Node ≥ 22) that will become the GitHub repo.

```
atlas/
  package.json            npm run data:check | data:upload | data:verify
  src/data-model.js       nested {people, places} ⇄ flat tables; runs in Node and the browser
  scripts/lib.mjs         dataset reference, source paths, CSV parser, data comparison
  scripts/sync-redivis.mjs    check, then upload to <dataset>:next (never releases)
  scripts/verify-redivis.mjs  read back from Redivis, rebuild, compare with data.json
  build/                  (ignored) the tables as .jsonl, written by data:check
```

Sources stay in the research folders (`tree/viz/data.json`, `tree/viz/scans/`,
`skanoteka/transcriptions/index_all.csv`); env vars `ATLAS_DATA_JSON`, `ATLAS_SCANS_DIR`, `ATLAS_INDEX_CSV`,
`ATLAS_DATASET` override them. The scripts sign in through the browser (cached in `~/.redivis`, account
**ianmathews91**).

Update loop after research changes: `cd tree && python3 tools/build_viz_data.py` → `cd atlas && npm run data:upload`
→ `npm run data:verify` → review and release on Redivis.

## Phase 1: data in Redivis (done)

| Table | Rows | Key | Notes |
|---|---|---|---|
| `people` | 165 | `person_id` | GEDCOM xref for tree people, P1… for proposed |
| `events` | 408 | `event_id` = `person_id#seq` | `date` kept as written (`ABT 1640`) |
| `relationships` | 252 | (`kind`, `person_id`, `related_id`) | `parent` rows (seq = parent order), one `spouse` row per couple; children derived |
| `records` | 59 | `record_id` = `person_id#seq` | `scan_file` → `scans` |
| `places` | 33 | `place_key` | lat/lon, historic names |
| `lipno_index` | 39,377 | (`unit`, `kt`, `row`) | the index transcription as is |
| `scans` (files) | 44 files, 33 MB | file name | full act scans, `<unit>_kt<N>_<act>.jpg` |

Every table and variable has a description. Column types came out as intended (ids/dates/units as strings, years and
act numbers as integers, `near`/`proposed` as booleans). Tabular tables use upload merge strategy **replace** (each
upload replaces the table in the next version); `scans` uses **append** and the script skips files already present.

Verified: row counts match, the five people tables rebuild `data.json` exactly (children/spouse order aside), all
44 referenced scans are present, and a downloaded scan is byte-identical to the local copy.

Still to do on Redivis (the user's call): look over the tables, write the dataset overview, **release v1.0**, and
share the dataset with the family members who should see the atlas. People it's shared with can only read released
versions, so the release is needed before anyone else can use the site.

## Phase 2: the page reads from Redivis (built)

What was built:
- `atlas/index.html` (copied from `tree/viz/krueger-family-atlas.html`, which stays as the artifact version) with the
  basemap in `atlas/basemap/`. The script is a module that imports `src/source.js`.
- `src/source.js`: the Redivis source (default) loads redivis-js 0.4.2 from jsDelivr, reads the five tables with
  `toRowsArray()` and rebuilds the page data with `fromTables()`; scans come from the `scans` file table as blob
  URLs, fetched only when a person's records are shown, cached per file. `?version=next` previews unreleased data
  (editors only); `?source=local` reads `local/data.json` and `local/scans/`.
- Sign-in: the page opens on a "Sign in with Redivis" panel; the views stay hidden until the data has loaded. The
  login lasts for the tab (sessionStorage), so a reload loads straight away. "Sign out" in the header. Errors
  (no access / no release yet / network) are explained in the panel with a button to try again.
- `npm run dev` (`scripts/dev-server.mjs`) serves the app on port 8766 and maps `/local/` to `tree/viz/`. The preview
  config is `atlas-app` in the root `.claude/launch.json`.
- Tables are read by their Redivis reference ids (`people:r0pc`, `events:9k1r`, `relationships:wgvg`, `records:asph`,
  `places:jz3v`, `scans:ffy2`), so renaming a table won't break the page.
- Tested: offline mode (map, timeline, family chart, thumbnails, scan viewer, no console errors). Redivis mode in
  the user's Chrome, signed in as ianmathews91 against `?version=next`: all 165 people load, the map and whole tree
  draw, Karl Krüger's 3 scans load as thumbnails and in the viewer, a reload stays signed in and loads straight away,
  console clean. Sign-in does not work in Claude's built-in browser pane (passkeys); use Chrome.

Original notes:
- Move the page into `atlas/` as `index.html`, with the basemap (`forest.json`, `water.json`) under `basemap/`.
  The basemap is public OSM-derived scenery, not family data, so it stays static in the repo and draws before sign-in.
- Import redivis-js as an ES module from jsDelivr, pinned (`https://cdn.jsdelivr.net/npm/redivis@0.4.2/+esm`), and
  import `src/data-model.js` directly; no build step.
- Private data means a **sign-in step**: show the basemap and a "Sign in with Redivis" button; its click handler
  calls `redivis.authorize()` (so the popup isn't blocked), then loads the five tables with `toRowsArray()` in
  parallel and calls `fromTables()` → `init()`. Signed-in state lasts for the tab; add a sign-out link
  (`redivis.deauthorize()`). Clear messages for "not signed in", "no access to this dataset", and network errors.
- Scans: `table.file(name)` → `stream()` → blob → object URL, cached per file. Load a record's scan only when its
  row is visible or opened. The list thumbnails currently load full ~750 KB scans; if that is slow over the API,
  add a `scan_thumbs` file table (480 px copies made with `sips`).
- The page reads the **current release** (`ianmathews91.genealogy:9xa0`), so data updates don't need a redeploy.
  `?version=next` lets the owner preview unreleased data.
- Keep `?source=local` reading `data.json` and `scans/` for offline work; those files are not in the repo.
- Test locally (`python3 -m http.server`) signed in as the owner and as a second account it's shared with.

## Phase 2b: all data on Redivis, the whole folder becomes the repo (step 1 done 2026-11-27)

The user wants every data file on Redivis and the whole `Genealogy/` folder to be a code-only repository, so that
new files are uploaded to Redivis and processed from there instead of being kept locally.

### What is local today (and where it would go)

| Local data | Size | On Redivis now? | Goes to |
|---|---|---|---|
| Index page scans, `skanoteka/data/id1196/<unit>/kt<N>_<catalog>/Sk*.jpg` (1,367 files) | ~1.1 GB | no | file table `index_scans`, paths kept (`1858/kt2_malzenstwa/SkM.jpg`) |
| Their manifest (`manifest.csv`: unit, catalog, Skanoteka URLs, bytes) | 1,367 rows | no | table `index_scan_manifest` (joins `index_scans` on path) |
| Act scans, `…/acts/*.jpg` (99 files) | 77 MB | 44 of them, renamed, in `scans` | file table `act_scans`, paths kept; `records.scan_file` points there, `scans` is dropped |
| Skanoteka listing-page cache, `_cache/*.html` (388) | 16 MB | no | parsed into table `skanoteka_catalog_files` (unit, kt, catalog, file, viewer URL), which is what `fetch_act.py` and `download_indexes.py` use it for |
| Per-catalog transcriptions, `transcriptions/raw/*.csv` (245) | 5.5 MB | merged only (`lipno_index`) | table `index_transcriptions` (all raw rows + `source_catalog`) = what transcribers write; `lipno_index` stays the merged/linked table built from it |
| Index transcription side work: `validation_1808-1830.csv`, `index_1810*.csv`, `alt_versions/`, `bakeoff/`, `partial_drafts/`, `remaining_catalogs.txt` | ~0.7 MB | no | file table `archive` (paths kept) |
| Geneteka samples (`skanoteka/geneteka/*.csv`) | 560 rows | no | table `geneteka_sample` (+ the two 1810–11 files in `archive`) |
| Research tables: `proposed_additions`, `person_records`, `kruger_births_1858_1880_acts`, `…_candidates` | ~230 rows | derived into the atlas tables only | tables of the same names |
| Gazetteer (`places/gazetteer.csv`) + geocoding intermediates | 45 rows | derived into `places` | table `gazetteer`; intermediates and Nominatim caches to `archive` |
| GEDCOM: `kruger24Nov.ged`, `…_with_additions.ged` | 2.2 MB | no | file table `gedcom` |
| Research notes: `karl_kruger_findings.md`, `tree_validation.md` | 80 KB | no | file table `notes` (and the findings summarised in the dataset's overview) |
| OSM basemap source (`viz/basemap_src`) | 70 MB | no | `archive` (it's re-downloadable, but kept so `simplify_osm.py` can rerun) |
| `lipno-genealogy-conversation.pdf` | 1 MB | no | `archive` |
| Derived copies: `tree/viz/data.json`, `tree/viz/scans/`, `index_all.csv`, `atlas/build/` | — | — | not stored; rebuilt from Redivis tables |
| Logs, `.DS_Store`, `__pycache__` | — | — | dropped |

Everything goes into the one dataset (`ianmathews91.genealogy`). Released versions only store changed tables, so
one dataset is simpler than splitting "sources" from "family tree".

### The repository

The whole `Genealogy/` folder becomes the repo: `atlas/` (site), `skanoteka/tools`, `tree/tools`, `SPEC.md`,
`RESUME.md`, `CLAUDE.md`, the plan. A `.gitignore` keeps every data path out (`skanoteka/data/`, `*.jpg`, `*.ged`,
`*.csv` outside fixtures, `tree/viz/`, `.cache/`). GitHub Pages publishes only `atlas/` through a small Actions
workflow. If the repo is public, note that CLAUDE.md and RESUME.md describe the research (names, findings); move
those summaries into the Redivis overview if that matters.

### How tools work afterwards: Redivis is the source, `.cache/` is scratch

- A small shared module per language (`tools/redivis_io.py` using the `redivis` Python package in a venv, and the
  existing Node scripts) with `pull(table)` → local CSV/rows, `pull_files(table, paths)` → `.cache/…`, and
  `push(table, rows)` / `push_files(...)` to the `next` version.
- Each tool reads its inputs from Redivis instead of fixed paths, e.g. `build_viz_data.py` pulls `gazetteer`,
  `proposed_additions`, `person_records`, `lipno_index` and the GEDCOM; `merge_and_compare.py` pulls
  `index_transcriptions` and pushes `lipno_index`; `validate_tree.py` pulls the GEDCOM and `lipno_index`.
- Transcription subagents still need images on disk to read them: they get them via `pull_files` into `.cache/`
  (deleted when done), and write their CSV rows with `push` instead of into `raw/`.
- New downloads (`download_indexes.py`, `fetch_act.py`) stream straight to the file tables and add manifest rows,
  instead of writing under `skanoteka/data/`.
- Later, heavier processing can run in a Redivis workflow/notebook next to the data instead of locally.

### Order

1. **Upload everything** above to `next` — **done 2026-11-27** with `atlas/scripts/upload-sources.mjs`
   (`npm run sources:check | sources:upload | sources:verify`). New tables: `index_scan_manifest` (1,367),
   `skanoteka_catalog_files` (28,462: 138 units, 359 catalogs; counts match Skanoteka's per unit and every downloaded
   scan is listed; built by `skanoteka/tools/catalog_listing.py`), `index_transcriptions` (39,377 from 245 catalogs),
   `geneteka_sample` (502), `proposed_additions` (30), `person_records` (59), `kruger_births_1858_1880_acts` (70),
   `kruger_births_1858_1880_candidates` (70), `gazetteer` (45). File tables: `index_scans` (1,370 files, 1.15 GB,
   incl. `1864/kt3_zgony/extra/`), `act_scans` (99, 81 MB), `gedcom` (2), `notes` (2), `archive` (453, 90 MB).
   Verified: every row count matches, and every one of the 1,926 files matches its local copy by MD5 (Redivis keeps a
   base64 MD5 per file). Table *contents* were checked by row count only. `scans` (the 44 renamed copies) is still
   there until step 2. Nothing local was deleted.
2. **Point the atlas at `act_scans`** and drop `scans` — **done 2026-11-27**. `records.scan_file` (and `record.scan`
   in the page) is now the act scan's path in `act_scans` (`1858/kt2_malzenstwa/acts/021.jpg`); `build_viz_data.py`
   no longer makes the 2600 px q70 copies (the originals are 3517×5014 and only ~10% bigger). The page reads
   `act_scans:mmn4`; `?source=local` serves `<data>/skanoteka/data/id1196/<path>`. `scans` was deleted from `next`
   after checking the records' 44 scans are in `act_scans`. Verified: `data:verify` matches, a scan fetched by path
   is byte-identical, offline mode shows the originals. The artifact copy in `tree/viz/` still expects
   `scans/<flat name>`, so its scans no longer load with the new data.json: it is superseded by the site.
3. **Rewrite the tools** to pull/push through Redivis — **done 2026-11-27**, more simply than planned: the Python
   tools keep their code and read/write a local working copy `.data/` (gitignored; `$GENEALOGY_DATA` overrides) laid
   out like the old folders (`ROOT` in each tool). `atlas/scripts/layout.mjs` maps tables ⇄ paths;
   `npm run data:pull` (`pull-data.mjs`) fills `.data` (tables, GEDCOM, act scans, listing cache; `-- scans <prefix>`,
   `-- archive`, `-- all`), `npm run data:push` = `upload-sources.mjs` + `sync-redivis.mjs`. Safety: tables whose
   file isn't in `.data` are skipped; a table isn't shrunk without `--allow-shrink`; one upload per table (uploads in
   one draft version add up — this doubled two tables once, which the shrink guard caught and the cleanup fixed);
   `source_row`/`source_catalog` keep row order. Verified: a fresh pull is byte-identical for 732 files and
   content-identical for the other 19 (LF vs CRLF; `index_all.csv` row order); `merge_and_compare.py` on `.data`
   rebuilds `index_all.csv` and the validation file byte-identical; `build_viz_data.py` on `.data` rebuilds an
   identical `data.json`; `sources:verify` on `.data` passes; offline preview from `.data` works.
   Also: the dataset's abstract, Methodology (+ Status and next steps) and Usage (+ Contents) are written from
   `docs/redivis/` by `npm run docs:push` (the API can't write custom documentation sections).
4. **Release** v1.0 (user's call), then **delete the local data** (user's call, after a final verify against the
   release; a local zip or Time Machine backup first is sensible).
5. **Repo + Pages** (Phase 3).

## Phase 3: GitHub repo + Pages

Decided 2026-11-27: the site is **https://family.lindakrueger.org/** (the user's mother owns lindakrueger.org; the
rest of the domain is left alone). The **whole `Genealogy/` folder is the repo**, `Linda1000/genealogy` on her
GitHub account (public; the user accepted that the code, CLAUDE.md, RESUME.md and research notes are public). The
user pushes as collaborator `imathews` (commits use the GitHub noreply address).

- `.gitignore` keeps all data out: scans/images/PDFs, `*.ged`, every CSV (except test fixtures), `skanoteka/data/`,
  `skanoteka/geneteka/`, `skanoteka/transcriptions/*` except SPEC.md, `tree/places/`, `tree/viz/*` except the
  artifact page, logs, caches, `node_modules/`, `atlas/build/`. 41 files, ~0.8 MB.
- `.github/workflows/pages.yml` publishes only the site (`atlas/index.html`, `src/`, `basemap/`, `CNAME`) on pushes
  to `main` that touch `atlas/`, or by hand (workflow_dispatch).

Steps (owner = linda1000 unless noted):
1. Commit and push (done by Claude once `gh auth login` is done as imathews).
2. (done) Empty public repo `Linda1000/genealogy`, imathews has push access.
3. —
4. Settings → Pages → Build and deployment → Source: **GitHub Actions**; Custom domain: `family.lindakrueger.org`.
   Then re-run the "Deploy atlas to GitHub Pages" workflow (Actions tab → Run workflow) if the first run failed
   because Pages wasn't on yet. Only the owner can change Pages settings on a personal-account repo.
5. Account Settings → Pages → Verified domains: add `lindakrueger.org`, put the TXT record GitHub shows
   (`_github-pages-challenge-linda1000.lindakrueger.org`) at the registrar, verify. Covers all subdomains and stops
   anyone else's repo claiming them.
6. DNS at the registrar: `CNAME family → linda1000.github.io`. Nothing else on the domain changes.
7. When the DNS check passes and the certificate is issued, tick "Enforce HTTPS".
8. Redivis (ianmathews91): release v1.0; share the dataset (data access) with each family member's Redivis account.
9. Test https://family.lindakrueger.org/ in Chrome: sign in, people and scans load.

## Later: editing from the app and a scan inbox (not now)

What the dataset layout already allows:
- Stable keys on every row, so an editor can update a person, event or record in place.
- redivis-js can write from the browser (`table.upload().create(rows)`, `table.addFiles({ files })`) for users with
  edit access, into the `next` version, followed by a release. An "edit mode" in the page would: sign in with edit
  scope → change rows → upload the changed tables to `next` → show a diff → release.
- New scans: a separate file table `scan_inbox` for raw uploads awaiting processing (transcription, cropping,
  linking to people). Processing moves a file into `scans` and adds `records` rows; `scans` already appends.

Open questions for then:
- **Source of truth.** Today the tables are generated from the Gramps `.ged` plus `research/proposed_additions.csv`.
  Once edits happen in the app, Redivis becomes the source, and `build_viz_data.py` must stop overwriting it
  (e.g. import from Gramps only for new people, or export Redivis back to GEDCOM).
- **Marriages** are stored once per spouse in `events`; an editor would be simpler with a `families` table
  (couple, marriage date/place) as in GEDCOM.
- **Index ids**: `lipno_index` has no single id column; add `index_id` (`unit-kt-row`) if records start linking to it.
