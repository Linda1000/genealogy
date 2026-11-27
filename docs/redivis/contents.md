## Atlas

| Table | Rows | What it is |
|---|---|---|
| `people` | 165 | everyone in the atlas: 141 from the family tree (`status` tree) and 24 research proposals (`proposed`) |
| `events` | 408 | births, marriages, deaths, residences, burials; `date` as written (e.g. `ABT 1640`) |
| `relationships` | 252 | parent links (`kind` parent: `related_id` is a parent of `person_id`) and one row per couple (`spouse`) |
| `records` | 59 | parish acts linked to people, with Skanoteka links and the act scan (`scan_file`) |
| `places` | 33 | places on the map with coordinates and historic names |

## Lipno parish index

| Table | Rows | What it is |
|---|---|---|
| `lipno_index` | 39,377 | every index entry 1808–1891 (births, marriages, deaths, banns), names as written and normalised |
| `index_transcriptions` | 39,377 | the same entries as transcribed, before merging, by catalog (`source_catalog`) |
| `index_scan_manifest` | 1,367 | the downloaded index pages, with Skanoteka URLs |
| `skanoteka_catalog_files` | 28,462 | every file Skanoteka lists for the collection (138 units, 359 catalogs), index pages and acts |
| `geneteka_sample` | 502 | Geneteka records 1808–1830 used to validate the transcription |

## Research

| Table | Rows | What it is |
|---|---|---|
| `proposed_additions` | 30 | proposed changes to the family tree, with evidence and confidence |
| `person_records` | 59 | which parish acts belong to which person, and in what role |
| `kruger_births_1858_1880_acts` | 70 | Krüger births 1858–1880 read in full from the acts |
| `kruger_births_1858_1880_candidates` | 70 | the index entries those were found from |
| `gazetteer` | 45 | places in the research with coordinates, names found in the records, and role |

## Files

| Table | Files | What it is |
|---|---|---|
| `index_scans` | 1,370 (1.15 GB) | index page scans, `<unit>/kt<N>_<catalog>/<file>.jpg` |
| `act_scans` | 99 (81 MB) | individual act scans, `<unit>/kt<N>_<catalog>/acts/<act or range>.jpg` |
| `gedcom` | 2 | `kruger24Nov.ged` (the family's Gramps export) and `kruger24Nov_with_additions.ged` (with the proposals merged in) |
| `notes` | 2 | `karl_kruger_findings.md`, `tree_validation.md` |
| `archive` | 455 (90 MB) | working files under their original project paths: the scan download logs, transcription bake-off and drafts, validation, geocoding steps, the cached Skanoteka pages, the raw OpenStreetMap basemap, the research conversation |

## Scope

- **People**: Karl Krüger (c. 1830–1899) of Ryszewek, his family and ancestors, the related Lemke, Harbart, Krause and
  Schwanke families, and the tree's lines back to 17th-century Württemberg; up to Reinhold Krueger (1937).
- **Places**: the Lipno–Toruń area on both sides of the 1815–1920 Prussian–Russian border.
- **Records**: Lipno Evangelical-Augsburg parish, 1808–1923 (index scans); index transcribed 1808–1891.
