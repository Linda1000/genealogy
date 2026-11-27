# Krüger family genealogy

This is the home of the **Krüger Family Atlas**, the family website at **https://family.lindakrueger.org/**, and of
the research behind it: the Krüger family of Ryszewek (Lipno parish, Poland) and related families.

You don't need to know how to program to work on it. You describe what you want in plain words to **Claude** (the
Claude desktop app), and Claude makes the change, shows it to you, and publishes it. This page explains how.

---

## What's where (in plain words)

- **This repository** ("repo") is the project's folder of files kept on **GitHub** at
  https://github.com/Linda1000/genealogy. It holds the website and the research tools. It holds **no family data**.
- **The family data** (people, dates, places, the scans of the old parish books, the transcriptions) is stored
  privately on **Redivis**, a website for storing data. The atlas reads it from there when someone signs in.
- **The website** at https://family.lindakrueger.org/ is published from this repository automatically. When a change
  to the website is sent to GitHub, the site updates by itself about a minute later.

A few words you'll see:

| Word | Meaning |
|---|---|
| **clone** | download your own copy of the repository to your computer (done once) |
| **preview** | look at the website on your own computer before anyone else sees the change |
| **commit** | save a set of changes with a short note saying what changed |
| **push** | send your saved changes up to GitHub, which then publishes the website |
| **pull** | bring your copy up to date with changes others have sent to GitHub |

You'll ask Claude to do all of these for you.

---

## One-time setup

Do this once per computer. Claude can help with every step: if anything is unclear, ask it.

1. **Install the Claude desktop app** from https://claude.ai/download and sign in. Use the **Code** tab, which
   is the part of the app that can work with files on your computer.
2. **Install Node.js** (the program that runs the preview) from https://nodejs.org: download the "LTS" version
   and run the installer with the default answers.
3. **Install the GitHub command-line tool** from https://cli.github.com (the macOS installer), again with the
   default answers. Claude uses it to send changes to GitHub.
4. **Get your copy of the project.** In the Claude app's Code tab, start a session in your **Documents** folder and
   say:

   > Please clone https://github.com/Linda1000/genealogy into my Documents folder, then sign me in to GitHub so you can
   > push changes for me.

   Claude will download the project into **Documents/genealogy**. To sign you in to GitHub it will show you a short
   code and a web address (github.com/login/device): open the address, sign in as **Linda1000**, and type the code.
   If your Mac asks to install "command line developer tools", click **Install** and wait for it to finish.
5. **Get access to the data.** The family data on Redivis is private. Create a free account at https://redivis.com
   if you don't have one, and ask Ian to share the dataset **ianmathews91.genealogy** with you (with **edit**
   access if you'll be changing the family data).

From now on, always start Claude sessions **in the `genealogy` folder** (choose it as the folder when you start a
new session in the Code tab).

---

## Everyday: make a change, look at it, publish it

### 1. Start: get the latest version

Start a new session in the `genealogy` folder and say:

> Pull the latest changes from GitHub.

