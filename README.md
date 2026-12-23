# Forgotten Places

<!-- coolcode:guide -->
Open a site with a Parks Canada map point to explore nearby official names. For an unmapped site you can search by its listed locality when available.

Try the photo quiz or skip straight to a story. Find out where Fort Langley shipped salmon, then compare the Halifax Town Clock in 1948 and 2005. Each photo leads into the Canadian Register of Historic Places.
Search a locality or choose a theme. Open a record and expand Explore related places to follow a town or subject. Previous place retraces your steps. Only records matched to published Parks Canada coordinates have atlas pins.
Browse the separate memorials and plaques directory by community. The register describes historical significance. Check present conditions and access separately.
<!-- /coolcode:guide -->

A browser-only CoolCode atlas of federal historic places drawn from the Canadian Register of Historic Places. Explore the country by province or territory, narrow by locality and designation, search English and French place names, or start with a theme such as defence installations, mills and mines, or historic settlements. Open a record for its description, heritage value, character-defining elements, and original government links.

The atlas uses Parks Canada's federal-designation extract. Select a province or territory to filter and zoom. Search, locality, designation and theme filters also narrow the visible pins. Select a pin or use **Show on atlas map** on a matched record to centre it and reveal the record, Parks Canada location page and a detailed OpenStreetMap link. Use the `+` and `−` controls to change scale, drag to pan, or focus the map and use the arrow keys. The atlas URL retains the filters and selected pin.

The register workbook has no coordinates. The map uses only records matched to official Parks Canada points, as described below, and summarizes that coverage for the current filters. A record's Google Maps search uses its name, address or locality as reported by the register. The atlas uses generalized Natural Earth geography. The OpenStreetMap link opens the published point using a detailed basemap.

Themes describe wording in the archive. They include evidence such as “company town,” “military,” and “archaeological remains.” A theme match does not establish present-day abandonment, physical condition, ownership, or permission to visit.

