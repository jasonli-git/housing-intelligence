"""Mark regions held only for comparison (Milestone 72).

A covered state is ranked among the 50 states, so the warehouse holds a state row and
state-level figures for the 48 others too (owner, 2026-12-15). They are regions like any
other, so rankings, medians and the values API need no second path; `covered` is false
for them, and every listing that becomes a page, a search entry or a sitemap row asks
for covered regions only. Every existing row is covered.

Revision ID: 0041
Revises: 0040
Create Date: 2026-12-15
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0041"
down_revision: str | None = "0040"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "regions",
        sa.Column("covered", sa.Boolean(), nullable=False, server_default=sa.true()),
    )


def downgrade() -> None:
    # Dropping the flag would make the 48 comparison states look covered, and their
    # figures hang off them, so it is refused while any remain.
    remaining = op.get_bind().execute(
        sa.text("SELECT count(*) FROM regions WHERE NOT covered")
    )
    if remaining.scalar_one():
        raise RuntimeError("regions held only for comparison remain; remove them first")
    op.drop_column("regions", "covered")
