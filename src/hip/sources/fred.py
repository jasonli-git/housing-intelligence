"""Federal Reserve Economic Data — national macro series.

`MORTGAGE30US`, the 30-year fixed mortgage rate, which is national and has no regional
breakdown; since 2026-10-23 Realtor.com's median days on market for New Jersey and its
counties (`dom_*`), which the visual stories read; and since 2026-10-24 six national
series for the home page's scoreboard (Milestone 57): Realtor.com's listings, price cuts
and days on market, BLS's rent CPI, and Census housing starts and new-home supply. The
national series land at the `nation` level against a synthetic US region (ARCHITECTURE
#30) rather than being attached to New Jersey, because recording a national rate as a
state measurement is the kind of quiet inaccuracy this platform exists to refuse.

**Two frequencies of one series** (Milestone 26). Freddie Mac publishes the rate weekly;
the platform had only ever asked FRED for monthly averages. So on 2026-09-23 the cost card
priced a mortgage at August's 6.67% while Freddie Mac's benchmark for the week of
September 17 was 6.95% — two different windows, not two contradictory sources. The weekly
benchmark now prices today's card; the monthly averages stay for history, where "the rate
buyers faced in July 2021" is a month.
"""

from __future__ import annotations

import os
from typing import ClassVar

from hip.config import FIFTY_STATES, ConfigError, fips_for
from hip.sources.base import ReleaseRef, SourceAdapter

BASE_URL = "https://api.stlouisfed.org/fred/series/observations"

# release layer -> (FRED series id, the `frequency` to ask FRED for, or None for the
# series' own). The layer is the series id for the monthly average, which is what every
# release before Milestone 26 was recorded under, so its provenance continues unbroken.
SERIES: dict[str, tuple[str, str | None]] = {
    "MORTGAGE30US": ("MORTGAGE30US", "m"),
    "MORTGAGE30US_weekly": ("MORTGAGE30US", None),
    # Realtor.com's median days a listing spends on the market, monthly from 2016, for
    # the state and each county (the stories, 2026-10-23). Realtor.com's copyright,
    # "citation required", which the source's display-only class already honours.
    "dom_34": ("MEDDAYONMARNJ", None),
    **{f"dom_34{c:03d}": (f"MEDDAYONMAR34{c:03d}", None) for c in range(1, 42, 2)},
    # Every other state's (Milestone 72): the 50-state comparison a covered state's
    # briefing is set against, and Pennsylvania's own.
    **{
        f"dom_{fips_for(s)}": (f"MEDDAYONMAR{s}", None) for s in FIFTY_STATES if s != "NJ"
    },
    # The home page's national scoreboard (Milestone 57, 2026-10-24): what the market is
    # doing now, beside the rate and FHFA's prices. Each layer is its FRED series id.
    # Realtor.com's three: listings for sale, how many had a price cut, and how long
    # they sat, monthly from July 2016, not seasonally adjusted.
    "ACTLISCOUUS": ("ACTLISCOUUS", None),
    "PRIREDCOUUS": ("PRIREDCOUUS", None),
    "MEDDAYONMARUS": ("MEDDAYONMARUS", None),
    # BLS's CPI for rent of a primary residence, seasonally adjusted; the change from a
    # year earlier is rent inflation as the CPI measures it.
    "CUSR0000SEHA": ("CUSR0000SEHA", None),
    # The Census Bureau's new residential construction and sales: housing starts at a
    # seasonally adjusted annual rate (thousands), and months' supply of new houses.
    "HOUST": ("HOUST", None),
    "MSACSR": ("MSACSR", None),
    # The Census Bureau's median sale price of new houses, quarterly: what the scoreboard
    # prices a mortgage on. The all-homes median is NAR's, whose data is copyrighted.
    "MSPUS": ("MSPUS", None),
    # Five more for the scoreboard (2026-11-05): new houses sold, monthly at an annual
    # rate in thousands (Census); median household income, yearly, current dollars
    # (Census, from the CPS); the rental vacancy and homeownership rates, quarterly
    # (Census's Housing Vacancy Survey); and the delinquency rate on single-family
    # mortgages at commercial banks, quarterly (Federal Reserve). Existing-home sales
    # are NAR's and copyrighted, so new-home sales stand in.
    "HSN1F": ("HSN1F", None),
    "MEHOINUSA646N": ("MEHOINUSA646N", None),
    "RRVRUSQ156N": ("RRVRUSQ156N", None),
    "RHORUSQ156N": ("RHORUSQ156N", None),
    "DRSFRMACBS": ("DRSFRMACBS", None),
    # The same three Census series for each of its four regions (Milestone 67,
    # 2026-11-30), for the home page's region map: starts and new houses sold, monthly
    # at an annual rate in thousands, and the median new-house price, quarterly. The
    # suffix is the region: NE Northeast, MW Midwest, S South, W West.
    **{
        f"{series}{region}": (f"{series}{region}", None)
        for series in ("HOUST", "HSN1F", "MSP")
        for region in ("NE", "MW", "S", "W")
    },
}


class FredAdapter(SourceAdapter):
    """National macro series: the 30-year rate, weekly and as monthly averages, and the
    scoreboard's market series; Realtor.com's days on market for New Jersey."""

    source_id: ClassVar[str] = "fred"
    default_vintage: ClassVar[str] = "current"
    landing_format: ClassVar[str] = "json"

    def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
        key = os.environ.get("FRED_API_KEY")
        if not key:
            raise ConfigError(
                "fred requires FRED_API_KEY — there is no anonymous access at all "
                "(HTTP 400). Free at https://fredaccount.stlouisfed.org/apikeys"
            )
        return [
            ReleaseRef(
                source_id=self.source_id,
                layer=layer,
                vintage=vintage or self.default_vintage,
                url=(
                    f"{BASE_URL}?series_id={series_id}&file_type=json"
                    + (f"&frequency={frequency}" if frequency else "")
                    + f"&api_key={key}"
                ),
            )
            for layer, (series_id, frequency) in SERIES.items()
        ]

    @classmethod
    def to_records(cls, payload: object, ref: ReleaseRef) -> list[dict[str, object]]:
        if not isinstance(payload, dict) or "observations" not in payload:
            raise ValueError(f"fred/{ref.key}: no 'observations' key in response")
        rows = payload["observations"]
        assert isinstance(rows, list)
        # Every observation names its date and value; one that does not means FRED changed
        # its shape, and dropping it would quietly shorten the series (2026-10-21).
        for r in rows:
            if not isinstance(r, dict) or "date" not in r or "value" not in r:
                raise ValueError(
                    f"fred/{ref.key}: an observation without 'date' and 'value' "
                    f"({r!r}); FRED's response shape changed"
                )
        # FRED writes "." for a missing period rather than null.
        return [
            {"series_id": ref.layer, "date": r["date"], "value": r["value"]}
            for r in rows
            if isinstance(r, dict) and r.get("value") not in (".", None, "")
        ]
