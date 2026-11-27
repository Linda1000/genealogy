## Sources

- **Parish registers.** The civil-status registers of the Lipno Evangelical-Augsburg parish (Akta stanu cywilnego
  Parafii Ewangelicko-Augsburskiej Lipno), as scanned and published by Skanoteka (skanoteka.genealodzy.pl, collection
  id 1196). Each year ("unit", e.g. `1858`; 1808–1823 have letter suffixes such as `1816b`) has catalogs ("kt") for
  births (*urodzenia*), marriages (*małżeństwa*), deaths (*zgony*) and occasionally banns (*zapowiedzi*). Most
  catalogs end with an alphabetical index, which is what was downloaded and transcribed. Registers are in Polish until
  1867 and Russian (Cyrillic) from 1868.
- **Family tree.** A Gramps export (`kruger24Nov.ged`, November 2026) of the family's own research.
- **Geneteka** (geneteka.genealodzy.pl): a sample of 502 indexed Lipno records 1808–1830, used only to check the
  transcription. Geneteka has no data for this parish after 1830 and doesn't allow bulk export; the sample was read
  from its search pages.
- **Places**: coordinates from OpenStreetMap (Nominatim); the atlas basemap is simplified OpenStreetMap data (ODbL).

## Index scans

All index pages of the collection (1,367 pages in 136 units, 1808–1923) were downloaded from Skanoteka with
`skanoteka/tools/download_indexes.py`, at the 60-second request spacing Skanoteka's robots.txt asks for.
`index_scan_manifest` records each page's Skanoteka URLs and size. One catalog's first index page (1864 deaths) is
filed by Skanoteka inside the last act scan; it is kept under `1864/kt3_zgony/extra/`. 1841 deaths has no index on
Skanoteka.

## Transcription (`index_transcriptions`, `lipno_index`)

Every index entry from 1808 to 1891 (245 catalogs) was transcribed from full-resolution crops by Claude (Anthropic)
subagents, following written rules (`skanoteka/transcriptions/SPEC.md` in the code repository). The model was chosen
in a blind bake-off on 1881 births (`archive`: `skanoteka/transcriptions/bakeoff/`): Claude Opus at normal effort
agreed best with checks against the page; Sonnet misread more surnames and Haiku was unusable for this handwriting.

- Names are kept **as written** (`*_as_written`, including Cyrillic and inflected forms) and **normalised**
  (`*_norm`: nominative case, Polish letters; given names in modern Polish form). For 1868+, `surname_norm` is first a
  literal transliteration, then `link_cyrillic.py` maps it to the spelling the family used before 1868 where one is
  known (Гофманъ → Gofman → Hoffmann); `norm_source` says which.
- Each row has a `confidence` (high 23,516; medium 13,803; low 2,058) and `alt_readings` for plausible alternatives.
- Checks: act numbers per catalog (gaps and duplicates; `check_consistency.py`), running numbers starting at 1
  (finds missing first pages), and, for 1808–1830, comparison with the Geneteka sample: 501 of 502 records found and
  96% of surnames exact or within two letters (`archive`: `skanoteka/transcriptions/validation_1808-1830.csv`).
- `index_transcriptions` is what the transcribers wrote, one file per catalog (`source_catalog`). `lipno_index` is
  built from it by `merge_and_compare.py` (merging and the Cyrillic linking); don't edit `lipno_index` directly.

## Research and the atlas tables

Karl Krüger's line was researched from the transcribed index and the act scans (acts read in full are in
`act_scans`). Findings are in the `notes` table (`karl_kruger_findings.md`); proposed tree changes, each with its
evidence and a confidence, are in `proposed_additions`; links between people and acts in `person_records`.

The atlas tables (`people`, `events`, `relationships`, `records`, `places`) are built by
`tree/tools/build_viz_data.py` from the GEDCOM, the proposals, `person_records`, `lipno_index`, the gazetteer and the
Skanoteka listing. People and events from the tree have status `tree`; proposals have status `proposed`. A record's
`scan_file` is the path of its act scan in `act_scans`.

## Limitations

- The transcription is of the **indexes**, not the acts: an index entry gives a name and an act number, not dates,
  parents or places. Those come from reading the act itself (Skanoteka viewer links in `skanoteka_catalog_files`).
- About 1–2% of act numbers form a gap-and-duplicate pair (one digit misread); the likely number is usually in
  `alt_readings`.
- Low- and medium-confidence rows deserve a look at the scan before being relied on.
- The proposals in `proposed_additions` are research conclusions, not all proven; see each row's evidence and
  confidence. The family's own GEDCOM (`kruger24Nov.ged`) has not been changed; `kruger24Nov_with_additions.ged` is a
  copy with the proposals merged in.
