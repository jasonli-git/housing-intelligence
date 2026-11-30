"""Add the Census Bureau's regions and divisions as region levels (Milestone 67).

The home page's map explores the country by region (ARCHITECTURE #539). The Census
Bureau publishes housing starts, new-home sales and the median new-home price for each
of its four regions, and FHFA a monthly price index for each of its nine divisions. Both
come from releases the platform already reads; the figures only need regions to belong
to. They are made the way the US region was (migration 0004, ARCHITECTURE #30): rows of
their own, with no boundary, rather than a figure for the South recorded against the
whole country.

Each region sits under the nation and each division under its region, so the existing
parent rule (a parent unless `zip`, `state` or `nation`) already holds. The GEOID is the
Census Bureau's own code for the region (1-4) or division (1-9); `(level, geoid)` is
unique, so the two sets of codes cannot collide. `state_code` is `US`, as the nation's is.

Revision ID: 0040
Revises: 0039
Create Date: 2026-11-30
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0040"
down_revision: str | None = "0039"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Census code, name. The Census Bureau's own numbering.
REGIONS = (("1", "Northeast"), ("2", "Midwest"), ("3", "South"), ("4", "West"))
# Census code, name, the region's code.
DIVISIONS = (
    ("1", "New England", "1"),
    ("2", "Middle Atlantic", "1"),
    ("3", "East North Central", "2"),
    ("4", "West North Central", "2"),
    ("5", "South Atlantic", "3"),
    ("6", "East South Central", "3"),
    ("7", "West South Central", "3"),
    ("8", "Mountain", "4"),
    ("9", "Pacific", "4"),
)


def upgrade() -> None:
    # As in 0004: a new enum value is unusable in the transaction that added it.
    op.execute("COMMIT")
    op.execute("ALTER TYPE region_level ADD VALUE IF NOT EXISTS 'census_region'")
    op.execute("ALTER TYPE region_level ADD VALUE IF NOT EXISTS 'census_division'")
    op.execute("COMMIT")

    for code, name in REGIONS:
        op.execute(
            f"""
            INSERT INTO regions
                (geoid, level, name, name_lsad, state_code, parent_id, geom)
            SELECT '{code}', 'census_region', '{name}', '{name} Region', 'US',
                   n.region_id, NULL
            FROM regions n WHERE n.level = 'nation' AND n.geoid = 'US'
            ON CONFLICT (level, geoid) DO NOTHING
            """
        )
    for code, name, region in DIVISIONS:
        op.execute(
            f"""
            INSERT INTO regions
                (geoid, level, name, name_lsad, state_code, parent_id, geom)
            SELECT '{code}', 'census_division', '{name}', '{name} Division', 'US',
                   r.region_id, NULL
            FROM regions r
            WHERE r.level = 'census_region' AND r.geoid = '{region}'
            ON CONFLICT (level, geoid) DO NOTHING
            """
        )


def downgrade() -> None:
    op.execute(
        """
        DELETE FROM fact_metric_observation WHERE region_id IN (
            SELECT region_id FROM regions
            WHERE level IN ('census_division', 'census_region')
        )
        """
    )
    op.execute("DELETE FROM regions WHERE level = 'census_division'")
    op.execute("DELETE FROM regions WHERE level = 'census_region'")
    # The enum values stay: Postgres cannot drop one (see 0004).
