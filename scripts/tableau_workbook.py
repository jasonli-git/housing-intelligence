# ruff: noqa: E501  (Tableau XML templates are kept one element per line to match
# what Tableau itself writes, which makes them easy to diff against its saves.)
"""Prototype: generate the Tableau workbook for "What New Jersey homes actually sell for".

Writes `data/tableau/nj_home_sales.twb`, reading the extract `tableau_hyper.py` writes
beside it (Tableau Public opens only workbooks built on extracts). Open it in Tableau
Public Desktop.

    uv run python scripts/tableau_workbook.py
"""

from __future__ import annotations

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
TOWNS = [
    ("geo_key", "string", "dimension"),
    ("population", "real", "measure"),
    ("median_tax_bill_2024", "real", "measure"),
    ("effective_tax_rate_2025", "real", "measure"),
]


def q(s: str) -> str:
    return quoteattr(s)


def field_type(datatype: str, role: str) -> str:
    if role == "measure":
        return "quantitative"
    return "ordinal" if datatype == "date" else "nominal"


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
    "median_tax_bill_2024": "Tax bill (2024)",
    "effective_tax_rate_2025": "Effective tax rate (2025)",
    "population": "Population",
}


def datasource_columns() -> tuple[str, str]:
    """The <cols> map and the <column> declarations for the joined datasource."""
    maps, decls = [], []
    for table, cols in (("town_month", TOWN_MONTH), ("towns", TOWNS)):
        for name, dt, role in cols:
            maps.append(f"        <map key='[{name}]' value='[{table}].[{name}]' />")
            cap = f" caption={q(CAPTIONS[name])}" if name in CAPTIONS else ""
            decls.append(
                f"      <column{cap} datatype={q(dt)} name='[{name}]' role={q(role)} "
                f"type={q(field_type(dt, role))} />"
            )
    maps.append("        <map key='[Geometry]' value='[towns].[Geometry]' />")
    decls.append(
        "      <column datatype='spatial' name='[Geometry]' role='measure' "
        "type='nominal' />"
    )
    return "\n".join(maps), "\n".join(decls)


# Calculated fields: (name, caption, datatype, role, type, formula).
CALCS = [
    (
        "[Calc_MonthsBack]",
        "Months back",
        "integer",
        "dimension",
        "ordinal",
        "DATEDIFF('month', [month], {FIXED : MAX([month])})",
    ),
    (
        "[Calc_InMonth]",
        "In selected month",
        "boolean",
        "dimension",
        "nominal",
        "[Calc_MonthsBack] = [Parameters].[Param_MonthsAgo]",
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
        "IF ISNULL([price_q1]) THEN 'Too few sales' "
        "ELSEIF [Parameters].[Param_Budget] < [price_q1] THEN 'Below most sales' "
        "ELSEIF [Parameters].[Param_Budget] > [price_q3] THEN 'Above most sales' "
        "ELSE 'Middle of the market' END",
    ),
    (
        "[Calc_PriceCapped]",
        "Median sale price (color capped at $1.5M)",
        "real",
        "measure",
        "quantitative",
        "MIN([median_price], 1500000)",
    ),
    (
        "[Calc_TaxShare]",
        "Tax bill as share of price",
        "real",
        "measure",
        "quantitative",
        "[median_tax_bill_2024] / [median_price]",
    ),
]


