# Runbook

How to run this project week to week, and how to bring it back if this Mac is lost.
Setup for a developer is in [README.md](../README.md); why things are built the way they
are is in [ARCHITECTURE.md](ARCHITECTURE.md). Sanctioned by the owner on 2026-11-29 as
the one place operating steps live.

- [Operating](#operating)
  - [The weekly refresh](#the-weekly-refresh)
  - [Hand downloads](#hand-downloads)
  - [Readings](#readings)
  - [Publishing](#publishing)
  - [When check-live fails](#when-check-live-fails)
  - [Removing an address under Daniel's Law](#removing-an-address-under-daniels-law)
  - [Backups](#backups)
  - [One-time hosting setup](#one-time-hosting-setup)
- [Restoring from scratch](#restoring-from-scratch)

## Operating

### The weekly refresh

`scripts/scheduled_refresh.py` runs every Friday at 08:00 (`launchd`, inside
`caffeinate`), the morning after Freddie Mac's Thursday rate release. In order:

1. **Checks the checkout.** It runs only from a clean `main`; anything else is skipped.
   This checkout is shared with development, so leave it on `main` before Friday.
2. **`hip refresh`** asks every publisher whether anything moved and runs the pipeline
   only if something did. Exits **0** when current, **3** when it completed with a source
   unreachable, **1** when the pipeline failed. Schedule `uv run hip refresh`, not
   `make refresh`, which turns every failure into 2.
3. **Publishes the check's date** (`make publish-status`), which the site's status link
   reads, quiet weeks included.
4. **Backs up the warehouse** to iCloud Drive (see [Backups](#backups)).
5. **Rewrites the Tableau Public piece's Google Sheet** (see
   [Tableau Public](#tableau-public)); skipped when it is not set up.
6. **If figures moved:** rebuilds packets and readings, then `make publish`,
   `make deploy` and `make check-live`. A quiet week stops here, unless the freshness
   page would read differently, in which case it republishes without rebuilding.

Run it by hand with `uv run python scripts/scheduled_refresh.py`. Its log is
`logs/scheduled-refresh.log`, one `=== … scheduled refresh starting ===` line per run.

**What each alert means** (Pushover):

| Alert | What to do |
|---|---|
| Weekly refresh skipped | The checkout was not a clean `main`. Merge or put the work away; the next Friday runs, or run it by hand |
| Weekly refresh stopped, or Regenerate now stopped: warehouse not ready | Nothing ran. The alert names the fix: `make migrate` on a clean `main` when a merged migration was never applied; merge the branch when the warehouse was migrated from one; `make db-up` when it could not be read. Then run the script by hand, or ask for the readings again |
| Weekly refresh failed | `hip refresh` exited 1. Read the end of the log for the stage and file, fix the cause, then run the script by hand |
| A source was unreachable | Wait a day. If it persists, see [When a source stops answering](#when-a-source-stops-answering) |
| Backup failed | The week carried on; older copies are untouched. Run `make backup` to see the error |
| Tableau sheet not updated | The week carried on; the Tableau piece shows last week's data. Run `uv run hip tableau-sheet` to see the error; see [Tableau Public](#tableau-public) |
| Publish failed, deploy failed | Read the log; fix, then `make publish`, `make deploy`, `make check-live` |
| Check-live failed after deploy | See [When check-live fails](#when-check-live-fails) |
| Zillow: time to download | See [Hand downloads](#hand-downloads) |

**The raw archive in R2.** With `HIP_ARCHIVE_REMOTE` set (`.env.example`), every
download is also copied to the private R2 bucket `housing-raw`, and `data/raw/` is a
working copy: `make archive-trim` lists files the bucket holds that can leave this Mac
(`ARGS=--apply` removes them; a current file stays until it is landed in Parquet), and a
stage that reads one fetches it back and checks its hash; `hip land --overwrite` fetches
them all. `make archive-status` shows what is not yet up. `make prune-raw` lists
superseded downloads (`ARGS=--apply` deletes them).

#### When a source stops answering

The refresh exits 3 and names it. Wait a day; if it persists or the answer changed
shape, follow that source's `fallback` in `config/sources.yml` and record the switch in
ARCHITECTURE.md. With no route, the last release stays, labelled historical.

### Hand downloads

Some publishers refuse scripts or forbid automated fetching. Their files go into
`data/manual/<source>/` by hand, keeping the publisher's file names, and the next refresh
picks them up. The [TODO.md](TODO.md) Calendar lists when each is due; `hip chores --due`
lists what is due this month. Add or change a chore in `config/calendar.yml`, then run
`hip chores` to rewrite the table.

**Zillow, monthly: nine files.** Its terms forbid automated fetching (ARCHITECTURE
#272). When Zillow publishes (the third Thursday of each month; the Friday refresh
notifies when the files are behind), download from
[zillow.com/research/data](https://www.zillow.com/research/data/):

| Folder | Files (County, City and Zip of each) |
|---|---|
| `data/manual/zillow_zhvi/` | `County_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv` and its `City_`, `Zip_` and `State_` siblings (the state file feeds the state briefings, Milestone 72) |
| `data/manual/zillow_zori/` | `County_zori_uc_sfrcondomfr_sm_month.csv` and its `City_` and `Zip_` siblings |
| `data/manual/zillow_zhvi_bottom/` | `County_zhvi_uc_sfrcondo_tier_0.0_0.33_sm_sa_month.csv` and its `City_` sibling (no ZIP file) |

**FCC broadband, each June and December**, and the others the Calendar names. A
hand-downloaded file is copied into the R2 archive like any other once a refresh has
read it.

### Readings

Regenerating AI readings is billed, so the refresh asks first:
`hip refresh-mode ask|auto` sets it (one file in iCloud Drive's `HousingPipeline`
folder, which an iPhone Shortcut can also write), and `hip regenerate-now` asks for one
outside the schedule. A second `launchd` agent watches for that request.

### Chore reminders

`hip chores --notify` runs on Thursdays at 21:00 (`launchd`,
`scripts/launchd/com.housing-intelligence.chores-reminder.plist`; what it sent in
`logs/chores-reminded.json`, its output in `logs/chores-reminder.log`). It sends one Pushover
message naming the chores in TODO's Calendar that are due: on the month's first run every
chore due that month, after that only chores newly due (a dated one is named from five
weeks before). Nothing new, no message. It reads only `config/calendar.yml`, so it runs
whether or not the Friday refresh does. When a chore is done for good, delete its entry
in `config/calendar.yml` and run `hip chores`; a recurring one stays.

Install once:

```bash
cp scripts/launchd/com.housing-intelligence.chores-reminder.plist ~/Library/LaunchAgents/
```

```bash
launchctl load ~/Library/LaunchAgents/com.housing-intelligence.chores-reminder.plist
```

If Pushover refuses the message, nothing is recorded as sent and the next Thursday sends
it again.

### Publishing

Production is files, not a running service: `make publish` builds them and `make deploy`
sends them. Measured 2026-11-22, with New Jersey and Pennsylvania:

```bash
make publish     # dist/artifacts (~75,800 files) + dist/site (~71,700 files, 10.6 GB)
make deploy      # checks, then artifacts -> R2 (keeping what it replaces), site -> Worker
make check-live  # the live site and data against dist/
make clean-dist  # after check-live passes: free dist/ (about 13 GB)
make rollback    # what restoring the previous build's data would do; ARGS=--yes to do it
make r2-cors     # once per bucket: let the site's pages read the data files
```

A publish needs about 25 GB free while it builds; a publish and deploy together take
about 40 minutes. Before anything uploads, `make deploy` runs `check-dist` (a complete tree,
every list complete, no `localhost` links), `check-terms` (every glossary word defined),
`check-accessibility` and the README screenshots. `make check-pages` runs the glossary
and accessibility checks on just the pages a branch changes, before it is merged. Deploy
on a change to published content, not on every push: the R2 half is an `rclone sync`,
which deletes what `dist/` no longer holds. A deploy from any branch is production.

**A merged migration.** When a merge adds a file under
`src/hip/warehouse/migrations/versions/`, run `make migrate` on `main` before the next
refresh, which otherwise stops before doing anything and sends an alert (ARCHITECTURE
#597). Never migrate the served warehouse from a branch: `main`'s refresh cannot
read a database at a revision it does not know.

**Place addresses.** Place pages live at pinned addresses such as `/nj/princeton`, listed
in `web/lib/placeRoutes.json` and never recomputed by a build. A New Jersey town's address
is its briefing and its full page is at `/nj/princeton/full`; a county's or ZIP code's
address is its full page; old numeric links (`/regions/224`) still redirect, answered by
the site's Worker from a list each build writes. A place gaining data for the first time
stops the build until it has an address: run `cd web && npm run routes:refresh`, review
and commit.

**Place photos** come from Wikimedia Commons, listed in `web/lib/photos.json` with credit,
licence and crop (public domain, CC0, CC BY or CC BY-SA only; check for faces, plates and
house numbers). A photo whose file changed on Commons stops the publish until reviewed.

### Traffic

Who reads the site and its data, from Cloudflare's zone analytics (ARCHITECTURE #557):

```bash
.venv/bin/python scripts/traffic_report.py                       # last 30 days, both hosts
.venv/bin/python scripts/traffic_report.py --days 7 --host housing.jasonli.app
```

It prints requests by status, page views by kind of visitor, the most-read pages, the
most-requested missing addresses, 301s, and the programs reading the data host. Counts
are Cloudflare's sampled estimates, and only the last 31 days exist. It needs
`CLOUDFLARE_ANALYTICS_TOKEN` in `.env`, a read-only token for the `jasonli.app` zone
(Analytics: Read, Zone: Read) that expires 2027-03-04: to replace it, open Cloudflare's
*My Profile → API Tokens*, roll or recreate it with the same two permissions, paste it
into `.env` with an editor, and update the `.env` note in Apple Passwords. After the
domain move, check that the old hosts answer with 301s, and read the new ones with
`--zone housingintelligence.app --host housingintelligence.app` (the token then needs
that zone added too).

### The old domain's redirects

`housing.jasonli.app` is sent to `housingintelligence.app` by a Worker of its own,
`housing-old-domain` (`config/old-domain-worker.json`, ARCHITECTURE #601). No deploy or
refresh touches it.

```bash
make old-domain-redirects   # turn on, or apply a changed config; the live site changes at once
make check-old-domain       # do the old addresses still redirect?
```

- **Turning on** stops first if a new address does not answer, the address change is not
  deployed there, or the new site may not read the data (`make r2-cors`). Afterwards it
  waits up to two minutes for the redirects; if they never show, the Worker is still
  deployed, so undo it or find out why.
- **Undoing it:** in Cloudflare, *jasonli.app → Workers Routes*, delete the route for
  `housing.jasonli.app/*`, and `housing-data.jasonli.app/*` if it is there. The site and
  the bucket answer there again, as long as `wrangler.jsonc` still lists
  `housing.jasonli.app`: never remove it from that list. Taking a route out of
  `config/old-domain-worker.json` does not delete it, and leaving it in brings it back the
  next time. A browser that has seen a 301 keeps following it.
- **Making it permanent:** set `STATUS` to 301 and add the `housing-data.jasonli.app/*`
  route, then turn it on again. Browsers and search engines remember a 301, so do this
  only once the new domain has come through a Friday refresh.

### When check-live fails

The weekly refresh runs `check-live` after deploying, retries once two minutes later,
and alerts only if both fail. Then:

1. Run `make check-live` again — a CDN settling usually passes now. If `dist/` is gone,
   `make publish` first.
2. Read what it names. A **manifest mismatch** (R2 holds another build) or a **page
   mismatch** (the Worker upload did not finish): run `make deploy` again. A **CORS or
   search failure**: run `make r2-cors`.
3. If `dist/` itself is wrong, fix forward: correct the cause, then `make publish`,
   `make deploy`, `make check-live`.
4. If readers are seeing a broken page meanwhile, roll back both halves: `make rollback
   ARGS=--yes`, then the pages: `wrangler rollback` from the repository root, choosing
   the version before the last one. It refuses if a Daniel's Law removal was recorded
   since that build; fix forward instead.

### Removing an address under Daniel's Law

A judge, prosecutor or police officer, or a member of their household, can ask for their
home address to come off the property tax lookup at `privacy@jasonli.app`. The law
allows **ten business days** from the notice (ARCHITECTURE #295).

```bash
uv run hip remove-address "12 Elm Ct" --town Montgomery --received 2026-10-02
make publish deploy
```

The first records every parcel at the address and prints the deadline; the second drops
them from the published files. The list is `address-removals.json` in iCloud Drive's
`HousingPipeline` folder, outside the repository (ARCHITECTURE #296);
`HIP_ADDRESS_REMOVALS` points elsewhere. `make publish` refuses to run if the list is
missing or still an iCloud placeholder.

### Tableau Public

The Tableau Public piece, "What New Jersey homes actually sell for", reads a Google
Sheet that the weekly refresh rewrites (`hip tableau-sheet`, ARCHITECTURE #561), and
Tableau Public syncs the workbook from it about once a day. The Sheet has four tabs:
`town_month`, `towns`, `boundaries` (town outlines as points, ARCHITECTURE #562) and
`about`, which says when the feed was written and which months it covers. Every data
source in the workbook must be this Sheet: Tableau Public offers *Keep data in sync*
only then. Only sources cleared for redistribution go in; Zillow and Freddie Mac never do.

**Setting it up** (once, about 15 minutes, with the Google account that will own the
Sheet):

1. At console.cloud.google.com, create a project and enable the **Google Sheets API**
   in it. No billing account is needed.
2. Under *IAM & Admin → Service accounts*, create a service account with no roles. On
   its *Keys* tab, add a JSON key; the file downloads.
3. Move the key out of Downloads: `mkdir -p ~/.config/hip`, move it to
   `~/.config/hip/google-service-account.json`, then `chmod 600` it. Never put it in
   the repository.
4. Create an empty Google Sheet and share it, as **Editor**, with the service
   account's address (`…@….iam.gserviceaccount.com`, on the key's line `client_email`).
5. In `.env`, set `HIP_TABLEAU_SHEET_ID` (the long ID in the Sheet's URL, between
   `/d/` and `/edit`) and `HIP_GOOGLE_CREDENTIALS` to the key's path.
6. Run `uv run hip tableau-sheet`. It prints the rows written per tab.
7. At public.tableau.com, *Account Settings → Connector Credentials → Add
   Credentials → Google Drive*, sign in with the account that owns the Sheet.
8. In Tableau Public on the Mac, connect the workbook to the Sheet (*Data → Google
   Sheets*), then *Data → (data source) → Refresh* and sign in to Google when asked:
   the workbook records the account, and without it the sync box stays greyed out.
9. *File → Save to Tableau Public As…* and tick **Keep my data in sync with the data
   source using saved credentials**.

**When it fails.** Run `uv run hip tableau-sheet` to see the error. "Not shared with
the service account" means step 4; "no service-account key" means the path in `.env`. A
key that Google reports as disabled or deleted needs a new key (step 2). If Tableau
Public stops syncing, its workbook page says why; signing in to Google again from
Tableau Public usually fixes it.

**On a new Mac** the key is not in any backup: make a new key (step 2), then do
steps 3 and 5.

### Backups

The warehouse is the one thing that exists only on this Mac, so it is copied to iCloud
Drive (ARCHITECTURE #537):

```bash
make backup         # pg_dump into iCloud Drive/HousingPipeline/backups: 8 weeks, 12 months
make restore-check  # restore the newest into a scratch database and compare row counts
```

The weekly refresh runs `make backup`'s command after every successful check, so the
newest copy is at most a week old. It keeps the last eight weeks and the first copy of
each of the last twelve months: about 20 files, 4 GB of iCloud. Restoring an old one
means replaying every refresh since from the R2 archive, so the monthly ones are for a
serious problem noticed late. A
dump is about 217 MB and takes about 15 seconds; it is written under a hidden name and
kept only once it reads back whole.

**Cloud-only.** Leave the `backups` folder out of *Keep Downloaded* in Finder. Each
backup then sends the older copies back to the cloud (`brctl evict`), so this Mac holds
only the newest; the rest show in Finder with a cloud icon and their full size, using no
disk. `restore-check` and a restore download a cloud-only copy first (`brctl download`):
reading one directly gives Postgres an empty file. `restore-check`
leaves the warehouse untouched: it restores into `hip_restore_check`, counts every
table's rows against the live ones, and drops it. Run it each quarter (TODO.md
Calendar) and after any change to the Postgres image. On 2026-11-29 it restored all
28 tables, 6,185,848 rows, in 17 seconds.

`data/backups` in the checkout is a link to that iCloud folder.

### One-time hosting setup

Cloudflare; nothing in the files is Cloudflare-specific.

- **Site data:** an R2 bucket (`housing-artifacts`) with a custom domain; an R2 token
  with Object Read & Write on it; an `rclone` remote named `r2` (type `s3`, provider
  `Cloudflare`, `no_check_bucket = true`); `ARTIFACT_URL` and `R2_BUCKET` set in the
  Makefile. Deploys keep what they replace in `housing-artifacts-previous`.
- **Raw archive:** a private bucket (`housing-raw`), an R2 token with read and write on
  it alone, and an `[r2-raw]` section in `~/.config/rclone/rclone.conf` like `[r2]`.
- **Pages:** Workers Paid, for the site's 100,000-file allowance (`wrangler.jsonc` names
  the Worker), and `wrangler login`. Deploys are direct uploads: the build reads a local
  warehouse that is never committed.

## Restoring from scratch

If this Mac is lost, the published site keeps running: Cloudflare serves it, and nothing
here needs restoring for readers. What is lost is the ability to refresh and publish.
Everything needed to get it back lives somewhere else:

| What | Where it lives | Comes back by |
|---|---|---|
| Code, county reports, evaluation reports | GitHub | `git clone` |
| Every download, hand-downloaded files included | R2 `housing-raw` | `hip archive pull`, then each stage fetches what it reads |
| The warehouse | iCloud Drive `HousingPipeline/backups/` | `pg_restore` (step 6) |
| The refresh setting, the Daniel's Law list | iCloud Drive `HousingPipeline/` | Signing in to iCloud |
| `.env` (19 keys) and `rclone.conf` (two R2 tokens) | **Your password manager** | Copying them back |
| Cloudflare deploy access | Your Cloudflare account | `wrangler login` |
| Pushover alerts | Your Pushover account | The keys in `.env` |
| The iPhone Shortcut | The iPhone | Nothing; it writes the same iCloud files |
| Parquet, DuckDB, packets, `dist/` | Rebuilt | The pipeline and `make publish` |

**Not kept anywhere else:** `data/eval/` (about 11 MB of evaluation runs; their reports
are in git) and `logs/`. A new evaluation is `make eval`, billed and hours long.

**Kept in Apple Passwords** as two notes, `housing-intelligence .env` and
`housing-intelligence rclone.conf` (2026-11-29); update them whenever a key changes: the whole `.env` (the database
settings, `CENSUS_API_KEY`, `FRED_API_KEY`, `BLS_API_KEY`, `HUD_API_TOKEN`,
`ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`,
`DATACOMMONS_API_KEY`, `PUSHOVER_USER_KEY`, `PUSHOVER_API_TOKEN`, `HIP_ARCHIVE_REMOTE`)
and `~/.config/rclone/rclone.conf`.

### Steps

1. **Tools.** Homebrew, then `brew install uv node poppler gdal rclone gh wrangler`
   and Docker Desktop. `uv` installs the pinned Python.
2. **Code.** Clone into `~/Developer/PROJECTS/housing-intelligence`. The `launchd` files
   name that path and the user `jasonli`; on another path or user, edit them in step 9.

   ```bash
   git clone https://github.com/jasonli-git/housing-intelligence.git
   cd housing-intelligence
   ```

3. **iCloud.** Sign in and let iCloud Drive's `HousingPipeline` folder download. In
   Finder, choose *Download Now* on it, so the Daniel's Law
   files (`address-removals.json` once any address is removed, and its
   `.published.json` ledger) are real files, not placeholders.
4. **Secrets.** Copy `.env` into the checkout and `rclone.conf` into
   `~/.config/rclone/`; then `wrangler login`. The Google key for the Tableau Sheet is
   not copied: make a new one ([Tableau Public](#tableau-public)).
5. **Dependencies and database.** `make setup`, then `make db-up`, then link the
   backups folder into the checkout:

   ```bash
   ln -s ~/Library/Mobile\ Documents/com~apple~CloudDocs/HousingPipeline/backups data/backups
   ```
6. **The warehouse.** Download the newest dump from iCloud, restore it, then confirm the
   schema is current:

   ```bash
   brctl download data/backups/hip-YYYY-MM-DD.dump   # wait until Finder shows no cloud icon
   docker exec -i hip-postgres pg_restore -U hip -d hip --clean --if-exists --no-owner \
     < data/backups/hip-YYYY-MM-DD.dump
   make migrate
   ```

7. **The raw archive.** `uv run hip archive pull` copies every manifest and index down
   (no release files); each stage then fetches the files it reads.
8. **Prove it works.** `make api` and open `http://localhost:8000/health`; then
   `make publish`, `make deploy` and `make check-live`. The first run builds Parquet and
   DuckDB again from the archive.
9. **Scheduled jobs.** Copy the three files in `scripts/launchd/` to `~/Library/LaunchAgents/`
   and `launchctl load` each (the comment at the top of each file has the commands).
   Run the weekly one by hand first: `uv run python scripts/scheduled_refresh.py`.
10. **Commit hooks.** `make hooks`: ruff and the secrets-file guard at each commit. The
    Claude Code guard against hand edits to `docs/STORIES.md` needs nothing: it is in the
    repository's `.claude/settings.json`, and the hook reads its input with `jq`, which macOS
    ships.

**Not yet rehearsed (2026-11-29):** steps 6 and 7 together on an empty Mac. The restore
alone is proven by `make restore-check`; how long the first refresh and publish take
when Parquet and DuckDB must be rebuilt from the archive has not been measured. TODO.md
tracks the rehearsal.
