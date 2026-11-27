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

Requires Node ≥ 22 and edit access to the Redivis dataset.

```bash
npm install
npm run data:check       # build the atlas tables from tree/viz/data.json and check them; uploads nothing
npm run data:upload      # upload them to the dataset's unreleased next version (signs in through the browser)
npm run data:verify      # read them back from Redivis and compare
npm run sources:check    # the research sources (scans, transcriptions, GEDCOM, research tables, archive)
npm run sources:upload   #   … upload: tables replaced, files already there skipped
npm run sources:verify   #   … compare every file's MD5 and every table's row count with Redivis
```

Then review the next version on Redivis and release it; the site shows the new release without a redeploy.

To work on the page: `npm run dev`, then open http://localhost:8766/ (or `/?source=local` offline).

## Credits

- Basemap: © OpenStreetMap contributors, available under the Open Database License (ODbL).
- Parish register scans: Lipno Evangelical-Augsburg parish, via Skanoteka (genealodzy.pl).