def calc_columns() -> str:
    out = []
    for name, caption, dt, role, typ, formula in CALCS:
        out.append(
            f"      <column caption={q(caption)} datatype={q(dt)} name={q(name)} "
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


def _xml_text(value: str) -> str:
    return escape(value, {"'": "&apos;", '"': "&quot;"})


def param_columns(indent: str) -> str:
    town = _xml_text(f'"{DEFAULT_TOWN}"')
    members = "\n".join(
        f"{indent}    <member value='{_xml_text(chr(34) + t + chr(34))}' />"
        for t in _town_choices()
    )
    return f"""{indent}<column caption='Months ago' datatype='integer' name='[Param_MonthsAgo]' param-domain-type='range' role='measure' type='quantitative' value='0'>
{indent}  <calculation class='tableau' formula='0' />
{indent}  <range granularity='1' max='72' min='0' />
{indent}</column>
{indent}<column caption='Town' datatype='string' name='[Param_Town]' param-domain-type='list' role='measure' type='nominal' value='{town}'>
{indent}  <calculation class='tableau' formula='{town}' />
{indent}  <members>
{members}
{indent}  </members>
{indent}</column>
{indent}<column caption='Budget' datatype='integer' default-format='c&quot;$&quot;#,##0' name='[Param_Budget]' param-domain-type='range' role='measure' type='quantitative' value='550000'>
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


def datasource() -> str:
    maps, decls = datasource_columns()
    hyper = str(OUT / "nj_home_sales.hyper")
    return f"""    <datasource caption='NJ home sales' inline='true' name='{DS}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='nj_home_sales' name='hyper.njsales'>
            <connection authentication='auth-none' author-locale='en_US' class='hyper' dbname={q(hyper)} default-settings='yes' port='' sslmode='' username='tableau_internal_user' />
          </named-connection>
        </named-connections>
        <relation join='left' type='join'>
          <clause type='join'>
            <expression op='='>
              <expression op='[town_month].[town_key]' />
              <expression op='[towns].[geo_key]' />
            </expression>
          </clause>
          <relation connection='hyper.njsales' name='town_month' table='[Extract].[town_month]' type='table' />
          <relation connection='hyper.njsales' name='towns' table='[Extract].[towns]' type='table' />
        </relation>
        <cols>
{maps}
        </cols>
      </connection>
      <aliases enabled='yes' />
{decls}
{calc_columns()}
      <column-instance column='[Calc_Budget]' derivation='None' name='[none:Calc_Budget:nk]' pivot='key' type='nominal' />
      <layout dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />
      <style>
        <style-rule element='mark'>
          <encoding attr='color' field='[none:Calc_Budget:nk]' type='palette'>
            <map to='#1b7f5f'><bucket>&quot;Middle of the market&quot;</bucket></map>
            <map to='#d9dee5'><bucket>&quot;Below most sales&quot;</bucket></map>
            <map to='#8c96a3'><bucket>&quot;Above most sales&quot;</bucket></map>
            <map to='#f4f4f4'><bucket>&quot;Too few sales&quot;</bucket></map>
          </encoding>
        </style-rule>
      </style>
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


def deps(columns: list[str], instances: list[str]) -> str:
    """Declare the columns a sheet uses, copied from the datasource's declarations."""
    _, decls = datasource_columns()
    lines = []
    for c in columns:
        for line in decls.splitlines():
            if f"name='{c}'" in line:
                lines.append("    " + line)
        for name, caption, dt, role, typ, formula in CALCS:
            if name == c:
                lines.append(
                    f"            <column caption={q(caption)} datatype={q(dt)} name={q(name)} "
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
) -> str:
    mapsources = (
        (
            "          <mapsources>\n            <mapsource name='Tableau' />\n"
            "          </mapsources>\n"
        )
        if mark == "Map"
        else ""
    )
    style = (
        (
            "<style>\n          <style-rule element='map'>\n            <format attr='washout' value='0.0' />\n"
            "          </style-rule>\n        </style>"
        )
        if mark == "Map"
        else "<style />"
    )
    mark = "Automatic" if mark == "Map" else mark
    return f"""    <worksheet name={q(name)}>
      <layout-options>
        <title><formatted-text><run>{title}</run></formatted-text></title>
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
            </encodings>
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
) -> str:
    level_d, level_r = ci("[level]", "None", "nominal")
    inm_d, inm_r = ci("[Calc_InMonth]", "None", "nominal")
    geo_d, geo_r = ci("[Geometry]", "Collect", "nominal")
    key_d, key_r = ci("[town_key]", "None", "nominal")
    place_d, place_r = ci("[place]", "Attribute", "nominal")
    county_d, county_r = ci("[county]", "Attribute", "nominal")
    col_d, col_r = ci(color_col, color_deriv, color_kind)
    sales_d, sales_r = ci("[sales_12m]", "Sum", "quantitative")
    price_d, price_r = ci("[median_price]", "Median", "quantitative")
    month_d, month_r = ci("[month]", "Max", "ordinal")
    instances = list(
        dict.fromkeys(
            [
                level_d,
                inm_d,
                geo_d,
                key_d,
                place_d,
                county_d,
                col_d,
                sales_d,
                price_d,
                month_d,
            ]
        )
    )
    columns = [
        "[level]",
        "[Calc_InMonth]",
        "[Calc_MonthsBack]",
        "[Geometry]",
        "[town_key]",
        "[place]",
        "[county]",
        color_col,
        "[sales_12m]",
        "[median_price]",
        "[month]",
        "[price_q1]",
        "[price_q3]",
        "[median_tax_bill_2024]",
    ]
    enc = "\n".join(
        [
            f"              <color column='{col_r}' />",
            f"              <lod column='{key_r}' />",
            f"              <lod column='{geo_r}' />",
            f"              <tooltip column='{place_r}' />",
            f"              <tooltip column='{county_r}' />",
            f"              <tooltip column='{price_r}' />",
            f"              <tooltip column='{sales_r}' />",
            f"              <geometry column='{geo_r}' />",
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
        rows=f"[{DS}].[Latitude (generated)]",
        cols=f"[{DS}].[Longitude (generated)]",
        mark="Map",
        encodings=enc,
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
        "Median sale price, 12 months to each month",
        ["[month]", "[median_price]", "[Calc_Line]", "[level]", "[town_key]", "[place]"],
        [month_d, price_d, line_d, level_d],
        [filt],
        rows=price_r,
        cols=month_r,
        mark="Line",
        encodings=f"              <color column='{line_r}' />",
    )


def scatter_sheet() -> str:
    level_d, level_r = ci("[level]", "None", "nominal")
    inm_d, inm_r = ci("[Calc_InMonth]", "None", "nominal")
    key_d, key_r = ci("[town_key]", "None", "nominal")
    place_d, place_r = ci("[place]", "Attribute", "nominal")
    price_d, price_r = ci("[median_price]", "Median", "quantitative")
    tax_d, tax_r = ci("[median_tax_bill_2024]", "Median", "quantitative")
    county_d, county_r = ci("[county]", "Attribute", "nominal")
    return worksheet(
        "Price vs tax",
        "Sale price against tax bill, one dot per town",
        [
            "[level]",
            "[Calc_InMonth]",
            "[Calc_MonthsBack]",
            "[town_key]",
            "[place]",
            "[median_price]",
            "[median_tax_bill_2024]",
            "[county]",
            "[month]",
        ],
        [level_d, inm_d, key_d, place_d, price_d, tax_d, county_d],
        [level_filter(level_r, "municipality"), true_filter(inm_r)],
        rows=tax_r,
        cols=price_r,
        mark="Circle",
        encodings="\n".join(
            [
                f"              <lod column='{key_r}' />",
                f"              <tooltip column='{place_r}' />",
                f"              <tooltip column='{county_r}' />",
            ]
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


def _param(zid: int, x: int, y: int, w: int, h: int, param: str, mode: str) -> str:
    return _zone(
        zid, x, y, w, h, mode=mode, param=f"[Parameters].[{param}]", type_v2="paramctrl"
    )


SOURCE_LINE = (
    "Sources: NJ Division of Taxation SR1A deed records (usable one- to four-family "
    "sales) and tax rates; MOD-IV tax bills via NJOGIS; Census boundaries. "
    "Each month is the 12 months of sales ending then; the last three months are "
    "still being recorded. housing-intelligence prototype."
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
    title = [
        ("bold='true' fontsize='22'", "What New Jersey homes actually sell for"),
        (
            "fontcolor='#555555' fontsize='12'",
            "\nMedian price of real, recorded sales in each of 564 towns, from the state's "
            "own deed records. Pick a month, a town and a budget.",
        ),
    ]
    main = "".join(
        [
            _text(2, 0, 0, 100000, 9000, title),
            _param(3, 0, 9000, 33000, 6000, "Param_MonthsAgo", "slider"),
            _param(4, 33000, 9000, 34000, 6000, "Param_Town", "compact"),
            _param(5, 67000, 9000, 33000, 6000, "Param_Budget", "slider"),
            _zone(6, 0, 15000, 52000, 80000, name="Price map"),
            _zone(7, 52000, 15000, 48000, 40000, name="Trend"),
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
                        "\nWhere a budget lands in each town's middle 50% of sales, and how far "
                        "assessments have fallen behind what homes sell for.",
                    ),
                ],
            ),
            _param(3, 0, 9000, 50000, 6000, "Param_MonthsAgo", "slider"),
            _param(4, 50000, 9000, 50000, 6000, "Param_Budget", "slider"),
            _zone(5, 0, 15000, 50000, 80000, name="Your budget"),
            _zone(6, 50000, 15000, 50000, 80000, name="Assessment gap"),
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


def workbook() -> str:
    sheets = "".join(
        [
            map_sheet(
                "Price map",
                "Median sale price by town",
                "[Calc_PriceCapped]",
                "Median",
                "quantitative",
            ),
            trend_sheet(),
            scatter_sheet(),
            map_sheet(
                "Assessment gap",
                "Assessed value as a share of sale price",
                "[sales_ratio]",
                "Median",
                "quantitative",
            ),
            map_sheet(
                "Your budget",
                "Where your budget sits in each town's market",
                "[Calc_Budget]",
                "None",
                "nominal",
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
    <WindowsPersistSimpleIdentifiers />
  </document-format-change-manifest>
  <preferences />
{parameters()}{datasource()}  <worksheets>
{sheets}  </worksheets>
{dashboards()}</workbook>
"""


def main() -> None:
    path = OUT / "nj_home_sales.twb"
    path.write_text(workbook())
    print(path)


if __name__ == "__main__":
    main()
