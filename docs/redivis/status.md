*Last updated 1 December 2026.*

## Done so far

- **Nov 24, 2026**: downloaded all 1,367 index pages of the Lipno Evangelical-Augsburg registers (1808–1923) from
  Skanoteka; transcribed 1808–1867 (Polish) and 1868–1869 (the pilot for the Cyrillic rules); model bake-off;
  Geneteka check of 1808–1830.
- **Nov 25**: transcribed 1870–1891, ending at 1891 by choice (245 catalogs, 39,377 entries). Researched Karl
  Krüger's line from the index and the acts (findings in `notes`, proposals in `proposed_additions`). Built the
  Krüger Family Atlas.
- **Nov 27**: moved all the data into this dataset and published the atlas at https://family.lindakrueger.org/ (code
  at https://github.com/Linda1000/genealogy, deployed by GitHub Pages). Every file was checked against the original
  by MD5, every table by row count, and the tools reproduce their outputs exactly from the data pulled back from here.
- **Nov 29**: added three act scans for the Lemke and Krause lines (1841 marriage act 56, 1849 marriage act 69, 1890
  death act 137) with their records and proposals (`notes`: lemke_krause_findings.md). The parish index gives the
  wrong act number for both marriages (58 and 68). The `gedcom` table was rebuilt so that
  `kruger24Nov_with_additions.ged` includes them. **Released as v1.0**, checked against the local data (every
  table by row count, every file by MD5).
- **Dec 1**: read ten more acts (`notes`: rychert_dawid_findings.md,
  lemke_schwenk_findings.md). Jan Lemke and Ewa
  Rychert married on 3 Nov 1818 (1818 marriage act 13); her parents Samuel Rychert (died 17 Feb 1839 at Budy Witkowo,
  aged 68; 1839 death act 17) and Eleonora née Klejer (died 22 Feb 1848 at Ryszewek, aged 72; 1848 death act 88).
  Dawid Krüger's son Karl died on 4 Sep 1887 (1887 death act 96) and his daughter Emilia Otylia on 18 Nov 1872 (1872
  death act 289). Also Leopoldine Lemke's birth (21 Aug 1853, 1853 birth
  act 182), Krystyan Germann's death (29 May 1857, 1857 death act 151), and the marriages of Karl Krause and Leopoldine
  Lemke (25 Nov 1873, act 53) and Gustav Schwenk and Anna Harbart (11 Nov 1873, act 42).
  **Released as v2.0**, checked against the local data (every table by row count, every file by MD5).

## Key findings (details in the `notes` table)

- Karl's 1858 marriage (1858 marriage act 21) gives his birthplace as "Złotolesie", which doesn't exist; it is most
  likely **Złotoria** (gmina Lubicz), on the Prussian side of the old border.
- **Dawid Krüger (c. 1823–1881)** is very probably Karl's brother: his death (1881 death act 92) names his parents,
  **Michael Krüger and Anna née Schwanke**, and his birthplace, Złotoria in Prussia; Karl reported the death. Still an
  inference: no record seen names Karl's own parents.
- Karl and Ewa née Lemke had at least **ten children**, not one. Ewa died on **29 January 1880**, not in 1894. Karl was
  born about **1830**, not 1832.
- **Johann Lemke** (c. 1821–1890) married **Louise Blümke** on 23 Nov 1841 and died at Tomaszewo on **12 Sep 1890**;
  "Ludowika", his widow in 1890, is the same Louise. **Michael Krause** was born about 1823 (not 1813) and married
  **Caroline Dickau** (Karolina Dykau, born about 1820 at Rumunki Fabijanki) on 18 Nov 1849 as a widower of a first
  wife, Louiza.
- **Eleonora**, Samuel Rychert's wife, was born **Klejer** (Kleyer), not Kleym or Klein. Dawid's son **Karl**, who
  died in 1887 "aged 16½", is **Karol Wilhelm, born 18 Nov 1869**: the age in the death act is about 1¼ years short,
  and Dawid had no other son Karl.
- **Michael Lemke** (c. 1827) was dead by Nov 1873; his brother Johann was guardian of his daughter Leopoldine (born
  1853, not 1854). Gustav Schwenk's 1873 marriage act calls both his parents "the late", which conflicts with the
  tree's death of **Gottlieb Schwenk** in 1887.

## Next steps

1. **Share** the dataset with the family members who should see the data in the atlas.
2. **Delete the local copies** on the research computer (a backup first is sensible). The code repository no longer
   reads them.
3. **Records to find for Karl**: his baptism near Złotoria (Prussian side; probably the Evangelical parish covering
   Lubicz/Grębocin, or Toruń), and his first marriage to Anna Ott(o), not in the Lipno index or in Geneteka; either
   should name his parents.
4. **Tree corrections**: the proposals in `proposed_additions` have not been applied to the family's own tree; review
   them and add the accepted ones in Gramps (or use `kruger24Nov_with_additions.ged`).
5. **Records to find for the Lemke and Krause lines**: Gottlieb Lembke's birth (about 1847; probably Johann and
   Louise's son), Michael Krause's first marriage to Louiza (about 1840–1848), Ewa Rychert's baptism (Bobrowniki
   parish?, about 1799) and Jan Lemke senior's death (before Nov 1848).
6. **Transcribe 1892–1923**: 96 catalogs left (listed in `archive`: `skanoteka/transcriptions/remaining_catalogs.txt`),
   if needed. Pull the scans for a unit, transcribe, push.
7. **Transcription clean-up**: re-check the act-number gap/duplicate pairs (1–2%) and the open items (1853 births row
   285; 1873 deaths, 16 gaps against 7 duplicates; 1877 births act 877; 1889 deaths second reading in `archive`).

## Ideas for later

- **Editing in the atlas**: let editors change people, events and records from the page and save to the next version.
  Every row already has a stable key (`person_id`, `event_id`, `record_id`). Marriages are stored once per spouse in
  `events`; a `families` table (couple, marriage date and place) would make editing simpler.
- **A scan inbox**: a `scan_inbox` file table for newly found scans awaiting processing (reading, cropping, linking to
  people); processing would move them into `act_scans` and add `records` rows.
- **Source of truth**: today the atlas tables are built from the Gramps export plus the proposals. Once editing happens
  here, this dataset becomes the source and the GEDCOM an import/export.
- `lipno_index` has no single id column; add one (`unit`-`kt`-`row`) if other tables start linking to index entries.

## Notes for maintainers

- Uploads to the same draft version add up: keep exactly one upload per table (the scripts do).
- Setting the upload merge strategy on an existing file table returns an error from the API; file tables only ever
  add files, so it isn't needed.
- Row order isn't preserved by Redivis; `source_row` restores it.
