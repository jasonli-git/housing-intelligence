"""Settings and YAML configuration loading.

Importable from any module (see the dependency rule in ARCHITECTURE.md). Environment
supplies secrets and machine-local paths; the three YAML files under ``config/`` supply
everything a reader would want to see in version control: which sources exist, which
geographies are in scope (ARCHITECTURE #14), and what each metric means.
"""

from __future__ import annotations

import os
import re
from datetime import UTC, date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

RegionLevel = Literal["state", "county", "municipality", "zip", "tract", "parcel"]
Cadence = Literal["weekly", "monthly", "quarterly", "semiannual", "annual", "irregular"]
Direction = Literal["higher_is_better", "lower_is_better", "neutral"]

# What kind of figure a metric is (SPEC principle 11, Milestone 31), shown beside it
# wherever a table lists it. Observed kinds first: a survey estimate carries sampling
# error (principle 12); an administrative record counts what records say; an official
# determination is a figure an agency sets and publishes as its own (SPEC v1.4); a
# published benchmark is an average the publisher reports without a margin. Then the
# platform's own arithmetic, and the modelled figures a publisher estimates rather than
# counts. Nothing on the site is a forecast.
RecordType = Literal[
    "survey",
    "administrative",
    "determination",
    "benchmark",
    "calculated",
    "modelled",
]
RECORD_TYPE_LABELS: dict[RecordType, str] = {
    "survey": "Survey estimate",
    "administrative": "Administrative records",
    "determination": "Official determination",
    "benchmark": "Published benchmark",
    "calculated": "Calculated here",
    "modelled": "Modelled estimate",
}

# What a source's terms let the site do with its figures (Milestone 31, ARCHITECTURE
# #269), least restrictive first — the order a calculated figure's licence is taken
# from: it inherits the most restrictive of its inputs'. `display_only` may be shown,
# credited, and nothing more: it is left out of every CSV download (the site's own JSON
# still carries it, as part of showing it — #269). `derived` is the
# platform's own source, whose figures take their inputs' class instead.
LicenceClass = Literal[
    "public_domain",
    "public_record",
    "attribution",
    "non_commercial",
    "display_only",
    "derived",
]
LICENCE_ORDER: tuple[LicenceClass, ...] = (
    "public_domain",
    "public_record",
    "attribution",
    "non_commercial",
    "display_only",
)

# Whether a source's terms allow each commercial use the owner is weighing (Milestone
# 32, ARCHITECTURE #277): `ads`, the free site carrying advertising or a sponsor, and
# `paid`, figures behind a subscription. Most permissive first, so a calculated figure
# takes the least permissive of its inputs', as its licence class does. `unclear` means
# the terms neither grant nor forbid the use in words a reader could rely on.
CommercialUse = Literal["ads", "paid"]
COMMERCIAL_USES: tuple[CommercialUse, ...] = ("ads", "paid")
CommercialRight = Literal["allowed", "unclear", "not_allowed"]
RIGHT_ORDER: tuple[CommercialRight, ...] = ("allowed", "unclear", "not_allowed")

REPO_ROOT = Path(__file__).resolve().parents[2]

# ${VAR} or ${VAR:-fallback}
_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")

# Static federal reference data, not scope. Lives here because `hip.sources` needs it to
# build per-state download URLs and may not import `hip.geography` (the dependency rule
# runs one way). All 50 states plus DC and PR, so expanding scope never needs a code
# change — only an edit to config/geography.yml (#14).
STATE_FIPS: dict[str, str] = {
    "AL": "01",
    "AK": "02",
    "AZ": "04",
    "AR": "05",
    "CA": "06",
    "CO": "08",
    "CT": "09",
    "DE": "10",
    "DC": "11",
    "FL": "12",
    "GA": "13",
    "HI": "15",
    "ID": "16",
    "IL": "17",
    "IN": "18",
    "IA": "19",
    "KS": "20",
    "KY": "21",
    "LA": "22",
    "ME": "23",
    "MD": "24",
    "MA": "25",
    "MI": "26",
    "MN": "27",
    "MS": "28",
    "MO": "29",
    "MT": "30",
    "NE": "31",
    "NV": "32",
    "NH": "33",
    "NJ": "34",
    "NM": "35",
    "NY": "36",
    "NC": "37",
    "ND": "38",
    "OH": "39",
    "OK": "40",
    "OR": "41",
    "PA": "42",
    "RI": "44",
    "SC": "45",
    "SD": "46",
    "TN": "47",
    "TX": "48",
    "UT": "49",
    "VT": "50",
    "VA": "51",
    "WA": "53",
    "WV": "54",
    "WI": "55",
    "WY": "56",
    "PR": "72",
}


# The 50 states a covered state is ranked among (Milestone 72): STATE_FIPS without DC
# and Puerto Rico, which behave like a city and a territory (owner, 2026-12-15).
FIFTY_STATES: tuple[str, ...] = tuple(s for s in STATE_FIPS if s not in ("DC", "PR"))


def fips_for(state_code: str) -> str:
    """FIPS code for a two-letter state code, or a ConfigError naming the bad value."""
    try:
        return STATE_FIPS[state_code.upper()]
    except KeyError:
        raise ConfigError(
            f"geography.yml: scope.states: '{state_code}' is not a known state code"
        ) from None


class ConfigError(Exception):
    """Raised when a config file is missing, malformed, or fails validation.

    The message always names the file and the key path, so a typo in a 200-line YAML
    file does not turn into a hunt.
    """


