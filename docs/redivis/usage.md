## Who can see it

The dataset is private. Family members it is shared with can view it on Redivis and use the atlas at
https://family.lindakrueger.org/ (sign in with Redivis). Editors can change it.

## Versions

Changes go into the dataset's unreleased **next** version and appear for everyone only when that version is
**released**. The atlas reads the latest release; editors can preview the next version at
https://family.lindakrueger.org/?version=next.

## Working with the data

The code repository (https://github.com/Linda1000/genealogy) holds no data. Its tools work on a local working copy
of this dataset laid out like the original project folders:

```
npm --prefix atlas run data:pull                 # tables, GEDCOM, act scans and working files into .data/
npm --prefix atlas run data:pull -- scans 1870   # index scans for a unit (or any path prefix)
npm --prefix atlas run data:push                 # send changes back to the next version
```

Push never releases and never deletes. It replaces a table's data with the local file (and refuses to make a table
smaller unless told to); it adds new files to the file tables but never replaces a file already there. The README in
the repository explains the whole routine in plain words.

## How the tables fit together

- `people.person_id` is the key for `events`, `relationships` (both columns) and `records`.
- `events.place_key` → `places.place_key`; `events.with_person_id` → the spouse in `people`.
- `records.scan_file` → a file path in `act_scans`; `records` (`unit`, `kt`, `act`) → `lipno_index` (`unit`, `kt`,
  `act_no`) and `skanoteka_catalog_files` (`unit`, `kt`).
- `lipno_index` and `index_transcriptions` → the index page they were read from: `image`, the path in `index_scans`
  (also `index_scan_manifest.local_path`).
- `source_row` (and `source_catalog` in `index_transcriptions`) record where each row sits in its working file, so the
  files can be rebuilt in order.

## Conventions

- Each tabular table holds exactly one upload, named after the table. Uploads to the same draft version add up, so a
  second upload with another name would double the rows.
- Don't edit `lipno_index` directly: change `index_transcriptions` (or the catalog's file in the working copy) and
  rebuild with `merge_and_compare.py`.
- The atlas reads its tables by reference id (`people:r0pc`, `events:9k1r`, `relationships:wgvg`, `records:asph`,
  `places:jz3v`, `act_scans:mmn4`), so renaming them doesn't break it, but deleting and recreating them would.

## Credits

Parish register scans: Lipno Evangelical-Augsburg parish, via Skanoteka (genealodzy.pl). Validation sample: Geneteka
(genealodzy.pl). Places and basemap: © OpenStreetMap contributors (ODbL).
