"""How fresh each source is, for a public page (Milestone 27).

Built from `source_discoveries` (`load_discoveries`, this module's write side),
`source_releases` (when it was acquired) and `config/sources.yml` (each source's name,
publisher and cadence) — because the whole reason this page exists is that *checked
today* must never read as *measured today*, and inventing a number to fill a gap would
be exactly that.

Two fields of `config/sources.yml` are never read here: `notes`, the maintainers' own
remarks, and `fallback`, which ARCHITECTURE
#211 records as internal — the plan for the day a source stops answering, not a
public claim about it.

**Four statuses, not the six once sketched, and why the other two are not here.**
`current`, `pending` and `unreachable` come straight from the discovery row's
`outcome` and `pending`. `not_tracked` is no row at all, which is the honest answer
for two different reasons this page cannot tell apart without more than
`source_discoveries` records: a source Milestone 26 never gave a `discover()` — most
of them are `current`-vintage (Zillow, FRED, FHFA), fresh-checked every refresh by
*revalidation* (ARCHITECTURE #188 — "has this exact file changed", a different
question from discovery's "does something newer exist") rather than discovery, and
whose check timestamp is not durably recorded anywhere this page reads from yet; or a
source pinned on purpose, like `census_tiger` (#206). Neither means neglect, so
`not_tracked` says "no discovery record", not "not checked" — a claim this page cannot
back for the first case. (A source never fetched at all, like `njgin_parcels`, is left
out of the report rather than given a status: see `build_report`.)

*Delayed* would need a per-source expected-release calendar this platform does not
keep — MOD-IV's own history (2019, 2021, 2022, 2023, 2024, 2025, no fixed month) is
exactly the case where guessing one would read as more precision than exists.
*Superseded* would need this page to join `fact_revision`, which is the "what changed"
page's job, not this one's. Both are recorded here as what they need, not faked to
fill out a list.

**"Next release" is what the publisher said, or nothing.** A release already published
and waiting to take effect states its own date (`pending_from`). Otherwise the date
comes from the publisher's own calendar, recorded by hand in `config/sources.yml`
(`release_calendar`, #298, amending this file's first rule of no schedule at all): the
announced dates still ahead, or the weekday a weekly release keeps, with the calendar's
address so a reader can check it. Nothing is inferred from a source's history — MOD-IV's
gaps are why — and a source whose publisher announces no date says so. A date a
publisher told the project directly, by email or a records request, is the exception
(2026-10-10, ARCHITECTURE #370): it comes from the source's `inquiries`, only where no
calendar exists, marked `expected_by="inquiry"` so the page shows it as the project's
own reporting with the publisher's words. `nj_modiv`'s February 2027 is the first.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from hip import __version__
from hip.config import REPO_ROOT, Inquiry, ReleaseDate, Source, Weekday
from hip.warehouse.determinations import income_limits_in_force

Status = Literal["current", "pending", "unreachable", "not_tracked"]


class SourceFreshness(BaseModel):
    source_id: str
    name: str
    publisher: str
    cadence: str
    # Whose places it covers (Milestone 70): "nj_pa", "nj", "pa" or "national".
    coverage: str
    # A snapshot, not figures for a period (config `snapshot`): the page shows when it
    # was taken rather than a period it "covers up to".
    snapshot: bool = False
    # Downloaded by hand (config `manual`), and where the publisher's dataset is
    # (config `homepage`), both shown on the freshness page (Milestone 71).
    manual: bool = False
    homepage: str | None = None
    status: Status
    # The newest period actually loaded into the warehouse, not merely discovered — a
    # refresh can find a newer release and not yet have processed it.
    period_observed_start: str | None = None
    period_observed_end: str | None = None
    # For a determination a publisher sets for a year — HUD's income limits — the day
    # the newest one took effect (#350). Its loaded period runs to 31 December, which a
    # reader would take for "data through December".
    in_force_from: str | None = None
    # What the publisher itself said, read at acquisition (`source_discoveries`).
    published: str | None = None
    checked_at: datetime | None = None
    pending: str | None = None
    pending_from: str | None = None
    # When this source's data was last downloaded, from `source_releases`.
    acquired_at: datetime | None = None
    # The publisher's calendar (#298): its announced releases from the day this report
    # was built, or the weekday of a weekly one, and where it says so. The page picks
    # the next from the reader's own clock, so a quiet week cannot leave a passed date.
    expected: list[ReleaseDate] = []
    expected_weekly: Weekday | None = None
    calendar_url: str | None = None
    # Where `expected` came from: the publisher's calendar, or what it told the project
    # directly (#370), which the page marks as the project's own reporting.
    expected_by: Literal["calendar", "inquiry"] | None = None
    inquiries: list[Inquiry] = []


class FreshnessReport(BaseModel):
    site_version: str
    generated_at: datetime
    sources: list[SourceFreshness]


def _status(discovery: dict[str, object] | None) -> Status:
    if discovery is None:
        return "not_tracked"
    if discovery["outcome"] == "unreachable":
        return "unreachable"
    if discovery["pending"]:
        return "pending"
    return "current"


def _not_yet_past(release: ReleaseDate, today: date) -> bool:
    """A release still to come, or under way: a month-precise one counts until its month
    ends, since the publisher has not said which day."""
    if release.precision == "month":
        return (release.day.year, release.day.month) >= (today.year, today.month)
    return release.day >= today


def _published_date(value: str | None) -> str | None:
    """A discovery's `published`, as an ISO date — or nothing, never a garbled string.

    Adapters record what their publisher said, in the publisher's own form: MOD-IV's
    metadata gives an ISO date ("2025-09-11"), while a probe's `Last-Modified` header is
    an HTTP date ("Wed, 11 Mar 2026 18:40:37 GMT", NJ's tax-rate workbook). Found on the
    freshness page, which printed the second as "Nov NaN, Wed,".
    """
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        pass
    try:
        return parsedate_to_datetime(value).date().isoformat()
    except (TypeError, ValueError):
        return None


def _changelog_version(changelog_path: Path) -> str:
    """The newest `## [X.Y.Z]` heading in CHANGELOG.md, the site's own version record.

    `hip.__version__` reads installed package metadata, which this project has never
    bumped alongside a release (`pyproject.toml` stays at a dev placeholder) — the
    changelog is the one file a version actually gets written to.
    """
    if changelog_path.exists():
        for line in changelog_path.read_text().splitlines():
            if line.startswith("## ["):
                return line[4 : line.index("]")]
    return __version__


def build_report(
    session: Session,
    sources: dict[str, Source],
    changelog_path: Path | None = None,
) -> FreshnessReport:
    changelog_path = (
        changelog_path if changelog_path is not None else REPO_ROOT / "CHANGELOG.md"
    )

    discoveries = {
        row["source_id"]: dict(row)
        for row in session.execute(
            text(
                """
                SELECT source_id, outcome, published, checked_at, pending, pending_from
                FROM source_discoveries
                """
            )
        ).mappings()
    }
    observed = {
        row["source_id"]: (row["start"], row["end"])
        for row in session.execute(
            text(
                """
                SELECT source_id, min(period_start)::text AS start,
                       max(period_end)::text AS "end"
                FROM (
                    SELECT m.source_id, f.period_start, f.period_end
                    FROM fact_metric_observation f
                    JOIN metrics m ON m.metric_id = f.metric_id
                    UNION ALL
                    SELECT source_id, snapshot, snapshot
                    FROM affordable_housing_records
                    UNION ALL
                    SELECT source_id,
                           coalesce((payload->>'first_sample')::date, snapshot),
                           coalesce((payload->>'last_sample')::date, snapshot)
                    FROM infrastructure_records
                    UNION ALL
                    SELECT source_id, snapshot, snapshot FROM community_records
                ) observed
                GROUP BY source_id
                """
            )
        ).mappings()
    }
    acquired = {
        row["source_id"]: row["fetched_at"]
        for row in session.execute(
            text(
                """
                SELECT source_id, max(fetched_at) AS fetched_at
                FROM source_releases
                GROUP BY source_id
                """
            )
        ).mappings()
    }

    rows = []
    for source_id, source in sorted(sources.items()):
        # The same set the site footer credits: sources actually downloaded, less the
        # platform's own computed layer. A configured source never fetched — like
        # `njgin_parcels`, whose own entry says so — has nothing to be fresh about, and
        # `hip_derived`'s freshness is "was `hip analyze` re-run", which is the "what
        # changed" page's question, not a publisher's.
        if source_id == "hip_derived" or source_id not in acquired:
            continue
        discovery = discoveries.get(source_id)
        start, end = observed.get(source_id, (None, None))
        calendar = source.release_calendar
        today = datetime.now(UTC).date()
        # A published calendar outranks a date told by email: it is the public record.
        told = [
            i.expected
            for i in source.inquiries
            if i.expected and _not_yet_past(i.expected, today)
        ]
        expected = (
            [d for d in calendar.dates if _not_yet_past(d, today)] if calendar else told
        )
        rows.append(
            SourceFreshness(
                source_id=source_id,
                name=source.name,
                publisher=source.publisher,
                cadence=source.cadence,
                coverage=source.coverage,
                snapshot=source.snapshot,
                manual=source.manual,
                homepage=source.homepage or source.url,
                status=_status(discovery),
                period_observed_start=start,
                period_observed_end=end,
                in_force_from=(
                    in_force.isoformat()
                    if source_id == "hud"
                    and end
                    and (in_force := income_limits_in_force(int(end[:4])))
                    else None
                ),
                published=_published_date(discovery["published"]) if discovery else None,
                checked_at=discovery["checked_at"] if discovery else None,
                pending=discovery["pending"] if discovery else None,
                pending_from=(
                    discovery["pending_from"].isoformat()
                    if discovery and discovery["pending_from"]
                    else None
                ),
                acquired_at=acquired.get(source_id),
                expected=expected,
                expected_weekly=calendar.weekly if calendar else None,
                calendar_url=calendar.url if calendar else None,
                expected_by=(
                    ("calendar" if calendar else "inquiry")
                    if (expected or calendar)
                    else None
                ),
                inquiries=source.inquiries,
            )
        )

    return FreshnessReport(
        site_version=_changelog_version(changelog_path),
        generated_at=datetime.now(UTC),
        sources=rows,
    )


def page_changes(published: dict[str, Any] | None, current: FreshnessReport) -> list[str]:
    """The sources whose line on the published freshness page would now read differently.

    What decides whether a week in which no figure moved still rebuilds the site
    (ARCHITECTURE #232): a publisher out of reach, or back, or a release now waiting,
    is news the page should carry within the week. Compared on what a reader sees
    change — each source's status and any pending release — and never on dates, which
    move with every week's checks and would rebuild the site every Friday, ending "a
    quiet week costs nothing" (#217). `published` is the live `freshness.json`, or
    None when there is none, which changes every line.
    """
    now = {s.source_id: (s.status, s.pending) for s in current.sources}
    if published is None:
        return sorted(now)
    then = {
        s["source_id"]: (s["status"], s.get("pending"))
        for s in published.get("sources", [])
    }
    return sorted(k for k in now.keys() | then.keys() if now.get(k) != then.get(k))
