# Krüger family genealogy — notes for Claude

Research into the user's grandfather Reinhold Krueger's line, centred on **Karl Krüger (c. 1830–1899) of Ryszewek**,
Lipno parish, Poland. Two parts: `skanoteka/` (transcribing the Lipno Evangelical-Augsburg parish indexes) and `tree/`
(the family tree, research findings and the interactive atlas). Git repo **Linda1000/genealogy** (public; the user's
mother's GitHub account, the user pushes as collaborator imathews): code and notes only, all data is gitignored
(`.gitignore`). Don't commit data files, and remember everything committed is public.

## Status (2026-11-25)

- **Index transcription 1808–1891 is complete**: 245 catalogs, ~39,400 rows in `skanoteka/transcriptions/index_all.csv`.
  The user chose to stop at 1891; 1892–1923 (96 catalogs) is left, listed in `skanoteka/transcriptions/remaining_catalogs.txt`.
  Full history, batch plan, model bake-off and open items: `skanoteka/RESUME.md`.
- **Karl Krüger research** is written up in `tree/research/karl_kruger_findings.md`; proposed tree changes with sources in
  `tree/research/proposed_additions.csv`. The user's `.ged` has NOT been modified.
- **Krüger Family Atlas** (private artifact): https://claude.ai/artifact/6d64nff8CmP4xtqjNimbGU — source in `tree/viz/`.
  Relationships tab has Close family / Whole tree (generation rows, pan/zoom; layout runs in the browser) plus relation and
  place filters measured from a reference person (default Reinhold). Pedigree collapse is real here (12 of Reinhold's
  ancestors, e.g. Eva Rychert ×3): each person is drawn once, and the kinship calculation lists every line separately.
- **Productionizing the atlas (2026-11-27)**: GitHub Pages site that loads data from the **private** Redivis dataset
  `ianmathews91.genealogy:9xa0` (owner account is ianmathews91, not imathews). Plan, decisions and the later
  "edit from the app / scan inbox" ideas: `tree/PRODUCTION_PLAN.md`. Phase 1 done: people, events, relationships,
  records, places, lipno_index and 44 full scans uploaded to `:next` and verified; **not released**. Phase 2 built:
  `atlas/index.html` loads from Redivis behind a sign-in panel (`atlas/src/source.js`). Phase 3: the whole folder is the
  repo Linda1000/genealogy; `.github/workflows/pages.yml` publishes `atlas/` (index.html, src, basemap, CNAME) to
  https://family.lindakrueger.org/. Owner still has to set Pages source = GitHub Actions + the custom domain, and the
  DNS CNAME `family → linda1000.github.io`. The artifact version in `tree/viz/` is superseded by the site (since 2b step 2 its scans no longer match data.json); change only `atlas/index.html`.
- **All local data is on Redivis too (Phase 2b step 1, 2026-11-27)**: index scans, act scans, manifest, Skanoteka
  file listing, per-catalog transcriptions, research tables, gazetteer, Geneteka sample, GEDCOM, notes and an
  `archive` of working files, in `:next`, every file verified by MD5. Local copies still exist (deleting them is the
  user's call, after release). Step 2 done: the atlas shows the original act scans from `act_scans` (record.scan = path there); `scans` is deleted. Next in 2b: tools read/write via Redivis.

## Key research findings (details and evidence in the findings file)

- Karl's 1858 marriage (Lipno 1858, marriage act 21) says born "w Złotolesie" — no such place. Probably **Złotoria**
  (gmina Lubicz, Prussian side of the 1815–1920 border).
- **Dawid Krüger (c. 1823–1881)** is very probably Karl's brother: his death (1881 death act 92) names parents
  **Michael Krüger & Anna née Schwanke** and birthplace Złotoria in Prussia; Karl reported the death. Still an inference:
  no record seen names Karl's own parents. Next records to find: Karl's baptism near Złotoria; his first marriage to
  Anna Ott(o) (not in the Lipno index or Geneteka).
- Karl & Ewa née Lemke had 10 children (births read from the acts); Ewa died **29 Jan 1880** (tree wrongly says 1894).
  Karl was born about 1830, not 1832.

## Layout

```
skanoteka/
  data/id1196/<unit>/kt<N>_<catalog>/Sk*.jpg    index scans (1,365); acts/ holds individual act scans fetched later
  data/id1196/_cache/                           cached Skanoteka catalog pages (file lists for every unit/catalog)
  transcriptions/SPEC.md                         transcription rules (Polish + Cyrillic) — subagents must follow it
  transcriptions/raw/<unit>_kt<N>.csv            one CSV per catalog: the source of truth
  transcriptions/index_all.csv                   merged output (rebuild, don't edit)
  geneteka/sample_1808-1830.csv                  Geneteka records used for validation
tree/
  kruger24Nov.ged                                copy of the user's Gramps export (original is on their Desktop)
  research/                                      findings, proposed additions, person↔record links, tree validation
  places/gazetteer.csv                           45 places with lat/lon (OSM Nominatim), historic names, role
  viz/krueger-family-atlas.html (+ data.json, forest.json, water.json, scans/)   the atlas
atlas/                                           the production app (Node; becomes the GitHub repo)
  index.html, basemap/, src/source.js            the page; data from Redivis (?version=next, ?source=local)
  src/data-model.js                              data.json ⇄ flat Redivis tables (Node + browser)
  scripts/sync-redivis.mjs, verify-redivis.mjs   upload to <dataset>:next / read back and compare
```

Catalog numbers (`kt`) are per unit, not fixed types: usually kt1 births, kt2 marriages, kt3 deaths, but 1808–1823 units
(`1809a`, `1816b`…) differ. Use the catalog name (urodzenia / malzenstwa / zgony / zapowiedzi).

## Commands (python3 -I; stdlib only)

- Download index scans: `skanoteka/tools/download_indexes.py --out data` (resumable; robots.txt asks 60 s between
  page requests — the default)
- Fetch individual act scans: `skanoteka/tools/fetch_act.py <year> <kt> --list` / `<year> <kt> <file.jpg>`
- Rebuild the merged index + Geneteka check: `skanoteka/tools/merge_and_compare.py` (also links Cyrillic surnames to
  pre-1868 spellings via `link_cyrillic.py`)
- Per-catalog act-number gaps/duplicates, missing first pages: `skanoteka/tools/check_consistency.py --from <year>`
- Tree checks: `tree/tools/validate_tree.py tree/kruger24Nov.ged skanoteka/transcriptions/index_all.csv out.md`
- Rebuild atlas data (people, places, record links, scan copies): `cd tree && python3 tools/build_viz_data.py`
- Tree with the proposals merged in: `cd tree && python3 tools/make_gedcom.py` → `kruger24Nov_with_additions.ged`
  (new records @IKR###@/@FKR###@, citations to @S0129@ with act + Skanoteka link, QUAY 3 = act read, 1 = index only)
- Run the atlas locally: `cd tree/viz && python3 -m http.server 8765` → http://localhost:8765/krueger-family-atlas.html
  (it fetches data files, so `file://` won't work). Republish to the same artifact URL after changes.
- Production app locally: `cd atlas && npm run dev` → http://localhost:8766/ (preview config `atlas`). Test signed-in Redivis loading in the user's Chrome (Claude in Chrome): passkey
  sign-in doesn't work in the built-in browser pane, and the pane blocks popups Claude opens.
- Redivis (Node ≥ 22, in `atlas/`): `npm run data:check` (build + check, no upload), `npm run data:upload` (to `:next`,
  replaces tables, adds new scans only; never releases), `npm run data:verify [next|current]`. Run
  `build_viz_data.py` first. First run signs in through the browser (cached in `~/.redivis`); the dataset is private,
  so a wrong account shows up as "Not found" — the upload prints which account it is using. Release on Redivis only
  with the user's OK. Source data: `npm run sources:check | sources:upload | sources:verify` (file tables append and
  skip paths already there; verify compares every file's MD5 with Redivis's `md5_hash`).

## Conventions and lessons

- **Surnames are kept both as written and normalised** (user's choice). Cyrillic (1868+) goes in `_as_written`; `_norm`
  is a literal Polish-spelling transliteration (Г→G); `link_cyrillic.py` later maps to the family's pre-1868 spelling.
- **Subagents for transcription**: model Opus at normal effort (user's choice after a bake-off; Haiku is unusable, Sonnet
  misreads more surnames). Brief them with SPEC.md, full-resolution crops, act-number check, write only new files to
  `raw/`, and **no subagents/forks of their own** (one fork-happy agent burned ~14% of the 5-hour limit in minutes).
- **Usage**: the account has extra usage enabled, so hitting the 5-hour limit bills instead of stopping. Check usage
  (`get_usage`) whenever a subagent finishes; run ~4 transcription subagents at a time, not 8 (8 used ~40% in 25 min).
  Stop launching at ~85%, stop running agents at ~95% (stop earlier if it's climbing fast).
- **Geneteka** (geneteka.genealodzy.pl) blocks bulk export: `api/getAct.php` returns random subsets outside its own page.
  Use the normal search page (50 rows/page) for samples only. Its Lipno (ewang) coverage ends in 1830, and its links to
  Skanoteka books are sometimes off by one book. Lipno ev. register ids: births 13111, marriages 7364, deaths 13112, region 02kp.
- **Skanoteka scans**: a catalog's first index page can hide inside the last act scan (1864 deaths); check that running
  numbers start at 1. Act files are named by act number or range (`021.jpg`, `041-042.jpg`).
- Python on this Mac lacks CA certificates; scripts fall back to `/etc/ssl/cert.pem`.
- The artifact viewer blocks external tiles/images, so the basemap is our own simplified OSM data (`tools/simplify_osm.py`)
  published beside the page; borders and German place names per era are simplified, hand-coded in the page.
