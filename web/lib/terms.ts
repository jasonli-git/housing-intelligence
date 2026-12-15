/**
 * Every term the site defines, in one dictionary (2026-10-19, ARCHITECTURE #387): each
 * metric by its id and each glossary word by its key, with what it is, why it matters and,
 * where a selector needs one, a one-line `short`. Glossary words also carry the `phrases`
 * that mark them in running text and a display `title`; labels (the "Computed from the
 * data" badge and the like) have a `title` and no phrases.
 *
 * Until now three files did this job — `definitions.ts` for metrics (Milestone 23),
 * `glossary.ts` for source vocabulary (Milestone 18) and `mapDefinitions.ts` for the
 * atlas's shorter wordings — so one thing could be worded three ways and a new page had to
 * know which to read. Those modules remain as views of this one, so no reader changes.
 *
 * The owner's rule for every entry: as succinct and plain as possible, so a beginner can
 * follow, ending with why it matters. `config/metrics.yml` keeps the maintainers'
 * descriptions; these are the reader's.
 */

export type TermEntry = {
  /** What it is, in a sentence or two. */
  what: string;
  /** Why it matters to someone deciding where to live. */
  why?: string;
  /** One line for a selector or map legend, where `what` is too long. */
  short?: string;
  /** Display name, for glossary words; a metric's name comes from its data. */
  title?: string;
  /** For a metric shown as a glossary word, what kind of figure it is (SPEC principle 11). */
  kind?: string;
  /** Exact, case-sensitive phrases that mark a glossary word in running text. */
  phrases?: string[];
};