The [memorial and plaque index](https://coolcode.ca/forgottenplaces/local-history/) includes a province and territory directory of communities with at least three saved records. These links work without JavaScript. Previous and next follow alphabetical order in the same province or territory. Search results can also open the matching record on its community page. Smaller collections are searchable in the full directory.

## Photo stories

The [album](https://coolcode.ca/forgottenplaces/postcards/) lists the ten photographs, stories, authors, source files and reuse licences. Each individual story links to the corresponding Parks Canada register entry. The historical Halifax aerial appears with separate credit on the clock page. The photographs in `web/photos/` are WebP copies of Wikimedia Commons files. The originals retain their individual licences, which also apply to resized previews. The photographer links and licence URLs in `scripts/postcards.json` are the source inventory. The images are photographs of the places, taken at different dates, and are not necessarily contemporary with the events described.

To add a question, check the story against the register entry, add a credited photo and a small preview to the matching folders, then add the record ID, unique slug, three choices, zero-based answer and related search to the JSON file. The build skips records absent from the current extract. The album and its individual stories work without JavaScript. The game remembers answers only until reload. A shared card URL opens the question afresh. A reveal counts as an opened story and leaves the guess total unchanged.

The atlas, postcards and memorial pages share the ruin mark in `web/ruin.svg` and the print-inspired colours in `web/identity.css`. Keep this mark aligned with the CoolCode catalogue icon when editing it. The browser check verifies the tab icon and masthead on generated pages.

## Run locally

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). Use `--input /path/to/crhp.xlsx` to develop with a local copy of the official workbook. A modern browser supporting the gzip DecompressionStream API loads the generated search index and individual record detail bundles. Search and filtering run in the browser with no API, framework, or mapping service dependency.

## Deploy and refresh

GitHub Actions reads the Open Government catalogue, downloads the official XLSX, and builds and deploys `dist/` to GitHub Pages. The workflow supports weekly refreshes and manual runs. A failed download or invalid workbook fails the build before deployment, preserving the previous published site. The built site's Source notes show the extract date, resource update, build date, and record count. `data/manifest.json` also records the exact source URL and SHA-256.

Use **Settings → Pages → GitHub Actions** as the publishing source. The project inherits the custom domain of `jsdyer/jsdyer.github.io` and uses relative assets under [coolcode.ca/forgottenplaces/](https://coolcode.ca/forgottenplaces/).

## Sources and licence

- [Canadian Register of Historic Places (CRHP)](https://open.canada.ca/data/en/dataset/e9385d68-ce65-46fa-a9fc-1b1f377f3f5d), Parks Canada. The official catalogue identifies the federal snapshot as extracted December 12, 2025. The downloadable workbook was published July 8, 2026. One duplicate place ID in the supplied snapshot is represented by its most complete row (2,527 unique entries from 2,528 rows).
- [Official workbook resource](https://open.canada.ca/data/en/dataset/e9385d68-ce65-46fa-a9fc-1b1f377f3f5d/resource/7e691189-5c74-4fb4-866c-5389d5abfa48), a bilingual XLSX. Source links are keyed on its `PLACE_ID`. `MAIN_FPT_ID` is a different identifier.
- [Directory of Federal Heritage Designations](https://www.parks.canada.ca/culture/adpf-dfhd), the current federal authority. The CRHP archive is no longer actively maintained.
- Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).
- Map made with [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/), public-domain base geography. The shapes use a generalized projection and are intended for browsing the archive.

## Nearby coastal history

**Find nearby sites and wrecks** compares both archives in one radius, ordered by straight-line distance. Use a Nova Scotia preset, enter coordinates, or start with a plotted vessel in [Shipwreck Explorer](https://coolcode.ca/shipwrecks/). The location is included in the page URL. Each result shows the available wreck or designation date and links to its official record.

The register workbook lacks coordinates. The builder matches unique National Historic Site names and provinces with the published [National historic sites map](https://parks.canada.ca/lhn-nhs?wbdisable=true) from Parks Canada. The match strips the common designation suffix and normalizes punctuation and accents. Ambiguous names and unmatched sites stay in the main register without entering the radius index. The tested snapshot matches 126 of 2,527 entries. The coordinate data in `scripts/parks-map-points.json` is copied from the Parks Canada map and follows the site's [terms](https://parks.canada.ca/termes-terms). To review and refresh that source copy, run `python3 scripts/nearby.py`.

The radius explorer also reads the compact, same-origin index published by Shipwreck Explorer. Provincial wreck positions are approximate and have separate source attribution. Serve both built sites at `/forgottenplaces/` and `/shipwrecks/` for end-to-end local testing.

## Regression checks

Pull requests that change code run logic tests and Chromium checks at this tool’s
Pages subpath, including a real control interaction and 320/390-pixel layouts.
Documentation-only pull requests skip this workflow. Publication waits for the
same checks. Test data stays in a separate job and is never packaged for Pages.

```sh
python3 -m unittest discover -s tests -v
python3 tests/build_fixture.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
```

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [pages.yml](.github/workflows/pages.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/forgottenplaces/actions) with the [published freshness data](https://coolcode.ca/forgottenplaces/data/manifest.json).
<!-- /schedule-reliability -->

## Search metadata

The build emits a descriptive page title, canonical URL, social preview metadata and
static `WebApplication` JSON-LD for the free browser tool. The visible application
name stays unchanged. Edit the search title in `web/index.html`; application details
come from `tool.json`. No ratings or reviews are invented.

## Memorials and plaques

The [local history directory](https://coolcode.ca/forgottenplaces/local-history/) combines a manually captured snapshot of Veterans Affairs Canada’s [National Inventory of Canadian Military Memorials](https://open.canada.ca/data/en/dataset/f62a5118-5f75-4166-9fd9-fff99b3f177c) with Canadian records from [Open Plaques](https://openplaques.org/). The public inventory supplies the memorial details under the Open Government Licence – Canada; Open Plaques community data is under PDDL 1.0. The sources remain separate and records are not deduplicated. Plaque inscription fields, photographs and contributor contact fields are not imported. Community pages include every matching entry in this snapshot, with links based on the source record ID. Optional address searches send the published address to OpenStreetMap only when followed. Map matches are unverified and inventories can be incomplete. Source retrieval timestamps and SHA-256 hashes are in the snapshot. To refresh the memorial source separately from the weekly federal-register workflow, run `python3 scripts/refresh_heritage.py`, review the changes and commit the new snapshot. The Open Plaques download in the script is a date-stamped November 15, 2026 snapshot; check for a newer upstream snapshot and update its URL before claiming refreshed plaque data.

## Follow the names around a historic site

[Open Fort Langley](https://coolcode.ca/forgottenplaces/?place=7614). Follow the Canadian names link to search the province within 10 km of the published point or open BC Place Names and confirm the search. The provincial service receives the coordinates when you submit. A point can stand for a park or site complex. The [Big House](https://coolcode.ca/forgottenplaces/?place=4275) example passes a published locality and province as a text search. Only these public fields travel. No street address or visitor-entered text is included.

After the standard build and Pages release, check both examples. Verify incomplete nearby URLs such as a single nearLat parameter show an error instead of loading Halifax. Run the model checks with `node --test tests/history.test.mjs`. No extra collector or credentials are required.

If no mapped point falls inside a radius, the nearest available point outside the circle is labelled separately. Expand the search explicitly when the nearest point is within the 250 km limit. A source with missing or invalid coordinates is marked unavailable.
