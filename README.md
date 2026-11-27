# Krüger family genealogy

Research into the Krüger family of Ryszewek (Lipno parish, Poland) and related families, and the **Krüger Family
Atlas**, published at **https://family.lindakrueger.org/**.

This repository holds code and notes only. The data (parish register scans, transcriptions, the family tree and the
atlas tables) is kept in a private Redivis dataset and in local copies that are not committed (see `.gitignore`).

| Folder | What it is |
|---|---|
| `atlas/` | the atlas web app (GitHub Pages) and the scripts that upload its data to Redivis; see `atlas/README.md` |
| `skanoteka/` | tools and rules for transcribing the indexes of the Lipno Evangelical-Augsburg parish registers (Skanoteka, genealodzy.pl); progress in `skanoteka/RESUME.md` |
| `tree/` | family-tree tools (GEDCOM parsing, validation, building the atlas data), research findings, and the production plan (`tree/PRODUCTION_PLAN.md`) |
| `CLAUDE.md` | working notes for Claude Code: status, layout, commands, conventions |

The site is deployed by `.github/workflows/pages.yml` whenever `atlas/` changes on `main`.

Credits: basemap © OpenStreetMap contributors (ODbL); parish register scans via Skanoteka (genealodzy.pl).