export const TERMS_BY_ID: Record<string, TermEntry> = {
  // Prices
  nj_ah_present_need: {
    what: "DCA’s non-binding calculation of existing affordable housing need for the 2025–2035 round, published in October 2024.",
    why: "A planning baseline, not a final court-approved obligation or a count of available homes.",
  },
  nj_ah_prospective_need: {
    what: "DCA’s non-binding calculation of added need for 2025–2035, with its published 1,000-home/20% cap.",
    why: "Shows the state’s planning calculation, not the town’s final legal obligation.",
  },
  nj_ah_completed_units: {
    what: "Affordable units in municipal reports that mark a certificate of occupancy granted. Missing counts and unknown completion statuses are left out.",
    why: "A partial reported inventory across rounds, including rehabilitation. It cannot measure completion of the fourth-round need.",
  },
  nj_ah_trust_balance: {
    what: "The balance towns report in their affordable housing trust funds. Missing submissions are omitted, not treated as zero.",
    why: "Unspent commitments are not deducted, so this is not the amount freely available for new projects. Negative reports stay negative.",
  },
  zhvi_sfr: {
    short: "Zillow’s estimate of a typical home’s value, houses and condos together, not a recent sale price.",
    what: "Zillow’s estimate of what a typical home here is worth, counting houses, condos and co-ops: one in the middle of the local market, not the cheapest or the dearest.",
    why: "It is the closest thing to “what a house costs here”, the figure a buyer’s budget starts from.",
  },
  zhvi_bottom_tier: {
    short: "Zillow’s estimate of what a starter home is worth: the cheapest third of homes here.",
    what: "Zillow’s typical value for the cheapest third of homes, houses and condos together. Published for counties and towns, not ZIP codes.",
    why: "A first-time buyer’s budget usually starts here, below the typical home.",
  },
  sr1a_median_sale_price: {
    what: "The price of the middle home actually sold here over the last three years. New Jersey sets aside sales that are not open-market \u2014 inheritances, sales between relatives, sheriff\u2019s sales \u2014 and counts only the rest.",
    why: "It is what buyers really paid, not an estimate of what homes are worth.",
  },
  acs_median_home_value: {
    short: "The middle value homeowners reported in a five-year Census survey. It includes all kinds of owned homes.",
    what: "What the middle homeowner says their home is worth, as owners told the Census Bureau’s survey. It covers every kind of owned home.",
    why: "An older, self-reported view of prices: useful where Zillow has no figure, and as a check on it.",
  },
  modiv_median_assessed_value: {
    what: "The middle value the town has put on one- to four-family homes for property tax. Not a market price: each town assesses on its own schedule.",
    why: "It decides how the tax bill is shared within a town, but cannot be compared between towns.",
  },
  zori_all: {
    short: "Zillow’s estimate of typical asking rent for listed rentals, including apartments and houses.",
    what: "Zillow’s typical asking rent for homes listed for rent here: apartments, condos and houses together.",
    why: "It is what a new tenant can expect to be asked today, often more than people already renting pay.",
  },
  acs_median_gross_rent: {
    short: "The middle monthly rent current tenants reported, including utilities.",
    what: "What the middle renting household actually pays each month, utilities included, as renters told the Census Bureau’s survey.",
    why: "It is what tenants already in place pay; the gap to today’s asking rent shows how fast the market has moved.",
  },
  hud_fmr_2br: {
    short: "HUD’s rent benchmark for a modest two-bedroom home, including utilities.",
    what: "HUD’s estimate of what a modest two-bedroom home rents for here, utilities included, set near the lower middle of recent movers’ rents.",
    why: "It sets what housing vouchers pay, so it marks the cost of a modest home to the programs that help renters.",
  },
  fhfa_hpi: {
    what: "The Federal Housing Finance Agency’s measure of how prices change for the same homes when they sell again. An index, not a price: 100 is early 1991. Statewide only.",
    why: "Because it follows the same homes, it shows true price growth rather than a change in what kinds of homes sold.",
  },
  fhfa_hpi_us_monthly: {
    what: "FHFA’s monthly U.S. index of repeat home sales financed by Fannie Mae or Freddie Mac mortgages. Purchase-only, seasonally adjusted, not inflation-adjusted. Not a dollar price.",
    why: "National price-change context, not an estimate for an individual home.",
  },
  fhfa_hpi_division_monthly: {
    what: "The same FHFA monthly index for one of the Census Bureau’s nine divisions, a group of neighbouring states. Purchase-only, seasonally adjusted, not inflation-adjusted. Not a dollar price.",
    why: "How fast prices are moving in a part of the country, beside the national pace.",
  },
  realtor_active_listings: {
    what: "Homes listed for sale across the country in the month, as Realtor.com counts them. Not seasonally adjusted, so the home page compares a month with the same month a year earlier.",
    why: "More homes for sale gives buyers more choice and less reason to bid over asking.",
  },
  realtor_price_reduced_listings: {
    what: "Listings across the country whose asking price was cut during the month, as Realtor.com counts them.",
    why: "Sellers cut prices when homes are not selling at the first ask.",
  },
  realtor_price_reduced_share: {
    what: "The share of homes listed for sale whose asking price was cut in the month: Realtor.com’s count of price cuts over its count of listings.",
    why: "A rising share means sellers are meeting buyers lower; a falling one, that first asks are holding.",
  },
  cpi_rent_primary_residence: {
    what: "The Consumer Price Index for rent, from the Bureau of Labor Statistics: what renters across the country pay, on new and existing leases alike. An index, not a rent; its change from a year earlier is rent inflation.",
    why: "It counts every lease, not only new ones, so it turns months after asking rents do.",
  },
  housing_starts_saar: {
    what: "New homes, houses and apartments alike, that builders started in the month across the country, at the yearly pace the month would set, adjusted for the season. From the Census Bureau.",
    why: "Homes started now are the supply that arrives in a year or two.",
  },
  new_home_months_supply: {
    what: "How many months the new houses for sale would last at the month’s pace of sales, adjusted for the season. Counts homes finished, under way and not yet started. From the Census Bureau.",
    why: "Above about six months, builders have more homes than buyers and tend to cut prices or buy down rates.",
  },
  new_home_median_sale_price: {
    what: "The middle price of new houses sold across the country in the quarter, from the Census Bureau: half sold for more, half for less. New homes only.",
    why: "The home page prices a mortgage on it, to show what a change in the rate costs a month.",
  },
  new_home_sales_saar: {
    what: "New houses sold across the country in the month, at the yearly pace the month would set, adjusted for the season. From the Census Bureau.",
    why: "Sales of new homes show whether buyers are taking up what builders put up.",
  },
  us_median_hh_income: {
    what: "The middle income of households across the country in a year, from the Census Bureau’s Current Population Survey: half earn more, half less.",
    why: "The home page sets a typical mortgage payment against it, to show how much of a typical income a typical new home takes.",
  },
  hvs_rental_vacancy_rate: {
    what: "The share of the country’s rental homes standing empty and for rent in the quarter, from the Census Bureau’s Housing Vacancy Survey.",
    why: "More empty rentals give renters more choice and landlords less room to raise rents.",
  },
  hvs_homeownership_rate: {
    what: "The share of the country’s occupied homes lived in by their owners in the quarter, from the Census Bureau’s Housing Vacancy Survey.",
    why: "It moves slowly, so a change of a point is a large one.",
  },
  mortgage_delinquency_rate: {
    what: "The share of home mortgages held by commercial banks that are 30 days or more past due, adjusted for the season. From the Federal Reserve. Bank-held loans only.",
    why: "A rise is an early sign that owners are struggling with their payments.",
  },
  fhfa_hpi_all_transactions: {
    what: "The same kind of index from FHFA, but counting refinance appraisals as well as sales. An index: 100 is early 1980. Statewide only.",
    why: "It reaches back further than the purchase-only index, so it shows the long run of prices.",
  },
  fhfa_hpi_county: {
    what: "FHFA’s index of home prices for the county, each year since 1975, from sales and refinance appraisals. An index: 100 is the county’s first recorded year, so it compares the county only with its own past.",
    why: "It is the price side of “Is this unusual for here?”, which sets prices against income over decades.",
  },

  // Affordability
  price_to_income: {
    short: "Typical home value divided by a typical household’s yearly income. Higher means buying is harder on local incomes.",
    what: "How many years of the typical household’s income the typical home costs: Zillow’s home value divided by the Census Bureau’s median income for the same year.",
    why: "Around 3 was long thought affordable; above 5 is a stretch for most buyers.",
  },
  sale_price_to_income: {
    short: "What homes actually sold for divided by a typical household’s yearly income. Higher means buying is harder on local incomes.",
    what: "How many years of the typical household’s income the typical sale cost: the state’s median of usable sales over three years, over the Census Bureau’s median income.",
    why: "It covers towns Zillow does not. Compare it with other sale-price ratios, not with home value to income.",
  },
  price_to_ami: {
    short: "Typical home value divided by HUD’s yearly income benchmark for families in this area.",
    what: "How many years of HUD’s area median income the typical home costs.",
    why: "Like home value to income, but against the official income that housing programs use.",
  },
  rent_to_income: {
    short: "The share of a typical household’s income needed for a year of asking rent.",
    what: "A year of typical asking rent as a share of the typical household’s income.",
    why: "Above 30%, a typical household renting a typical home here would be cost-burdened.",
  },
  fmr_to_income: {
    short: "The share of a typical household’s income needed for HUD’s two-bedroom rent benchmark.",
    what: "A year of HUD’s two-bedroom Fair Market Rent as a share of the typical household’s income.",
    why: "It shows whether a modest home fits within 30% of a typical income here.",
  },
  acs_renter_cost_burden: {
    short: "The share of renters spending over 30% of their income on rent and utilities.",
    what: "The share of renting households spending more than 30% of their income on rent and utilities.",
    why: "30% is the line the government uses for “cost-burdened”: above it, rent squeezes everything else.",
  },
  chas_renter_cost_burden: {
    what: "The share of renting households spending more than 30% of income on housing, as HUD counts it from Census data.",
    why: "HUD’s own count of cost-burdened renters, the figure behind official housing plans.",
  },
  chas_renter_severe_burden: {
    what: "The share of renting households spending more than half their income on housing.",
    why: "It leaves little for food, travel or savings, so it marks the households under the most strain.",
  },
  chas_owner_cost_burden: {
    what: "The share of homeowners spending more than 30% of their income on housing: mortgage, tax, insurance and utilities.",
    why: "Owners can be squeezed too; this shows how many are stretched by what they pay.",
  },
  acs_median_home_insurance: {
    what: "What the middle homeowner with a mortgage pays a year to insure the home, as owners told the Census. Worked out from the Census’s price brackets, so no margin is given.",
    why: "Lenders require it, so it is part of the monthly cost; a new policy can cost more than owners already insured pay.",
  },
  acs_median_real_estate_taxes: {
    what: "What the middle owner-occupied home here pays in property tax a year, as owners told the Census over five years of surveys.",
    why: "Part of the monthly cost of owning. It trails new bills, and a buyer whose home is reassessed on sale can pay more.",
  },
  acs_median_electricity: {
    what: "The middle monthly electricity bill among homes here that pay one, owners and renters alike, as households told the Census. Worked out from the Census’s price brackets, so no margin is given.",
    why: "Part of what a home costs to run every month, on top of the mortgage or the rent.",
  },
  acs_median_gas: {
    what: "The middle monthly gas bill among homes here that pay one, as households told the Census. Worked out from the Census’s price brackets, so no margin is given.",
    why: "Many New Jersey homes heat with gas, so it can be the second-largest utility bill.",
  },
  acs_median_water_sewer: {
    what: "The middle yearly water and sewer bill among homes here billed for it, as households told the Census. Worked out from the Census’s price brackets, so no margin is given.",
    why: "Often billed by the town or a utility every quarter, so easy to leave out of a monthly budget.",
  },
  acs_median_other_fuel: {
    what: "The middle yearly cost of heating oil, propane, wood or other fuels among homes here that buy them, as households told the Census. The Census gives only three brackets, so where the middle home pays $750 or more no figure is shown.",
    why: "Homes that heat with oil can pay more for it than for electricity and gas together.",
  },
  acs_renters_paying_utilities: {
    what: "The share of renting households here that pay for at least one utility on top of their rent.",
    why: "It says how often a quoted rent leaves the bills to the tenant, which matters when setting a rent against the cost of owning.",
  },
  acs_median_rent_studio: {
    what: "What the middle studio apartment here rents for each month, utilities included, as tenants told the Census.",
    why: "Rent depends on size; this sets a small place against the typical rent for every size.",
  },
  acs_median_rent_1br: {
    what: "What the middle one-bedroom home here rents for each month, utilities included, as tenants told the Census.",
    why: "Rent depends on size; this is the figure to compare when looking for a one-bedroom.",
  },
  acs_median_rent_2br: {
    what: "What the middle two-bedroom home here rents for each month, utilities included, as tenants told the Census.",
    why: "The size HUD’s Fair Market Rent is set for, so the two can be compared.",
  },
  acs_median_rent_3br: {
    what: "What the middle three-bedroom home here rents for each month, utilities included, as tenants told the Census.",
    why: "What a family needing room would pay to rent rather than buy.",
  },
  acs_median_rent_4br: {
    what: "What the middle four-bedroom rental here costs each month, utilities included, as tenants told the Census.",
    why: "Large rentals are scarce in most places, so the margin is often wide.",
  },
  acs_rent_lower_quartile: {
    what: "A quarter of renters here pay their landlord less than this each month. Utilities are not included.",
    why: "Shows what the cheaper rentals cost, which the middle figure hides.",
  },
  acs_rent_upper_quartile: {
    what: "A quarter of renters here pay their landlord more than this each month. Utilities are not included.",
    why: "With the lower quarter, shows how wide the range of rents is.",
  },
  acs_owner_costs_mortgage: {
    what: "What the middle owner with a mortgage here pays each month for the loan, tax, insurance, utilities and fees, as owners told the Census.",
    why: "What owning costs people who already own, many on older, cheaper loans than a buyer gets today.",
  },
  acs_owner_costs_no_mortgage: {
    what: "What the middle owner without a mortgage here pays each month for tax, insurance, utilities and fees.",
    why: "The cost of a home that never goes away, even once the loan is paid off.",
  },
  acs_renter_severe_burden: {
    what: "The share of renting households here paying half their income or more on rent and utilities.",
    why: "Households this stretched have little left for anything else and are the most at risk of losing their home.",
  },
  acs_owner_severe_burden: {
    what: "The share of homeowners here paying half their income or more on their mortgage, tax, insurance and utilities.",
    why: "Owning does not always mean affordable; this counts owners under the most strain.",
  },
  acs_share_detached: {
    what: "The share of homes here that are houses standing on their own, as the Census counts them.",
    why: "Says whether a place is mostly houses or mostly apartments, which shapes what is for sale and for rent.",
  },
  acs_share_attached: {
    what: "The share of homes here that are single-family homes sharing a wall, such as townhouses and rowhouses.",
    why: "Part of the mix of homes; often cheaper than a detached house nearby.",
  },
  acs_share_2_4_units: {
    what: "The share of homes here in two- to four-family buildings, such as duplexes and triple-deckers.",
    why: "Small multi-family buildings are where many renters live, and some owners live in one and rent the rest.",
  },
  acs_share_5_19_units: {
    what: "The share of homes here in buildings of five to 19 apartments.",
    why: "Part of the mix of homes; mid-sized buildings are mostly rentals and condos.",
  },
  acs_share_20plus_units: {
    what: "The share of homes here in apartment buildings of 20 or more units.",
    why: "A high share means a dense place with large rental or condo buildings.",
  },
  acs_share_mobile_homes: {
    what: "The share of homes here that are mobile or manufactured homes.",
    why: "Often among the cheapest homes to own, though the land under them may be rented.",
  },
  acs_median_year_built: {
    what: "The year the middle home here was built: half are older and half newer, as households told the Census.",
    why: "Older homes can need more upkeep and may contain lead paint or outdated wiring.",
  },
  acs_share_built_2000_later: {
    what: "The share of homes here built in 2000 or later.",
    why: "Shows how much has been built recently, and how new the homes on offer may be.",
  },
  acs_share_built_1980_1999: {
    what: "The share of homes here built between 1980 and 1999.",
    why: "Part of the age of the homes here, from newest to oldest.",
  },
  acs_share_built_1940_1979: {
    what: "The share of homes here built between 1940 and 1979.",
    why: "Homes built before 1978 may contain lead paint, which a seller must disclose.",
  },
  acs_share_built_pre_1940: {
    what: "The share of homes here built before 1940.",
    why: "Very old homes can have character and high upkeep costs.",
  },
  acs_share_0_1_bedrooms: {
    what: "The share of homes here that are studios or have one bedroom.",
    why: "Says how much there is here for people living alone or as a couple.",
  },
  acs_share_2_bedrooms: {
    what: "The share of homes here with two bedrooms.",
    why: "Part of the mix of home sizes here.",
  },
  acs_share_3_bedrooms: {
    what: "The share of homes here with three bedrooms.",
    why: "Part of the mix of home sizes here; the usual family house.",
  },
  acs_share_4plus_bedrooms: {
    what: "The share of homes here with four or more bedrooms.",
    why: "Says how much there is here for large households.",
  },
  acs_share_3plus_bedrooms: {
    what: "The share of homes here with three or more bedrooms.",
    why: "Says how much room there is here for families.",
  },
  acs_overcrowded_share: {
    what: "The share of homes here with more people than rooms, counting every room but bathrooms, as the Census measures crowding.",
    why: "Crowding is often how households cope when homes cost more than they can pay.",
  },
  acs_lacking_plumbing_share: {
    what: "The share of homes here missing hot and cold running water, a bathtub or shower, or a flush toilet.",
    why: "A rare but basic sign of homes in poor condition.",
  },
  acs_lacking_kitchen_share: {
    what: "The share of homes here missing a sink with a faucet, a stove or range, or a refrigerator.",
    why: "Often rooming houses or units carved out of larger homes, as well as homes in poor repair.",
  },
  acs_avg_household_size: {
    what: "How many people live in the average home here, as households told the Census.",
    why: "Larger households need more room, which says what kind of homes are in demand.",
  },
  acs_no_vehicle_share: {
    what: "The share of households here that have no car, van or truck.",
    why: "High where transit is good, and where households cannot afford a car.",
  },
  acs_rental_vacancy_rate: {
    what: "The share of rental homes here that stood empty and for rent, as the Census defines the rental vacancy rate.",
    why: "A low rate means few rentals open at a time, which tends to push rents up.",
  },
  acs_homeowner_vacancy_rate: {
    what: "The share of owned homes here that stood empty and for sale, as the Census defines the homeowner vacancy rate.",
    why: "A low rate means few homes on the market at a time, so buyers compete.",
  },
  acs_vacant_seasonal_share: {
    what: "Of the homes here with nobody living in them, the share kept as summer homes, rentals for vacations, or for occasional use.",
    why: "Explains a high vacancy rate at the shore, where most empty homes are not for rent or sale.",
  },
  acs_vacant_other_share: {
    what: "Of the homes here with nobody living in them, the share empty for none of the usual reasons: being repaired, tied up in an estate or foreclosure, or abandoned.",
    why: "A high share can be a sign of neglected homes.",
  },
  acs_heat_gas_share: {
    what: "The share of homes here heated mainly with gas piped in by a utility.",
    why: "The heating fuel sets which bills a home runs up in winter.",
  },
  acs_heat_electric_share: {
    what: "The share of homes here heated mainly with electricity, by heat pump or by resistance heat.",
    why: "The heating fuel sets which bills a home runs up in winter.",
  },
  acs_heat_oil_share: {
    what: "The share of homes here heated mainly with heating oil or kerosene, delivered by truck.",
    why: "Oil can cost more than gas, and an old tank can be a costly problem when buying.",
  },
  acs_heat_propane_share: {
    what: "The share of homes here heated mainly with propane from a tank.",
    why: "Common where gas lines do not reach; prices swing with the season.",
  },
  acs_heat_other_share: {
    what: "The share of homes here heated with wood, coal, solar or another fuel, or not heated at all.",
    why: "Part of the mix of heating fuels here.",
  },
  acs_commute_transit_share: {
    what: "The share of workers living here who usually get to work by bus, train, light rail or ferry.",
    why: "Shows how practical it is to get around here without a car.",
  },
  acs_work_from_home_share: {
    what: "The share of workers living here who usually work from home.",
    why: "A place where many work from home draws people for its homes rather than its commute.",
  },
  acs_commute_drove_alone_share: {
    what: "The share of workers living here who usually drive to work alone.",
    why: "Part of how people here get to work.",
  },
  acs_commute_walked_share: {
    what: "The share of workers living here who usually walk to work.",
    why: "Part of how people here get to work.",
  },
  acs_mean_commute_minutes: {
    what: "How many minutes the average worker living here takes to get to work, one way, not counting those who work from home.",
    why: "A cheaper home farther out can cost hours a week in travel.",
  },
  acs_commute_60plus_share: {
    what: "The share of workers living here who take an hour or more to get to work, one way.",
    why: "Long commutes are often the price of a cheaper home farther from jobs.",
  },
  acs_living_alone_share: {
    what: "The share of households here that are one person living alone.",
    why: "Says how much of the demand here is for smaller homes.",
  },
  acs_married_couple_share: {
    what: "The share of households here headed by a married couple.",
    why: "Part of who lives here.",
  },
  acs_with_children_share: {
    what: "The share of households here with at least one child under 18.",
    why: "Families with children look for space and schools, which shapes what homes are in demand.",
  },
  acs_disability_share: {
    what: "The share of people here with a disability affecting hearing, sight, memory, walking, self-care or living on their own.",
    why: "Says how many people here may need homes that are accessible without stairs.",
  },
  acs_k12_private_share: {
    what: "Of the children who live here and attend kindergarten to grade 12, the share enrolled at a private school. Charter and county vocational schools count as public.",
    why: "Not every child who lives here attends the local district’s schools.",
  },
  acs_k8_private_share: {
    what: "Of the children who live here in kindergarten to grade 8, the share enrolled at a private school.",
    why: "Private enrollment often differs between the younger grades and high school.",
  },
  acs_hs_private_share: {
    what: "Of the children who live here in grades 9 to 12, the share enrolled at a private school.",
    why: "Private enrollment often differs between the younger grades and high school.",
  },
  modiv_median_tax_bill: {
    what: "What the middle one- to four-family home paid in property tax in the tax year shown, before any relief a household may claim.",
    why: "New Jersey’s property taxes are among the highest in the country, so this can matter as much as the price.",
  },
  nj_effective_tax_rate: {
    what: "Property tax per $100 of what a home is actually worth on the market, as New Jersey publishes it.",
    why: "The one property tax figure that can be compared between towns, because it is measured against market value rather than each town\u2019s own assessment.",
  },
  nj_general_tax_rate: {
    what: "Property tax per $100 of the value the town has assessed \u2014 the rate printed on a tax bill.",
    why: "It is the rate you are charged, but it cannot be compared between towns: a town that assesses homes at half their worth needs twice the rate to raise the same money.",
  },
  nj_director_ratio: {
    what: "How close the town\u2019s assessments are to market value, as a percentage. 100 means they match; 60 means homes are on the books at about 60% of what they would sell for.",
    why: "It shows how out of date a town\u2019s assessments are: the further from 100, the longer since it revalued.",
  },
  mortgage_rate_30y: {
    what: "The average interest rate on a 30-year fixed-rate home loan across the country, from Freddie Mac’s weekly survey, averaged by month. A month still in progress covers only the weeks reported so far.",
    why: "It sets the monthly payment: on the same house, a higher rate can add hundreds of dollars a month.",
  },
  mortgage_rate_30y_weekly: {
    what: "This week’s national benchmark for a 30-year fixed-rate home loan, from Freddie Mac’s weekly survey of lenders. A benchmark, not a rate any one borrower is offered.",
    why: "It is the rate a mortgage is priced at today; the monthly averages show how it got here.",
  },

  // Incomes and jobs
  acs_median_hh_income: {
    short: "Middle household income in a five-year Census survey: half of households earn more, half less.",
    what: "The income of the household in the middle: half of households here earn more, half less. From the Census Bureau’s survey, pooled over five years.",
    why: "It is the yardstick for affordability; prices only mean something next to what people earn.",
  },
  saipe_median_hh_income: {
    what: "The Census Bureau’s estimate of the middle household income for a single year, made by combining its survey with tax and benefit records. Published each year since 1989, with a margin.",
    why: "It is the income side of “Is this unusual for here?”; the five-year survey figure is the one shown elsewhere.",
  },
  hud_area_median_income: {
    short: "HUD’s estimate of middle family income in this area. Housing programs use it to set eligibility.",
    what: "HUD’s official middle income for families in this area, set each year.",
    why: "Affordable-housing programs are set as a percentage of it, so it decides who qualifies.",
  },
  hud_fmr_0br: {
    what: "HUD’s estimate of what a modest studio home rents for here, utilities included, set near the lower middle of recent movers’ rents.",
    why: "It sets what housing vouchers pay for this size, so it marks the cost of a modest home to the programs that help renters.",
  },
  hud_fmr_1br: {
    what: "HUD’s estimate of what a modest one-bedroom home rents for here, utilities included, set near the lower middle of recent movers’ rents.",
    why: "It sets what housing vouchers pay for this size, so it marks the cost of a modest home to the programs that help renters.",
  },
  hud_fmr_3br: {
    what: "HUD’s estimate of what a modest three-bedroom home rents for here, utilities included, set near the lower middle of recent movers’ rents.",
    why: "It sets what housing vouchers pay for this size, so it marks the cost of a modest home to the programs that help renters.",
  },
  hud_fmr_4br: {
    what: "HUD’s estimate of what a modest four-bedroom home rents for here, utilities included, set near the lower middle of recent movers’ rents.",
    why: "It sets what housing vouchers pay for this size, so it marks the cost of a modest home to the programs that help renters.",
  },
  hud_safmr_0br: {
    what: "HUD’s rent standard for a modest studio home in this ZIP code, utilities included, set ZIP by ZIP where HUD prices the metro area that way.",
    why: "Where it exists, vouchers pay against it rather than the county figure, so it tracks rents street by street more closely.",
  },
  hud_safmr_1br: {
    what: "HUD’s rent standard for a modest one-bedroom home in this ZIP code, utilities included, set ZIP by ZIP where HUD prices the metro area that way.",
    why: "Where it exists, vouchers pay against it rather than the county figure, so it tracks rents street by street more closely.",
  },
  hud_safmr_2br: {
    what: "HUD’s rent standard for a modest two-bedroom home in this ZIP code, utilities included, set ZIP by ZIP where HUD prices the metro area that way.",
    why: "Where it exists, vouchers pay against it rather than the county figure, so it tracks rents street by street more closely.",
  },
  hud_safmr_3br: {
    what: "HUD’s rent standard for a modest three-bedroom home in this ZIP code, utilities included, set ZIP by ZIP where HUD prices the metro area that way.",
    why: "Where it exists, vouchers pay against it rather than the county figure, so it tracks rents street by street more closely.",
  },
  hud_safmr_4br: {
    what: "HUD’s rent standard for a modest four-bedroom home in this ZIP code, utilities included, set ZIP by ZIP where HUD prices the metro area that way.",
    why: "Where it exists, vouchers pay against it rather than the county figure, so it tracks rents street by street more closely.",
  },
  sr1a_sales_count: {
    what: "How many one- to four-family homes sold here in an arm’s-length sale over the three years shown, as the state recorded them.",
    why: "Every sales figure on this page rests on this many sales: the fewer, the more one sale can move them.",
  },
  sr1a_turnover_per_1000: {
    what: "How many homes sold here in a year, on average over the three years shown, for every 1,000 homes on the tax rolls.",
    why: "How often homes change hands. A low rate can mean few homes come up for sale, or simply that owners stay put.",
  },
  sr1a_price_lower_quartile: {
    what: "A quarter of the homes that sold here went for less than this, over three years.",
    why: "The cheaper end of what actually sells, which a median hides.",
  },
  sr1a_price_upper_quartile: {
    what: "A quarter of the homes that sold here went for more than this, over three years.",
    why: "With the lower quarter, it shows how wide the range of prices paid is.",
  },
  sr1a_median_sale_price_12m: {
    what: "The middle price paid for homes sold here in the last twelve months on file. Shown only where 50 or more sold.",
    why: "Fresher than the three-year figure, and noisier, so it is shown only where there are enough sales.",
  },
  sr1a_median_year_built_sold: {
    what: "The middle year built of the homes that sold here over three years — the age of what changed hands, not of every home.",
    why: "Says whether buyers here are mostly buying older homes or new ones.",
  },
  sr1a_median_price_per_sqft: {
    what: "The middle sale price per square foot of living space, among homes sold here over three years that record their size.",
    why: "Compares prices across homes of different sizes, which a median price cannot.",
  },
  sr1a_median_sales_ratio: {
    what: "A home’s assessed value as a share of what it sold for, the middle of recent sales here, as the state works it out.",
    why: "Below 100% means assessments trail the market; how far is why two towns’ tax rates cannot be compared directly.",
  },
  nj_revaluation_year: {
    what: "The latest tax year the state recognized a revaluation or reassessment here, which brings assessments back toward market value. Its lists begin with 2017.",
    why: "After a revaluation, who pays what share of the tax can change, even if the total does not.",
  },
  hud_income_limit_80: {
    short: "The income cutoff for HUD to count a four-person family as low-income here.",
    what: "The income below which HUD counts a family of four as low-income here: 80% of the area median.",
    why: "Many affordable-housing programs start from this line, each with rules of its own, so it is a reference point rather than a test of who qualifies.",
  },
  unemployment_rate: {
    short: "The share of people working or looking for work who have no job.",
    what: "The share of the labor force — people working or looking for work — who have no job, from the Bureau of Labor Statistics.",
    why: "Jobs pay for housing; a rising rate can mean more people struggling with rent or a mortgage.",
  },

  // Homes and people
  permits_total_units: {
    short: "New homes approved for construction in a year, counting each apartment separately.",
    what: "How many new homes builders were given permission to build here in a year, each apartment counted as one.",
    why: "More permits mean more homes on the way, which can ease prices; few mean supply is not keeping up.",
  },
  nj_units_certified: {
    what: "How many new homes were finished and certified ready to live in during the year, from each town’s construction office.",
    why: "Permits say what may be built; this says what was. A town that reported nothing has no figure, not zero.",
  },
  nj_units_certified_1_2: {
    what: "New homes finished in houses and two-family buildings.",
    why: "Shows how much of what gets built is single-family housing.",
  },
  nj_units_certified_multi: {
    what: "New homes finished in buildings of three or more homes, mostly apartments.",
    why: "Apartments add the most homes per acre, and usually the most rentals.",
  },
  nj_units_certified_mixed: {
    what: "New homes finished in buildings that also hold shops or offices.",
    why: "Homes above stores are common in downtowns and near train stations.",
  },
  nj_units_demolished: {
    what: "How many homes were torn down during the year, counted from demolition permits.",
    why: "A home demolished cancels out a home built; the net is what the stock really gained.",
  },
  nj_net_units_added: {
    what: "Homes finished minus homes demolished in the year, where the town reported both.",
    why: "The real change in how many homes there are.",
  },
  nj_net_units_per_1000: {
    what: "Net homes added in the year for every 1,000 homes already standing.",
    why: "Compares how fast places of different sizes are growing their housing. One big building can swing a small town for a year.",
  },
  nj_certificates_reporting_share: {
    what: "The share of the area’s towns whose construction offices reported finished homes that year.",
    why: "A county total only covers the towns that reported, so this says how complete it is.",
  },
  nj_demolitions_reporting_share: {
    what: "The share of the area’s towns whose construction offices reported demolitions that year.",
    why: "Says how complete the demolition total is.",
  },
  acs_housing_units: {
    what: "How many homes there are, occupied or empty, from the Census Bureau’s survey, pooled over five years.",
    why: "The size of the housing stock that new building is measured against.",
  },
  acs_vacancy_rate: {
    short: "The share of homes with no resident, including seasonal homes. It does not mean all are for rent.",
    what: "The share of all homes standing empty, including holiday homes and homes for sale or rent.",
    why: "Low vacancy means a tight market where homes fill fast. Shore towns read high because of holiday homes.",
  },
  acs_homeownership_rate: {
    short: "The share of occupied homes lived in by their owners rather than renters.",
    what: "The share of occupied homes lived in by their owners rather than rented out.",
    why: "It shows whether a place is mostly owners or has plenty of rentals.",
  },
  pep_population: {
    short: "The Census Bureau’s yearly estimate of how many people live here.",
    what: "The Census Bureau’s estimate of residents as of July 1, using the last census plus births, deaths and migration. Not a survey average.",
    why: "A newer population snapshot. Survey-based population stays the denominator of this site’s calculated ratios.",
  },
  acs_population: {
    short: "A Census survey estimate of how many people live here, based on five years of responses.",
    what: "How many people live here, from the Census Bureau’s survey, pooled over five years.",
    why: "Growth means more people competing for homes; decline can mean the opposite.",
  },
  net_migration_returns: {
    short: "Households moving in minus those moving out, based on tax-return addresses.",
    what: "How many more households moved in than moved out, counted from the addresses on federal tax returns.",
    why: "People moving in add demand for homes; people leaving can be a sign that it has become too dear.",
  },
  irs_inflow_returns: {
    what: "Households that moved into the county from somewhere else in the year, counted from federal tax returns.",
    why: "Every one of them needed a home here. People who file no return, such as many retirees, are not counted.",
  },
  irs_outflow_returns: {
    what: "Households that moved out of the county in the year, counted from federal tax returns.",
    why: "Set against those moving in, it says whether the county is gaining or losing households.",
  },
  irs_net_migration_per_1000: {
    what: "Households moving in less those moving out, for every 1,000 tax returns filed in the county the year before.",
    why: "Compares counties of different sizes: a positive figure means the county is gaining households by moves.",
  },
  irs_inflow_agi_per_return: {
    what: "The average income reported by households that moved in, from federal tax returns.",
    why: "Newcomers with more to spend can bid more for homes. An average, so a few very high earners can lift it.",
  },
  irs_outflow_agi_per_return: {
    what: "The average income reported by households that moved out, from federal tax returns.",
    why: "Who is leaving: higher earners moving away, or households priced out.",
  },
  irs_nonmigrant_agi_per_return: {
    what: "The average income reported by households that filed in the county both years.",
    why: "The yardstick for newcomers: what the households already here earn.",
  },
  irs_arrival_income_ratio: {
    what: "The average income of households moving in, as a multiple of the average for those who stayed.",
    why: "Above 1×, newcomers bring more income than residents have, which can add pressure on prices. It does not show that they caused any rise.",
  },
  modiv_residential_parcels: {
    what: "How many one- to four-family properties are on the tax roll. A parcel is a lot and what stands on it.",
    why: "It shows how large a place’s stock of houses is, as against its apartments.",
  },
  modiv_multifamily_share: {
    what: "Apartment buildings as a share of residential properties. It counts buildings, not homes: a 200-unit building counts once.",
    why: "More apartment buildings usually mean more rentals to choose from and a denser, more mixed place.",
  },
  modiv_vacant_land_share: {
    what: "The share of properties on the tax roll that are vacant land, including wetland and preserved land that cannot be built on.",
    why: "A rough sign of how much room is left to build, to be read with care.",
  },
  modiv_median_year_built: {
    what: "The middle year one- to four-family homes here were built, from the property tax records.",
    why: "Older homes often mean more upkeep and more character; newer ones, recent building and prices to match.",
  },
  modiv_median_lot_acres: {
    what: "The middle lot size of one- to four-family homes here, in acres. An acre is 43,560 square feet.",
    why: "Bigger lots mean more space and fewer homes to a street, and usually a higher price per home.",
  },

  // Flood and environment (Milestone 40)
  fema_flood_homes_share: {
    what: "The share of homes inside FEMA’s 1%-a-year flood zone, estimated from the 2020 Census’s homes against FEMA’s map in force.",
    why: "A flood there has at least a 26% chance over a 30-year mortgage, and a federally backed mortgage requires flood insurance. Outside the zone is not safe.",
  },
  fema_flood_homes_share_moderate: {
    what: "The share of homes in FEMA’s 0.2%-a-year flood zone, or behind a levee.",
    why: "Insurance is not required there, but floods still reach it.",
  },
  fema_flood_homes: {
    what: "How many homes, as counted in 2020, are estimated to be in FEMA’s 1% flood zone.",
    why: "The number behind the share.",
  },
  fema_mapped_homes_share: {
    what: "The share of homes where FEMA’s digital flood map gives a flood zone at all.",
    why: "Below 95%, no share in the zones is given: a share over homes the map does not reach would read as dry. Most of Morris County is in that position.",
  },
  njdep_tidal_homes_share: {
    what: "The share of homes in NJDEP’s tidal flood area with four feet of sea-level rise added, for the 14 counties NJDEP mapped.",
    why: "New Jersey plans new coastal building for this line; it is a planning layer, not a flood map in force.",
  },
  fema_flood_claims: {
    what: "Flood insurance claims the National Flood Insurance Program paid on, by the year of the flood.",
    why: "Where floods have actually cost insured owners. Only insured homes claim, so it undercounts.",
  },
  fema_flood_claims_per_1000: {
    what: "Paid flood insurance claims a year over the last ten complete years, per 1,000 homes.",
    why: "How often insured homes flood here, comparable across the 50 states.",
  },
  fema_flood_claims_paid: {
    what: "What the National Flood Insurance Program paid for floods in the year, in that year’s dollars.",
    why: "How costly a flood year was here.",
  },
  fema_flood_claims_unplaced: {
    what: "Paid flood claims that may be this town’s but that FEMA’s records cannot place between it and a neighbour.",
    why: "The most a town’s estimated claims could be short by.",
  },
  njdep_sites_open: {
    what: "Contaminated sites NJDEP lists whose cleanup is under way or not yet begun.",
    why: "A count, not a risk: where each site is, and what it is, is on NJDEP’s map.",
  },
  njdep_sites_post_remedy: {
    what: "Sites cleaned up with controls that stay, such as a deed notice or a limit on using the ground water.",
    why: "The land is usable, with conditions that pass to the next owner.",
  },
  njdep_sites_heating_oil: {
    what: "Leaking home heating-oil tanks being cleaned up, nearly all at houses.",
    why: "Common where homes were heated with oil; worth asking about when buying an older house.",
  },
  water_homes_share_public: {
    what: "The share of homes inside a public water system’s service area.",
    why: "The rest mostly drink from private wells, which New Jersey has tested only when a home is sold or leased.",
  },
  water_homes_share_violation: {
    what: "The share of homes whose water system had a health-based violation in the last five full years: a contaminant over its limit, or treatment not done.",
    why: "A period the water broke a rule, not a measure of the water today; each system’s record says what happened.",
  },
  lodes_resident_jobs: {
    what: "Jobs held by people who live here, wherever the job is: jobs covered by unemployment insurance and federal civilian jobs, from the Census Bureau’s LODES.",
    why: "The base the work shares are taken of. Self-employment and military jobs are not counted, and two jobs count twice.",
  },
  lodes_work_same_town_share: {
    what: "The share of residents’ jobs located in this town.",
    why: "A town where few residents work locally is one most people leave each morning.",
  },
  lodes_work_home_county_share: {
    what: "The share of residents’ jobs located in the county they live in, their own town included.",
    why: "Shows how far most residents’ work reaches.",
  },
  lodes_work_other_nj_share: {
    what: "The share of residents’ jobs in New Jersey but outside their home county.",
    why: "Part of where residents work.",
  },
  lodes_work_nyc_share: {
    what: "The share of residents’ jobs located in New York City’s five boroughs.",
    why: "Where many residents work in the city, the trip across the Hudson shapes daily life and costs.",
  },
  lodes_work_pennsylvania_share: {
    what: "The share of residents’ jobs located in Pennsylvania, Philadelphia included.",
    why: "Part of where residents work.",
  },
  lodes_work_other_pa_share: {
    what: "The share of a Pennsylvania place’s residents’ jobs in Pennsylvania but outside their home county.",
    why: "Part of where residents work.",
  },
  lodes_work_new_jersey_share: {
    what: "The share of a Pennsylvania place’s residents’ jobs located in New Jersey.",
    why: "Part of where residents work.",
  },
  lodes_work_other_state_share: {
    what: "The share of residents’ jobs outside New Jersey, New York City and Pennsylvania.",
    why: "Part of where residents work. LODES 2023 has no records for Alaska or Michigan.",
  },
  osm_wawa_count: {
    what: "How many Wawa locations are mapped in OpenStreetMap here, a store mapped twice counted once. © OpenStreetMap contributors, ODbL.",
    why: "Read only by the visual stories, for what a town’s shops say about it. Volunteer-mapped, so a floor.",
  },
  osm_sheetz_count: {
    what: "How many Sheetz locations are mapped in OpenStreetMap here, a store mapped twice counted once. © OpenStreetMap contributors, ODbL.",
    why: "Read only by the visual stories, for what a town’s shops say about it. Volunteer-mapped, so a floor.",
  },
  osm_quickchek_count: {
    what: "How many QuickChek locations are mapped in OpenStreetMap here, a store mapped twice counted once. © OpenStreetMap contributors, ODbL.",
    why: "Read only by the visual stories, for what a town’s shops say about it. Volunteer-mapped, so a floor.",
  },
  osm_starbucks_count: {
    what: "How many Starbucks locations are mapped in OpenStreetMap here, a store mapped twice counted once. © OpenStreetMap contributors, ODbL.",
    why: "Read only by the visual stories, for what a town’s shops say about it. Volunteer-mapped, so a floor.",
  },
  osm_dunkin_count: {
    what: "How many Dunkin’ locations are mapped in OpenStreetMap here, a store mapped twice counted once. © OpenStreetMap contributors, ODbL.",
    why: "Read only by the visual stories, for what a town’s shops say about it. Volunteer-mapped, so a floor.",
  },
  osm_trader_joes_count: {
    what: "How many Trader Joe’s locations are mapped in OpenStreetMap here, a store mapped twice counted once. © OpenStreetMap contributors, ODbL.",
    why: "Read only by the visual stories, for what a town’s shops say about it. Volunteer-mapped, so a floor.",
  },
  osm_whole_foods_count: {
    what: "How many Whole Foods Market locations are mapped in OpenStreetMap here, a store mapped twice counted once. © OpenStreetMap contributors, ODbL.",
    why: "Read only by the visual stories, for what a town’s shops say about it. Volunteer-mapped, so a floor.",
  },
  osm_diner_count: {
    what: "How many diners are mapped in OpenStreetMap here: restaurants tagged as a diner or named one. © OpenStreetMap contributors, ODbL.",
    why: "Read only by the visual stories. Volunteer-mapped, so a diner nobody tagged is missing and the count is a floor.",
  },
  tree_canopy_homes_share: {
    what: "The share of ground under tree canopy where the homes are, from the Forest Service’s satellite canopy map, weighted by each census block’s homes.",
    why: "Read only by the visual stories: the shade where people live, not across a town’s woods.",
  },
  elevation_homes_feet: {
    what: "The average height above sea level of the ground under the homes, in feet, from USGS elevation data, weighted by each census block’s homes.",
    why: "Read only by the visual stories. Ground height, not flood risk.",
  },
  elevation_low_homes_share: {
    what: "The share of homes on ground less than 10 feet above sea level, from USGS elevation data by census block.",
    why: "Read only by the visual stories. A seawall, a dune or a raised floor is not in it, so it is not flood risk.",
  },
  streets_court_circle_share: {
    what: "The share of a town’s local street names ending in Court, Circle, Lane, Way, Place or Terrace, from the Census Bureau’s road files.",
    why: "Read only by the visual stories: those are the names of post-war subdivisions.",
  },
  streets_street_avenue_share: {
    what: "The share of a town’s local street names ending in Street or Avenue, from the Census Bureau’s road files.",
    why: "Read only by the visual stories: those are the names of the older grid.",
  },
  noise_homes_share_55db: {
    what: "The share of homes where the federal transportation noise model puts road, rail and aircraft noise at 55 decibels or more, averaged over a day.",
    why: "Read only by the visual stories. A model for comparing places, not a measurement of one street.",
  },
  noise_homes_share_65db: {
    what: "The share of homes where the federal transportation noise model puts road, rail and aircraft noise at 65 decibels or more, like a busy road close by.",
    why: "Read only by the visual stories. A model for comparing places, not a measurement of one street.",
  },
  lights_homes_radiance: {
    what: "How bright the night sky is over the homes, from satellite night-light measurements averaged over a year, weighted by each census block’s homes.",
    why: "Read only by the visual stories: the darker the sky, the more stars you can see.",
  },
  osm_bagel_count: {
    what: "Bagel shops mapped in OpenStreetMap: a place tagged as one or named for bagels.",
    why: "Read only by the visual stories. Volunteer-mapped, so a floor.",
  },
  osm_pizza_count: {
    what: "Pizzerias mapped in OpenStreetMap: a place tagged as one or named for pizza.",
    why: "Read only by the visual stories. Volunteer-mapped, so a floor.",
  },
  overture_wawa_count: {
    what: "How many Wawa locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_sheetz_count: {
    what: "How many Sheetz locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_quickchek_count: {
    what: "How many QuickChek locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_starbucks_count: {
    what: "How many Starbucks locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_dunkin_count: {
    what: "How many Dunkin’ locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_trader_joes_count: {
    what: "How many Trader Joe’s locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_whole_foods_count: {
    what: "How many Whole Foods Market locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_diner_count: {
    what: "How many diners Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_bagel_count: {
    what: "How many bagel shops Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_pizza_count: {
    what: "How many pizzerias Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_kings_count: {
    what: "How many Kings Food Markets locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_wegmans_count: {
    what: "How many Wegmans locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_playa_bowls_count: {
    what: "How many Playa Bowls locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_mcdonalds_count: {
    what: "How many McDonald’s locations Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_dollar_store_count: {
    what: "How many Dollar General, Dollar Tree and Family Dollar stores Overture Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_tennis_count: {
    what: "How many tennis courts and clubs, public or private, Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_yoga_count: {
    what: "How many yoga studios Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_golf_count: {
    what: "How many golf courses Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_laundromat_count: {
    what: "How many laundromats Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  overture_pawn_count: {
    what: "How many pawn and gold-buying shops Overture Maps Places lists here, closed places left out and a place listed twice counted once. Overture Maps Foundation, from Meta, Microsoft, Foursquare and others.",
    why: "Read only by the visual stories. A store only All the Places lists is left out, so the count is a floor.",
  },
  realtor_median_days_on_market: {
    what: "The median number of days a listing spent on the market in the month, as Realtor.com counts them.",
    why: "A short wait means homes sell fast. Shown for the country on the home page and for New Jersey in the visual stories.",
  },
  wikidata_incorporated_year: {
    what: "The year the town was incorporated or set off, as Wikidata records it.",
    why: "Read only by the visual stories. Some towns have no date recorded.",
  },
  nj_incorporated_year: {
    what: "The year the town became the kind of municipality it is now, from John P. Snyder’s history of New Jersey’s civil boundaries (1969).",
    why: "Read only by the visual stories. A town changed since 1968 keeps Wikidata’s date.",
  },
  wikidata_notable_births: {
    what: "How many people Wikidata records as born in the town.",
    why: "Read only by the visual stories: notable as Wikidata’s editors judge it.",
  },
  nclimgrid_days_over_90: {
    what: "Days in the year the county’s average daily high reached 90°F, from NOAA’s gridded daily temperatures.",
    why: "Read only by the visual stories. A county average runs cooler than its hottest streets.",
  },
  nlcd_impervious_homes_share: {
    what: "The share of ground covered by roofs, roads and pavement where the homes are, from the National Land Cover Database.",
    why: "Read only by the visual stories: paved ground holds heat and sheds rain.",
  },
  msft_median_footprint_sqft: {
    what: "The median footprint of the town’s house-sized buildings, from outlines traced from aerial imagery.",
    why: "Read only by the visual stories. A roof seen from above, garage included.",
  },
  transit_rail_homes_share: {
    what: "The share of homes within half a mile, in a straight line, of a commuter rail, PATH, PATCO, subway or light rail stop.",
    why: "Nearness to a station, not how often trains call there.",
  },
  transit_bus_homes_share: {
    what: "The share of homes within a quarter mile, in a straight line, of a bus stop.",
    why: "A stop served once a day counts the same as one served every ten minutes.",
  },
  transit_any_homes_share: {
    what: "The share of homes near a rail stop (half a mile) or a bus stop (a quarter mile).",
    why: "How much of the place is within a walk of some transit.",
  },
  hmda_purchase_loans: {
    what: "Mortgages made to buy an owner-occupied home here in the year, as lenders report them under HMDA.",
    why: "How active home buying with a mortgage is here. Cash purchases and small lenders below HMDA’s thresholds are not counted.",
  },
  hmda_median_rate: {
    what: "The median interest rate on home-purchase mortgages made here in the year.",
    why: "What borrowers here actually got, not a rate anyone is offered today.",
  },
  hmda_median_loan_amount: {
    what: "The median amount borrowed to buy a home here.",
    why: "Published rounded to the middle of each $10,000 range, for privacy.",
  },
  hmda_median_ltv: {
    what: "The median loan as a share of the home’s value.",
    why: "100% less this is the typical down payment.",
  },
  hmda_median_loan_costs: {
    what: "The median of the loan costs disclosed at closing: origination charges, points and third-party services.",
    why: "Cash a buyer needs beyond the down payment.",
  },
  hmda_median_income: {
    what: "The median income lenders relied on for home-purchase mortgages here.",
    why: "Who is buying here with a mortgage.",
  },
  hmda_conventional_share: {
    what: "The share of home-purchase mortgages here that no government program insures.",
    why: "Part of how buyers here finance.",
  },
  hmda_fha_share: {
    what: "The share of home-purchase mortgages here insured by the FHA, which allows 3.5% down up to a county limit.",
    why: "A high share means many buyers here put little down.",
  },
  hmda_va_share: {
    what: "The share of home-purchase mortgages here guaranteed by the Department of Veterans Affairs.",
    why: "Part of how buyers here finance.",
  },
  hmda_denial_rate: {
    what: "Applications denied as a share of those decided.",
    why: "HMDA has no credit scores, so this is not a measure of who could qualify.",
  },
  hmda_denial_dti_share: {
    what: "The share of denials whose first stated reason was debt-to-income.",
    why: "The most common reason a purchase loan is denied.",
  },
  hmda_denial_value_share: {
    what: "The share of denials whose first stated reason was the home’s value, usually an appraisal below the price.",
    why: "Common where prices outrun appraisals.",
  },
  hmda_denial_credit_share: {
    what: "The share of denials whose first stated reason was credit history.",
    why: "Part of why loans here are denied.",
  },
  hud_fha_limit_1unit: {
    what: "The largest mortgage FHA insures on a one-unit home in this county this year.",
    why: "Above it, a 3.5%-down FHA loan is not available.",
  },

  // Glossary: the vocabulary of the sources themselves (Milestone 18), marked in running
  // text by their phrases.
  "acs": {
    title: "ACS",
    phrases: ["ACS"],
    what:
      "American Community Survey: the Census Bureau’s rolling survey. Figures here are " +
      "five-year estimates, so “2023” means the survey years 2019–2023, not a count taken " +
      "that year.",
  },
  "chas": {
    title: "CHAS",
    phrases: ["CHAS"],
    what:
      "Comprehensive Housing Affordability Strategy: HUD’s special tabulation of ACS " +
      "microdata, counting households by the share of their income that goes on housing.",
  },
  "fmr": {
    title: "Fair Market Rent",
    phrases: ["Fair Market Rent"],
    what:
      "HUD’s estimate of what a modest home rents for in an area, set near the 40th " +
      "percentile of recent movers’ rents. It sets Housing Choice Voucher payments.",
  },
  "ami": {
    title: "Area median income",
    phrases: ["Area median income", "area median income", "AMI"],
    what:
      "HUD’s median family income for an area. HUD sets the income limits that decide " +
      "who qualifies for housing programs from it.",
  },
  "zhvi": {
    title: "Home value index",
    phrases: ["Home value index"],
    what:
      "Zillow Home Value Index (ZHVI): Zillow’s estimate of the typical value of homes in " +
      "the middle third of the market, smoothed and seasonally adjusted.",
  },
  "zori": {
    title: "Observed rent index",
    phrases: ["Observed rent index"],
    what:
      "Zillow Observed Rent Index (ZORI): the typical rent asked for homes listed for rent, " +
      "smoothed and seasonally adjusted.",
  },
  // The home page's one figure this site works out from others (critique 2026-12-03).
  "payment_share": {
    title: "Payment share of income",
    phrases: ["Payment share of income"],
    kind: "Calculated here",
    what:
      "The monthly payment on a typical new home as a share of a typical household’s " +
      "monthly income: principal and interest on the median new-home price with 20% down, " +
      "at the week’s 30-year rate (Freddie Mac), over a twelfth of the previous year’s " +
      "median household income (Census).",
    why: "It leaves out taxes and insurance, so what a household actually pays is higher.",
  },
  // Carries the packet's `fhfa_state_only` caveat on the New Jersey page, in plainer
  // words, so the note is there for a reader who asks rather than a paragraph for all.
  "fhfa-hpi": {
    title: "House price index",
    phrases: ["House price index"],
    what:
      "The Federal Housing Finance Agency’s repeat-sales index: how the price of the same " +
      "homes changes from one sale to the next. An index, not a price — the purchase-only " +
      "index is 100 in the first quarter of 1991, and the all-transactions index, which " +
      "adds refinance appraisals, 100 in the first quarter of 1980. The figures here are " +
      "for New Jersey as a whole: FHFA's county indexes are not loaded yet, so counties " +
      "cannot be compared on it.",
  },
  // The tables keep the metrics' own labels — "Residential parcels", "Apartment share
  // of residential parcels" — because renaming a metric changes every packet. The word
  // is defined where it first appears instead.
  "parcel": {
    title: "Parcel",
    phrases: ["parcels"],
    what:
      "One property on the tax roll: a lot and whatever stands on it. A one- to four-family " +
      "home is one parcel, and so is a 200-unit apartment building, so parcels count " +
      "properties, not homes.",
  },
  "modiv": {
    title: "MOD-IV",
    phrases: ["MOD-IV"],
    what:
      "New Jersey’s property tax assessment records, kept by the Division of Taxation: a " +
      "record for every parcel, with its assessed value, property class and year built.",
  },

  // Added 2026-10-20 (#392): the agencies, datasets and money and data words readers
  // meet most often on these pages, measured across eleven page types.
  "hud": {
    title: "HUD",
    phrases: ["HUD"],
    what:
      "The U.S. Department of Housing and Urban Development, the federal housing agency. It " +
      "sets the income limits and Fair Market Rents housing programs use, and publishes " +
      "data on who struggles with housing costs.",
  },
  "fema": {
    title: "FEMA",
    phrases: ["FEMA"],
    what:
      "The Federal Emergency Management Agency. It draws the flood maps lenders use and runs " +
      "the National Flood Insurance Program, whose claims are counted here.",
  },
  "hmda": {
    title: "HMDA",
    phrases: ["HMDA"],
    what:
      "Home Mortgage Disclosure Act data: a record of most mortgage applications, filed " +
      "each year by lenders above a size threshold, with the loan amount, the rate and " +
      "whether it was approved. It has no credit scores.",
  },
  "fha": {
    title: "FHA",
    phrases: ["FHA"],
    what:
      "The Federal Housing Administration, part of HUD. It insures mortgages with as little " +
      "as 3.5% down, in exchange for an upfront and a yearly insurance premium, up to a " +
      "loan limit set for each county.",
  },
  "fhfa": {
    title: "FHFA",
    phrases: ["FHFA"],
    what:
      "The Federal Housing Finance Agency, which oversees Fannie Mae and Freddie Mac and " +
      "publishes the house price index built from the mortgages they buy.",
  },
  "lodes": {
    title: "LODES",
    phrases: ["LODES"],
    what:
      "The Census Bureau’s LEHD Origin-Destination Employment Statistics: where people live " +
      "and where they work, from state unemployment-insurance records. Counts carry a little " +
      "deliberate noise to protect privacy.",
  },
  "sr1a": {
    title: "SR1A",
    phrases: ["SR1A"],
    what:
      "New Jersey’s record of each property sale, compiled from deeds by county tax boards, " +
      "with the price, date and property. The sale prices here are the arm’s-length ones, " +
      "not listings.",
  },
  "lihtc": {
    title: "LIHTC",
    phrases: ["LIHTC"],
    what:
      "The Low-Income Housing Tax Credit, the largest federal program for building " +
      "affordable rentals: developers get tax credits in return for keeping rents within " +
      "reach of lower-income households for decades.",
  },
  "pfas": {
    title: "PFAS",
    phrases: ["PFAS"],
    what:
      "“Forever chemicals”: man-made compounds used in non-stick, stain-resistant and " +
      "firefighting products that build up in water and the body. EPA has set limits on " +
      "some of them, with compliance years away.",
  },
  "median": {
    title: "Median",
    phrases: ["median", "Median"],
    what:
      "The middle value: half are above it and half below. Unlike an average, a few very " +
      "large values do not pull it up.",
  },
  "principal": {
    title: "Principal",
    phrases: ["principal"],
    what:
      "The part of a mortgage payment that pays down the loan itself, rather than interest. " +
      "It stays yours, as equity in the home.",
  },
  "equity": {
    title: "Equity",
    phrases: ["equity"],
    what:
      "The share of a home you own outright: its value minus what is still owed on the " +
      "mortgage. It grows as the loan is paid down and as the home gains value.",
  },
  "mortgage-insurance": {
    title: "Mortgage insurance",
    phrases: ["mortgage insurance"],
    what:
      "Insurance a borrower pays for that protects the lender, usually required when the " +
      "down payment is under 20%. On a conventional loan it can be dropped once enough is " +
      "paid off.",
  },
  "closing-costs": {
    title: "Closing costs",
    phrases: ["closing costs"],
    what:
      "One-time fees paid when a purchase completes: the lender’s charges, title insurance, " +
      "the appraisal and recording fees. Often a few percent of the price; the seller " +
      "usually pays New Jersey’s transfer fee.",
  },
  "hoa": {
    title: "HOA",
    phrases: ["HOA"],
    what:
      "A homeowners or condominium association, which charges owners a monthly fee for " +
      "shared upkeep and amenities. It is set by each building or community, so no " +
      "published figure covers it.",
  },
  "debt-to-income": {
    title: "Debt-to-income",
    phrases: ["debt-to-income"],
    what:
      "A borrower’s monthly debt payments, the new mortgage included, as a share of monthly " +
      "income before tax. Lenders use it to decide how much they will lend.",
  },
  "margin-of-error": {
    title: "Margin of error",
    phrases: ["margin of error", "margins of error"],
    what:
      "How far a survey figure could be from the true value. A ± figure here is the Census " +
      "Bureau’s 90% margin: the true value is very likely within that range.",
  },
  "five-year-estimate": {
    title: "Five-year estimate",
    phrases: ["five-year estimate", "five-year estimates"],
    what:
      "A Census survey figure pooled over five years of responses, so “2020–2024” describes " +
      "that whole span, not one year. Pooling is what makes small places measurable.",
  },
  "percentile": {
    title: "Percentile",
    phrases: ["percentile"],
    what:
      "Where a value sits in a ranked list, as the share below it: the 90th percentile is " +
      "higher than 90% of the values.",
  },
  "assessed-value": {
    title: "Assessed value",
    phrases: ["assessed value", "assessed values"],
    what:
      "The value the town puts on a property for tax purposes. It can be far from today’s " +
      "market price, since towns reassess only every few years.",
  },
  "flood-zone": {
    title: "Flood zone",
    phrases: ["flood zone", "flood zones"],
    what:
      "An area FEMA’s maps put at high risk of flooding, with at least a 1% chance each " +
      "year. A home there with a federally backed mortgage must carry flood insurance.",
  },
  "mbps": {
    title: "Mbps",
    phrases: ["Mbps"],
    what:
      "Megabits per second, the speed of an internet connection. “100/20 Mbps” means 100 " +
      "down and 20 up, the federal benchmark for adequate home broadband.",
  },

  // Labels: a named idea the site explains where it shows it, never marked in running
  // text. They have a `title` and no `phrases`.
  "computed": {
    title: "Computed from the data, not AI",
    what:
      "The figures, rankings, costs, profiles, summaries and maps on this page are assembled " +
      "from published data by fixed rules, not written by AI. When a region includes a labelled " +
      "interpretation inside its expanded detail, that is the one part a language model wrote.",
  },
  "ai-interpretation": {
    title: "AI-written interpretation",
    what: "Interpretation of area figures, not a measurement or advice.",
  },
  "cost-gone": {
    title: "Money gone each month",
    what:
      "The part of a month of owning that does not come back: interest, tax, insurance, " +
      "mortgage insurance, utilities, upkeep and any fees. The rest, principal, pays the " +
      "loan down and stays the owner’s as equity. These are the first month’s figures: " +
      "each month after, a little more of the payment is principal.",
  },
  "cost-income": {
    title: "Income to keep it at 30% of pay",
    what:
      "The yearly household income, before tax, at which a month’s cost is 30% of a month’s " +
      "pay — HUD’s line for cost burden. It is the monthly cost × 12 ÷ 0.3.",
  },
  "fhfa-us-annual-change": {
    title: "Annual change · Single-family homes",
    what: "Calculated from FHFA’s national purchase-only house price index: the latest published month compared with the same month a year earlier. Seasonally adjusted, not adjusted for inflation. Covers homes financed with mortgages bought or securitized by Fannie Mae or Freddie Mac—not every home or your home's value. The plot shows annual percentage changes for successive months, not index levels. Historical figures may be revised.",
  },
};

/** The entry for an id, or null for one the dictionary does not know yet. */
export function termOf(id: string): TermEntry | null {
  return TERMS_BY_ID[id] ?? null;
}
