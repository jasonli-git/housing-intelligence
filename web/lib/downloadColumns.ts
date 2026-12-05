/**
 * What each column of the data downloads means (Milestone 64), shown on `/data` beside
 * the state files. A place's CSV has the last 23; a state's file puts the first five in
 * front. The names must match `STATE_COLUMNS` in `src/hip/packets/download.py`, which a
 * Python test checks against this file.
 */
export const DOWNLOAD_COLUMNS: readonly { name: string; meaning: string; stateOnly?: true }[] = [
  { name: "state", meaning: "The state's two-letter code.", stateOnly: true },
  { name: "level", meaning: "county, town or ZIP code.", stateOnly: true },
  { name: "geoid", meaning: "The Census Bureau's code for the place, which joins to other Census data.", stateOnly: true },
  { name: "place", meaning: "The place's name.", stateOnly: true },
  { name: "county", meaning: "The county a town is in, or holding most of a ZIP code; empty for a county.", stateOnly: true },
  { name: "metric_id", meaning: "A fixed name for the measure, the same in every file and release." },
  { name: "label", meaning: "The measure in words, as the site shows it." },
  { name: "figure", meaning: "“latest value” for the newest figure, or “change over the window” for how it moved." },
  { name: "kind", meaning: "Survey estimate, administrative records, official determination, published benchmark, calculation or modelled estimate." },
  { name: "value", meaning: "The figure, unrounded. A share is a fraction (0.25 is 25%); money is in dollars." },
  { name: "shown_as", meaning: "The figure as the site prints it, rounded and with its unit." },
  { name: "unit", meaning: "What the value counts: dollars, ratio, people, minutes and so on." },
  { name: "margin_of_error", meaning: "A survey estimate's margin of error at 90% confidence; empty for figures that are not estimates." },
  { name: "period_start", meaning: "The first day the figure covers." },
  { name: "period_end", meaning: "The last day the figure covers." },
  { name: "start_value", meaning: "For a change row, the figure at the start of the window." },
  { name: "start_margin", meaning: "The start value's margin of error, where it has one." },
  { name: "pct_change", meaning: "For a change row, the change as a fraction (0.12 is up 12%)." },
  { name: "pct_change_margin", meaning: "The change's margin of error, where both ends are estimates." },
  { name: "rank", meaning: "Where the place ranks among its peers in its state, 1 highest." },
  { name: "rank_best", meaning: "The best rank the margin of error allows." },
  { name: "rank_worst", meaning: "The worst rank the margin of error allows." },
  { name: "of", meaning: "How many places were ranked." },
  { name: "source", meaning: "The dataset the figure came from." },
  { name: "publisher", meaning: "Who publishes that dataset." },
  { name: "originator", meaning: "Who produced the data, where it differs from the publisher." },
  { name: "vintage", meaning: "Which release of the dataset." },
  { name: "licence", meaning: "What you may do with the figure: free to use, use with attribution, or non-commercial use only." },
];
