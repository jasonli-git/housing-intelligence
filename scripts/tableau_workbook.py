# ruff: noqa: E501  (Tableau XML templates are kept one element per line to match
# what Tableau itself writes, which makes them easy to diff against its saves.)
"""Prototype: generate the Tableau workbook for "What New Jersey homes actually sell for".

Writes `data/tableau/nj_home_sales.twb`, reading the extract `tableau_hyper.py` writes
beside it (Tableau Public opens only workbooks built on extracts). Open it in Tableau
Public Desktop.

    uv run python scripts/tableau_workbook.py
"""

from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "tableau"
DS = "federated.njsales"

# (name, Tableau datatype, role) for every column of each file, in file order.
TOWN_MONTH = [
    ("town_key", "string", "dimension"),
    ("place", "string", "dimension"),
    ("county", "string", "dimension"),
    ("geoid", "string", "dimension"),
    ("level", "string", "dimension"),
    ("month", "date", "dimension"),
    ("sales_12m", "integer", "measure"),
    ("sales_month", "integer", "measure"),
    ("median_price", "real", "measure"),
    ("price_q1", "real", "measure"),
    ("price_q3", "real", "measure"),
    ("price_per_sqft", "real", "measure"),
    ("sales_ratio", "real", "measure"),
    ("still_filling", "boolean", "dimension"),
]
# The Sheet's `towns` tab. Its first five columns repeat names `town_month` has, and
# Tableau names a joined table's repeats "<name> (<table>)", so they are declared so.
TOWNS = [
    ("town_key (towns)", "string", "dimension"),
    ("geoid (towns)", "string", "dimension"),
    ("place (towns)", "string", "dimension"),
    ("name_lsad", "string", "dimension"),
    ("county (towns)", "string", "dimension"),
    ("population", "real", "measure"),
    ("median_tax_bill", "real", "measure"),
    ("effective_tax_rate", "real", "measure"),
    ("last_revaluation", "real", "measure"),
]
# The Sheet's `boundaries` tab: each town's outline as points, drawn as polygons.
BOUNDARIES = [
    ("town_key (boundaries)", "string", "dimension"),
    ("shape", "integer", "dimension"),
    ("point", "integer", "dimension"),
    ("longitude", "real", "measure"),
    ("latitude", "real", "measure"),
]
SEMANTIC = {
    "longitude": "[Geographical].[Longitude]",
    "latitude": "[Geographical].[Latitude]",
}


def q(s: str) -> str:
    return quoteattr(s)


def field_type(datatype: str, role: str) -> str:
    if role == "measure":
        return "quantitative"
    return "ordinal" if datatype in ("date", "integer") else "nominal"


# Display names, so axes and tooltips read "Median Sale price" rather than a column name.
CAPTIONS = {
    "place": "Town",
    "county": "County",
    "month": "Month",
    "level": "Level",
    "median_price": "Sale price",
    "price_q1": "Lower quartile price",
    "price_q3": "Upper quartile price",
    "price_per_sqft": "Price per sq ft",
    "sales_ratio": "Assessed value / sale price",
    "sales_12m": "Sales (12 months)",
    "sales_month": "Sales (this month)",
    "median_tax_bill": "Tax bill (2024)",
    "effective_tax_rate": "Effective tax rate, % (2025)",
    "population": "Population",
    "last_revaluation": "Last revaluation (tax year)",
}


# Number formats, so legends and tooltips read as dollars and percentages.
DOLLARS = "c&quot;$&quot;#,##0"
FORMATS = {
    "median_price": DOLLARS,
    "price_q1": DOLLARS,
    "price_q3": DOLLARS,
    "price_per_sqft": DOLLARS,
    "median_tax_bill": DOLLARS,
    "Calc_PriceCapped": DOLLARS,
    "sales_ratio": "p0%",
    "Calc_TaxRate": "p0.00%",
    "Calc_TaxShare": "p0.0%",
    "Calc_PriceDone": DOLLARS,
    "Calc_PriceFirst": DOLLARS,
    "Calc_Rise": "p0%",
    "Calc_RatioDone": "p0%",
    "Calc_TaxLow": "p0.0%",
    "Calc_TaxHigh": "p0.0%",
}


def fmt(name: str) -> str:
    f = FORMATS.get(name.strip("[]"))
    return f" default-format='{f}'" if f else ""


def datasource_columns() -> tuple[str, str]:
    """The <cols> map and the <column> declarations for the joined datasource."""
    maps, decls = [], []
    for table, cols in (
        ("town_month", TOWN_MONTH),
        ("towns", TOWNS),
        ("boundaries", BOUNDARIES),
    ):
        for name, dt, role in cols:
            source = name.removesuffix(f" ({table})")
            maps.append(f"        <map key='[{name}]' value='[{table}].[{source}]' />")
            cap = f" caption={q(CAPTIONS[name])}" if name in CAPTIONS else ""
            sem = f" semantic-role={q(SEMANTIC[name])}" if name in SEMANTIC else ""
            decls.append(
                f"      <column{cap} datatype={q(dt)}{fmt(name)} name='[{name}]' role={q(role)} "
                f"{sem.strip()}{' ' if sem else ''}type={q(field_type(dt, role))} />"
            )
    return "\n".join(maps), "\n".join(decls)


