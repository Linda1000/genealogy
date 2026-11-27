# Krüger Family Atlas

An interactive map, timeline and family tree of the Krüger, Lemke and related families around Lipno and Toruń
(Poland), 1700–1960, with the parish records behind them.

**Site:** https://family.lindakrueger.org/

This folder holds the page and its tools; GitHub Pages publishes it with `../.github/workflows/pages.yml`. The family data (people, events, relationships, linked parish
records, places, act scans and a transcription of the Lipno parish register indexes) is in a **private Redivis
dataset**. Visitors sign in with a Redivis account that the dataset has been shared with; the page then loads the
data in the browser with [redivis-js](https://docs.redivis.com/api/client-libraries/redivis-js).

## Layout

| Path | What it is |
|---|---|
| `index.html` | the atlas (map & timeline, relationships) |
| `src/source.js` | where the data comes from: Redivis (default) or local files |
| `src/data-model.js` | converts between the page's data and the flat Redivis tables (browser and Node) |
| `basemap/` | simplified rivers, lakes and forests from OpenStreetMap |
| `scripts/` | upload/verify the data on Redivis, and a local dev server |
| `CNAME`, `.nojekyll` | GitHub Pages: custom domain, and serve files as they are (copied into the published site) |

## Viewing options

- `/` reads the latest release of the dataset.
- `/?version=next` reads the unreleased next version (only the dataset's editors can).
- `/?source=local` reads `local/data.json` and `local/scans/<path>` instead of Redivis (local development only;
  `npm run dev` serves them from the local data folder).

Scans are the original act scans in the `act_scans` file table; `records.scan_file` is the path within it
(e.g. `1858/kt2_malzenstwa/acts/021.jpg`).

## Updating the data (maintainers)

Requires Node ≥ 22 and edit access to the Redivis dataset. The data is never in the repository: the tools work on
a local working copy, `../.data/` (or `$GENEALOGY_DATA`), laid out like the project folders. `scripts/layout.mjs`
says which table goes where.

```bash
npm install
npm run data:pull                 # fill .data from the next version: tables, GEDCOM, act scans, working files
npm run data:pull -- scans 1870   # … plus index scans under a path prefix (or: archive <prefix>, all)
# … run the tools (e.g. python3 -I ../tree/tools/build_viz_data.py) …
npm run data:push                 # send changes back: sources (upload-sources.mjs) + atlas tables (sync-redivis.mjs)

npm run sources:check | sources:verify   # what a push would send / compare .data with Redivis (row counts, file MD5s)
npm run data:check | data:verify         # the atlas tables from .data/tree/viz/data.json / read back and compare
npm run docs:check | docs:push           # the dataset's documentation, from ../docs/redivis/
```

A push never releases and never deletes. It replaces each table with its local file, skipping tables not in `.data`
and refusing to make a table smaller unless given `--allow-shrink`; it adds new files to the file tables but never
replaces one already there. Then review the next version on Redivis and release it; the site shows the new release
without a redeploy.

To work on the page: `npm run dev`, then open http://localhost:8766/ (or `/?source=local` offline).

## Credits

- Basemap: © OpenStreetMap contributors, available under the Open Database License (ODbL).
- Parish register scans: Lipno Evangelical-Augsburg parish, via Skanoteka (genealodzy.pl).
