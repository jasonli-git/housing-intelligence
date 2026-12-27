# Housing Intelligence Platform.
# Every target is run from the repo root. `make` on its own lists what is available.

.DEFAULT_GOAL := help
.PHONY: help backup restore-check check-terms check-accessibility check-pages screenshots publish-status setup setup-eval venv-fix hooks rollback data-dirs db-up db-down db-logs migrate pipeline refresh prune-raw archive-push \
        archive-status archive-trim publish r2-cors \
        check-dist check-live clean-dist deploy old-domain-redirects check-old-domain api web \
        test test-all test-py test-web lint format check-config dbt-debug eval clean

SITE_PACKAGES = $(wildcard .venv/lib/python*/site-packages)

# Every recipe below runs with src/ on the import path, so nothing depends on the
# editable install's .pth file. uv sets macOS's UF_HIDDEN flag on .pth files and
# CPython's site.py skips hidden .pth files, which silently breaks `import hip` after
# any sync (ARCHITECTURE #24). PYTHONPATH is immune to that and portable.
export PYTHONPATH := $(CURDIR)/src

help:  ## List available targets
	@grep -hE '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk -F':.*## ' '{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

setup:  ## Install Python and Node dependencies, create local data dirs
	uv sync --group dev --group dbt
	$(MAKE) venv-fix
	@# Asks the config where the tiers are rather than assuming ./data, so a setup run
	@# with HIP_DATA_DIR set does not leave an unused data/ in the repo. Every write
	@# path creates its own parents anyway; this just makes a fresh tree visible.
	$(MAKE) data-dirs
	cd web && npm install
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example")
	$(MAKE) hooks

setup-eval:  ## Also install the optional mlx + eval groups (Milestone 8, Apple silicon)
	@# `uv sync` makes the environment match exactly the groups named, so syncing
	@# without these REMOVES them — plain `make setup` uninstalls mlx-lm and anthropic.
	@# Run this instead whenever the evaluation harness is needed (ARCHITECTURE #56).
	uv sync --group dev --group dbt --group mlx --group eval
	$(MAKE) venv-fix

eval:  ## Full evaluation into a new run: make eval RUN=v3 (hours; hosted models and judging are billed)
	@# Split into four commands rather than one because the stages have very different
	@# costs: generation is hours of local inference and resumable, judging is billed.
	@# RUN has no default. Every earlier run is frozen, and a default of `v1` is how the
	@# bare commands could rewrite it (ARCHITECTURE #103). `hip eval run` without
	@# --model runs every declared candidate; run the stages by hand to name fewer.
	@test -n "$(RUN)" || { echo "usage: make eval RUN=<new run name>" >&2; exit 2; }
	uv run hip eval scenarios --run $(RUN)
	uv run hip eval run --run $(RUN)
	uv run hip eval judge --run $(RUN)
	uv run hip eval report --run $(RUN)

data-dirs:  ## Create the storage tiers wherever the config points them
	@.venv/bin/python -c "\
from pathlib import Path; from hip.config import get_settings; s = get_settings(); \
dirs = [s.raw_dir, s.parquet_dir, s.duckdb_path.parent, s.packets_dir, s.reports_dir / 'validation']; \
[d.mkdir(parents=True, exist_ok=True) for d in dirs]; \
print('\n'.join(str(d) for d in dirs))"