# Calculated fields: (name, caption, datatype, role, type, formula).
CALCS = [
    (
        "[Calc_InMonth]",
        "In selected month",
        "boolean",
        "dimension",
        "nominal",
        "[month] = [Parameters].[Param_Month]",
    ),
    (
        "[Calc_Line]",
        "Line",
        "string",
        "dimension",
        "nominal",
        "IF [level] = 'state' THEN 'New Jersey' "
        "ELSEIF [place] + ' (' + [county] + ')' = [Parameters].[Param_Town] THEN [place] END",
    ),
    (
        "[Calc_Budget]",
        "Your budget",
        "string",
        "dimension",
        "nominal",
        "IF ISNULL([price_q1]) THEN 'Too few sales to say' "
        "ELSEIF [Parameters].[Param_Budget] < [price_q1] THEN 'Most homes here cost more' "
        "ELSEIF [Parameters].[Param_Budget] > [price_q3] THEN 'Most homes here cost less' "
        "ELSE 'Typical price for this town' END",
    ),
    (
        "[Calc_PriceCapped]",
        "sale price (shading tops out at $1.5M)",
        "real",
        "measure",
        "quantitative",
        "MIN([median_price], 1500000)",
    ),
    (
        "[Calc_Scatter2024]",
        "In 2024 comparison",
        "boolean",
        "dimension",
        "nominal",
        "[month] = #2024-12-01# AND NOT ISNULL([median_price]) "
        "AND NOT ISNULL([median_tax_bill])",
    ),
    # The boundaries join repeats each town-month row once per outline point, which
    # changes nothing a median or a maximum reads but weights a percentile by how many
    # points a town's outline has. This keeps one row per town-month.
    (
        "[Calc_OneRow]",
        "One row per town-month",
        "boolean",
        "dimension",
        "nominal",
        "IFNULL([shape], 1) = 1 AND IFNULL([point], 1) = 1",
    ),
    (
        "[Calc_Chosen]",
        "Chosen town",
        "string",
        "dimension",
        "nominal",
        "IF [place] + ' (' + [county] + ')' = [Parameters].[Param_Town] "
        "THEN 'Chosen town' ELSE 'Other towns' END",
    ),
    (
        "[Calc_Reval]",
        "Last revaluation",
        "string",
        "dimension",
        "nominal",
        "IF ISNULL([last_revaluation]) THEN 'Before 2017' "
        "ELSE STR(INT([last_revaluation])) END",
    ),
    (
        "[Calc_TaxRate]",
        "Effective tax rate (2025)",
        "real",
        "measure",
        "quantitative",
        "[effective_tax_rate] / 100",
    ),
    (
        "[Calc_TaxShare]",
        "Tax bill as share of price",
        "real",
        "measure",
        "quantitative",
        "[median_tax_bill] / [median_price]",
    ),
    # Figures quoted in the text, worked out by Tableau from the data, so they follow
    # the Google Sheet as it is rewritten each week rather than being fixed at build time.
    # The headline uses the latest month that is no longer filling in, so it is not
    # revised as late deeds arrive.
    (
        "[Calc_DoneMonth]",
        "Latest settled month",
        "date",
        "dimension",
        "ordinal",
        "{FIXED : MAX(IF [level] = 'state' AND NOT [still_filling] THEN [month] END)}",
    ),
    (
        "[Calc_LastMonth]",
        "Latest month",
        "date",
        "dimension",
        "ordinal",
        "{FIXED : MAX([month])}",
    ),
    (
        "[Calc_FirstMonth]",
        "First month",
        "date",
        "dimension",
        "ordinal",
        "{FIXED : MIN([month])}",
    ),
    (
        "[Calc_DoneLabel]",
        "Latest settled month (label)",
        "string",
        "dimension",
        "nominal",
        "LEFT(DATENAME('month', [Calc_DoneMonth]), 3) + ' ' + STR(YEAR([Calc_DoneMonth]))",
    ),
    (
        "[Calc_FirstLabel]",
        "First month (label)",
        "string",
        "dimension",
        "nominal",
        "LEFT(DATENAME('month', [Calc_FirstMonth]), 3) + ' ' + STR(YEAR([Calc_FirstMonth]))",
    ),
    (
        "[Calc_PriceDone]",
        "Statewide price, latest settled month",
        "real",
        "measure",
        "quantitative",
        "{FIXED : MAX(IF [level] = 'state' AND [month] = [Calc_DoneMonth] "
        "THEN [median_price] END)}",
    ),
    (
        "[Calc_PriceFirst]",
        "Statewide price, first month",
        "real",
        "measure",
        "quantitative",
        "{FIXED : MAX(IF [level] = 'state' AND [month] = [Calc_FirstMonth] "
        "THEN [median_price] END)}",
    ),
    (
        "[Calc_Rise]",
        "Statewide rise",
        "real",
        "measure",
        "quantitative",
        "[Calc_PriceDone] / [Calc_PriceFirst] - 1",
    ),
    (
        "[Calc_RatioDone]",
        "Statewide assessment ratio, latest settled month",
        "real",
        "measure",
        "quantitative",
        "{FIXED : MAX(IF [level] = 'state' AND [month] = [Calc_DoneMonth] "
        "THEN [sales_ratio] END)}",
    ),
    (
        "[Calc_TaxLow]",
        "Tax share, 10th percentile",
        "real",
        "measure",
        "quantitative",
        "{FIXED : PERCENTILE(IF [level] = 'municipality' AND [Calc_Scatter2024] "
        "AND [Calc_OneRow] THEN [Calc_TaxShare] END, 0.1)}",
    ),
    (
        "[Calc_TaxHigh]",
        "Tax share, 90th percentile",
        "real",
        "measure",
        "quantitative",
        "{FIXED : PERCENTILE(IF [level] = 'municipality' AND [Calc_Scatter2024] "
        "AND [Calc_OneRow] THEN [Calc_TaxShare] END, 0.9)}",
    ),
]


def calc_columns() -> str:
    out = []
    for name, caption, dt, role, typ, formula in CALCS:
        out.append(
            f"      <column caption={q(caption)} datatype={q(dt)}{fmt(name)} name={q(name)} "
            f"role={q(role)} type={q(typ)}>\n"
            f"        <calculation class='tableau' formula={q(formula)} />\n"
            f"      </column>"
        )
    return "\n".join(out)


def _town_choices() -> list[str]:
    """Every municipality as "Place (County)", the Town control's choices."""
    rows = (OUT / "towns.csv").read_text().splitlines()[1:]
    import csv

    return sorted({f"{r[2]} ({r[4]})" for r in csv.reader(rows)})


