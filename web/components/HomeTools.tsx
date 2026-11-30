/** The site's tools, as the footer lists them. The home page's tool cards that also
 *  read this list were retired before Milestone 67, which removed their component. */

export const HOME_TOOLS = [
  { href: "/atlas?level=municipality&measure=sr1a_median_sale_price&view=latest&budget=1", shot: "budget-explorer", title: "Within your budget", text: "Fade towns beyond your budget." },
  { href: "/guide", shot: "buyers-guide", title: "Briefing", text: "Where any town stands out." },
  { href: "/tax", shot: "tax-lookup", title: "Property tax lookup", text: "Check assessments and tax bills." },
  { href: "/compare", shot: "compare", title: "Compare places", text: "Costs and incomes, side by side." },
  { href: "/atlas", shot: "atlas", title: "Housing map", text: "Explore housing data by map." },
] as const;
