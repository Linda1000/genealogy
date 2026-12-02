# Krüger family genealogy — notes for Claude

Research into the user's grandfather Reinhold Krueger's line, centred on **Karl Krüger (c. 1830–1899) of Ryszewek**,
Lipno parish, Poland. Two parts: `skanoteka/` (transcribing the Lipno Evangelical-Augsburg parish indexes) and `tree/`
(the family tree, research findings and the interactive atlas). Git repo **Linda1000/genealogy** (public; the user's
mother's GitHub account, the user pushes as Linda1000 via the `gh` login on this Mac): code and notes only, all data is gitignored
(`.gitignore`). Don't commit data files, and remember everything committed is public.

## Status (2026-12-01)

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
  records, places, lipno_index and 44 full scans uploaded and verified; **released as v1.0 on 2026-11-29** (later uploads go to a new `next`). Phase 2 built:
  `atlas/index.html` loads from Redivis behind a sign-in panel (`atlas/src/source.js`). Phase 3: the whole folder is the
  repo Linda1000/genealogy; `.github/workflows/pages.yml` publishes `atlas/` (index.html, src, basemap, CNAME) to
  https://family.lindakrueger.org/. Owner still has to set Pages source = GitHub Actions + the custom domain, and the
  DNS CNAME `family → linda1000.github.io`. The artifact version in `tree/viz/` is superseded by the site (since 2b step 2 its scans no longer match data.json); change only `atlas/index.html`.
- **All local data is on Redivis too (Phase 2b step 1, 2026-11-27)**: index scans, act scans, manifest, Skanoteka
  file listing, per-catalog transcriptions, research tables, gazetteer, Geneteka sample, GEDCOM, notes and an
  `archive` of working files, in `:next`, every file verified by MD5. Local copies still exist (deleting them is the
  user's call, after release). Step 2 done: the atlas shows the original act scans from `act_scans` (record.scan = path there); `scans` is deleted. Step 3 done: tools work on `.data/` (pull/push, see Commands). The dataset's documentation comes from `docs/redivis/` (`npm run docs:push`); keep its status.md current. Left: sharing the dataset with family, and deleting the old local copies (user's call, after a backup).
- **New act records (2026-11-29, 2026-12-01)**: acts the user sends (or we fetch) are read, stored under their
  Skanoteka names in `act_scans` (fetch the full-size original with `fetch_act.py`; the user's files may be low-res
  webp), added as `person_records` rows and `proposed_additions` rows, applied to tree people in `build_viz_data.py`
  and `make_gedcom.py` (one dated block each), written up in a new `tree/research/*_findings.md` (copied to
  `.data/tree/research/` for the `notes` table), then `data:push`. Dec 1: ten acts 1818–1887, **released as v2.0**
  (checked against the local data). Notes: `rychert_dawid_findings.md`, `lemke_schwenk_findings.md`.

## Key research findings (details and evidence in the findings file)

- Karl's 1858 marriage (Lipno 1858, marriage act 21) says born "w Złotolesie" — no such place. Probably **Złotoria**
  (gmina Lubicz, Prussian side of the 1815–1920 border).
- **Dawid Krüger (c. 1823–1881)** is very probably Karl's brother: his death (1881 death act 92) names parents
  **Michael Krüger & Anna née Schwanke** and birthplace Złotoria in Prussia; Karl reported the death. Still an inference:
  no record seen names Karl's own parents. Next records to find: Karl's baptism near Złotoria; his first marriage to
  Anna Ott(o) (not in the Lipno index or Geneteka).
- Karl & Ewa née Lemke had 10 children (births read from the acts); Ewa died **29 Jan 1880** (tree wrongly says 1894).
  Karl was born about 1830, not 1832.
- **Dawid's children rechecked (Dec 1)**: his son Karl who died 4 Sep 1887 "aged 16½" (1887 death act 96) is Karol
  Wilhelm, b. 18 Nov 1869, the act's age being ~1¼ years short (no other Karl of Dawid's; Emilia b. Sep 1871).
  Emilia Otylia (not Ofelia) died 18 Nov 1872 (1872 death act 289).
- **Rychert line**: Jan Lemke & Ewa Rychert married 3 Nov 1818 (1818b marriage act 13); her father Samuel Rychert died
  17 Feb 1839 at Budy Witkowo, aged 68; her mother Eleonora née **Klejer** (tree "Kleym", not Klein) died 22 Feb 1848
  at Ryszewek, aged 72.
- **Lemke/Krause/Schwenk**: Krystyan Germann (Ewa's first husband) died 29 May 1857, leaving one child; Leopoldine
  Lemke b. 21 Aug 1853 (not 1854), married Karl Krause 25 Nov 1873, her father Michael Lemke already dead; Gustav
  Schwenk's 1873 marriage act calls both parents "the late", conflicting with the tree's death of Gottlieb Schwenk in 1887.

## Layout

The repository (GitHub Linda1000/genealogy) holds **code and notes only**. All data lives on Redivis
(`ianmathews91.genealogy:9xa0`); the tools work on a local working copy in **`.data/`** (gitignored; or
`$GENEALOGY_DATA`) laid out like the old folders. `npm --prefix atlas run data:pull` fills it, `data:push` sends
changes back to the `next` version. The old local copies at the repo root (`skanoteka/data/`, `skanoteka/transcriptions/raw/`,
`tree/*.ged`, …) still exist until the user deletes them; tools no longer read them.

```
.data/                                            working copy of the Redivis data (pull/push; never committed)
  skanoteka/data/id1196/<unit>/kt<N>_<catalog>/Sk*.jpg   index scans (table index_scans; pull with `data:pull -- scans <prefix>`)
  skanoteka/data/id1196/…/acts/*.jpg              act scans (act_scans; pulled by default)
  skanoteka/data/id1196/_cache/, manifest.csv     Skanoteka listing pages (archive) and index_scan_manifest
  skanoteka/transcriptions/raw/<unit>_kt<N>.csv   one CSV per catalog = index_transcriptions (the source of truth)
  skanoteka/transcriptions/index_all.csv          merged output = lipno_index (rebuild, don't edit)
  skanoteka/geneteka/sample_1808-1830.csv         geneteka_sample
  tree/kruger24Nov*.ged                           gedcom
  tree/research/*.csv, tree/places/gazetteer.csv  research tables, gazetteer (+ archive: geocoding intermediates)
  tree/viz/data.json                              atlas data, built by build_viz_data.py
skanoteka/tools/, skanoteka/transcriptions/SPEC.md   transcription tools and rules — subagents must follow SPEC.md
tree/tools/, tree/research/*.md                   tree tools; research write-ups (also in the notes table)
atlas/                                            the site (index.html, src/, basemap/) and the Redivis scripts (scripts/)
```

Catalog numbers (`kt`) are per unit, not fixed types: usually kt1 births, kt2 marriages, kt3 deaths, but 1808–1823 units
(`1809a`, `1816b`…) differ. Use the catalog name (urodzenia / malzenstwa / zgony / zapowiedzi).

## Commands

Python tools: `python3 -I`, stdlib only; they read and write under `.data/` (env `GENEALOGY_DATA` overrides). Node
scripts: Node ≥ 22, run in `atlas/` (`npm --prefix atlas run …` from the root).

- **Get the data**: `npm run data:pull` (tables, GEDCOM, act scans, listing cache; ~100 MB, files already up to date
  are skipped); `-- scans 1870 1871/kt1_urodzenia` for index scans; `-- archive <prefix>`; `-- all`;
  `--version current` for the release. Tables are overwritten: push local changes first.
- **Send changes back**: `npm run data:push` = `upload-sources.mjs` (CSV tables replaced, new files added; skips
  anything not in `.data`; refuses to shrink a table unless `--allow-shrink`; files already on Redivis are never
  replaced) + `sync-redivis.mjs` (atlas tables from `tree/viz/data.json`). Checks: `npm run sources:check`,
  `data:check`; afterwards `sources:verify` (row counts, MD5 of every local file) and `data:verify [next|current]`.
  Never releases; release only with the user's OK. The scripts sign in as krueger_linda, which can edit but **not
  release** through the API (403); the user releases on the Redivis site themself (no need for ianmathews91). Check a release with
  `data:verify -- current` and `sources:verify -- --version current`.
- Download index scans: `skanoteka/tools/download_indexes.py --out .data/skanoteka/data` (resumable; robots.txt asks
  60 s between page requests — the default), then `data:push`
- Fetch individual act scans: `skanoteka/tools/fetch_act.py <year> <kt> --list` / `<year> <kt> <file.jpg>` (into
  `.data`), then `data:push`
- Rebuild the merged index + Geneteka check: `skanoteka/tools/merge_and_compare.py` (also links Cyrillic surnames to
  pre-1868 spellings via `link_cyrillic.py`)
- Per-catalog act-number gaps/duplicates, missing first pages: `skanoteka/tools/check_consistency.py --from <year>`
- Tree checks: `tree/tools/validate_tree.py .data/tree/kruger24Nov.ged .data/skanoteka/transcriptions/index_all.csv out.md`
- Rebuild atlas data (people, places, record links): `python3 -I tree/tools/build_viz_data.py` → `.data/tree/viz/data.json`;
  `record.scan` is the act scan's path in act_scans
- Tree with the proposals merged in: `python3 -I tree/tools/make_gedcom.py` → `.data/tree/kruger24Nov_with_additions.ged`
  (new records @IKR###@/@FKR###@, citations to @S0129@ with act + Skanoteka link, QUAY 3 = act read, 1 = index only)
- Site locally: `npm run dev` → http://localhost:8766/ (preview config `atlas`; `?source=local` reads `.data`). Test
  signed-in Redivis loading in the user's Chrome (Claude in Chrome): passkey sign-in doesn't work in the built-in
  browser pane, and the pane blocks popups Claude opens.
- Redivis sign-in for scripts: first run opens the browser (cached in `~/.redivis`; currently krueger_linda). The dataset
  is private, so a wrong account shows up as "Not found"; the scripts print which account they use.
- Publish the site: commit and push to `main`; `.github/workflows/pages.yml` deploys `atlas/` (~30 s).
- Dataset documentation on Redivis: edit `docs/redivis/*` (abstract, methodology, usage, contents, status), then
  `npm run docs:check` / `docs:push` (wrapped lines are joined; Redivis shows every newline as a break).

## Conventions and lessons

- **Surnames are kept both as written and normalised** (user's choice). Cyrillic (1868+) goes in `_as_written`; `_norm`
  is a literal Polish-spelling transliteration (Г→G); `link_cyrillic.py` later maps to the family's pre-1868 spelling.
- **Subagents for transcription**: model Opus at normal effort (user's choice after a bake-off; Haiku is unusable, Sonnet
  misreads more surnames). Pull the catalog's scans first (`data:pull -- scans <unit>`), brief them with SPEC.md,
  full-resolution crops, act-number check, write only new files to `.data/skanoteka/transcriptions/raw/` (then
  `data:push`), and **no subagents/forks of their own** (one fork-happy agent burned ~14% of the 5-hour limit in minutes).
- **Usage**: the account has extra usage enabled, so hitting the 5-hour limit bills instead of stopping. Check usage
  (`get_usage`) whenever a subagent finishes; run ~4 transcription subagents at a time, not 8 (8 used ~40% in 25 min).
  Stop launching at ~85%, stop running agents at ~95% (stop earlier if it's climbing fast).
- **Geneteka** (geneteka.genealodzy.pl) blocks bulk export: `api/getAct.php` returns random subsets outside its own page.
  Use the normal search page (50 rows/page) for samples only. Its Lipno (ewang) coverage ends in 1830, and its links to
  Skanoteka books are sometimes off by one book. Lipno ev. register ids: births 13111, marriages 7364, deaths 13112, region 02kp.
- **Skanoteka scans**: a catalog's first index page can hide inside the last act scan (1864 deaths); check that running
  numbers start at 1. Act files are named by act number or range (`021.jpg`, `041-042.jpg`).
- Python on this Mac lacks CA certificates; scripts fall back to `/etc/ssl/cert.pem`.
- **Redivis quirks**: uploads to the same draft version add up ("replace" only replaces the previous version's data),
  so each table keeps exactly one upload named `<table>.csv` (upload-sources removes others). A file already in a file table
  can't be replaced: a changed file (e.g. `kruger24Nov_with_additions.ged`) means deleting that table in `next` and
  pushing again, only with the user's OK (done for `gedcom` on Dec 1; its id is now `gedcom:xvkv`). Setting
  `uploadMergeStrategy` on an existing file table returns HTTP 500. Row order isn't kept, hence `source_row`. Each
  file has a base64 `md5_hash`. Reference tables by id in the page (`people:r0pc`, `act_scans:mmn4`, …).
- The artifact viewer blocks external tiles/images, so the basemap is our own simplified OSM data (`tools/simplify_osm.py`)
  published beside the page; borders and German place names per era are simplified, hand-coded in the page.