DEFAULT_TOWN = "Princeton (Mercer)"


def last_month() -> str:
    """The newest month in the local feed: only the month control's value as saved.

    The control's choices come from the data's months and it opens on the newest of them
    (`source-field`, `default-value-field`, both refreshed whenever the workbook opens),
    so a weekly rewrite of the Sheet moves it on without a rebuild.
    """
    import csv

    rows = csv.DictReader((OUT / "town_month.csv").open())
    return max(r["month"] for r in rows)


LAST_MONTH = last_month()


def _xml_text(value: str) -> str:
    return escape(value, {"'": "&apos;", '"': "&quot;"})


def param_columns(indent: str) -> str:
    town = _xml_text(f'"{DEFAULT_TOWN}"')
    members = "\n".join(
        f"{indent}    <member value='{_xml_text(chr(34) + t + chr(34))}' />"
        for t in _town_choices()
    )
    return f"""{indent}<column caption='Sales in the 12 months to' datatype='date' datatype-customized='true' default-format='*mmm yyyy' default-value-field='[{DS}].[Calc_LastMonth]' name='[Param_Month]' param-domain-type='list' role='measure' source-field='[{DS}].[month]' type='quantitative' value='#{LAST_MONTH}#'>
{indent}  <calculation class='tableau' formula='#{LAST_MONTH}#' />
{indent}</column>
{indent}<column caption='Town' datatype='string' name='[Param_Town]' param-domain-type='list' role='measure' type='nominal' value='{town}'>
{indent}  <calculation class='tableau' formula='{town}' />
{indent}  <members>
{members}
{indent}  </members>
{indent}</column>
{indent}<column caption='Your budget' datatype='integer' default-format='c&quot;$&quot;#,##0' name='[Param_Budget]' param-domain-type='range' role='measure' type='quantitative' value='550000'>
{indent}  <calculation class='tableau' formula='550000' />
{indent}  <range granularity='25000' max='2000000' min='200000' />
{indent}</column>
"""


def parameters() -> str:
    return f"""  <datasources>
    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>
      <aliases enabled='yes' />
{param_columns("      ")}    </datasource>
"""


# With `--sheet`, every table is read from the Google Sheet `hip tableau-sheet` rewrites
# each week: Tableau Public offers "Keep data in sync" only when all of a workbook's data
# comes from Google. Without it, all three come from the local extract.
# Set by `main`: the Sheet's ID and title.
SHEET: tuple[str, str] | None = None
GDRIVE = "cloudfile:googledrive-excel-direct"


