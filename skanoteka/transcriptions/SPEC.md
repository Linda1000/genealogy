# Index transcription spec (Lipno Evangelical parish, Skanoteka collection 1196)

## Source
- Images: `skanoteka/data/id1196/<unit>/kt<N>_<catalog>/Sk*.jpg` (3300–3500 × 5014 px scans).
- Each image is a page of a handwritten alphabetical index ("Seryasz Akt …" / "Alfabetyczny spis") to one
  register book. Catalog folder names: `urodzenia` = births, `zgony` = deaths,
  `malzenstwa` = marriages, `zapowiedzi` = banns.
- Columns are usually: running number (Nr ciągły) | surname and given names | act number (Nr Aktu) |
  leaf/page number (Nr Karty). Some books omit the leaf column.
- Language: Polish (before ~1868), Polish cursive with German names; spelling is 19th-century.
- Marriage and banns entries read "<groom surname> <groom given> z <bride surname> <bride given>", with the
  bride in the Polish instrumental case (e.g. "z Witkowską Marianną").

## How to read
1. Look at a downscaled whole page first (`sips -Z 1200 in.jpg --out preview.jpg`) to find the table and
   whether the image is a single page or a two-page spread with a second column of entries.
2. Then read at full resolution in crops of about 1700 px wide × 1400 px tall
   (`sips -c <h> <w> --cropOffset <y> <x> in.jpg --out crop.jpg`; note sips takes height before width and
   y before x). Overlap crops slightly so no row is cut in half. Never transcribe from the downscaled preview.
3. Use the alphabetical order as a check: an entry sitting among the G surnames starts with G even if the
   capital looks like F or Z.
4. One catalog can span several images, and an image may show the edge of the neighbouring page. Use the
   running number to avoid duplicates: transcribe each running number once, from the image where it is
   fully visible.
5. Common confusions in this hand: r/z, a/o, e/c, n/u, tz/z/c, initial capital letters (B/P/S, F/G/Z, K/H).
   When a letter could reasonably be read two ways, put the main reading in the `_as_written` column and
   the alternatives in `alt_readings`.
6. Transcribe exactly what is on the page. Do not use outside databases or other sources to "correct" names.
   If something is illegible, write `?` for the illegible part and explain in `notes`.

## Later layouts
- **1831–1867 (Polish):** usually running number | name | act number, with no leaf column (leave `leaf_no`
  blank). In the mid-1860s an index page often holds only ~10 entries below the closing certificate text;
  transcribe only the index entries, not the certificate.
- **1868 onward (Russian Cyrillic, "Алфавитный указатель"):** names are written in Russian cursive with
  pre-1918 spelling (ъ, і, ѣ). Rules:
  - `_as_written` columns: the name in Cyrillic exactly as written, including ъ/і/ѣ (e.g. `Шульцъ`, `Людовикъ`).
  - `surname_norm` / `spouse_surname_norm`: the surname in Polish Latin spelling, matching how this parish
    wrote German names in Polish before 1868: ш→sz, ч→cz, щ→szcz, ж→ż, ц→c, х→ch, в→w, й→j, ю→ju, я→ja,
    е after a consonant→e, final ъ dropped. Use the Polish female form where the Cyrillic has one
    (Бонковская → Bąkowska; Бонковскій → Bąkowski). If the name is clearly a Polish surname with nasal
    vowels or ó/ł (Бонковскій), restore them; otherwise do not guess German spellings.
  - `given_norm` / `spouse_given_norm`: the usual Polish form (Иванъ/Іоганнъ → Jan, Людовикъ → Ludwik,
    Фридрихъ → Fryderyk, Генрихъ → Henryk, Вильгельмъ → Wilhelm, Іоганна → Joanna, Марія → Maria).
  - In marriage indexes the bride is often in the instrumental (`съ Анною`); normalise to nominative.
  - Transliterate Г literally as G and й as j in `_norm` (Гофманъ → Gofman). Do not try to restore German
    spellings yourself: a later linking step (tools/link_cyrillic.py) matches each surname to the spelling
    the parish used for that family before 1868 (Gofman → Hoffmann) and keeps your literal form.
  - Russian cursive confusions to watch: т (written like m), д/g, и/н/п, л/м, ш/щ, capital Б/В/Г/Е, ъ/ь.

## Checks before writing (lessons from the 1808–1830 run)
- **Act-number sequence:** list the act numbers you read. Each act from 1 to the highest should normally
  appear once. Re-zoom on every duplicate and gap; this hand writes 3/6, 4/7/9 and 5/S alike. If the index
  genuinely repeats or skips a number, keep it as written and say so in `notes`.
- **Drifting number columns:** on many pages the act/leaf numbers sit up to a line above or below their
  names. Count names and number pairs on the page; if they agree, pair them in order and note
  "assigned in sequence".
- **Bride name order:** brides are written either given-first ("z Anną Glezmanów") or surname-first
  ("z Głowacka Ewą"). Put the surname in the `spouse_surname_*` columns either way, and check a few rows of
  the finished CSV to make sure no field has shifted into the wrong column.
- **Surname forms:** keep "-owa" (wife of) and "-ów"/"-ich" (née) forms in `_as_written`; in `_norm`, give the
  root surname (Gercowa → Gerc, Weysów → Weys, Witkowskich → Witkowska).

## Output
One CSV per catalog: `skanoteka/transcriptions/raw/<unit>_kt<N>.csv`, UTF-8, header row, these columns:

| column | meaning |
|---|---|
| unit | e.g. `1810a`, `1826` |
| kt | catalog number, e.g. `1` |
| catalog | folder catalog name: `urodzenia`, `zgony`, `malzenstwa`, `zapowiedzi` |
| image | path relative to `data/id1196`, e.g. `1810a/kt1_urodzenia/SkU.jpg` |
| row | running number as written in the index (if missing, number sequentially and say so in notes) |
| surname_as_written | surname exactly as written (groom for marriages/banns) |
| given_as_written | given names exactly as written; blank if none written |
| surname_norm | surname in nominative case, standard Polish letters; keep the spelling otherwise (do not Germanise or guess) |
| given_norm | given names in modern Polish form: Chrystyan→Krystian, Euphrosyna→Eufrozyna, Luyza→Luiza, Gotlib stays Gotlib |
| spouse_surname_as_written | marriages/banns only: bride surname as written (instrumental case and all) |
| spouse_given_as_written | marriages/banns only: bride given names as written |
| spouse_surname_norm | bride surname in nominative (Witkowską → Witkowska) |
| spouse_given_norm | bride given names in nominative modern form (Marianną → Marianna) |
| act_no | act number as written (digits only) |
| leaf_no | leaf/page number, blank if the book has no such column |
| alt_readings | other plausible readings, `;`-separated, e.g. `Breza;Brera` |
| confidence | `high`, `medium`, or `low` for the row as a whole |
| notes | anything odd: crossed-out text, marginal notes, no given name, overwritten digits |

Quote any field that contains a comma. Do not add rows for headers, totals, or blank lines.