venv-fix:  ## Un-hide .pth files so bare `uv run hip` works (see ARCHITECTURE #24)
	@# Only needed outside make: every make target already exports PYTHONPATH. uv
	@# re-hides these on each sync, so re-run this whenever `uv run hip` starts failing
	@# with ModuleNotFoundError.
	@-chflags nohidden $(SITE_PACKAGES)/*.pth 2>/dev/null || true
	@.venv/bin/python -c "import hip" 2>/dev/null \
		&& echo "venv OK: bare 'uv run hip' works" \
		|| echo "still broken outside make; use make targets, which set PYTHONPATH"

db-up:  ## Start Postgres + PostGIS (requires Docker)
	docker compose up -d
	@echo "Waiting for Postgres to report healthy..."
	@until [ "$$(docker inspect -f '{{.State.Health.Status}}' hip-postgres)" = healthy ]; \
		do sleep 1; done
	@echo "Postgres ready."

db-down:  ## Stop Postgres (data volume is preserved)
	docker compose down

db-logs:  ## Tail Postgres logs
	docker compose logs -f postgres

migrate:  ## Apply Alembic migrations to the warehouse
	uv run alembic upgrade head

pipeline:  ## Full pipeline: acquire -> land -> stage -> geocode -> validate -> load -> analyze -> pack
	@# Each stage persists before the next begins, so any one can be re-run alone.
	@# `validate` is a gate: a non-zero exit here stops the load, and make stops with it.
	uv run hip acquire
	uv run hip land
	uv run hip stage
	uv run hip geocode
	uv run hip validate
	uv run hip load
	uv run hip analyze
	uv run hip pack --report

refresh:  ## Ask every publisher what changed, and rebuild only if something did
	@# For interactive use. **Do not schedule this one**: make collapses any failing
	@# recipe to its own exit 2, so a scheduler reading it cannot tell "completed with a
	@# publisher down" (3) from "the pipeline broke" (1). Schedule `uv run hip refresh`
	@# directly, which is what README documents.
	uv run hip refresh

prune-raw:  ## Show raw releases nothing points at (add ARGS=--apply to delete)
	uv run hip prune-raw $(ARGS)

archive-push:  ## Copy raw files the R2 archive lacks up to it (HIP_ARCHIVE_REMOTE)
	uv run hip archive push

archive-status:  ## How much of data/raw/ the R2 archive holds
	uv run hip archive status

archive-trim:  ## Show local raw files R2 holds and can go (add ARGS=--apply to delete)
	uv run hip archive trim $(ARGS)

backup:  ## Copy the warehouse to iCloud Drive's backups folder: 8 weeks and 12 months
	uv run hip backup

restore-check:  ## Restore the newest backup into a scratch database and compare row counts
	uv run hip restore-check

api:  ## Run the API on http://localhost:8000 (docs at /docs)
	uv run uvicorn hip.api.main:app --reload --port 8000

web:  ## Run the dashboard on http://localhost:3000
	cd web && npm run dev

test:  ## Run both test suites, slow Python tests left out (about a minute)
	uv run pytest -m "not slow"
	@# The dashboard suite covers the pure chart arithmetic. Skipped rather than failed
	@# when node_modules is absent, so `make test` still works before `make setup`.
	@# publication:test holds the site Worker's redirect tests (#454).
	@if [ -d web/node_modules ]; then \
		cd web && npm test --silent && npm run --silent publication:test; \
	else \
		echo "web/node_modules missing — skipping dashboard tests (run make setup)"; \
	fi

test-all:  ## Every test, the slow analytics and publish ones too — before a merge
	uv run pytest
	@if [ -d web/node_modules ]; then \
		cd web && npm test --silent && npm run --silent publication:test; \
	else \
		echo "web/node_modules missing — skipping dashboard tests (run make setup)"; \
	fi

test-py:  ## Run the Python test suite alone, slow tests included
	uv run pytest

test-web:  ## Run the dashboard test suite alone
	cd web && npm test

hooks:  ## Run ruff on staged Python files before each commit (once per checkout)
	@# A setting in this checkout's git config, so it covers every agent working here.
	git config core.hooksPath .githooks
	@echo "pre-commit hook active: ruff checks staged Python files"

lint:  ## Lint and type-check
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

format:  ## Auto-format and apply safe lint fixes
	uv run ruff check --fix .
	uv run ruff format .

check-config:  ## Validate config/*.yml and cross-check them
	uv run hip check-config

dbt-debug:  ## Verify dbt can reach both targets
	uv run dbt debug --project-dir dbt --profiles-dir dbt --target duckdb
	uv run dbt debug --project-dir dbt --profiles-dir dbt --target postgres

# Deployment configuration. In the Makefile rather than in .env on purpose: none of it
# is secret — the artifact URL is embedded in 1,135 public pages — and .env is both
# gitignored and documented as "secrets and paths only, never product configuration".
# Keeping it here means a fresh clone builds correctly instead of silently baking in
# localhost, and one file states where this project deploys. Override per-invocation
# with `make publish ARTIFACT_URL=...` when testing against somewhere else.
#
# The names are fixed rather than passed in because the failure they prevent is a
# mistyped path: `rclone sync` deletes destination files absent from the source, so the
# wrong bucket does not merely upload badly, it erases whatever was there.
R2_BUCKET     ?= housing-artifacts
R2_REMOTE     ?= r2
# Private: what the last deploy replaced, for `make rollback` (#359). Never served — it
# can hold addresses withdrawn under Daniel's Law since.
R2_BACKUP_BUCKET ?= housing-artifacts-previous
# A clock line before each step of publish, deploy and check-live, so a slow run says
# which step was slow: on 2026-10-07 a full deploy took 18-27 minutes, and only the two
# uploads could be timed from their own output.
STAMP = @echo "[$$(date +%H:%M:%S)] $(1)"
SITE_URL      ?= https://housingintelligence.app
ARTIFACT_URL  ?= https://data.housingintelligence.app

publish:  ## Build both halves of the deployable site into dist/
	@# Two directories on purpose, not one merged tree (ARCHITECTURE #68). They go to
	@# different hosts: the HTML to a static page host, which caps files per deployment,
	@# and the JSON/Markdown artifacts to object storage, which does not. Merging them
	@# would fit New Jersey and break at the Northeast.
	@#
	@# The API has to be running: a static export fetches its data at build time. It is
	@# started here and stopped again, so `make publish` is one command rather than two
	@# terminals.
	@echo "Artifact origin: $(ARTIFACT_URL)"
	@# Next's incremental cache is keyed on source, not on data fetched during the
	@# build. A component whose markup is unchanged but whose API response has gained a
	@# field is served from cache, so on 2026-09-05 every source link in the footer
	@# rendered with no href at all while the artifact beside it held the right value.
	@# A publish is not a dev loop: correctness beats the seconds a warm cache saves.
	$(call STAMP,publish: clean build started)
	rm -rf dist web/.next web/out
	uv run hip publish --out dist/artifacts
	@# Place photos (#368) ride with the artifacts: the R2 sync deletes what it was not given.
	node web/scripts/make-photos.mjs --out dist/artifacts/photos
	$(call STAMP,publish: artifacts written; starting the API for the page export)
	@uv run uvicorn hip.api.main:app --port 8000 > /tmp/hip-publish-api.log 2>&1 & \
	  echo $$! > /tmp/hip-publish-api.pid; \
	  until curl -sf http://localhost:8000/health > /dev/null; do sleep 1; done; \
	  echo "API ready."
	$(call STAMP,publish: page export started)
	@cd web && NEXT_PUBLIC_ARTIFACT_URL=$(ARTIFACT_URL) npm run build; status=$$?; \
	  kill $$(cat /tmp/hip-publish-api.pid) 2>/dev/null; rm -f /tmp/hip-publish-api.pid; \
	  exit $$status
	@# Moved, not copied, and Next's build cache dropped: both are rebuilt from scratch
	@# by the next publish anyway (the `rm -rf` above), and keeping them held two more
	@# copies of the site, about 6.4 GB of disk at 14,000 pages (2026-10-02).
	mkdir -p dist && mv web/out dist/site && rm -rf web/.next
	@# The Worker bundles this beside the site, not in it (ARCHITECTURE #454).
	cp web/.publication/legacy-redirects.json dist/legacy-redirects.json
	$(call STAMP,publish: done)
	@echo
	@echo "dist/artifacts  $$(find dist/artifacts -type f | wc -l | tr -d ' ') files, $$(du -sh dist/artifacts | cut -f1)  -> object storage (R2)"
	@echo "dist/site       $$(find dist/site -type f | wc -l | tr -d ' ') files, $$(du -sh dist/site | cut -f1)  -> Workers static assets"

check-dist:  ## Verify dist/ is complete and was built for production
	@test -f dist/artifacts/manifest.json || { \
	  echo "dist/artifacts/manifest.json missing — run 'make publish' first"; exit 1; }
	@test -f dist/legacy-redirects.json || { \
	  echo "dist/legacy-redirects.json missing — the Worker cannot be built; run 'make publish'"; exit 1; }
	@test ! -e dist/site/_redirects || { \
	  echo "dist/site/_redirects would bring back the 2,000-rule cap (ARCHITECTURE #454)"; exit 1; }
	@test -f dist/site/index.html || { \
	  echo "dist/site/index.html missing — run 'make publish' first"; exit 1; }
	uv run python scripts/check_list_completeness.py dist/artifacts
	@# A static export bakes the artifact origin into every page, so localhost in the
	@# output means the whole site would ship with dead download links. Caught here
	@# rather than by a reader clicking one.
	@if grep -rl "localhost:8000" dist/site --include="*.html" | head -1 | grep -q .; then \
	  echo "dist/site contains localhost links — rebuild with:"; \
	  echo "  NEXT_PUBLIC_ARTIFACT_URL=$(ARTIFACT_URL) make publish"; exit 1; fi
	@# A page whose data fetch failed during the build still renders — as an error
	@# message — and still counts as a page: on 2026-09-12 eleven county reports shipped
	@# reading "No report" from a build that reported success. Refuse any such page.
	@if grep -rqE '>(No report|Region not found)<' dist/site --include='*.html'; then \
	  echo "dist/site has pages built without their data (the API failed during the build):"; \
	  grep -rlE '>(No report|Region not found)<' dist/site --include='*.html' | head -10; exit 1; fi
	@echo "dist OK: $$(find dist/artifacts -type f | wc -l | tr -d ' ') artifacts, \
$$(find dist/site -type f | wc -l | tr -d ' ') site files"

check-live: check-dist  ## Verify the deployed site and artifacts match dist/
	$(call STAMP,check-live: started)
	cd web && SITE_URL='$(SITE_URL)' ARTIFACT_URL='$(ARTIFACT_URL)' node scripts/check-live.mjs
	$(call STAMP,check-live: done)

clean-dist:  ## Delete dist/ once a deploy has passed check-live (about 5 GB)
	@# `make publish` deletes and rebuilds dist/ from scratch, so between deploys it only
	@# serves a re-run of `make check-live`. Measured 2026-10-07: 5.3 GB on disk, the
	@# largest thing in the checkout. Run it after check-live passes, never before: the
	@# runbook's retry compares the live site with this tree.
	@if [ -d dist ]; then echo "Removing dist/ ($$(du -sh dist | cut -f1))"; rm -rf dist; \
	  else echo "dist/ is already gone"; fi

r2-cors:  ## Let the site's pages read the R2 artifacts (the property-tax lookup needs it)
	@# A standing bucket setting rather than part of `deploy`: it changes only when this
	@# file does. GET and HEAD from the site's own origin; nothing else (#291).
	npx wrangler r2 bucket cors set $(R2_BUCKET) --file config/r2-cors.json --force

check-terms: check-dist  ## Fail if a glossary word's first use on a page has no definition (#389, #392)
	@# Against the tree about to ship, served locally, so a failure stops the deploy before
	@# anything uploads rather than reporting a page already live.
	@cd web && { A11Y_ROOT=../dist/site A11Y_PORT=3005 node scripts/serve-accessibility.mjs > /dev/null & \
	  pid=$$!; sleep 1; TERMS_ORIGIN=http://localhost:3005 node scripts/check-terms.mjs; status=$$?; \
	  kill $$pid; exit $$status; }

check-accessibility: check-dist  ## Fail on any axe finding, skip-link or overflow error in the tree about to ship
	@# Thirteen pages (three of them visual stories) at 1440 and 390px, light and dark,
	@# collapsed and expanded (#309). It ran
	@# by hand only, and broke unnoticed between 2026-10-10 and 2026-10-20 (#404).
	@cd web && { A11Y_ROOT=../dist/site A11Y_PORT=3007 node scripts/serve-accessibility.mjs > /dev/null & \
	  pid=$$!; sleep 1; A11Y_ORIGIN=http://localhost:3007 node scripts/check-accessibility.mjs; status=$$?; \
	  [ $$status -eq 0 ] || echo "check-accessibility failed: details in /tmp/hip-accessibility.json"; \
	  kill $$pid; exit $$status; }

check-pages:  ## Run the glossary and accessibility checks on the pages this branch changes
	@cd web && node scripts/check-changed-pages.mjs

screenshots: check-dist  ## Capture the README's screenshots from dist/site into dist/artifacts (#393)
	@# From the tree about to ship, so the README always shows the deployed site. The
	@# images go up with the artifacts and are never committed (ARCHITECTURE #175).
	@cd web && { A11Y_ROOT=../dist/site A11Y_PORT=3006 node scripts/serve-accessibility.mjs > /dev/null & \
	  pid=$$!; sleep 1; SCREENSHOT_ORIGIN=http://localhost:3006 node scripts/capture-readme.mjs; status=$$?; \
	  kill $$pid; exit $$status; }

deploy: check-dist check-terms check-accessibility screenshots  ## Upload artifacts to R2 and the site to its Worker
	@# Keep a way back (#359): the private backup bucket is emptied, then given the list of
	@# keys live now and, through `--backup-dir`, every file this sync replaces or deletes.
	@# `make rollback` restores from it. Refuses up front if the bucket is unreachable,
	@# rather than deploying with no way back.
	@rclone lsf $(R2_REMOTE):$(R2_BACKUP_BUCKET) --max-depth 1 > /dev/null 2>&1 || { \
	  echo "The backup bucket $(R2_BACKUP_BUCKET) is not reachable. Create it (private, no"; \
	  echo "public domain) and give rclone's R2 token read and write on it; ARCHITECTURE #359."; \
	  exit 1; }
	$(call STAMP,deploy: backing up the live artifacts)
	rclone delete $(R2_REMOTE):$(R2_BACKUP_BUCKET)
	rclone lsf -R --files-only $(R2_REMOTE):$(R2_BUCKET) > /tmp/hip-live-keys.txt
	rclone copyto /tmp/hip-live-keys.txt $(R2_REMOTE):$(R2_BACKUP_BUCKET)/_keys.txt
	$(call STAMP,deploy: artifacts to R2 started)
	@# `status.json` is the weekly check's, not the build's (#411): never deleted here.
	rclone sync dist/artifacts $(R2_REMOTE):$(R2_BUCKET) --progress --checksum \
	  --exclude /status.json --backup-dir $(R2_REMOTE):$(R2_BACKUP_BUCKET)/files
	@# Screenshots keep their names across deploys, so the edge's default four-hour cache
	@# showed the README and home page the previous build's pictures (2026-10-23). Sent
	@# again, all ~100, with a five-minute lifetime: `--checksum` above skips an unchanged
	@# file, which would otherwise keep whatever cache header it was first uploaded with.
	rclone copy dist/artifacts/screenshots $(R2_REMOTE):$(R2_BUCKET)/screenshots \
	  --ignore-times --header-upload "Cache-Control: public, max-age=300"
	@# One Worker version holds the pages and the old-address redirects together
	@# (ARCHITECTURE #454); `wrangler.jsonc` names it. Unlike `wrangler pages deploy` it
	@# has no git-branch previews, so a deploy from any branch is production (#400's
	@# 2026-09-23 lesson no longer needs `--branch`).
	$(call STAMP,deploy: site to Workers started)
	wrangler deploy
	$(call STAMP,deploy: done)

old-domain-redirects:  ## Send the old addresses to housingintelligence.app (changes the live site at once)
	cd web && node scripts/check-old-domain.mjs --targets
	wrangler deploy --config config/old-domain-worker.json
	@sleep 20
	cd web && node scripts/check-old-domain.mjs

check-old-domain:  ## Check that the old addresses redirect to the new ones
	cd web && node scripts/check-old-domain.mjs

publish-status:  ## Publish when the sources were last checked (CHECKED_AT=, OUTCOME=current|unreachable)
	@# Written by the weekly refresh after a successful check, deploy or not (#411): the
	@# site's status link reads it, so a quiet Friday still shows it ran.
	@case "$(OUTCOME)" in current|unreachable) ;; *) echo "OUTCOME must be current or unreachable"; exit 1;; esac
	@echo "$(CHECKED_AT)" | grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}\+00:00$$' || { echo "CHECKED_AT must be an ISO UTC time"; exit 1; }
	@printf '{"checked_at":"%s","outcome":"%s"}\n' "$(CHECKED_AT)" "$(OUTCOME)" > /tmp/hip-status.json
	rclone copyto /tmp/hip-status.json $(R2_REMOTE):$(R2_BUCKET)/status.json \
	  --header-upload "Content-Type: application/json" --header-upload "Cache-Control: public, max-age=300"

rollback:  ## Restore the published data to the build before the last deploy (ARGS=--yes)
	@# Data half only, and never past a Daniel's Law removal; it prints how to roll the
	@# pages back to match in Cloudflare's dashboard (#359).
	uv run hip rollback --remote $(R2_REMOTE) --bucket $(R2_BUCKET) \
	  --backup $(R2_BACKUP_BUCKET) $(ARGS)

clean:  ## Remove build artifacts and caches (leaves data/ alone)
	rm -rf .pytest_cache .mypy_cache .ruff_cache dbt/target dbt/logs web/.next web/out dist
	find . -type d -name __pycache__ -not -path './.venv/*' -exec rm -rf {} +