def _sheet_connection() -> str:
    """Tableau's Google Drive connection to the Sheet, as Tableau Public 2026.3 saves it.

    No Google account is written: Tableau asks for the sign-in when the workbook opens.
    """
    assert SHEET is not None
    sheet_id, title = SHEET
    url = (
        f"https://www.googleapis.com/drive/v3/files/{sheet_id}/export?mimeType="
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return f"""          <named-connection caption={q(title)} name='{GDRIVE}.njsheet'>
            <connection class='{GDRIVE}' cleaning='no' cloudFileExtension='xlsx' cloudFileId={q(sheet_id)} cloudFileMetadata_-_folder='root' cloudFileName={q(title + ".xlsx")} cloudFileProvider='googledrive' cloudFileRequestURL={q(url)} compat='no' dataRefreshTime='' filename={q(title + ".xlsx")} interpretationMode='0' server='' validate='no' />
          </named-connection>
"""


def _table(name: str) -> str:
    """The relation for one of the feed's tables, from the Sheet or the extract."""
    if SHEET is not None:
        return (
            f"<relation connection='{GDRIVE}.njsheet' name='{name}' "
            f"table='[{name}$]' type='table' />"
        )
    return (
        f"<relation connection='hyper.njsales' name='{name}' "
        f"table='[Extract].[{name}]' type='table' />"
    )


def _extract() -> str:
    """Sheet mode only: the extract Tableau Public requires, which it refreshes from the
    Sheet. Locally it is `nj_sheet_extract.hyper`, the joined feed in one table."""
    if SHEET is None:
        return ""
    dbname = str(OUT / "nj_sheet_extract.hyper")
    return f"""      <extract count='-1' enabled='true' units='records'>
        <connection access_mode='readonly' authentication='auth-none' author-locale='en_US' class='hyper' dbname={q(dbname)} default-settings='yes' schema='Extract' sslmode='' tablename='Extract' update-time='12/05/2026 03:00:00 AM' username='tableau_internal_user'>
          <relation name='Extract' table='[Extract].[Extract]' type='table' />
          <refresh increment-key='' incremental-updates='false' />
        </connection>
      </extract>
"""


def datasource() -> str:
    maps, decls = datasource_columns()
    hyper = str(OUT / "nj_home_sales.hyper")
    connection = (
        _sheet_connection()
        if SHEET is not None
        else f"""          <named-connection caption='nj_home_sales' name='hyper.njsales'>
            <connection authentication='auth-none' author-locale='en_US' class='hyper' dbname={q(hyper)} default-settings='yes' port='' sslmode='' username='tableau_internal_user' />
          </named-connection>
"""
    )
    return f"""    <datasource caption='NJ home sales' inline='true' name='{DS}' version='18.1'>
      <connection class='federated'>
        <named-connections>
{connection}        </named-connections>
        <relation join='left' type='join'>
          <clause type='join'>
            <expression op='='>
              <expression op='[town_month].[town_key]' />
              <expression op='[boundaries].[town_key]' />
            </expression>
          </clause>
          <relation join='left' type='join'>
            <clause type='join'>
              <expression op='='>
                <expression op='[town_month].[town_key]' />
                <expression op='[towns].[town_key]' />
              </expression>
            </clause>
            {_table("town_month")}
            {_table("towns")}
          </relation>
          {_table("boundaries")}
        </relation>
        <cols>
{maps}
        </cols>
      </connection>
      <aliases enabled='yes' />
{decls}
{calc_columns()}
      <column-instance column='[Calc_Budget]' derivation='None' name='[none:Calc_Budget:nk]' pivot='key' type='nominal' />
      <column-instance column='[Calc_Chosen]' derivation='None' name='[none:Calc_Chosen:nk]' pivot='key' type='nominal' />
{_extract()}      <layout dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />
      <style>
        <style-rule element='mark'>
          <encoding attr='color' field='[none:Calc_Budget:nk]' type='palette'>
            <map to='#1b7f5f'><bucket>&quot;Typical price for this town&quot;</bucket></map>
            <map to='#b8c0ca'><bucket>&quot;Most homes here cost more&quot;</bucket></map>
            <map to='#4b5563'><bucket>&quot;Most homes here cost less&quot;</bucket></map>
            <map to='#ffffff'><bucket>&quot;Too few sales to say&quot;</bucket></map>
          </encoding>
          <encoding attr='color' field='[none:Calc_Chosen:nk]' type='palette'>
            <map to='#f28e2b'><bucket>&quot;Chosen town&quot;</bucket></map>
            <map to='#4e79a7'><bucket>&quot;Other towns&quot;</bucket></map>
          </encoding>
        </style-rule>
      </style>
      <default-sorts>
        <manual-sort column='[none:Calc_Budget:nk]' direction='ASC'>
          <dictionary>
            <bucket>&quot;Most homes here cost less&quot;</bucket>
            <bucket>&quot;Typical price for this town&quot;</bucket>
            <bucket>&quot;Most homes here cost more&quot;</bucket>
            <bucket>&quot;Too few sales to say&quot;</bucket>
          </dictionary>
        </manual-sort>
      </default-sorts>
    </datasource>
  </datasources>
"""


def ci(column: str, derivation: str, kind: str) -> tuple[str, str]:
    """A column-instance declaration and its shelf reference."""
    prefix = {
        "None": "none",
        "Median": "med",
        "Sum": "sum",
        "Max": "max",
        "Avg": "avg",
        "Month-Trunc": "tmn",
        "Collect": "clct",
        "Attribute": "attr",
        "User": "usr",
    }[derivation]
    suffix = {"nominal": "nk", "ordinal": "ok", "quantitative": "qk"}[kind]
    bare = column.strip("[]")
    name = f"[{prefix}:{bare}:{suffix}]"
    decl = (
        f"            <column-instance column='{column}' derivation='{derivation}' "
        f"name='{name}' pivot='key' type='{kind}' />"
    )
    return decl, f"[{DS}].{name}"


def _with_inputs(columns: list[str]) -> list[str]:
    """`columns` plus every column their calculations read, however deep."""
    formulas = {name: formula for name, _, _, _, _, formula in CALCS}
    out: list[str] = []
    todo = list(columns)
    while todo:
        c = todo.pop(0)
        if c in out:
            continue
        out.append(c)
        if c in formulas:
            todo += [
                f"[{n}]"
                for n in re.findall(r"\[([^\]]+)\]", formulas[c])
                if n != "Parameters" and not n.startswith("Param_")
            ]
    return out


def deps(columns: list[str], instances: list[str]) -> str:
    """Declare the columns a sheet uses, copied from the datasource's declarations."""
    _, decls = datasource_columns()
    lines = []
    for c in _with_inputs(columns):
        for line in decls.splitlines():
            if f"name='{c}'" in line:
                lines.append("    " + line)
        for name, caption, dt, role, typ, formula in CALCS:
            if name == c:
                lines.append(
                    f"            <column caption={q(caption)} datatype={q(dt)}{fmt(name)} "
                    f"name={q(name)} "
                    f"role={q(role)} type={q(typ)}>"
                    f"<calculation class='tableau' formula={q(formula)} /></column>"
                )
    return "\n".join(lines + instances)


def level_filter(level_ref: str, member: str) -> str:
    return (
        f"          <filter class='categorical' column='{level_ref}'>\n"
        f"            <groupfilter function='member' level='{level_ref.split('.')[-1]}' "
        f"member='&quot;{member}&quot;' user:ui-domain='database' "
        f"user:ui-enumeration='inclusive' user:ui-marker='enumerate' />\n"
        f"          </filter>"
    )


def true_filter(ref: str) -> str:
    return (
        f"          <filter class='categorical' column='{ref}'>\n"
        f"            <groupfilter function='member' level='{ref.split('.')[-1]}' "
        f"member='true' user:ui-domain='database' user:ui-enumeration='inclusive' "
        f"user:ui-marker='enumerate' />\n"
        f"          </filter>"
    )


def param_deps() -> str:
    return f"""          <datasource-dependencies datasource='Parameters'>
{param_columns("            ")}          </datasource-dependencies>
"""


def tooltip_xml(lines: list[tuple[str, str]]) -> str:
    """A custom tooltip: one line per (label, field reference); an empty label makes the
    value a bold heading line."""
    runs = []
    for i, (label, ref) in enumerate(lines):
        if i:
            runs.append("<run>Æ&#10;</run>")
        if label:
            runs.append(f"<run fontcolor='#787878'>{_xml_text(label)} </run>")
        runs.append(f"<run bold='true'><![CDATA[{ref}]]></run>")
    return (
        "\n            <customized-tooltip>\n              <formatted-text>"
        + "".join(runs)
        + "</formatted-text>\n            </customized-tooltip>"
    )


def worksheet(
    name: str,
    title: str,
    columns: list[str],
    instances: list[str],
    filters: list[str],
    rows: str,
    cols: str,
    mark: str,
    encodings: str,
    subtitle: str = "",
    pane_style: str = "",
    axis_style: str = "",
    tooltip: str = "",
    map: bool = False,
) -> str:
    mapsources = (
        (
            "          <mapsources>\n            <mapsource name='Tableau' />\n"
            "          </mapsources>\n"
        )
        if map
        else ""
    )
    style = (
        (
            "<style>\n          <style-rule element='map'>\n            <format attr='washout' value='0.0' />\n"
            "          </style-rule>\n        </style>"
        )
        if map
        else (
            f"<style>\n          <style-rule element='axis'>\n{axis_style}\n"
            "          </style-rule>\n        </style>"
            if axis_style
            else "<style />"
        )
    )
    sub = (
        f"<run fontcolor='#666666' fontsize='9'>{_xml_text(chr(10) + subtitle)}</run>"
        if subtitle
        else ""
    )
    pstyle = (
        f"\n            <style>\n              <style-rule element='mark'>\n{pane_style}\n"
        "              </style-rule>\n            </style>"
        if pane_style
        else ""
    )
    return f"""    <worksheet name={q(name)}>
      <layout-options>
        <title><formatted-text><run>{_xml_text(title)}</run>{sub}</formatted-text></title>
      </layout-options>
      <table>
        <view>
          <datasources>
            <datasource caption='NJ home sales' name='{DS}' />
            <datasource name='Parameters' />
          </datasources>
{mapsources}{param_deps()}          <datasource-dependencies datasource='{DS}'>
{deps(columns, instances)}
          </datasource-dependencies>
{chr(10).join(filters)}
          <aggregation value='true' />
        </view>
        {style}
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view><breakdown value='auto' /></view>
            <mark class={q(mark)} />
            <encodings>
{encodings}
            </encodings>{tooltip}{pstyle}
          </pane>
        </panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
      <simple-id uuid='{{{uuid(name)}}}' />
    </worksheet>
"""


def uuid(seed: str) -> str:
    import uuid as _uuid

    return str(_uuid.uuid5(_uuid.NAMESPACE_URL, "njsales/" + seed)).upper()


def map_sheet(
    name: str,
    title: str,
    color_col: str,
    color_deriv: str,
    color_kind: str,
    extra_filters: list[str] | None = None,
    subtitle: str = "",
    extra_tooltips: list[tuple[str, str, str, str]] | None = None,
    lods: list[tuple[str, str, str]] | None = None,
) -> str:
    """A town map. `extra_tooltips` adds (label, column, derivation, kind) lines to the
    tooltip; `lods` puts (column, derivation, kind) on Detail, so the title can quote
    them."""
    extra = [ci(c, d, k) for _, c, d, k in extra_tooltips or []]
    lod = [ci(c, d, k) for c, d, k in lods or []]
    q1_d, q1_r = ci("[price_q1]", "Median", "quantitative")
    q3_d, q3_r = ci("[price_q3]", "Median", "quantitative")
    level_d, level_r = ci("[level]", "None", "nominal")
    inm_d, inm_r = ci("[Calc_InMonth]", "None", "nominal")
    lat_d, lat_r = ci("[latitude]", "Avg", "quantitative")
    lon_d, lon_r = ci("[longitude]", "Avg", "quantitative")
    shape_d, shape_r = ci("[shape]", "None", "ordinal")
    point_d, point_r = ci("[point]", "None", "ordinal")
    key_d, key_r = ci("[town_key]", "None", "nominal")
    place_d, place_r = ci("[place]", "Attribute", "nominal")
    county_d, county_r = ci("[county]", "Attribute", "nominal")
    col_d, col_r = ci(color_col, color_deriv, color_kind)
    # Median, not sum: each town's row repeats once per outline point.
    sales_d, sales_r = ci("[sales_12m]", "Median", "quantitative")
    price_d, price_r = ci("[median_price]", "Median", "quantitative")
    month_d, month_r = ci("[month]", "Max", "ordinal")
    instances = list(
        dict.fromkeys(
            [
                level_d,
                inm_d,
                lat_d,
                lon_d,
                shape_d,
                point_d,
                key_d,
                place_d,
                county_d,
                col_d,
                sales_d,
                price_d,
                month_d,
                q1_d,
                q3_d,
                *[d for d, _ in extra],
                *[d for d, _ in lod],
            ]
        )
    )
    columns = [
        "[level]",
        "[Calc_InMonth]",
        "[latitude]",
        "[longitude]",
        "[shape]",
        "[point]",
        "[town_key]",
        "[place]",
        "[county]",
        color_col,
        "[sales_12m]",
        "[median_price]",
        "[month]",
        "[price_q1]",
        "[price_q3]",
        "[median_tax_bill]",
        *[c for _, c, _, _ in extra_tooltips or []],
        *[c for c, _, _ in lods or []],
    ]
    if any(c == "[Calc_Reval]" for _, c, _, _ in extra_tooltips or []):
        columns.append("[last_revaluation]")
    if any(c == "[Calc_TaxRate]" for _, c, _, _ in extra_tooltips or []):
        columns.append("[effective_tax_rate]")
    enc = "\n".join(
        [
            f"              <color column='{col_r}' />",
            f"              <lod column='{key_r}' />",
            f"              <lod column='{shape_r}' />",
            f"              <tooltip column='{place_r}' />",
            f"              <tooltip column='{county_r}' />",
            f"              <tooltip column='{price_r}' />",
            f"              <tooltip column='{sales_r}' />",
            f"              <tooltip column='{q1_r}' />",
            f"              <tooltip column='{q3_r}' />",
            *[f"              <tooltip column='{r}' />" for _, r in extra],
            *[f"              <lod column='{r}' />" for _, r in lod],
            f"              <path column='{point_r}' />",
        ]
    )
    filters = [level_filter(level_r, "municipality"), true_filter(inm_r)]
    filters += extra_filters or []
    return worksheet(
        name,
        title,
        columns,
        instances,
        filters,
        rows=lat_r,
        cols=lon_r,
        mark="Polygon",
        map=True,
        encodings=enc,
        subtitle=subtitle,
        tooltip=tooltip_xml(
            [
                ("", f"<{place_r}>, <{county_r}> County"),
                ("Median sale price:", f"<{price_r}>"),
                ("Typical range:", f"<{q1_r}> to <{q3_r}>"),
                ("Sales in the 12 months:", f"<{sales_r}>"),
                *[
                    (label, f"<{r}>")
                    for (label, *_), (_, r) in zip(
                        extra_tooltips or [], extra, strict=True
                    )
                ],
            ]
        ),
    )


def trend_sheet() -> str:
    month_d, month_r = ci("[month]", "Month-Trunc", "quantitative")
    price_d, price_r = ci("[median_price]", "Median", "quantitative")
    line_d, line_r = ci("[Calc_Line]", "None", "nominal")
    level_d, level_r = ci("[level]", "None", "nominal")
    filt = (
        f"          <filter class='categorical' column='{line_r}'>\n"
        f"            <groupfilter function='except' user:ui-domain='database' "
        f"user:ui-enumeration='exclusive' user:ui-marker='enumerate'>\n"
        f"              <groupfilter function='level-members' level='{line_r.split('.')[-1]}' />\n"
        f"              <groupfilter function='member' level='{line_r.split('.')[-1]}' member='%null%' />\n"
        f"            </groupfilter>\n"
        f"          </filter>"
    )
    return worksheet(
        "Trend",
        "<[Parameters].[Param_Town]> against New Jersey",
        ["[month]", "[median_price]", "[Calc_Line]", "[level]", "[town_key]", "[place]"],
        [month_d, price_d, line_d, level_d],
        [filt],
        rows=price_r,
        cols=month_r,
        mark="Line",
        encodings=(
            f"              <color column='{line_r}' />\n"
            f"              <text column='{line_r}' />"
        ),
        subtitle=(
            "Median sale price over each rolling 12 months. The last three months are "
            "still being recorded."
        ),
        # Each line named at its right-hand end, so no legend is needed.
        pane_style=(
            "                <format attr='mark-labels-show' value='true' />\n"
            "                <format attr='mark-labels-cull' value='false' />\n"
            "                <format attr='mark-labels-mode' value='line-ends' />\n"
            "                <format attr='mark-labels-line-first' value='false' />\n"
            "                <format attr='mark-labels-line-last' value='true' />"
        ),
        axis_style=(
            f"            <format attr='title' class='0' field='{month_r}' "
            "scope='cols' value='' />\n"
            f"            <format attr='title' class='0' field='{price_r}' "
            "scope='rows' value='Median sale price' />"
        ),
    )


def headline_sheet() -> str:
    """The dashboard's opening sentence, worked out from the data.

    A dashboard's text boxes cannot quote fields, so the sentence is a one-mark text
    sheet whose label quotes the statewide figures (`Calc_PriceDone` and friends).
    """
    fields = [
        ("[Calc_PriceDone]", "Max", "quantitative"),
        ("[Calc_PriceFirst]", "Max", "quantitative"),
        ("[Calc_Rise]", "Max", "quantitative"),
        ("[Calc_DoneLabel]", "Attribute", "nominal"),
        ("[Calc_FirstLabel]", "Attribute", "nominal"),
    ]
    made = [ci(c, d, k) for c, d, k in fields]
    price, first, rise, done, start = (r for _, r in made)
    grey = "fontcolor='#555555' fontsize='12'"
    runs = [
        ("The typical home sold for ", False),
        (f"<{price}>", True),
        (" in the 12 months to ", False),
        (f"<{done}>", False),
        (", up ", False),
        (f"<{rise}>", True),
        (" from ", False),
        (f"<{first}>", False),
        (" in the 12 months to ", False),
        (f"<{start}>", False),
        (
            ". Recorded sale prices from the state's deed records, not asking prices "
            "or estimates.",
            False,
        ),
    ]
    label = "".join(
        f"<run {grey}{' bold=' + chr(39) + 'true' + chr(39) if bold else ''}>"
        f"<![CDATA[{text}]]></run>"
        for text, bold in runs
    )
    return worksheet(
        "Headline",
        "",
        [c for c, _, _ in fields],
        [d for d, _ in made],
        [],
        rows="",
        cols="",
        mark="Text",
        encodings="\n".join(f"              <text column='{r}' />" for _, r in made),
        tooltip=(
            "\n            <customized-label>\n              <formatted-text>"
            + label
            + "</formatted-text>\n            </customized-label>"
        ),
        pane_style=(
            "                <format attr='mark-labels-show' value='true' />\n"
            "                <format attr='text-align' value='left' />"
        ),
    )


def scatter_sheet() -> str:
    """Sale price against tax bill, both for 2024, so the two are the same year.

    Not tied to the month slider: the tax bills are 2024's. Price is on a log axis, since
    a few towns sell for several million and would otherwise squeeze the rest into a
    corner. The chosen town is orange.
    """
    level_d, level_r = ci("[level]", "None", "nominal")
    yr_d, yr_r = ci("[Calc_Scatter2024]", "None", "nominal")
    key_d, key_r = ci("[town_key]", "None", "nominal")
    place_d, place_r = ci("[place]", "Attribute", "nominal")
    price_d, price_r = ci("[median_price]", "Median", "quantitative")
    tax_d, tax_r = ci("[median_tax_bill]", "Median", "quantitative")
    county_d, county_r = ci("[county]", "Attribute", "nominal")
    chosen_d, chosen_r = ci("[Calc_Chosen]", "None", "nominal")
    share_d, share_r = ci("[Calc_TaxShare]", "Median", "quantitative")
    low_d, low_r = ci("[Calc_TaxLow]", "Max", "quantitative")
    high_d, high_r = ci("[Calc_TaxHigh]", "Max", "quantitative")
    return worksheet(
        "Price vs tax",
        "Pricier towns pay bigger tax bills, at very different rates",
        [
            "[level]",
            "[Calc_Scatter2024]",
            "[Calc_Chosen]",
            "[town_key]",
            "[place]",
            "[median_price]",
            "[median_tax_bill]",
            "[county]",
            "[month]",
            "[Calc_TaxShare]",
            "[Calc_TaxLow]",
            "[Calc_TaxHigh]",
        ],
        [
            level_d,
            yr_d,
            key_d,
            place_d,
            price_d,
            tax_d,
            county_d,
            chosen_d,
            share_d,
            low_d,
            high_d,
        ],
        [level_filter(level_r, "municipality"), true_filter(yr_r)],
        rows=tax_r,
        cols=price_r,
        mark="Circle",
        encodings="\n".join(
            [
                f"              <color column='{chosen_r}' />",
                f"              <lod column='{key_r}' />",
                f"              <tooltip column='{place_r}' />",
                f"              <tooltip column='{county_r}' />",
                f"              <tooltip column='{share_r}' />",
                f"              <lod column='{low_r}' />",
                f"              <lod column='{high_r}' />",
            ]
        ),
        subtitle=(
            f"In most towns the 2024 tax bill was <{low_r}> to <{high_r}> of the "
            "median sale price. Sales in the 12 months to "
            "Dec 2024; towns with under 20 sales left out."
        ),
        tooltip=tooltip_xml(
            [
                ("", f"<{place_r}>, <{county_r}> County"),
                ("Median sale price, 2024:", f"<{price_r}>"),
                ("Median tax bill, 2024:", f"<{tax_r}>"),
                ("Tax bill as a share of price:", f"<{share_r}>"),
            ]
        ),
        pane_style="                <format attr='mark-transparency' value='170' />",
        axis_style=(
            f"            <encoding attr='space' class='0' field='{price_r}' "
            "field-type='quantitative' max='8000000.0' min='100000.0' range-type='fixed' "
            "scale='log' scope='cols' type='space' />\n"
            f"            <format attr='title' class='0' field='{price_r}' "
            "scope='cols' value='Median sale price, 2024 (log scale)' />\n"
            f"            <format attr='title' class='0' field='{tax_r}' "
            "scope='rows' value='Median tax bill, 2024' />"
        ),
    )


ZONE_STYLE = """<zone-style>
              <format attr='border-style' value='none' />
              <format attr='margin' value='4' />
            </zone-style>"""


def _zone(zid: int, x: int, y: int, w: int, h: int, body: str = "", **attrs: str) -> str:
    extra = "".join(f" {k.replace('_', '-')}={q(v)}" for k, v in attrs.items())
    return (
        f"          <zone h='{h}' id='{zid}'{extra} w='{w}' x='{x}' y='{y}'>\n"
        f"            {body}{ZONE_STYLE}\n          </zone>\n"
    )


def _text(zid: int, x: int, y: int, w: int, h: int, runs: list[tuple[str, str]]) -> str:
    body = (
        "<formatted-text>"
        + "".join(f"<run{(' ' + a) if a else ''}>{_xml_text(t)}</run>" for a, t in runs)
        + "</formatted-text>\n            "
    )
    return _zone(zid, x, y, w, h, body, type_v2="text")


def _legend(
    zid: int,
    x: int,
    y: int,
    w: int,
    h: int,
    sheet: str,
    column: str,
    layout: str = "horz",
) -> str:
    """A colour legend for `sheet`, keyed to the column instance its colour shelf uses.
    `layout` "horz" lays items side by side; "vert" stacks them, for long labels."""
    return _zone(
        zid,
        x,
        y,
        w,
        h,
        leg_item_layout=layout,
        show_title="false",
        name=sheet,
        pane_specification_id="0",
        param=f"[{DS}].[{column}]",
        type_v2="color",
    )


def _param(zid: int, x: int, y: int, w: int, h: int, param: str, mode: str) -> str:
    return _zone(
        zid, x, y, w, h, mode=mode, param=f"[Parameters].[{param}]", type_v2="paramctrl"
    )


SOURCE_LINE = (
    "Sources: NJ Division of Taxation SR1A deed records (arm's-length one- to four-family "
    "sales), tax rates and revaluation lists; MOD-IV tax bills via NJOGIS; Census "
    "boundaries. Each period is the 12 months of sales ending that month; the last three "
    "months are still being recorded. "
    "By Jason Li, housing.jasonli.app"
)


def dashboard(name: str, zones: str) -> str:
    return f"""    <dashboard name={q(name)}>
      <style />
      <size maxheight='900' maxwidth='1300' minheight='900' minwidth='1300' sizing-mode='fixed' />
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
{zones}        </zone>
      </zones>
      <simple-id uuid='{{{uuid(name)}}}' />
    </dashboard>
"""


def dashboards() -> str:
    title = [("bold='true' fontsize='22'", "What New Jersey homes actually sell for")]
    main = "".join(
        [
            _text(2, 0, 0, 100000, 4500, title),
            _zone(11, 0, 4500, 100000, 6000, name="Headline", show_title="false"),
            _param(3, 0, 10500, 33000, 6000, "Param_Month", "slider"),
            _param(4, 33000, 10500, 34000, 6000, "Param_Town", "compact"),
            _param(5, 67000, 10500, 33000, 6000, "Param_Budget", "slider"),
            _zone(6, 0, 16500, 52000, 73500, name="Price map"),
            _legend(10, 0, 90000, 52000, 5000, "Price map", "med:Calc_PriceCapped:qk"),
            _zone(7, 52000, 16500, 48000, 38500, name="Trend"),
            _zone(8, 52000, 55000, 48000, 40000, name="Price vs tax"),
            _text(
                9,
                0,
                95000,
                100000,
                5000,
                [("fontcolor='#777777' fontsize='9'", SOURCE_LINE)],
            ),
        ]
    )
    detail = "".join(
        [
            _text(
                2,
                0,
                0,
                100000,
                9000,
                [
                    (
                        "bold='true' fontsize='22'",
                        "Budgets and assessments, town by town",
                    ),
                    (
                        "fontcolor='#555555' fontsize='12'",
                        "\nWhere your budget falls in each town's typical price range, and "
                        "how far each town's assessments are from what homes sell for.",
                    ),
                ],
            ),
            _param(3, 0, 9000, 50000, 6000, "Param_Month", "slider"),
            _param(4, 50000, 9000, 50000, 6000, "Param_Budget", "slider"),
            _zone(5, 0, 15000, 50000, 70000, name="Your budget"),
            _zone(6, 50000, 15000, 50000, 75000, name="Assessment gap"),
            _legend(
                8, 0, 85000, 50000, 10000, "Your budget", "none:Calc_Budget:nk", "vert"
            ),
            _legend(9, 50000, 90000, 50000, 5000, "Assessment gap", "med:sales_ratio:qk"),
            _text(
                7,
                0,
                95000,
                100000,
                5000,
                [("fontcolor='#777777' fontsize='9'", SOURCE_LINE)],
            ),
        ]
    )
    return (
        "  <dashboards>\n"
        + dashboard("NJ home sales", main)
        + dashboard("Budgets and assessments", detail)
        + "  </dashboards>\n"
    )


DASHBOARD_SHEETS = {
    "NJ home sales": ["Headline", "Price map", "Trend", "Price vs tax"],
    "Budgets and assessments": ["Your budget", "Assessment gap"],
}


def windows() -> str:
    """Each dashboard's sheets set to fill their zones, Tableau's "Entire View".

    Without it a sheet keeps Tableau's "Standard" size, and the scatter drew at half the
    width of its zone.
    """
    out = ["  <windows source-height='30'>"]
    for dash, sheets in DASHBOARD_SHEETS.items():
        out.append(f"    <window class='dashboard' name={q(dash)}>\n      <viewpoints>")
        for sheet in sheets:
            out.append(
                f"        <viewpoint name={q(sheet)}>\n"
                "          <zoom type='entire-view' />\n        </viewpoint>"
            )
        out.append(
            "      </viewpoints>\n      <active id='-1' />\n"
            f"      <simple-id uuid='{{{uuid('window/' + dash)}}}' />\n    </window>"
        )
    out.append("  </windows>\n")
    return "\n".join(out)


def workbook() -> str:
    sheets = "".join(
        [
            map_sheet(
                "Price map",
                "Homes cost most in the north and along the Shore",
                "[Calc_PriceCapped]",
                "Median",
                "quantitative",
                subtitle=(
                    "Median sale price, 12 months to <[Parameters].[Param_Month]>. "
                    "Shading tops out at $1.5M or more; blank towns had fewer than 20 "
                    "sales."
                ),
            ),
            trend_sheet(),
            scatter_sheet(),
            headline_sheet(),
            map_sheet(
                "Assessment gap",
                "Assessments trail sale prices almost everywhere",
                "[sales_ratio]",
                "Median",
                "quantitative",
                subtitle=(
                    "Assessed value as a share of sale price, 12 months to "
                    "<[Parameters].[Param_Month]>. Statewide it was "
                    f"<[{DS}].[max:Calc_RatioDone:qk]> in the 12 months to "
                    f"<[{DS}].[attr:Calc_DoneLabel:nk]>. A low share "
                    "means the town has not revalued recently, not lower taxes: the tax "
                    "rate rises to make up the difference."
                ),
                extra_tooltips=[
                    (
                        "Assessed value as a share of price:",
                        "[sales_ratio]",
                        "Median",
                        "quantitative",
                    ),
                    (
                        "Effective tax rate (2025):",
                        "[Calc_TaxRate]",
                        "Median",
                        "quantitative",
                    ),
                    ("Last revaluation:", "[Calc_Reval]", "Attribute", "nominal"),
                ],
                lods=[
                    ("[Calc_RatioDone]", "Max", "quantitative"),
                    ("[Calc_DoneLabel]", "Attribute", "nominal"),
                ],
            ),
            map_sheet(
                "Your budget",
                "Where <[Parameters].[Param_Budget]> sits in each town's market",
                "[Calc_Budget]",
                "None",
                "nominal",
                subtitle=(
                    "A town's typical price is the middle half of its sale prices in the "
                    "12 months to <[Parameters].[Param_Month]>."
                ),
            ),
        ]
    )
    return f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version='18.1' source-build='2026.3.2 (20263.26.1120.1648)' source-platform='mac' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <document-format-change-manifest>
    <AnimationOnByDefault />
    <MarkAnimation />
    <ObjectModelEncapsulateLegacy />
    <ObjectModelTableType />
    <SchemaViewerObjectModel />
    <SheetIdentifierTracking />
    <SortTagCleanup />
    <WindowsPersistSimpleIdentifiers />
  </document-format-change-manifest>
  <preferences />
{parameters()}{datasource()}  <worksheets>
{sheets}  </worksheets>
{dashboards()}{windows()}</workbook>
"""


def main() -> None:
    """`--sheet` reads the Sheet named by HIP_TABLEAU_SHEET_ID (and its title, through
    the service account in HIP_GOOGLE_CREDENTIALS); without it, the local extract."""
    import sys

    global SHEET
    if "--sheet" in sys.argv:
        from hip.config import get_settings
        from hip.tableau_feed import open_sheet

        settings = get_settings()
        if not settings.tableau_sheet_id or settings.google_credentials is None:
            sys.exit("--sheet needs HIP_TABLEAU_SHEET_ID and HIP_GOOGLE_CREDENTIALS")
        book = open_sheet(
            settings.tableau_sheet_id, settings.google_credentials.expanduser()
        )
        SHEET = (settings.tableau_sheet_id, book.title)
    path = OUT / "nj_home_sales.twb"
    path.write_text(workbook())
    print(path, "(every table from the Google Sheet)" if SHEET else "")


if __name__ == "__main__":
    main()
