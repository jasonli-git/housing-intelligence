"""Which sources have adapters, and how to build them.

`config/sources.yml` lists every source the platform intends to use; this module lists
the ones that can actually be fetched today. The two diverge on purpose — the registry
tells a caller "not yet, that ships in Milestone N" instead of failing on an import.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from hip.config import ConfigError, GeographyScope, fips_for, get_settings
from hip.sources.base import SourceAdapter, read_discovery
from hip.sources.bls import BlsAdapter
from hip.sources.bts_ntm import TransitStopsAdapter
from hip.sources.buildings import FootprintsAdapter
from hip.sources.census_acs import AcsAdapter
from hip.sources.census_blocks import BlockRelationshipAdapter, BlocksAdapter
from hip.sources.census_lodes import LodesAdapter
from hip.sources.census_pep import PepAdapter
from hip.sources.census_permits import PermitsAdapter
from hip.sources.census_saipe import SaipeAdapter
from hip.sources.community import (
    CrimeAdapter,
    DistrictDirectoryAdapter,
    PlacesAdapter,
    SchoolBoundariesAdapter,
    SchoolPerformanceAdapter,
)
from hip.sources.epa_sdwis import SdwisAdapter
from hip.sources.epa_water import EpaWaterAreasAdapter
from hip.sources.fcc import BroadbandLocationsAdapter, BroadbandSummaryAdapter
from hip.sources.fema import NfhlAdapter, NfipClaimsAdapter
from hip.sources.fhfa import HpiAdapter, HpiCountyAdapter
from hip.sources.fred import FredAdapter
from hip.sources.hmda import HmdaAdapter
from hip.sources.hud import (
    HudAdapter,
    HudChasAdapter,
    HudChasBulkAdapter,
    HudFmrAdapter,
)
from hip.sources.hud_assistance import HudAssistedAdapter, HudLihtcAdapter
from hip.sources.hud_limits import HudFhaLimitsAdapter
from hip.sources.imagery import ElevationAdapter, TreeCanopyAdapter
from hip.sources.infrastructure import (
    EiaAdapter,
    EnergyBurdenAdapter,
    LeadLinesAdapter,
    LeadLinesOpraAdapter,
    UcmrAdapter,
    UtilityAreasAdapter,
)
from hip.sources.irs_migration import MigrationAdapter
from hip.sources.manual_rasters import NightLightsAdapter, NoiseAdapter
from hip.sources.nclimgrid import NClimGridAdapter
from hip.sources.nj_affordable import NjAffordableAdapter
from hip.sources.nj_bpu import BpuAnnualReportsAdapter, BpuReliabilityAdapter
from hip.sources.nj_civil_boundaries import NjCivilBoundariesAdapter
from hip.sources.nj_construction import NjConstructionAdapter
from hip.sources.nj_equalized import NjEqualizedAdapter
from hip.sources.nj_modiv import ModivAdapter
from hip.sources.nj_revaluations import NjRevaluationsAdapter
from hip.sources.nj_sr1a import Sr1aAdapter
from hip.sources.nj_tax_rates import NjTaxRatesAdapter
from hip.sources.njdep import CafeAdapter, KcslAdapter, WaterAreasAdapter
from hip.sources.nlcd import ImperviousAdapter
from hip.sources.osm import OsmAdapter
from hip.sources.overture import OvertureAdapter
from hip.sources.tiger import TigerAdapter, TigerRoadsAdapter
from hip.sources.wikidata import WikidataAdapter
from hip.sources.zillow import ZhviAdapter, ZhviBottomAdapter, ZoriAdapter

# source_id -> the milestone that delivers its adapter. Sources absent from this map
# and absent from the builders below are simply unknown.
# Floors: the newest year each of these sources was known to have when it was written.
# Since Milestone 26 they are no longer bumped by hand. Acquisition *discovers* the
# newest release (`SourceAdapter.discover`) and records it beside the cache; these are
# what an adapter answers with before discovery has ever run, and discovery never moves
# below them. They were the reason BLS stopped at 2025 while BLS held data through July
# 2026 — a constant nobody had bumped.
BLS_END_YEAR = 2025

# The ACS adapter takes the four vintages before its newest too. Hard-coded inside the
# adapter from Milestone 3 until Milestone 24 moved the control here.
ACS_END_YEAR = 2024

# NJ's rate and ratio workbooks. The year also names the worksheet —
# `General Tax Rates 1997-2025` — so a stale value fails loudly on read.
NJ_TAX_END_YEAR = 2025

# `njgin_parcels` stays planned: the MOD-IV composite layer already carries parcel
# geometry alongside the assessment attributes, so a separate geometry source would
# fetch the same shapes twice. It is kept here because a parcel map layer (post-V1)
# needs geometry this adapter deliberately does not download.
PLANNED: dict[str, int] = {
    "njgin_parcels": 8,
}

IMPLEMENTED: tuple[str, ...] = (
    TigerAdapter.source_id,
    ZhviAdapter.source_id,
    ZhviBottomAdapter.source_id,
    ZoriAdapter.source_id,
    HpiAdapter.source_id,
    # Milestone 52.
    HpiCountyAdapter.source_id,
    SaipeAdapter.source_id,
    PermitsAdapter.source_id,
    MigrationAdapter.source_id,
    AcsAdapter.source_id,
    PepAdapter.source_id,
    FredAdapter.source_id,
    BlsAdapter.source_id,
    HudAdapter.source_id,
    HudFmrAdapter.source_id,
    HudChasAdapter.source_id,
    # Margins for HUD's CHAS figures (#353).
    HudChasBulkAdapter.source_id,
    ModivAdapter.source_id,
    Sr1aAdapter.source_id,
    NjTaxRatesAdapter.source_id,
    NjRevaluationsAdapter.source_id,
    NjEqualizedAdapter.source_id,
    NjConstructionAdapter.source_id,
    # Milestone 40.
    NfhlAdapter.source_id,
    CafeAdapter.source_id,
    NfipClaimsAdapter.source_id,
    KcslAdapter.source_id,
    WaterAreasAdapter.source_id,
    EpaWaterAreasAdapter.source_id,
    SdwisAdapter.source_id,
    BlocksAdapter.source_id,
    # 2010 block groups placed among 2020 blocks, for flood claims (#354).
    BlockRelationshipAdapter.source_id,
    NjAffordableAdapter.source_id,
    HudAssistedAdapter.source_id,
    HudLihtcAdapter.source_id,
    EiaAdapter.source_id,
    LeadLinesAdapter.source_id,
    LeadLinesOpraAdapter.source_id,
    UcmrAdapter.source_id,
    UtilityAreasAdapter.source_id,
    EnergyBurdenAdapter.source_id,
    BpuReliabilityAdapter.source_id,
    BpuAnnualReportsAdapter.source_id,
    # Milestone 45.
    LodesAdapter.source_id,
    TransitStopsAdapter.source_id,
    SchoolPerformanceAdapter.source_id,
    SchoolBoundariesAdapter.source_id,
    # Why a district has no NJDOE results (#356).
    DistrictDirectoryAdapter.source_id,
    CrimeAdapter.source_id,
    PlacesAdapter.source_id,
    BroadbandSummaryAdapter.source_id,
    # Town and ZIP broadband, from the location files (#372).
    BroadbandLocationsAdapter.source_id,
    # Milestone 48.
    HmdaAdapter.source_id,
    HudFhaLimitsAdapter.source_id,
    # The visual stories (2026-10-22).
    OsmAdapter.source_id,
    # Milestone 60: the Starbucks index and the pizza–bagel line.
    OvertureAdapter.source_id,
    TigerRoadsAdapter.source_id,
    TreeCanopyAdapter.source_id,
    ElevationAdapter.source_id,
    NoiseAdapter.source_id,
    NightLightsAdapter.source_id,
    # The third batch of stories (2026-10-23).
    WikidataAdapter.source_id,
    # Boroughitis's incorporation dates (review of 2026-11-06).
    NjCivilBoundariesAdapter.source_id,
    NClimGridAdapter.source_id,
    ImperviousAdapter.source_id,
    FootprintsAdapter.source_id,
)

# Sources carrying housing metrics, as opposed to geometry. `hip stage` and the fact
# loader iterate this; TIGER is deliberately absent because it produces regions.
METRIC_SOURCES: tuple[str, ...] = (
    ZhviAdapter.source_id,
    ZhviBottomAdapter.source_id,
    ZoriAdapter.source_id,
    HpiAdapter.source_id,
    # Milestone 52.
    HpiCountyAdapter.source_id,
    SaipeAdapter.source_id,
    PermitsAdapter.source_id,
    MigrationAdapter.source_id,
    AcsAdapter.source_id,
    PepAdapter.source_id,
    FredAdapter.source_id,
    BlsAdapter.source_id,
    HudAdapter.source_id,
    HudFmrAdapter.source_id,
    HudChasAdapter.source_id,
    # Margins for HUD's CHAS figures (#353).
    HudChasBulkAdapter.source_id,
    ModivAdapter.source_id,
    Sr1aAdapter.source_id,
    NjTaxRatesAdapter.source_id,
    NjRevaluationsAdapter.source_id,
    NjEqualizedAdapter.source_id,
    NjConstructionAdapter.source_id,
    # Milestone 40.
    NfhlAdapter.source_id,
    CafeAdapter.source_id,
    NfipClaimsAdapter.source_id,
    KcslAdapter.source_id,
    WaterAreasAdapter.source_id,
    EpaWaterAreasAdapter.source_id,
    SdwisAdapter.source_id,
    NjAffordableAdapter.source_id,
    HudAssistedAdapter.source_id,
    HudLihtcAdapter.source_id,
    EiaAdapter.source_id,
    LeadLinesAdapter.source_id,
    LeadLinesOpraAdapter.source_id,
    UcmrAdapter.source_id,
    UtilityAreasAdapter.source_id,
    EnergyBurdenAdapter.source_id,
    BpuReliabilityAdapter.source_id,
    BpuAnnualReportsAdapter.source_id,
    # Milestone 45.
    LodesAdapter.source_id,
    TransitStopsAdapter.source_id,
    SchoolPerformanceAdapter.source_id,
    SchoolBoundariesAdapter.source_id,
    # Why a district has no NJDOE results (#356).
    DistrictDirectoryAdapter.source_id,
    CrimeAdapter.source_id,
    PlacesAdapter.source_id,
    BroadbandSummaryAdapter.source_id,
    # Town and ZIP broadband, from the location files (#372).
    BroadbandLocationsAdapter.source_id,
    # Milestone 48.
    HmdaAdapter.source_id,
    HudFhaLimitsAdapter.source_id,
    # The visual stories (2026-10-22).
    OsmAdapter.source_id,
    # Milestone 60: the Starbucks index and the pizza–bagel line.
    OvertureAdapter.source_id,
    TigerRoadsAdapter.source_id,
    TreeCanopyAdapter.source_id,
    ElevationAdapter.source_id,
    NoiseAdapter.source_id,
    NightLightsAdapter.source_id,
    # The third batch of stories (2026-10-23).
    WikidataAdapter.source_id,
    # Boroughitis's incorporation dates (review of 2026-11-06).
    NjCivilBoundariesAdapter.source_id,
    NClimGridAdapter.source_id,
    ImperviousAdapter.source_id,
    FootprintsAdapter.source_id,
    # Where New Jersey lives: people by block (2026-11-27).
    BlocksAdapter.source_id,
)


# County FIPS for BLS and HUD come from the loaded geography spine, not an arithmetic
# sequence (county/equivalent codes need not be odd or stop at 041). Use a short-lived
# read connection: sources must not import the later warehouse pipeline stage.
def _county_fips(scope: GeographyScope) -> list[str]:
    engine = create_engine(get_settings().database_url)
    counties: set[str] = set()
    try:
        with engine.connect() as conn:
            for state in scope.states:
                state = state.upper()
                prefix = fips_for(state)
                codes = (
                    conn.execute(
                        text(
                            "SELECT DISTINCT geoid FROM regions "
                            "WHERE level = 'county' AND state_code = :state "
                            "ORDER BY geoid"
                        ),
                        {"state": state},
                    )
                    .scalars()
                    .all()
                )
                if not codes:
                    raise ConfigError(
                        f"No county regions loaded for {state}; "
                        "load its geography spine before BLS/HUD acquisition"
                    )
                if any(
                    len(code) != 5
                    or not code.isdigit()
                    or not code.startswith(prefix)
                    or code[2:] == "000"
                    for code in codes
                ):
                    raise ConfigError(
                        f"Invalid county GEOID in the geography spine for {state}"
                    )
                counties.update(codes)
    except DBAPIError as exc:
        # A new database has no `regions` table until the spine is loaded; say that,
        # not SQLAlchemy's "no such table" (2026-10-21).
        raise ConfigError(
            "No geography spine in the warehouse yet; run the pipeline through "
            "`hip load` before BLS/HUD acquisition"
        ) from exc
    finally:
        engine.dispose()
    return sorted(counties)


def _source_classes() -> dict[str, type[SourceAdapter]]:
    """Every adapter class by its source id, without constructing one (BLS and HUD read
    the warehouse when built)."""
    found: dict[str, type[SourceAdapter]] = {}
    pending = list(SourceAdapter.__subclasses__())
    while pending:
        cls = pending.pop()
        pending.extend(cls.__subclasses__())
        sid = getattr(cls, "source_id", None)
        if isinstance(sid, str) and sid not in found:
            found[sid] = cls  # type: ignore[type-abstract]  # subclasses, never the base
    return found


def uncovered(
    adapter: type[SourceAdapter] | SourceAdapter, scope: GeographyScope
) -> list[str]:
    """The scoped states a source does not cover (ARCHITECTURE #406): none for a source
    that follows the scope, the others for one declared as a single state's."""
    if adapter.states is None:
        return []
    return [s.upper() for s in scope.states if s.upper() not in adapter.states]


SOURCE_CLASSES: dict[str, type[SourceAdapter]] = _source_classes()


class UnknownSourceError(Exception):
    """Named source has no adapter. Message says whether it is planned or unknown."""


def build_adapter(
    source_id: str, scope: GeographyScope, *, raw_dir: Path | None = None
) -> SourceAdapter:
    """An adapter for `source_id`, answering with its recorded newest release.

    `raw_dir` is where acquisition records what it discovered. Every stage passes it, so
    the stages after acquisition build their refs from the same newest release
    acquisition fetched — offline, and without asking the publisher again (#197). A
    caller that omits it gets the adapter's floor, which is what tests want.
    """
    adapter = _construct(source_id, scope)
    if raw_dir is not None and (recorded := read_discovery(raw_dir, source_id)):
        adapter.newest = recorded.newest
    if raw_dir is not None and isinstance(
        adapter, (HudLihtcAdapter, BroadbandSummaryAdapter)
    ):
        adapter.use_cached_vintage(raw_dir)
    return adapter


def _construct(source_id: str, scope: GeographyScope) -> SourceAdapter:
    for builder in (
        SchoolPerformanceAdapter,
        SchoolBoundariesAdapter,
        CrimeAdapter,
        BroadbandSummaryAdapter,
        BpuReliabilityAdapter,
        BpuAnnualReportsAdapter,
        EiaAdapter,
        LeadLinesAdapter,
        LeadLinesOpraAdapter,
        UcmrAdapter,
        UtilityAreasAdapter,
    ):
        if source_id == builder.source_id:
            return builder()
    if source_id == EpaWaterAreasAdapter.source_id:
        return EpaWaterAreasAdapter(states=scope.states)
    if source_id == BroadbandLocationsAdapter.source_id:
        return BroadbandLocationsAdapter(states=scope.states)
    if source_id == EnergyBurdenAdapter.source_id:
        return EnergyBurdenAdapter(states=scope.states)
    if source_id == PlacesAdapter.source_id:
        return PlacesAdapter(states=scope.states)
    if source_id == TigerAdapter.source_id:
        return TigerAdapter(states=scope.states)
    if source_id == DistrictDirectoryAdapter.source_id:
        # New Jersey's alone: it explains NJDOE's district results (#356), which no
        # other covered state has a counterpart for (Milestone 63).
        covered = DistrictDirectoryAdapter.states or ()
        return DistrictDirectoryAdapter(states=[s for s in scope.states if s in covered])
    if source_id == ZhviAdapter.source_id:
        return ZhviAdapter()
    if source_id == ZhviBottomAdapter.source_id:
        return ZhviBottomAdapter()
    if source_id == ZoriAdapter.source_id:
        return ZoriAdapter()
    if source_id == HpiAdapter.source_id:
        return HpiAdapter()
    if source_id == HpiCountyAdapter.source_id:
        return HpiCountyAdapter(states=scope.states)
    if source_id == SaipeAdapter.source_id:
        return SaipeAdapter(states=scope.states)
    if source_id == PermitsAdapter.source_id:
        return PermitsAdapter(states=scope.states)
    if source_id == MigrationAdapter.source_id:
        return MigrationAdapter()
    if source_id == AcsAdapter.source_id:
        return AcsAdapter(states=scope.states, end_year=ACS_END_YEAR)
    if source_id == PepAdapter.source_id:
        return PepAdapter(states=scope.states)
    if source_id == FredAdapter.source_id:
        return FredAdapter()
    if source_id == BlsAdapter.source_id:
        return BlsAdapter(county_fips=_county_fips(scope), end_year=BLS_END_YEAR)
    if source_id == HudAdapter.source_id:
        return HudAdapter(states=scope.states, county_fips=_county_fips(scope))
    if source_id == HudFmrAdapter.source_id:
        return HudFmrAdapter(states=scope.states)
    if source_id == HudChasAdapter.source_id:
        return HudChasAdapter(states=scope.states, county_fips=_county_fips(scope))
    if source_id == HudChasBulkAdapter.source_id:
        return HudChasBulkAdapter(states=scope.states)
    if source_id == ModivAdapter.source_id:
        return ModivAdapter()
    if source_id == Sr1aAdapter.source_id:
        return Sr1aAdapter()
    if source_id == NjTaxRatesAdapter.source_id:
        return NjTaxRatesAdapter(end_year=NJ_TAX_END_YEAR)
    if source_id == NjRevaluationsAdapter.source_id:
        return NjRevaluationsAdapter()
    if source_id == NjEqualizedAdapter.source_id:
        return NjEqualizedAdapter()
    if source_id == NjConstructionAdapter.source_id:
        return NjConstructionAdapter()
    if source_id == NjAffordableAdapter.source_id:
        return NjAffordableAdapter()
    if source_id == HudAssistedAdapter.source_id:
        return HudAssistedAdapter()
    if source_id == HudLihtcAdapter.source_id:
        return HudLihtcAdapter()
    if source_id == BlocksAdapter.source_id:
        return BlocksAdapter(states=scope.states)
    if source_id == BlockRelationshipAdapter.source_id:
        return BlockRelationshipAdapter(states=scope.states)
    if source_id == NfhlAdapter.source_id:
        return NfhlAdapter(states=scope.states)
    if source_id == CafeAdapter.source_id:
        return CafeAdapter()
    if source_id == NfipClaimsAdapter.source_id:
        return NfipClaimsAdapter(states=scope.states)
    if source_id == KcslAdapter.source_id:
        return KcslAdapter()
    if source_id == WaterAreasAdapter.source_id:
        return WaterAreasAdapter()
    if source_id == SdwisAdapter.source_id:
        return SdwisAdapter(states=scope.states)
    if source_id == LodesAdapter.source_id:
        return LodesAdapter(states=scope.states)
    if source_id == TransitStopsAdapter.source_id:
        return TransitStopsAdapter(states=scope.states)
    if source_id == HmdaAdapter.source_id:
        return HmdaAdapter(states=scope.states)
    if source_id == HudFhaLimitsAdapter.source_id:
        return HudFhaLimitsAdapter()
    if source_id == OsmAdapter.source_id:
        return OsmAdapter(states=scope.states)
    if source_id == OvertureAdapter.source_id:
        return OvertureAdapter(states=scope.states)
    if source_id == TigerRoadsAdapter.source_id:
        return TigerRoadsAdapter(states=scope.states)
    if source_id == TreeCanopyAdapter.source_id:
        return TreeCanopyAdapter(states=scope.states)
    if source_id == ElevationAdapter.source_id:
        return ElevationAdapter(states=scope.states)
    if source_id == NoiseAdapter.source_id:
        return NoiseAdapter(states=scope.states)
    if source_id == NightLightsAdapter.source_id:
        return NightLightsAdapter(states=scope.states)
    if source_id == WikidataAdapter.source_id:
        return WikidataAdapter(states=scope.states)
    if source_id == NjCivilBoundariesAdapter.source_id:
        return NjCivilBoundariesAdapter()
    if source_id == NClimGridAdapter.source_id:
        return NClimGridAdapter(states=scope.states)
    if source_id == ImperviousAdapter.source_id:
        return ImperviousAdapter(states=scope.states)
    if source_id == FootprintsAdapter.source_id:
        return FootprintsAdapter(states=scope.states)
    if (milestone := PLANNED.get(source_id)) is not None:
        raise UnknownSourceError(
            f"'{source_id}' has no adapter yet — it ships in Milestone {milestone}. "
            f"See ROADMAP.md."
        )
    raise UnknownSourceError(
        f"'{source_id}' is not a known source. Implemented: {', '.join(IMPLEMENTED)}"
    )