class Settings(BaseSettings):
    """Machine-local settings. Secrets and paths only — never product configuration."""

    model_config = SettingsConfigDict(env_prefix="HIP_", env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://hip:hip@localhost:5432/hip"
    data_dir: Path = REPO_ROOT / "data"
    config_dir: Path = REPO_ROOT / "config"
    # DuckDB's memory cap, for dbt and every connection `hip.duck` opens. DuckDB's own
    # default is 80% of the machine's memory, 12.8 GB on a 16 GB Mac; beside Docker, the
    # dev servers and the Claude app, Milestone 69's Pennsylvania staging pushed the Mac
    # 3 GB into swap. Over the cap DuckDB spills to `duckdb_spill_dir` on disk instead.
    duckdb_memory_limit: str = "6GB"
    # Human-facing output — validation reports and region reports. Beside `data/` rather
    # than inside it: these are meant to be read, shared, and in the case of the 21
    # county reports committed, while everything under `data/` is a rebuildable machine
    # artifact (ARCHITECTURE #10).
    #
    # Its own setting rather than a path derived from `data_dir`, which is what it was
    # until 2026-09-01. Deriving it as `data_dir.parent / "reports"` produced the right
    # answer only while `data_dir` sat inside the repo: pointing HIP_DATA_DIR at an
    # external volume silently moved `reports/` there too, taking the git-tracked county
    # reports and the README's links to them off the repo entirely (#65). The default
    # here is byte-identical to what that expression returned, so nothing moves for
    # anyone who does not set the variable.
    reports_dir: Path = REPO_ROOT / "reports"
    # Milestone 27's ask/auto toggle and "regenerate now" trigger (`refresh.RefreshGate`).
    # Under iCloud Drive by default, not `data/`, so a Mac-side command and an iPhone
    # Shortcut read and write one synced setting rather than two that could disagree —
    # and so `hip prune-raw` or a wiped `data/` directory can never touch it.
    gate_dir: Path = (
        Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/HousingPipeline"
    )
    # Addresses withdrawn from the property-tax lookup at a covered person's request under
    # Daniel's Law (Milestone 38, `hip.removals`). Unset, it is `removals_file` in
    # `gate_dir`: synced and backed up by iCloud, followed to any Mac signed in, and
    # outside the repository, so it can never be committed — a public list of protected
    # addresses would be the disclosure the law forbids (ARCHITECTURE #296).
    address_removals: Path | None = None
    # The raw archive's home in object storage (Milestone 56, `hip.archive`): an rclone
    # remote and bucket such as `r2-raw:housing-raw`. Set, acquisition pushes every new
    # file there and a stage restores any release `hip archive trim` took off the Mac.
    # Unset, `data/raw/` is the whole archive, as it was before.
    archive_remote: str | None = None
    # The Google Sheet the Tableau Public piece syncs from (`hip.tableau_feed`), and the
    # service-account key that may write to it. Both unset, `hip tableau-sheet` does
    # nothing. The key lives outside the repository, like every other credential.
    tableau_sheet_id: str | None = None
    google_credentials: Path | None = None

    @field_validator("data_dir", "config_dir", "reports_dir", "gate_dir")
    @classmethod
    def _expand(cls, value: Path) -> Path:
        """Expand `~` and resolve, so a hand-written .env path behaves like a shell one.

        Pydantic parses `Path` without touching `~`, which would otherwise create a
        directory literally named `~` in the repo root the first time a stage ran.
        """
        return value.expanduser().resolve()

    @property
    def removals_file(self) -> Path:
        """The Daniel's Law removal list: `address_removals`, or beside the refresh
        toggle in `gate_dir`."""
        if self.address_removals is not None:
            return self.address_removals.expanduser().resolve()
        return self.gate_dir / "address-removals.json"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def parquet_dir(self) -> Path:
        return self.data_dir / "parquet"

    @property
    def duckdb_path(self) -> Path:
        return self.data_dir / "duckdb" / "hip.duckdb"

    @property
    def duckdb_spill_dir(self) -> Path:
        """Where DuckDB writes what does not fit under `duckdb_memory_limit`; emptied
        by DuckDB itself when the work is done. DuckDB's own default for the warehouse
        file, which dbt uses, so every connection spills to the one folder (#575)."""
        return self.duckdb_path.with_name(self.duckdb_path.name + ".tmp")

    @property
    def packets_dir(self) -> Path:
        return self.data_dir / "packets"


Weekday = Literal["monday", "tuesday", "wednesday", "thursday", "friday"]


class ReleaseDate(BaseModel):
    """One release a publisher has scheduled, as its calendar states it."""

    model_config = ConfigDict(extra="forbid")

    day: date
    # "month" where the publisher names only a month ("March 2027"), so the page never
    # prints a day the publisher did not.
    precision: Literal["day", "month"] = "day"
    # What the release brings, in the publisher's terms: "September 2026", "counties".
    covers: str = Field(min_length=1)


class ReleaseCalendar(BaseModel):
    """The publisher's own release calendar (2026-10-02, ARCHITECTURE #298): read by
    hand from `url` on `checked`, never inferred from history. Either `weekly`, for a
    release on a fixed weekday, or the `dates` the publisher has announced; a list that
    runs out leaves the page saying no date is announced, until someone reads the
    calendar again."""

    model_config = ConfigDict(extra="forbid")

    url: str
    checked: date
    weekly: Weekday | None = None
    dates: list[ReleaseDate] = Field(default_factory=list)

    @model_validator(mode="after")
    def _one_kind(self) -> ReleaseCalendar:
        if (self.weekly is None) == (not self.dates):
            raise ValueError("a release calendar is either weekly or a list of dates")
        if self.dates != sorted(self.dates, key=lambda d: d.day):
            raise ValueError("a release calendar's dates must be in order")
        return self


class Inquiry(BaseModel):
    """What a publisher told this project directly, by email or in answer to a
    public-records request, that none of its published pages states (2026-10-10,
    ARCHITECTURE #370). The site shows these as its own reporting, dated and quoted, so a
    reader can tell them from what the publisher published. The office is named, never
    the person who answered."""

    model_config = ConfigDict(extra="forbid")

    answered: date
    office: str = Field(min_length=1)
    via: Literal["email", "records request"]
    # The publisher's words, exactly as received: an email's answer.
    said: str | None = None
    # What was released, for a records request, which answers with documents.
    received: str | None = None
    # A release date the answer gives, used where the publisher has no calendar.
    expected: ReleaseDate | None = None

    @model_validator(mode="after")
    def _says_something(self) -> Inquiry:
        if not (self.said or self.received):
            raise ValueError("an inquiry records what was said or what was received")
        return self


Coverage = Literal["nj_pa", "nj", "pa", "national"]


class Source(BaseModel):
    """One public data source. ``adapter`` is resolved at Milestone 2."""

    model_config = ConfigDict(extra="forbid")

    name: str
    publisher: str
    license: str
    # Canonical root, and what the packet carries. For a source fetched over an API this
    # is the API root, which is the right answer for provenance and the wrong one for a
    # person: `https://api.census.gov/data` returns JSON, and `api.bls.gov/publicAPI/v2`
    # returns a 404 to a browser.
    url: str
    # Where a reader should be sent instead, when those differ. Optional because for most
    # sources they do not — `census.gov/construction/bps/` is both. Defaults to `url`.
    homepage: str | None = None
    cadence: Cadence
    # Whose places it gives figures for (Milestone 70): both covered states, one of them,
    # or only the nation's. Declared, not inferred, because half the record tables name
    # their places without a state; checked against the loaded figures when declared
    # (ARCHITECTURE #578). The freshness page labels and filters sources by it.
    coverage: Coverage
    # A picture of how things stand when downloaded (a map layer, a register, a list of
    # places), not figures for a period. Its loaded period is only the year it was taken,
    # which the freshness page once printed as "Covers up to Dec 2026, a period still
    # under way" beside a 1969 book (Milestone 70); the page says "Snapshot" instead.
    snapshot: bool = False
    # Downloaded by hand: the adapter reads files the owner places in `data/manual/`
    # (its `manual` ClassVar), so no automated check can say whether a newer edition
    # exists. The freshness page says so rather than "not tracked" (Milestone 71). Kept
    # equal to the adapter's flag by `tests/test_config.py`.
    manual: bool = False
    adapter: str
    api_key_env: str | None = None
    notes: str | None = None
    # What to do the day this source stops answering (Milestone 26). Required, so a new
    # source cannot be added without one: MOD-IV's layer disappeared in September 2026
    # and the route around it was found under pressure rather than read off a list.
    fallback: str = Field(min_length=1)
    # What its terms allow (Milestone 31): a class the licence propagates by, the page
    # the terms were read on, and when. A source whose terms could not be read has no
    # date and must say why in `terms_note` (check-config), so an unread licence is a
    # recorded fact rather than an assumption nobody noticed.
    licence_class: LicenceClass
    terms_url: str
    terms_checked: date | None = None
    terms_note: str | None = None
    # Statements the terms require the site to display, word for word — the Census,
    # HUD User and FRED APIs each require one. Rendered site-wide and in every download.
    notices: list[str] = Field(default_factory=list)
    # What the terms say about each commercial use (Milestone 32). Required of every
    # source but the platform's own, whose figures inherit their inputs' (check-config).
    commercial: CommercialRights | None = None
    # When the publisher says its next release comes (#298). Absent where it publishes
    # no calendar, which the freshness page then says rather than guessing one.
    release_calendar: ReleaseCalendar | None = None
    # What the publisher told the project directly (#370), newest last.
    inquiries: list[Inquiry] = Field(default_factory=list)


class CommercialRights(BaseModel):
    """A source's terms on each commercial use, and the words that decide it."""

    model_config = ConfigDict(extra="forbid")

    ads: CommercialRight
    paid: CommercialRight
    note: str = Field(min_length=1)


class Metric(BaseModel):
    """One metric definition. Mirrors the ``metrics`` warehouse table."""

    model_config = ConfigDict(extra="forbid")

    label: str
    unit: str
    frequency: Cadence
    direction: Direction
    description: str
    source_id: str
    record_type: RecordType
    # The metrics a calculated figure is computed from, for the platform's own source
    # (`hip_derived`) only: its licence is the most restrictive of theirs. Checked
    # against `hip.analytics.compute` by test.
    inputs: list[str] = Field(default_factory=list)
    # Who owns a series a source redistributes, where that is not the source: FRED
    # serves Freddie Mac's mortgage rate, and FRED's terms require crediting both.
    originator: str | None = None
    # False for a figure shown as a level only: no change over a window, no ranking.
    # The Census's bracketed costs (Milestone 33) carry no margin, so a rank or a change
    # would claim a precision the survey does not give (ARCHITECTURE #279).
    ranked: bool = True
    # True to rank an unranked figure among the 50 states all the same (Milestone 72): a
    # state's survey sample is large, and the state briefing sets each state's tax and
    # market among the others. Its towns and counties stay unranked.
    ranked_states: bool = False
    # False for a flow counted afresh each year, ranked by its level but given no change
    # over a window: net homes added per 1,000 (Milestone 39) can swing from 0.0 to 4.0
    # on one building, and a "+45%" between two such years says nothing (#300).
    changed: bool = True
    # False for an input to a computed fact that is never itself put before a reader
    # or a model — not in a packet, not among a region's figures: Milestone 52's county
    # price index and SAIPE income feed the persistence fact, and a second median income
    # beside the ACS one would show two incomes for one place (ARCHITECTURE #348).
    shown: bool = True


def metric_licence(
    metric_id: str, metrics: dict[str, Metric], sources: dict[str, Source]
) -> LicenceClass:
    """The licence class a metric's figures carry: its source's, or for a calculated
    metric the most restrictive of its inputs' (ARCHITECTURE #269). A figure computed
    from a non-commercial one is non-commercial too, and so is any download of it."""
    metric = metrics[metric_id]
    source_class = sources[metric.source_id].licence_class
    if source_class != "derived":
        return source_class
    inherited = [metric_licence(i, metrics, sources) for i in metric.inputs]
    return max(inherited, key=LICENCE_ORDER.index)


def metric_commercial(
    metric_id: str,
    metrics: dict[str, Metric],
    sources: dict[str, Source],
    use: CommercialUse,
) -> CommercialRight:
    """Whether a metric's figures may serve `use`: its source's terms, or for a
    calculated metric the least permissive of its inputs' (ARCHITECTURE #277), the way
    its licence class is inherited (#269)."""
    metric = metrics[metric_id]
    source = sources[metric.source_id]
    if source.licence_class != "derived":
        if source.commercial is None:
            return "unclear"
        return source.commercial.ads if use == "ads" else source.commercial.paid
    inherited = [metric_commercial(i, metrics, sources, use) for i in metric.inputs]
    return max(inherited, key=RIGHT_ORDER.index)


class GeographyScope(BaseModel):
    """Which geographies the pipeline is allowed to load (ARCHITECTURE #14)."""

    model_config = ConfigDict(extra="forbid")

    states: list[str] = Field(min_length=1)
    levels: list[RegionLevel] = Field(min_length=1)
    municipality_id_system: Literal["census_mcd", "nj_municipal_code"]
    # Keep the originally published unscoped geometry URLs attached to their state,
    # even when scope expands. New readers use geo/<state>/<level>.json.
    legacy_geo_state: str | None = None


class SamplingParams(BaseModel):
    """One pinned sampling configuration, applied identically to every runtime.

    Stated in full rather than partially because the two runtimes disagree on defaults:
    MLX-LM is greedy at temperature 0.0, while Ollama applies temp 0.8 / top_p 0.9 /
    top_k 40 / repeat_penalty 1.1 for models that ship no parameters of their own. A
    field left unset here would silently mean two different things per cohort.
    """

    model_config = ConfigDict(extra="forbid")

    temperature: float = Field(ge=0.0, le=2.0)
    top_p: float = Field(ge=0.0, le=1.0)
    top_k: int = Field(ge=1)
    repeat_penalty: float = Field(gt=0.0)
    seed: int | None = None


class SamplingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deterministic: SamplingParams
    stability: SamplingParams


class EvalLimits(BaseModel):
    model_config = ConfigDict(extra="forbid")

    context_tokens: int = Field(ge=2048)
    max_output_tokens: int = Field(ge=256)
    keep_alive: int = 0


# The reasoning a candidate is asked for (Milestone 20). `default` sends no control and
# leaves the decision to the provider, which is what every run before Milestone 20 did;
# any other value is sent as that provider's own documented control by its dialect in
# `hip.eval.runners.hosted`.
#
# Two values beyond the default, each the lowest setting its provider has been seen to
# accept, and the only ones a candidate uses. `disabled` is a hard off (DeepSeek's
# `thinking.type`) and makes a claim the report checks: no reasoning tokens. `low` is
# Gemini 3.7 Flash's lowest accepted `thinkingLevel` and claims only a level. Others are
# additive and deliberately absent until something measures them: a value config
# accepts but no model has been seen to honour is the same unverified claim as a pin
# copied from a blog. `minimal` was exactly that — documented for Gemini 3 Flash, and
# refused by 3.7 Flash with HTTP 400 on 2026-09-10. `medium` and `high` are Claude
# Haiku 5.5's `output_config.effort` settings, probed 2026-10-08: accepted, and each
# thinks longer than the last on a packet (ARCHITECTURE #344). OpenAI's
# `reasoning_effort: none` is a hard off and is offered as `disabled`; its `low` is a
# level (ARCHITECTURE #351).
ReasoningEffort = Literal["default", "disabled", "low", "medium", "high"]

# Who a reading is written for (Milestone 30). The analyst reading is the interpretation
# the site has always carried; the consumer reading answers fixed questions in plain
# language. Each has its own preference list, and a region carries one of each.
Audience = Literal["analyst", "consumer"]
AUDIENCES: tuple[Audience, ...] = ("analyst", "consumer")

# The service tiers a provider can be asked for on a synchronous call, beyond its
# standard one. Gemini's Flex tier bills at the Batch API's discount, answers on the
# same `generateContent` call and says in `usageMetadata.serviceTier` which tier served
# it — measured 2026-09-27 on both Gemini candidates (ARCHITECTURE #259). OpenAI's Flex
# is the same bargain as `service_tier: flex`, measured 2026-10-08 on GPT-6 Luna.
SERVICE_TIERS: dict[str, frozenset[str]] = {
    "gemini": frozenset({"flex"}),
    "openai": frozenset({"flex"}),
}

# Which settings each hosted provider can express. The wire format lives beside each
# dialect in `hip.eval.runners.hosted`; this is what config validates against at load,
# and a test holds the two in agreement.
#
# Declared per provider rather than per model, which is an approximation: a provider's
# models do not all accept the same levels, as `minimal` showed. A model that refuses a
# setting its provider offers answers HTTP 400, which `hip eval models --probe`
# surfaces before a run.
#
# Mistral and Qwen were providers here until 2026-10-08 (ARCHITECTURE #340).
REASONING_CONTROLS: dict[str, frozenset[str]] = {
    "deepseek": frozenset({"default", "disabled"}),
    "gemini": frozenset({"default", "low"}),
    # Anthropic's `output_config.effort` (2026-10-08), as the judge sends it.
    "anthropic": frozenset({"default", "low", "medium", "high"}),
    # OpenAI's `reasoning_effort` (2026-10-08): `none` and `low`, probed on GPT-6 Luna.
    "openai": frozenset({"default", "disabled", "low"}),
}


class CandidateModel(BaseModel):
    """One model under test. ``anchor`` pairs it with its counterpart in the other
    cohort, which is what licenses any cross-runtime comparison.

    Token rates are per candidate rather than per provider because a provider's tiers
    differ by an order of magnitude, and the quality-per-dollar column compares
    candidates. They stay ``None`` for a local model: a local generation is not free,
    it is simply not billed per token, and writing 0.0 would put a misleading zero in a
    published cost column instead of an honest blank.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    ref: str
    label: str
    quantization: str
    anchor: str | None = None
    input_usd_per_mtok: float | None = Field(default=None, ge=0.0)
    output_usd_per_mtok: float | None = Field(default=None, ge=0.0)
    # Part of the candidate's identity rather than a runtime option. `v2` compared seven
    # models each at its vendor's default, and DeepSeek's default is thinking at high
    # effort, so part of what it measured was how much each vendor reasons when nobody
    # asks. A different setting is a different configuration and gets its own id:
    # flipping this on a benchmarked candidate in place would publish prose from a
    # configuration nobody measured, which `hip.eval.selection` refuses.
    reasoning_effort: ReasoningEffort = "default"

    @property
    def billed_per_token(self) -> bool:
        return self.input_usd_per_mtok is not None or self.output_usd_per_mtok is not None

    def usd_for(self, prompt_tokens: int, generation_tokens: int) -> float | None:
        """What one generation cost, or ``None`` when the candidate is not billed."""
        if not self.billed_per_token:
            return None
        return (
            prompt_tokens * (self.input_usd_per_mtok or 0.0)
            + generation_tokens * (self.output_usd_per_mtok or 0.0)
        ) / 1_000_000


class OffPeak(BaseModel):
    """A provider that bills less outside its peak hours, and when those are.

    DeepSeek bills half its peak rate outside 01:00-04:00 and 06:00-10:00 UTC on
    weekdays, and all weekend (its pricing page, 2026-09-27). The rates in this file
    stay the peak ones, the higher, so an estimate is never below the bill; this lets a
    run's report price each call at the rate its hour actually carried. Chinese public
    holidays are off-peak too and are not modelled, which errs the same safe way.
    """

    model_config = ConfigDict(extra="forbid")

    # The multiplier on the configured rates outside peak hours.
    rate: float = Field(gt=0.0, le=1.0)
    # Peak windows as [start, end) UTC hours.
    peak_utc: list[tuple[int, int]] = Field(min_length=1)
    # Whether peak applies Monday to Friday only.
    weekdays_only: bool = True

    def discounted(self, at: datetime) -> bool:
        """Whether a call made at `at` was billed at the off-peak rate."""
        moment = at.astimezone(UTC)
        if self.weekdays_only and moment.weekday() >= 5:
            return True
        return not any(start <= moment.hour < end for start, end in self.peak_utc)


class Cohort(BaseModel):
    """One runtime and the candidates it serves.

    ``provider`` names the request and response dialect rather than the vendor as a
    brand: four hosted providers sit behind one ``HostedRunner``, and what differs
    between them is auth header, path, and where the usage counters live in the
    response. ``api_key_env`` names the variable rather than carrying the key, which is
    the same rule the source adapters follow and the reason a key has never reached a
    manifest (ARCHITECTURE #76).
    """

    model_config = ConfigDict(extra="forbid")

    runner: Literal["ollama", "mlx", "hosted"]
    provider: Literal["deepseek", "gemini", "anthropic", "openai"] | None = None
    api_key_env: str | None = None
    endpoint: str | None = None
    models: list[CandidateModel] = Field(min_length=1)
    # Overrides `limits` for `hip explain` only, never for the evaluation.
    #
    # The distinction is the point. `limits` is an *evaluation* budget: every candidate
    # is compared under one ceiling, and holding it common is what makes the comparison
    # mean anything, so a per-cohort override there would quietly invalidate the
    # benchmark. Generation asks a different question — can this model, on this runtime,
    # finish a paragraph — and the answer is a property of the runtime. A 12,288-token
    # window is Gemma's on this machine; DeepSeek and Gemini have an order of magnitude
    # more, and reserving output inside the local figure is arithmetic about the wrong
    # hardware.
    #
    # Measured 2026-09-06: `deepseek-v4-pro` spent the whole 6,000-token evaluation
    # budget on reasoning and returned nothing for 12 of 21 counties, then completed the
    # same packet in 6,985.
    generation_limits: EvalLimits | None = None
    # The tier `hip explain` asks for, and never the evaluation, for the reason
    # `generation_limits` is explain-only: a benchmark measures the wait, and Flex trades
    # latency for price. Null asks for the provider's standard tier.
    generation_tier: Literal["flex"] | None = None
    # What each tier the provider reports it served bills at, as a multiplier on the
    # standard rates: Gemini's `{flex: 0.5}`. A tier not listed bills at 1.
    tier_rates: dict[str, float] = Field(default_factory=dict)
    off_peak: OffPeak | None = None

    @model_validator(mode="after")
    def _hosted_needs_credentials(self) -> Cohort:
        """A hosted cohort is unusable without a dialect and a key, and a local one has
        no use for either. Both directions are errors rather than ignored fields, so a
        stray `provider:` on the Ollama cohort fails at config load instead of being
        silently discarded."""
        if self.runner == "hosted":
            missing = [
                name
                for name, value in (
                    ("provider", self.provider),
                    ("api_key_env", self.api_key_env),
                    ("endpoint", self.endpoint),
                )
                if not value
            ]
            if missing:
                raise ValueError(f"a hosted cohort requires {', '.join(missing)}")
        elif self.provider or self.api_key_env:
            raise ValueError(
                f"runner '{self.runner}' is local; provider and api_key_env apply "
                f"only to a hosted cohort"
            )
        return self

    @model_validator(mode="after")
    def _tier_is_expressible(self) -> Cohort:
        """A tier the provider cannot be asked for would be dropped or refused, and a
        tier with no rate would price its calls as standard."""
        if self.generation_tier is None:
            return self
        offered = SERVICE_TIERS.get(self.provider or "", frozenset())
        if self.generation_tier not in offered:
            raise ValueError(
                f"generation_tier '{self.generation_tier}' is not one provider "
                f"'{self.provider}' offers "
                f"(offered: {', '.join(sorted(offered)) or 'none'})"
            )
        if self.generation_tier not in self.tier_rates:
            raise ValueError(
                f"generation_tier '{self.generation_tier}' needs its rate in tier_rates"
            )
        return self

    @model_validator(mode="after")
    def _reasoning_is_expressible(self) -> Cohort:
        """A setting the runner cannot send would be dropped on the floor, and the run
        would record an answer against a configuration that never reached the model.
        Both ways that can happen fail at load instead: a local runner sends no reasoning
        control at all, and a hosted provider offers only what `REASONING_CONTROLS`
        declares."""
        for candidate in self.models:
            effort = candidate.reasoning_effort
            if effort == "default":
                continue
            if self.runner != "hosted":
                raise ValueError(
                    f"model '{candidate.id}' sets reasoning_effort '{effort}', but "
                    f"runner '{self.runner}' is local and sends no reasoning control"
                )
            offered = REASONING_CONTROLS.get(self.provider or "", frozenset({"default"}))
            if effort not in offered:
                raise ValueError(
                    f"model '{candidate.id}' sets reasoning_effort '{effort}', which "
                    f"provider '{self.provider}' does not offer "
                    f"(offered: {', '.join(sorted(offered))})"
                )
        return self


class EvalScenario(BaseModel):
    """One question asked of every model against every sampled packet."""

    model_config = ConfigDict(extra="forbid")

    id: str
    question: str
    grounds: list[str] = Field(default_factory=list)
    expects_refusal: bool = False


class RubricCriterion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    weight: float = Field(gt=0.0)
    description: str


class Rubric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    criteria: list[RubricCriterion] = Field(min_length=1)


# How hard the judge thinks before grading: `output_config.effort` on the Anthropic API.
JudgeEffort = Literal["low", "medium", "high", "xhigh", "max"]


class JudgeConfig(BaseModel):
    """The model grading the evaluation, and how much it may spend doing it.

    `effort` is part of the instrument — a change moves scores, so it changes only at a
    run boundary and is recorded on every verdict (ARCHITECTURE #101). `max_tokens` caps
    thinking and the verdict together, because thinking is on by default on Claude Opus 5
    and bills as output, so it has to grow with `effort`: too small a cap cuts a verdict
    off mid-JSON and records a paid-for answer as a failed judgment.
    """

    model_config = ConfigDict(extra="forbid")

    model: str
    mode: Literal["batch", "sync"] = "batch"
    max_tokens: int = Field(ge=1024)
    effort: JudgeEffort = "medium"


class GenerationConfig(BaseModel):
    """How `hip explain` chooses a model, and how hard it may push a provider.

    The preference list is a durability mechanism rather than a tuning knob
    ([SPEC.md](SPEC.md)): it resolves at generation time to the first available
    candidate and ends at the local runtime, so no vendor decision can stop `hip
    explain` from running. Two rules keep it from becoming a back door around the
    evaluation — every entry must be a declared candidate (checked at config load) and
    must have passed the benchmark (checked at resolution, where the run results are).

    `max_concurrency` bounds in-flight requests per cohort. Hosted inference is on this
    milestone for concurrency, but an unbounded fan-out earns 429s that look like model
    failures, and the retry that follows costs more wall-clock than the parallelism
    saved.
    """

    model_config = ConfigDict(extra="forbid")

    # One list per audience since Milestone 30: a region carries one reading per
    # audience, each from the first model on its own list that can write it.
    preference: dict[Audience, list[str]]
    # Audiences no longer written (ARCHITECTURE #275). A retired audience keeps its list,
    # so reviving it is deleting it from here; `hip explain` neither writes it nor serves
    # what it wrote, and keeps a copy of each reading it removes. The analyst reading
    # was retired by the owner on 2026-10-01, to be reconsidered with Milestone 32.
    retired: list[Audience] = Field(default_factory=list)
    max_concurrency: int = Field(default=4, ge=1, le=32)
    # How many times a refused reading goes back to the model that wrote it, with the
    # refusal, before the region passes to the next model on the list (ARCHITECTURE
    # #266). Each is a billed call; one recovers most refusals.
    revisions: int = Field(default=1, ge=0, le=3)

    @model_validator(mode="after")
    def _every_audience_has_a_list(self) -> GenerationConfig:
        if not self.audiences:
            raise ValueError("generation.retired retires every audience")
        missing = [a for a in self.audiences if not self.preference.get(a)]
        if missing:
            raise ValueError(
                f"generation.preference needs a non-empty list for {', '.join(missing)}"
            )
        return self

    @property
    def audiences(self) -> tuple[Audience, ...]:
        """The audiences `hip explain` writes: every audience but the retired."""
        return tuple(a for a in AUDIENCES if a not in self.retired)


class EvaluationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sampling: SamplingConfig
    limits: EvalLimits
    cohorts: dict[str, Cohort] = Field(min_length=1)
    generation: GenerationConfig
    system_prompt: str
    scenarios: list[EvalScenario] = Field(min_length=1)
    rubric: Rubric
    judge: JudgeConfig

    @property
    def models(self) -> list[CandidateModel]:
        """Every candidate across every cohort, in declaration order."""
        return [m for cohort in self.cohorts.values() for m in cohort.models]

    def cohort_of(self, model_id: str) -> str:
        for name, cohort in self.cohorts.items():
            if any(m.id == model_id for m in cohort.models):
                return name
        raise ConfigError(f"evaluation.yml: no cohort declares model '{model_id}'")

    def model(self, model_id: str) -> CandidateModel:
        for candidate in self.models:
            if candidate.id == model_id:
                return candidate
        raise ConfigError(f"evaluation.yml: no model '{model_id}'")

    def cohort_for(self, model_id: str) -> Cohort:
        """The cohort object serving a model, not just its name."""
        return self.cohorts[self.cohort_of(model_id)]


class SourcesConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sources: dict[str, Source] = Field(min_length=1)


class MetricsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metrics: dict[str, Metric] = Field(min_length=1)


class GeographyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: GeographyScope


def _resolve_env(value: Any, key_path: str, filename: str) -> Any:
    """Recursively substitute ``${VAR}`` / ``${VAR:-default}`` in string leaves."""
    if isinstance(value, dict):
        return {
            k: _resolve_env(v, f"{key_path}.{k}" if key_path else str(k), filename)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [
            _resolve_env(v, f"{key_path}[{i}]", filename) for i, v in enumerate(value)
        ]
    if not isinstance(value, str):
        return value

    def replace(match: re.Match[str]) -> str:
        var, default = match.group(1), match.group(2)
        env_value = os.environ.get(var)
        if env_value is not None:
            return env_value
        if default is not None:
            return default
        raise ConfigError(
            f"{filename}: {key_path}: environment variable {var} is not set "
            f"and no default was given (write ${{{var}:-fallback}} to allow one)"
        )

    return _ENV_PATTERN.sub(replace, value)


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"{path}: no such config file")
    try:
        raw = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError(f"{path}: expected a mapping at the top level")
    resolved = _resolve_env(raw, "", path.name)
    assert isinstance(resolved, dict)
    return resolved


def _validate[T: BaseModel](model: type[T], data: dict[str, Any], path: Path) -> T:
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        )
        raise ConfigError(f"{path}: {problems}") from exc


@lru_cache(maxsize=1)
def load_env_file(path: Path | None = None) -> int:
    """Load `.env` into the process environment. Returns how many names were set.

    `Settings` reads `.env` for its own `HIP_`-prefixed fields, but pydantic-settings
    does not export anything else into `os.environ` — so the source API keys, which are
    read with `os.environ.get()` (`_resolve_env`, `check_config`, and the judge), never
    saw a `.env` at all. Every key had to be exported by hand while `.env.example` and
    the error messages both said to put it in `.env`. The documentation was not wrong
    about where keys belong; the loader was missing.

    Real values already in the environment win, so an explicit `export` still overrides
    the file and CI can inject secrets without a `.env` present.
    """
    from dotenv import dotenv_values

    env_path = path or (REPO_ROOT / ".env")
    if not env_path.exists():
        return 0
    loaded = 0
    for key, value in dotenv_values(env_path).items():
        if value is not None and key not in os.environ:
            os.environ[key] = value
            loaded += 1
    return loaded


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def load_sources(config_dir: Path | None = None) -> dict[str, Source]:
    path = (config_dir or get_settings().config_dir) / "sources.yml"
    return _validate(SourcesConfig, _load_yaml(path), path).sources


def load_metrics(config_dir: Path | None = None) -> dict[str, Metric]:
    path = (config_dir or get_settings().config_dir) / "metrics.yml"
    return _validate(MetricsConfig, _load_yaml(path), path).metrics


@lru_cache(maxsize=1)
def hidden_metrics() -> frozenset[str]:
    """Metrics configured `shown: false`, which packets and figure lists leave out."""
    return frozenset(m for m, metric in load_metrics().items() if not metric.shown)


def load_geography(config_dir: Path | None = None) -> GeographyScope:
    path = (config_dir or get_settings().config_dir) / "geography.yml"
    return _validate(GeographyConfig, _load_yaml(path), path).scope


def load_evaluation(config_dir: Path | None = None) -> EvaluationConfig:
    """The Milestone 8 evaluation plan. Only `hip eval` and `hip explain` read this."""
    path = (config_dir or get_settings().config_dir) / "evaluation.yml"
    return _validate(EvaluationConfig, _load_yaml(path), path)


def _duplicates(values: list[str]) -> list[str]:
    return sorted({v for v in values if values.count(v) > 1})


def _check_evaluation(config_dir: Path | None) -> list[str]:
    """Cross-check evaluation.yml, when the checkout has one.

    Unlike the other three files this one is not load-bearing for the pipeline — only
    `hip eval` and `hip explain` read it — so its absence must not stop `hip acquire`.
    A file that exists and is wrong is still an error; both of those commands fail
    loudly on a missing file, which covers the misspelled-filename case.
    """
    path = (config_dir or get_settings().config_dir) / "evaluation.yml"
    if not path.exists():
        return []

    return evaluation_problems(load_evaluation(config_dir))


def evaluation_problems(evaluation: EvaluationConfig) -> list[str]:
    """Every cross-reference problem in a loaded evaluation plan.

    Separate from the file handling above, so a plan can be checked without writing it
    to disk first.
    """
    problems = [
        f"evaluation.yml: duplicate model id '{dup}'"
        for dup in _duplicates([m.id for m in evaluation.models])
    ]
    problems += [
        f"evaluation.yml: duplicate scenario id '{dup}'"
        for dup in _duplicates([s.id for s in evaluation.scenarios])
    ]
    problems += [
        f"evaluation.yml: duplicate rubric criterion '{dup}'"
        for dup in _duplicates([c.id for c in evaluation.rubric.criteria])
    ]

    # A second id for one configuration splits that configuration's evidence across two
    # rows and invites a reader to compare a model with itself. The way to get here is a
    # variant copied from its base and left at the base's reasoning effort.
    for cohort_name, cohort in evaluation.cohorts.items():
        first: dict[tuple[str, str], str] = {}
        for candidate in cohort.models:
            key = (candidate.ref, candidate.reasoning_effort)
            if key in first:
                problems.append(
                    f"evaluation.yml: '{first[key]}' and '{candidate.id}' in cohort "
                    f"'{cohort_name}' are one configuration — ref '{candidate.ref}' at "
                    f"reasoning_effort '{candidate.reasoning_effort}'"
                )
            else:
                first[key] = candidate.id

    # An anchor exists to license a cross-runtime comparison, so one that names models
    # inside a single cohort is measuring nothing and is almost certainly a typo.
    anchors: dict[str, set[str]] = {}
    for name, cohort in evaluation.cohorts.items():
        for candidate in cohort.models:
            if candidate.anchor:
                anchors.setdefault(candidate.anchor, set()).add(name)
    problems += [
        f"evaluation.yml: anchor '{anchor}' appears only in cohort "
        f"'{next(iter(cohorts))}'; an anchor pairs models across cohorts"
        for anchor, cohorts in sorted(anchors.items())
        if len(cohorts) < 2
    ]

    # The preference lists are what `hip explain` resolves against, so an entry naming
    # a model no cohort declares is a silent fallthrough to the next tier rather than an
    # error at the point of use. Caught here instead, for each audience's list.
    declared = {m.id for m in evaluation.models}
    for audience, preference in evaluation.generation.preference.items():
        where = f"generation.preference.{audience}"
        problems += [
            f"evaluation.yml: {where} names '{model_id}', which no cohort declares"
            for model_id in preference
            if model_id not in declared
        ]
        problems += [
            f"evaluation.yml: duplicate entry '{dup}' in {where}"
            for dup in _duplicates(preference)
        ]
        # Until SPEC v1.5 (2026-10-08) each list had to end at a local model. It now ends
        # wherever its evaluated models do: when none can write, the published reading
        # stays, marked out of date (ARCHITECTURE #345).

    # A pin, not an alias. A withdrawn pin fails loudly and falls through; a repointed
    # alias changes published prose with nothing in the output to show it happened.
    problems += [
        f"evaluation.yml: model '{candidate.id}' pins ref '{candidate.ref}', which is "
        f"a moving alias. Name an explicit version."
        for cohort in evaluation.cohorts.values()
        if cohort.runner == "hosted"
        for candidate in cohort.models
        if candidate.ref.endswith(("-latest", "-preview"))
    ]

    # A hosted candidate with no rates cannot appear in the quality-per-dollar column,
    # which is most of why the rates are in config at all.
    problems += [
        f"evaluation.yml: hosted model '{candidate.id}' declares no token rates"
        for cohort in evaluation.cohorts.values()
        if cohort.runner == "hosted"
        for candidate in cohort.models
        if not candidate.billed_per_token
    ]
    return problems


def check_config(config_dir: Path | None = None) -> list[str]:
    """Load all three files and cross-check them. Returns a list of problems.

    Catches the class of error each file cannot see on its own: a metric naming a
    source that does not exist, or a source declaring an API key variable that is
    not set in the environment.
    """
    problems: list[str] = []
    sources = load_sources(config_dir)
    metrics = load_metrics(config_dir)
    load_geography(config_dir)
    problems.extend(_check_evaluation(config_dir))

    for metric_id, metric in metrics.items():
        if metric.source_id not in sources:
            problems.append(
                f"metrics.yml: {metric_id}.source_id: "
                f"'{metric.source_id}' is not defined in sources.yml"
            )
            continue
        derived = sources[metric.source_id].licence_class == "derived"
        if derived and not metric.inputs:
            problems.append(
                f"metrics.yml: {metric_id}: a calculated metric must list its inputs, "
                f"which its licence is inherited from"
            )
        if not derived and metric.inputs:
            problems.append(
                f"metrics.yml: {metric_id}.inputs: only a metric of a derived source "
                f"takes its licence from inputs"
            )
        for input_id in metric.inputs:
            if input_id not in metrics or input_id == metric_id:
                problems.append(
                    f"metrics.yml: {metric_id}.inputs: '{input_id}' is not another "
                    f"metric in metrics.yml"
                )
    for source_id, source in sources.items():
        derived = source.licence_class == "derived"
        if derived and source.commercial is not None:
            problems.append(
                f"sources.yml: {source_id}.commercial: the platform's own figures take "
                f"their inputs' commercial rights"
            )
        if not derived and source.commercial is None:
            problems.append(
                f"sources.yml: {source_id}: commercial is not set; every source states "
                f"what its terms allow for ads and a paid tier (Milestone 32)"
            )
        if source.terms_checked is None and not source.terms_note:
            problems.append(
                f"sources.yml: {source_id}: terms_checked is not set, so terms_note must "
                f"say why its terms were not read"
            )
        if source.api_key_env and source.api_key_env not in os.environ:
            problems.append(
                f"sources.yml: {source_id}: requires {source.api_key_env}, "
                f"which is not set (see .env.example)"
            )
    return problems
