#!/usr/bin/env python3
"""Who reads the site and its data, from Cloudflare's zone analytics.

Step 1 of the domain move.

Run before and after the domain move (docs/TODO.md) to see what the old addresses still
receive: requests and status codes per host, page views by kind of visitor, the most-read
pages, the most-requested missing addresses, and which programs read the data host.

    .venv/bin/python scripts/traffic_report.py            # last 30 days, both hosts
    .venv/bin/python scripts/traffic_report.py --days 7 \\
        --zone jasonli.app --host housing.jasonli.app

Reads Cloudflare's GraphQL Analytics API (`httpRequestsAdaptiveGroups`), not Worker logs:
the site is static assets, which never reach the Worker and so never appear in its logs,
and Workers Logs have been billed by volume since 2026-12-01. The free plan keeps 31 days
and samples requests, so every count is an estimate (in multiples of the sample rate,
usually 10).

The token is `CLOUDFLARE_ANALYTICS_TOKEN`, read from the environment or `.env`: a
read-only token limited to the `jasonli.app` and `housingintelligence.app` zones
(Analytics: Read, Zone: Read), created 2026-12-04 and expiring 2027-03-04. It is sent
only to api.cloudflare.com and never printed.

Every query counts only `requestSource: "eyeball"`, requests from outside Cloudflare.
Without it, Cloudflare's own Early Hints cache fill dominates: 145,820 of the site's
648,260 requests from 2026-11-05 to 2026-12-04, every one a 504 with no body, which reads
as an outage that is not there.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOKEN_VAR = "CLOUDFLARE_ANALYTICS_TOKEN"
API = "https://api.cloudflare.com/client/v4"
ZONE = "housingintelligence.app"
SITE = "housingintelligence.app"
DATA = "data.housingintelligence.app"
OLD_DATA = "housing-data.jasonli.app"
MAX_DAYS = 30  # the free plan's longest query; data older than 31 days is gone


def load_token(env_file: Path = REPO_ROOT / ".env") -> str:
    """The token from the environment, else from `.env`. Never echoed."""
    token = os.environ.get(TOKEN_VAR, "").strip()
    if not token and env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith(f"{TOKEN_VAR}="):
                token = line.split("=", 1)[1].strip()
    if not token:
        sys.exit(
            f"{TOKEN_VAR} is not set (environment or .env); see docs/RUNBOOK.md, Traffic."
        )
    return token


def window(days: int, now: datetime | None = None) -> tuple[str, str]:
    """ISO start and end of the last `days` days, held inside what the plan allows."""
    days = max(1, min(days, MAX_DAYS))
    end = (now or datetime.now(UTC)).replace(microsecond=0)
    # An hour short of the full span, so a query is never refused as too long.
    start = end - timedelta(days=days) + timedelta(hours=1)
    iso = lambda t: t.isoformat().replace("+00:00", "Z")  # noqa: E731
    return iso(start), iso(end)


def groups_query(
    zone_id: str,
    start: str,
    end: str,
    dimensions: str,
    filters: Mapping[str, object],
    *,
    limit: int = 20,
    order: str = "count_DESC",
) -> str:
    """One `httpRequestsAdaptiveGroups` query, always limited to outside requests."""
    terms = {
        "datetime_geq": start,
        "datetime_leq": end,
        "requestSource": "eyeball",
        **filters,
    }
    where = ", ".join(f"{key}: {json.dumps(value)}" for key, value in terms.items())
    return (
        f'{{viewer{{zones(filter: {{zoneTag: "{zone_id}"}}){{'
        f"httpRequestsAdaptiveGroups(limit: {limit}, orderBy: [{order}], "
        f"filter: {{{where}}})"
        f"{{count dimensions{{{dimensions}}}}}}}}}}}"
    )


class Cloudflare:
    def __init__(self, token: str) -> None:
        self._token = token

    def call(self, path: str, body: dict | None = None) -> dict:
        request = urllib.request.Request(
            API + path,
            data=json.dumps(body).encode() if body else None,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            return json.load(error)

    def zone_id(self, name: str) -> str:
        found = self.call(f"/zones?name={name}")
        if not found.get("success") or not found.get("result"):
            sys.exit(f"Cloudflare did not return zone {name}: {found.get('errors')}")
        return found["result"][0]["id"]

    def groups(self, query: str) -> list[dict]:
        answer = self.call("/graphql", {"query": query})
        if answer.get("errors"):
            sys.exit(f"Cloudflare refused the query: {answer['errors']}")
        return answer["data"]["viewer"]["zones"][0]["httpRequestsAdaptiveGroups"]


def _table(title: str, rows: list[dict], label) -> None:
    print(f"\n{title}")
    if not rows:
        print("  (none)")
    for row in rows:
        print(f"  {row['count']:>9,}  {label(row['dimensions'])}")


def report(
    cf: Cloudflare, zone: str, zone_id: str, start: str, end: str, hosts: list[str]
) -> None:
    def q(dims: str, filters: Mapping[str, object], **kw) -> list[dict]:
        return cf.groups(groups_query(zone_id, start, end, dims, filters, **kw))

    print(f"{zone}, {start} to {end}.")
    print("Outside requests only; counts are sampled estimates.")
    for host in hosts:
        on = {"clientRequestHTTPHost": host}
        print(f"\n=== {host}")
        _table(
            "Requests by status",
            q("edgeResponseStatus", on, limit=10),
            lambda d: d["edgeResponseStatus"],
        )
        pages = {**on, "edgeResponseContentTypeName": "html", "edgeResponseStatus": 200}
        _table(
            "Page views by visitor ('not a known bot' still includes crawlers)",
            q("verifiedBotCategory", pages, limit=10),
            lambda d: d["verifiedBotCategory"] or "(not a known bot)",
        )
        _table(
            "Most-read pages, not known bots",
            q("clientRequestPath", {**pages, "verifiedBotCategory": ""}, limit=15),
            lambda d: d["clientRequestPath"],
        )
        _table(
            "Most-requested missing addresses",
            q(
                "clientRequestPath verifiedBotCategory",
                {**on, "edgeResponseStatus": 404},
                limit=20,
            ),
            lambda d: (
                f"{d['clientRequestPath'][:90]}  {d['verifiedBotCategory']}".rstrip()
            ),
        )
        _table(
            "Moved addresses (301), the check after the domain move",
            q("clientRequestPath", {**on, "edgeResponseStatus": 301}, limit=10),
            lambda d: d["clientRequestPath"][:90],
        )
        if host in (DATA, OLD_DATA):
            _table(
                "Programs reading data files, not known bots (outside use shows up here)",
                q(
                    "userAgent",
                    {**on, "edgeResponseStatus": 200, "verifiedBotCategory": ""},
                    limit=15,
                ),
                lambda d: d["userAgent"][:100],
            )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--days", type=int, default=MAX_DAYS, help=f"1 to {MAX_DAYS} (default {MAX_DAYS})"
    )
    parser.add_argument(
        "--host", action="append", help=f"repeatable; default {SITE} and {DATA}"
    )
    parser.add_argument(
        "--zone",
        default=ZONE,
        help=f"the Cloudflare zone the hosts are in (default {ZONE})",
    )
    args = parser.parse_args(argv)
    cf = Cloudflare(load_token())
    start, end = window(args.days)
    report(cf, args.zone, cf.zone_id(args.zone), start, end, args.host or [SITE, DATA])


if __name__ == "__main__":
    main()
