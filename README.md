# Phantom Peak Trail Notes

A public archive of Phantom Peak Canada Water trail write-ups, organised by year and season. The landing page also reserves a place for Stratford trails when those write-ups are ready.

## Contents

- `index.html`: location landing page
- `canada-water.html`: searchable Canada Water collection and season PDF downloads
- `canada-water.js`: season catalogue, filters and browsing behaviour
- `trails.json`: searchable individual trail index
- `pdfs/`: season write-ups from 2022 through The Great Undoing (2026)
- `content/`: new write-ups drafted from supplied notes for Seasons 14–16
- `scripts/build_trail_reports.py`: builds the three-page illustrated PDFs from the trail index
- `scripts/build_new_seasons.py`: refreshes the late-season entries from `content/` and rebuilds their PDFs
- `assets/`: supplied venue photos, the PPEC favicon, illustrated trail cards, and 17 season covers in `season-art/`

The season downloads use the trail index and artwork to produce one cover and two illustrated recap pages. The earlier supplied PDFs remain in the repository history. The 2025 Hallowed Peak and Wintermas write-ups and the 2026 Great Undoing write-up were drafted from notes supplied for the archive.

The recap for **The Dramatic Question** (Summer 2023) corrects the diamant mapping to **blue = time, red = space, purple = both**.

With Pillow and ReportLab installed, run `python scripts/build_trail_reports.py --website` to rebuild the existing download paths. Use `--output <folder>` in place of `--website` to save named copies by year.

The site is static and runs on GitHub Pages at https://ppec.club/trail-notes/. For local browsing, serve the repository over HTTP so the page can load `trails.json`.

The Canada Water page lists every season by year. Selecting a season shows all of its trails; selecting a trail opens its portrait card and full recap. Search at the top matches trail names, characters, seasons, themes and recap text across the archive. Season PDFs can be opened or downloaded from season and trail pages. Cards use 55:85 portrait image slots. Add an image file and set that trail’s `image` path in `trails.json` when its artwork is ready.