(Do this every time, so you're working on the newest version.)

### 2. Ask for the change

Describe what you want, as you would to a person. For example:

> On the atlas, make the title bigger and change the subtitle to "Our family in Poland, 1700–1960".

> In the person panel, show the birth place before the birth date.

> The map's "Play" button goes too fast. Slow it down by half.

Claude will say what it plans to change and then make the change. Ask questions whenever you like ("What did you
change?", "Can you undo that?").

### 3. Preview it

Say:

> Start the atlas preview and show it to me.

Claude starts the website on your own computer (at **http://localhost:8766**) and opens it in its browser panel.
Nobody else can see this preview.

- The atlas asks you to **Sign in with Redivis** before it shows the family. Click it and sign in.
- If signing in doesn't work inside Claude's browser panel, open **http://localhost:8766/?version=next** in Chrome
  instead and sign in there. (`?version=next` shows the newest data, including changes not yet released on
  Redivis; leave it off to see exactly what visitors see.)
- Not happy? Say what's wrong ("the title is now too big") and look again. Repeat until it's right.

### 4. Publish it

When it looks right, say:

> Commit and push my changes, with a note describing them.

Claude saves the changes and sends them to GitHub. About a minute later, the website at
https://family.lindakrueger.org/ shows them (reload the page). To watch it happen, ask:

> Did the website deploy succeed?

Only changes inside the **atlas** folder change the website. Changes to notes or tools are saved on GitHub but don't
redeploy the site.

---

## Changing the family data

The website's look and behaviour live in this repository; the **family data** lives on Redivis. Changing data (a
date, a place, a new person, a new scan) works differently:

1. Ask Claude, for example:

   > Karl Krüger's birth year should be 1830, not 1832. Please update the family data on Redivis.

2. Claude downloads a working copy of the data into a hidden `.data` folder on your computer, makes the change there,
   and sends it back to the **next version** of the Redivis dataset, a draft that only editors can see. Check it in
   the preview with **http://localhost:8766/?version=next**. (The `.data` folder is never sent to GitHub.)
3. Visitors see the change only after the next version is **released** on Redivis. Releasing is a deliberate step:
   ask Claude to do it ("Release the next version on Redivis") or ask Ian.

---

## If something goes wrong

- **"Permission denied" or "authentication failed" when pushing:** say *"Sign me in to GitHub again"*.
- **The atlas says the data couldn't be loaded:** you may not be signed in to Redivis with the account the data is
  shared with, or nothing has been released yet. Try `?version=next`, or ask Ian.
- **The preview won't start:** say *"The preview won't start. Can you check what's wrong?"*
- **You changed something by mistake and haven't pushed yet:** say *"Undo the changes I haven't pushed"*. After a push,
  say *"Undo my last pushed change"*: GitHub keeps every version, so nothing is lost.
- **Two people changed the same thing:** say *"Pull the latest changes and sort out any conflicts with me"*.

When in doubt, describe the problem to Claude in your own words. It can read this README and the project's notes.

---

## For maintainers (technical overview)

| Folder | What it is |
|---|---|
| `atlas/` | the atlas web app (GitHub Pages) and the scripts that upload data to Redivis; see `atlas/README.md` |
| `skanoteka/` | tools and rules for transcribing the indexes of the Lipno Evangelical-Augsburg parish registers (Skanoteka, genealodzy.pl); progress in `skanoteka/RESUME.md` |
| `tree/` | family-tree tools (GEDCOM parsing, validation, building the atlas data), research findings, and the production plan (`tree/PRODUCTION_PLAN.md`) |
| `CLAUDE.md` | working notes for Claude Code: status, layout, commands, conventions |

- Data: private Redivis dataset `ianmathews91.genealogy:9xa0` (tables for the atlas, the index transcriptions and
  research, and file tables for all scans, the GEDCOM and working files); its documentation on Redivis describes every
  table. Nothing in `.gitignore`d data paths is committed.
- Working copy: the Python tools read and write `.data/` (or `$GENEALOGY_DATA`), laid out like the project folders.
  `npm --prefix atlas run data:pull` fills it from Redivis (`-- scans <unit>` for index scans, `-- all` for
  everything); `npm --prefix atlas run data:push` sends changes back to the next version (never releases, never
  deletes, won't shrink a table without `--allow-shrink`). Details in `CLAUDE.md` and `atlas/README.md`.
- Dataset documentation: kept in `docs/redivis/`; `npm --prefix atlas run docs:push` updates it on Redivis.
- Deploy: `.github/workflows/pages.yml` publishes `atlas/index.html`, `src/`, `basemap/` and `CNAME` whenever
  `atlas/` changes on `main`.
- Preview: `.claude/launch.json` → `atlas` (`npm --prefix atlas run dev`, port 8766).

Credits: basemap © OpenStreetMap contributors (ODbL); parish register scans via Skanoteka (genealodzy.pl).
