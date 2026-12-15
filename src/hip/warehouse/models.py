"""Declarative models for the curated warehouse.

These mirror the schema section of ARCHITECTURE.md. The migration is authoritative for
DDL; these exist so the API can query with types rather than strings, and so Alembic
autogenerate has something to diff against.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

REGION_LEVELS = ("state", "county", "municipality", "zip", "tract", "parcel")

# TIGER ships NAD83. Storing in the source CRS avoids a lossy reprojection on load;
# equal-area work reprojects at query time instead.
GEOM_SRID = 4269

region_level_enum = Enum(*REGION_LEVELS, name="region_level")


class Base(DeclarativeBase):
    pass


class Region(Base):
    """One geography at one level. All levels share this table (ARCHITECTURE #7)."""

    __tablename__ = "regions"

    region_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    geoid: Mapped[str] = mapped_column(String(16), nullable=False)
    level: Mapped[str] = mapped_column(region_level_enum, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    # TIGER's NAMELSAD — the name carrying its legal status. `name` is what a reader
    # sees; this is what tells "Boonton town" from "Boonton township", which share a
    # name and a county and are otherwise separable only by GEOID (migration 0008).
    name_lsad: Mapped[str] = mapped_column(Text, nullable=False)
    state_code: Mapped[str] = mapped_column(String(2), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("regions.region_id"), nullable=True
    )
    # False for the 48 states held only to rank the covered ones among the 50 (Milestone
    # 72, migration 0041): they carry figures but no page, search entry or sitemap row.
    covered: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    geom: Mapped[object] = mapped_column(
        Geometry("MULTIPOLYGON", srid=GEOM_SRID), nullable=False
    )

    parent: Mapped[Region | None] = relationship(remote_side=[region_id])

    __table_args__ = (
        UniqueConstraint("level", "geoid", name="uq_regions_level_geoid"),
        Index("ix_regions_level_state", "level", "state_code"),
        Index("ix_regions_parent", "parent_id"),
        # ZIPs nest in nothing, so they must not claim a parent; every other level
        # except state must have one. Encoding it here stops a loader bug from
        # silently producing an orphaned tract.
        CheckConstraint(
            "(level = 'zip' AND parent_id IS NULL) "
            "OR (level = 'state' AND parent_id IS NULL) "
            "OR (level NOT IN ('zip', 'state') AND parent_id IS NOT NULL)",
            name="ck_regions_parent_by_level",
        ),
    )


class RegionIdentifier(Base):
    """Alternate identifiers for a region, one row per scheme.

    Census MCD FIPS is `regions.geoid` at the municipality level; NJ's own municipal
    code lives here so MOD-IV can join without a second geography table. Empty until
    Milestone 7 supplies the NJ codes.
    """

    __tablename__ = "region_identifiers"

    region_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("regions.region_id", ondelete="CASCADE"), primary_key=True
    )
    scheme: Mapped[str] = mapped_column(String(32), primary_key=True)
    identifier: Mapped[str] = mapped_column(String(32), nullable=False)

    __table_args__ = (Index("ix_region_identifiers_lookup", "scheme", "identifier"),)


class RegionExplanation(Base):
    """A model's prose about one region, precomputed and attributed.

    The only place generated text enters the warehouse, and it enters as a leaf: nothing
    reads this to compute anything. `hip explain` writes it, the explanation endpoints
    serve it, and the dashboard labels it as interpretation (migrations 0007, 0010).

    Keyed on the audience since migration 0019 (Milestone 30): a region carries one
    analyst reading and one consumer reading, each from the first model on its
    audience's preference list that wrote one fit to publish. Migration 0010 had keyed it
    on the model, so a region could carry every model's reading side by side. `rank` is
    the writer's position in its audience's list when the row was written — provenance:
    the row records which tier produced it, not merely that some model did, and whether a
    fallback wrote it. `sections` holds a consumer reading's answers: each fixed
    question's id and heading, and where its answer sits in `body`.

    `packet_sha256` is what makes staleness detectable rather than invisible — the text
    is pinned to the packet bytes it was written from, so a later pipeline run leaves a
    mismatch the API can report instead of quietly serving prose about old numbers. It
    is per row, so one model's explanation can be current while another's is stale.

    Since migration 0011, `binding` holds every figure in `body` resolved to the packet
    field, release, period and match method that licensed it, and `content_sha256` the
    hash of what the packet said without its provenance, which is what staleness is now
    decided on. Both are null on rows written before Milestone 13, whose figures were
    never checked; the API says so rather than implying otherwise.
    """

    __tablename__ = "region_explanations"

    region_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("regions.region_id", ondelete="CASCADE"), primary_key=True
    )
    window: Mapped[str] = mapped_column(String(16), primary_key=True)
    audience: Mapped[str] = mapped_column(String(16), primary_key=True)
    model_id: Mapped[str] = mapped_column(String(64), nullable=False)
    model_label: Mapped[str] = mapped_column(Text, nullable=False)
    runtime: Mapped[str] = mapped_column(String(16), nullable=False)
    rank: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    packet_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # `none_as_null`, or a Python None is stored as the JSON value `null`, which
    # `binding IS NULL` does not match: a row restored with no binding would count as
    # bound in any SQL that asks. The test fixture that restores explanations wrote
    # exactly those until 2026-09-11.
    binding: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    sections: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("length(body) > 0", name="ck_explanation_body_not_empty"),
        CheckConstraint(
            "audience IN ('analyst', 'consumer')", name="ck_region_explanations_audience"
        ),
        Index("ix_region_explanations_model", "model_id"),
    )


class RegionCrosswalk(Base):
    """Allocation weights between geographies that do not nest (ZIP → anything)."""

    __tablename__ = "region_crosswalk"

    from_region_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("regions.region_id", ondelete="CASCADE"), primary_key=True
    )
    to_region_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("regions.region_id", ondelete="CASCADE"), primary_key=True
    )
    weight: Mapped[float] = mapped_column(Numeric(9, 8), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)

    __table_args__ = (
        CheckConstraint("weight > 0 AND weight <= 1", name="ck_crosswalk_weight_range"),
        Index("ix_crosswalk_to", "to_region_id"),
    )


class MapBackdrop(Base):
    """An outline drawn as context on the map. Not a region (migration 0012).

    A region has observations, a parent, identifiers and a place in the counts the site
    quotes. These have a shape and nothing else, so they sit apart from `regions` and
    join to nothing — which is the whole point of the separation.
    """

    __tablename__ = "map_backdrop"

    # Deliberately not `region_level`: reusing that enum would invite the join this
    # table exists to prevent.
    level: Mapped[str] = mapped_column(Text, primary_key=True)
    code: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    geom: Mapped[object] = mapped_column(
        Geometry("MULTIPOLYGON", srid=GEOM_SRID), nullable=False
    )
