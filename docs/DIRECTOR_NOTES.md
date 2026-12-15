# Director Notes

This file contains user-originated feedback, observations, and possible directions.

Notes are not automatically approved requirements. Ideas must receive explicit user approval before implementation. Promotion into `SPEC.md`, `ROADMAP.md`, `TODO.md`, or milestone work requires an explicit decision.

---

## README audit and documentation auto-maintenance

**Status:** Possible direction — not approved for implementation
**Recorded:** 2026-09-19

Reduce the README's hand-maintained surface and have most of it refresh
automatically on pushes to `main`.

### Per-section intent

| Section | Intent |
|---|---|
| Status (top) | Much shorter: a summary of what is already implemented/deployed, then a few sentences on the latest of the project. Updated automatically as often as possible. |
| Screenshots | Delete the current section for now. Open question: can screenshots be automated on every push to `main`? If that works, cover desktop and mobile views. |
| Features | Keep, but keep it current on every push to `main`. |
| Sample output | Undecided. Probably removable *if* automated screenshots work out. |
| Model evaluations | Much shorter, concise, automated. Should read as a story of progression over time across existing and new evals, with links out for readers who want the evals themselves. |
| Tech Stack | Content is fine. Keep it current on every push to `main`. |
| Setup / Publishing | Audit and update automatically. |
| Project Status | Fine at its current length, since the top status section becomes much shorter. |
| Resource Requirements, Storage Footprint | Suspend for now; mark stale or outdated. Interest in automating both per push to `main`, not yet explored. |

### Also raised

- Audit whether `TODO.md` is useful, and how to make it more relevant to the
  workflow.
- Explore automating a `SPEC.md` audit.

### Open question

How much of this can actually be generated or verified on each push to `main`,
and by what mechanism. Several items above are conditional on that answer.

Do not implement yet.

---


## Decision: documentation images follow the deployed site

**Status:** Approved direction
**Recorded:** 2026-09-19

Settles the screenshot half of the note above. The note itself is left as written.

README images will represent the **deployed site**, captured from the finished static
export at deploy time and never committed to the repository. A bot-opened PR carrying
regenerated images and a ruleset bypass for CI were both considered and rejected — see
ARCHITECTURE #175 for the rationale and `docs/handoffs/screenshot-automation.md` for
the costed investigation.

**Blocked on automated deployment**, which does not exist yet. Until it does the
Screenshots section stays empty and retakes are a manual `npm run screenshot:poc`.

**Still open from the note above:** whether the non-image sections regenerate, and which
of their figures are mechanically derivable at all. The Features list is prose and
cannot write itself; a staleness *check* against `ROADMAP.md` is tracked in `TODO.md`
instead.

---

## Accessible, comprehensive, and current housing data

**Status:** Exploratory — not approved for implementation
**Recorded:** 2026-09-19

The long-term ambition is to reduce dependence on expensive, fragmented, or
gate-walled institutions for housing data. The platform should make useful
housing information as inexpensive, accurate, precise, accessible, and
trustworthy as responsibly possible. In other words, this platform should aim
to be better than a Google search for housing questions: not merely returning a
convenient number, but providing a timely, sourced, comparable, and explainable
answer whose underlying evidence can be inspected.

The original specification approached completeness from the ground up: build a
large-scale analytics platform around the most complete feasible public
datasets. Explore adding a complementary top-down perspective:

- What information does an ordinary person actually want when trying to
  understand housing?
- Which additional data and functionality would help answer those questions?
- How can those answers remain grounded in traceable evidence rather than
  requiring users to trust a chatbot?

### Data-source exploration

Conduct a broader source and licensing audit that considers:

- Untapped public datasets, open-data portals, and free APIs.
- The [New Jersey DCA Data Hub](https://datahub.dca.nj.gov/search?tags=housing).
- Providers identified through resources such as the
  [Ficstar real-estate data-provider overview](https://www.ficstar.com/best-real-estate-data-providers).
- Paid sources costing no more than approximately $10 per month, prioritized
  by their likely usefulness and impact.
- Free, legally reusable, and operationally sustainable web sources when no API
  or affordable provider exists.
- Alternatives to the Zillow Research data currently in use, particularly
  sources whose licensing would permit a feasible path toward a commercial
  product.
- Whether outreach to government agencies, universities, nonprofits, industry
  organizations, or other institutions could produce better access, bulk
  releases, partnerships, or otherwise unavailable data.

Licensing, commercial reuse, geographic coverage, update frequency,
reliability, and provenance should be evaluated alongside the contents of each
source.

### Existing-source freshness

Audit current sources to determine:

- Which datasets have newer releases available.
- Which acquisition processes need scheduled refreshes.
- Which metrics appear current but are actually tied to an older source
  release.
- Which datasets or metrics cannot be refreshed through their original source.

For metrics that cannot be refreshed, explore a repeatable and documented
alternative to manually searching for newer figures one at a time.

### Possible temporal modes

Explore whether the website could distinguish among different levels of
temporal certainty:

- **Firm data:** Observed metrics from the latest successfully acquired and
  validated source releases. Firm mode should also be capable of incorporating
  frequently refreshed, authoritative inputs when they are reliably available,
  such as current mortgage rates. For example, the website currently cites a
  6.67% mortgage rate, while a contemporaneous Google result reportedly
  displayed 6.95%. That discrepancy should be verified and used to examine
  whether the source, refresh cadence, or displayed “as of” date needs
  improvement; Google should not automatically be treated as the authoritative
  source.
- **Current — projected:** Clearly labeled estimates of current-month metrics
  and rankings derived from the latest firm data and other defensible signals.
- **Future — forecast:** Possible forward-looking estimates of where metrics
  may move. This mode is optional and should be omitted if it cannot be
  validated, explained, and presented responsibly.

Observed, projected, and forecast values must never appear interchangeable. Any
projected mode would need conspicuous labeling, an “as of” date, methodology,
validation evidence, uncertainty, and a clear path back to the underlying firm
observations.

AI may help users interpret evidence, but it should not be the foundation of
trust. Trust should come from transparent sources, reproducible calculations,
visible dates, explicit limitations, and an unambiguous separation between
measured and modeled values.

### Cost-breakdown comprehensiveness

Explore whether the platform’s housing cost breakdowns omit costs that could be
reliably sourced, estimated, or calculated.

Consider adding relevant costs such as taxes and other recurring or
transaction-related expenses when the necessary inputs and methodology are
dependable. The audit should cover both costs already modeled and plausible
missing costs.

Additional cost figures should only be included when the platform can explain:

- The source or calculation.
- The date and geographic scope of the underlying data.
- Whether the value is observed, calculated, estimated, or based on a
  user-supplied assumption.
- The limitations or uncertainty associated with the figure.

The goal is a more complete real-world cost picture without introducing false
precision.

### Open presentation questions

- The statewide house-price-index values, such as `442.7` and `967.6`, already
  have definitions but may not communicate their scale or baseline at a glance.
  Explore adding a compact baseline or interpretation cue beside each value
  rather than replacing the existing definition. No presentation change has
  been decided.
- The sentence “every figure ranked against New Jersey’s 21 counties” consumes
  an additional line, but removing it could make the comparison set unclear.
  Consider incorporating the context directly into each rank treatment—for
  example, **“Rank 4 of 21 NJ counties”**—or finding another compact
  presentation that preserves the meaning without requiring a separate line.

### Roadmap and release scope

Many of the directions in this note will probably need to be researched,
scoped, prioritized, scheduled, and integrated across multiple releases.
Consider them candidates for **v3 and beyond**, rather than commitments for the
current roadmap.

Before any item is scheduled, evaluate its:

- Usefulness to ordinary users.
- Data availability, licensing, and commercial-use constraints.
- Accuracy and validation requirements.
- Refresh and long-term maintenance burden.
- Implementation complexity and operating cost.
- Fit with the platform’s trust and provenance principles.

This Director Note should inform future roadmap planning, but it does not itself
add these features to the roadmap or approve them for implementation.

Do not implement yet.

---

## Decision: measured and modeled values are never interchangeable

**Status:** Approved direction
**Recorded:** 2026-09-19

Promotes one principle out of the note above, at the owner's explicit direction. The
note itself is left as written.

`SPEC.md` gains **principle 11** and moves to v1.2: every figure is observed,
calculated, estimated or forecast, and which one is always visible; a modeled figure
carries labeling, an "as of" date, methodology, validation evidence, uncertainty, and a
path back to the observed figures beneath it; and trust rests on provenance rather than
on the AI layer.

**What was not promoted.** The note's current-projected and future-forecast modes stay
exploratory. Principle 11 fixes the condition such modes would have to meet, not a
decision to build them — whether the platform offers modeled figures at all remains a
scoping question for v3 and beyond.

**Also still open from the note above:** the source and licensing audit, the
existing-source freshness audit, cost-breakdown completeness, the two presentation
questions, and the 6.67% versus 6.95% mortgage-rate discrepancy, which is a checkable
data-freshness question rather than a direction.

---

## Batch pricing for regeneration, not for benchmarks

**Status:** Possible direction — not approved for implementation
**Recorded:** 2026-09-19

Explore routing `hip explain` through each provider's batch API, while leaving the
evaluation harness on synchronous calls.

The reasoning is a split, not a preference:

- **Regeneration has no reader waiting.** `hip explain` runs as a background job before
  a publish, so a batch turnaround measured in hours costs nothing. It currently makes
  one synchronous request per (region, model) at list price — 105 of them for New
  Jersey's counties.
- **Benchmarks measure the wait.** `hip eval run` records `tokens_per_second` and TTFT
  per generation and reports them per model. A batch submission has neither, so batching
  would empty columns that model selection reads. `reports/evaluation/v3.md` already
  notes that a hosted `tok/s` is "a latency number wearing a throughput label"; under
  batch it would be a queue number wearing the same label.
- **Judging already batches**, through Anthropic's Batch API at a flat 50%, and should
  stay there.

Worth establishing before building:

- Whether each provider in the preference list offers a batch API at all, what discount,
  and what turnaround.
- What a partial batch failure means for a publish — whether a run completes with gaps
  or blocks.
- Whether the local tier (`gemma-4-e4b-q4`) stays synchronous, since it cannot batch,
  and what a mixed-mode run costs in complexity.
- Whether a batch path changes which model writes a given region, which would change
  published prose for reasons unrelated to the figures.

**Scale is what decides this.** At 21 counties and five models a run is under a dollar
and takes about 45 minutes, so the saving is noise. The Milestone 19 estimate for full
New Jersey municipal coverage is roughly $42 per refresh, where half is material.

Do not implement yet.

---

## Decision: current, complete housing data becomes Version 3

**Status:** Approved direction
**Recorded:** 2026-09-23

Promotes *Accessible, comprehensive, and current housing data* into the roadmap, at the
owner's explicit direction, after a research report from Codex on that note — sources,
freshness, costs, licensing and presentation — was checked against the code. The note
itself is left as written. ROADMAP.md, Versions 3 and 4, carries the milestones; the
report is [`docs/handoffs/data-completeness-research.md`](handoffs/data-completeness-research.md).

**What changed in the roadmap:**

- Version 3 absorbs Version 4 and the note's directions as Milestones 26–50; Version 5
  becomes Version 4; unbuilt milestones are renumbered in build order.
- Freshness and publication come first: release discovery and a weekly mortgage
  benchmark (26), a refresh that reaches the site with a public freshness page (27), and
  survey uncertainty with both presentation questions (28).
- Cost completeness is Milestone 33; new public sources arrive one family per milestone
  (35–46); decision guides assemble them (47).
- The paid-data and Zillow-alternative questions become a go / no-go study (32), not a
  purchase.
- *Current — projected* becomes selected, validated nowcasts and *future — forecast*
  stays the forecasting milestone, both in Version 4 and both bound by principle 11.
  There is no global mode switch.
- *Data complete* gets a measured definition: the completeness standing check.

**Also decided in the same review:**

- Interpretations are split by audience (30): one analyst reading per region from
  Gemini 3.7 Flash and its fallbacks, in place of several models side by side, and one
  consumer reading — a bottom line and fixed questions — from a model chosen after a
  three-county comparison.
- Batch pricing for every hosted model on the analyst list, promoted from *Batch pricing
  for regeneration, not for benchmarks*. The rest of that note stays open.
- Qwen 3.7 Plus leaves regeneration, its free quota spent; its readings disappear at the
  next regeneration (26).
- Bring-your-own-model comparison returns to unscheduled.
- Where the refresh runs and what it may do unattended are decided at the start of
  Milestone 27; whether HUD's Location Affordability Index is used, at the start of 43.

**Not promoted:** a paid subscription (32 decides), a Spanish edition and alerts (both
unscheduled), and the institutional outreach, which is the owner's to send.
*README audit and documentation auto-maintenance* stays open.

---

## Grounded synthesis beyond the automated data summary

**Status:** Exploratory — not approved for implementation
**Recorded:** 2026-09-29

The current summary accurately gathers reported figures, but it does not always connect
them into a useful “so what?” for a resident. Explore a separate, short synthesis on a
few varied counties. Each pilot should lead with a consequential pattern, connect only
time-compatible and cited evidence, explain why it may matter, and distinguish
observation from inference. It should name uncertainty and missing context, avoid
unsupported claims about causes or the wider economy, and add something the existing
“What’s changing?” headline does not already say. Evaluate usefulness, readability,
redundancy, and factual support with human review before changing generation or
regenerating any readings.

---

## Observation: Flex capacity limits the batch-pricing saving

**Status:** Feedback
**Recorded:** 2026-10-01

Milestone 30 put Gemini on its Flex tier, which bills at half price. When Flex has no
capacity, the call goes to the standard tier at full price. In the last two
regenerations most Gemini 3.7 Flash calls got no Flex capacity
(`logs/regenerate-now.log`):

| Run | Gemini 3.7 Flash calls | Flex | Standard | Run cost |
|---|---|---|---|---|
| 2026-09-28 | 42 | 15 | 27 | $0.22 |
| 2026-09-30 | 23 | 15 | 8 | $0.07 |

So far the saving is roughly a quarter to a third of the bill, not half. At 21 counties
a full run costs under 25¢, so this doesn't matter yet. It becomes a real question at
full municipal coverage (about $42 a refresh, Milestone 19's estimate). At that point the
options would include retrying Flex later instead of falling back, or Gemini's Batch
API. Nothing has been decided.

Do not implement yet.

---

## Utilities and drinking water: closing Milestone 40's limits

**Status:** Possible direction — recorded in Milestone 42's scope (ROADMAP), not yet built
**Recorded:** 2026-10-03

After Milestone 40, the owner asked how useful the water section is and what could be
done about electricity. Milestone 42 (utilities) was added to the roadmap the same day.
These are Claude's recommendations for the four limits of Milestone 40's water
section, as given.

### 1. Answers are town-level only

- Find out first whether a property's own answers are possible; build them only if so.
- The parcel data has addresses but no locations. New Jersey's statewide address points
  (NJOGIS) would place an address, so the property lookup could say which flood zone,
  water system and electric utility a home is in.
- Read the address-point terms and Daniel's Law's reach before anything is built. If
  either rules it out, stay at town level and keep linking New Jersey's flood disclosure
  lookup for one address.

### 2. A violation is a past period, not the water today

- Show whether each violation was returned to compliance, and when ("resolved June
  2024" or "still open"). EPA records the date (`rtc_date`), already downloaded.
- Link each system's annual water quality report (Consumer Confidence Report), the
  closest public thing to "the water today".

### 3. New Jersey's PFAS limits are missing

- Use EPA's UCMR 5 sampling (2023–2025): measured PFAS for every public system serving
  more than about 3,300 people, federal and free to reuse, set against EPA's limits.
- EPA's PFAS compliance deadlines are years away, so there are no violations to show
  yet; measured levels are the honest figure.
- Not reading NJDEP's Drinking Water Watch directly: no data feed, and its terms would
  have to be read first.

### 4. No lead service lines

- Use NJDEP's service line inventory: per water system, the share of lines that are
  lead, galvanized or of unknown material, against New Jersey's 2031 replacement
  deadline.
- The most actionable of the four: a buyer can ask the utility about one address, and
  some utilities replace a lead line free of charge.
- Its terms and fields have not been read yet.

### Electricity and gas (the same milestone)

- Which electric and gas utility serves each town, from New Jersey's utility service
  territories.
- Each utility's average residential price per kWh and its outage frequency and
  duration from EIA Form 861, beside the BPU's own reliability reports.
- Energy burden from DOE's LEAD tool, moved from Milestone 47.
- Already held: the ACS electricity bill (Milestone 33) and heating fuel (Milestone 34).

Terms to be read for every source before it is built.

---

## Outside review of the roadmap (ChatGPT, via the owner)

**Status:** Feedback — not approved for implementation
**Recorded:** 2026-10-03

The owner had ChatGPT review ROADMAP.md and asked for its feedback to be kept here. Its
view: the roadmap already covers most obvious housing-data gaps, and only a few
additions are worth making. None of its factual claims below have been checked.

### Suggested additions

- **Radon risk** (rated a strong add). NJDEP publishes a municipality-level radon
  potential classification, and homebuyers check radon. Could fit Milestone 40's
  follow-ups or Milestone 47. Caveat it raised: NJDEP says a town's tier does not
  predict one home's result and recommends testing every home.
- **Market turnover and liquidity** (strong add). From the SR1A sales already held and
  housing-stock counts: how often homes sell here, and whether that is rising or
  falling. For example sales per 1,000 owner-occupied homes, a rolling three-year
  turnover, and recent against historical activity. No new source needed.
- **Affordability sensitivity, not forecasting** (strong add). Show how the monthly
  cost of owning changes at 5%, 6%, 7% and 8% mortgage rates, other down payments or
  other prices. Each output is a stated scenario ("at 7%, this costs X; at 6%, Y"),
  which it judged more defensible than predicting rates or prices. Possibly a
  deterministic rent-against-buy break-even horizon under stated assumptions.
- **Evidence-strength indicator** (worth considering). A small per-answer label such as
  *Strong evidence / Partial coverage / Limited evidence*, set mechanically from
  freshness, geographic match, margin or sample quality, and source type — not a
  subjective confidence score — to surface the completeness work to readers without
  provenance tables.

### A larger idea

- Make Milestone 49's "what should I check before an offer?" much more prominent: a
  town or ZIP — and an address, if the address-point work clears its legal and data
  gates — assembling flood, utilities, water, lead service lines, taxes, sales context,
  schools, environmental issues, radon and transit into one homebuyer due-diligence
  page. It called this the natural consumer culmination of the project rather than
  another dataset.

### What it advised against

- Generic amenities, restaurant counts, nightlife, subjective neighbourhood scores,
  "hotness" scores and broad quality-of-life rankings, as diluting what makes the site
  distinctive.

Do not implement yet.

---

## Decision: three suggestions from the roadmap review join Milestone 49

**Status:** Approved direction
**Recorded:** 2026-10-07

Settles part of "Outside review of the roadmap" above; the note itself is left as
written. The owner promoted three of its suggestions into Milestone 49, decision guides
(ROADMAP):

- **Market turnover**, from the recorded sales already held.
- **An evidence-strength label** on each answer, set mechanically, never a judgement.
- **Radon**, gated on its vintage, a crosswalk to the 564 towns and its terms; where the
  gate does not clear, the guide links NJDEP and says to test every home.

Affordability at other rates was promoted earlier, into Milestone 48 (ARCHITECTURE
#327). The note's larger idea — a single due-diligence page — is Milestone 49's own scope;
what it advised against stays advised against.

---

## Decision: relationship facts settle the grounded-synthesis note's evidence rule

**Status:** Approved direction
**Recorded:** 2026-10-07

Settles part of "Grounded synthesis beyond the automated data summary" above; the note
itself is left as written. The owner agreed that Milestone 51 delivers its rule that a
reading connect only time-compatible, cited evidence and make no unsupported claim
about causes: readings may now connect two figures only as a computed relationship fact
connects them, and say "because" only of a ratio explained by its two sides
(ARCHITECTURE #336–#337). The note's pilot had already become "What stands out here?"
(#275). Nothing else in the note is promoted.

---

## Follow-up: Milestone 42 built most of the utilities note

**Status:** Feedback — records what was built; the note above is left as written
**Recorded:** 2026-10-09

Milestone 42 (0.39.0, 2026-10-04) and later work built points 2–4 and the electricity
and gas section of "Utilities and drinking water: closing Milestone 40's limits":

- Each water violation says whether it was returned to compliance, and systems link
  their annual water quality report.
- Measured PFAS from EPA's UCMR 5.
- NJDEP's service-line inventory by water system, through its 2024 submission; 2025–26
  is requested under OPRA.
- Electric and gas utilities by town, EIA-861 prices and outages, BPU's reliability
  reports for 2024–2025 (released under OPRA), and DOE's energy burden, with five
  counties withheld.

Still open from the note: point 1, answers for a property's own address. That stays
gated on NJOGIS's address-point terms and on Daniel's Law (ROADMAP's source register;
TODO's open decision on a lawyer's read).

---

## Follow-up: which notes are still open (2026-10-19)

**Status:** Feedback — records where each note stands; the notes above are left as written
**Recorded:** 2026-10-19

Reviewed with the owner on 2026-10-19.

**Settled, nothing left open:**

- *Accessible, comprehensive, and current housing data* — promoted into Version 3
  (decision of 2026-09-23), which is complete. Its mortgage-rate question was answered
  by Milestone 26's weekly benchmark.
- *Grounded synthesis beyond the automated data summary* — settled by Milestone 51's
  relationship facts (decision of 2026-10-07).
- *Outside review of the roadmap* — three suggestions joined Milestone 49 (decision of
  2026-10-07); the rest stays advised against.

**Still open:**

- *README audit and documentation auto-maintenance* — every per-section intent, the
  TODO usefulness audit and an automated SPEC audit. The image decision was "blocked on
  automated deployment"; deployment is now automated (the Friday `launchd` refresh
  rebuilds and deploys, ARCHITECTURE #216), so that block has lifted. Nothing scheduled.
- *Batch pricing* and *Flex capacity* — the regeneration half not yet promoted. Scale
  decides it, and a second state is the scale that would.
- *Utilities and drinking water*, point 1 — answers for a property's own address, gated
  on NJOGIS's address-point terms and a lawyer's read of Daniel's Law.

---

## Parity with Zillow's home page

**Status:** Exploratory — not approved for implementation
**Recorded:** 2026-10-20

The owner compared the site with Zillow, including Zillow's page for their own home. The
aim is not to replace Zillow, an institution built on agents' listings, but to reach
parity wherever that's free and legally possible.

### Where the site is ahead

Real recorded sale prices, the actual tax bill and a full monthly cost, and risk and
environment (flood, water, PFAS, lead lines). Also utilities and broadband, housing help,
cheaper alternatives, and a stated source, date and margin of error for every figure. No
ads and no tracking.

### Gaps that cannot close

- **Listings:** homes for sale and rent, photos, listing events. They belong to agents and
  the portals' terms forbid reuse (ARCHITECTURE, "Never").
- **Beds, baths, heating and parking:** listing data, not in public records.
- **Cash offers, agents and lenders:** commercial (ARCHITECTURE #323).

### Possible directions, roughly in priority order

1. **Make the tax lookup a fuller home page,** from data already loaded: lot size, a link
   to the cost of owning this home (the guide pre-filled with its likely value and actual
   tax bill), the town's rent for its size, and links to the town's flood, water and
   schools sections.
2. **Keep a tax history** by saving every year's parcel file instead of replacing it. Next
   file: about February 2027.
3. **A New Jersey housing-protections card.** Source-of-income protection is statewide
   under the Law Against Discrimination.
4. **ZIP-level market speed** where Zillow Research publishes it. Already in TODO as
   "Zillow's other datasets".
5. **Saved places in the browser,** beside the compare page (already in TODO).
6. **A labelled value trend for a home,** modelled from its assessment and the town's
   index. It would need principle 11's labelling.
7. **A home's own sale history and nearby comparable sales,** joining the deed file to
   parcels without names. **Gated on the Daniel's Law decision** (TODO).
8. **Heat risk** from free federal data, and **walkability** (EPA's index, named in ROADMAP
   for Milestone 45).

### Open question

Realtor.com publishes county and ZIP inventory, days on market and price cuts, but only
with Move's written permission. Whether to ask is the owner's call.

Do not implement yet. Each item is promoted to TODO only when the owner decides to do it.

## House-level detail in the housing atlas

**Status:** Exploratory — not approved for implementation
**Recorded:** 2026-10-21

Explore whether the housing atlas could show individual homes when zoomed in to street
level, starting with New Jersey. The state and county views would stay as they are.

What exists:

- The data per home is already held: about 3.08 million parcels from the state's
  property tax assessment list (MOD-IV), with property class, assessed values and tax.
- The state's sales file (SR1A) is used today only for town-level medians.

What's missing or unsettled:

- **Lot shapes.** The statewide parcel file is behind bot protection, which this project
  won't get around (ARCHITECTURE #49). The state's public parcel API may return shapes;
  that needs checking, along with the download size.
- **A different map engine.** Millions of shapes would likely need map tiles in a single
  R2 file, drawn with MapLibre, at street zoom only.
- **What to show for each home.** Possibly assessed value and class only. Showing each
  home's sale price would need sales matched to parcels without names, which is gated on
  the Daniel's Law question.
- **Privacy.** Homes withdrawn under Daniel's Law would have to stay out of the map,
  including withdrawals made after a build. A map colouring every home by value makes
  individuals easy to look up, so the lawyer's read already open in TODO may need to come
  first.
- **Other states.** Each depends on its own assessor data and terms.

A possible first step, if pursued: check feasibility on one county by fetching its parcel
shapes, measuring the size, and building a test tile file.

Do not implement yet.

---

## Decision: README numbers are filled, its writing is checked

**Status:** Approved direction
**Recorded:** 2026-10-21

Settles the open question in *README audit and documentation auto-maintenance* above,
which is left as written.

- Every number and list in the README that has a source in the data or config (counts of
  sources, places and tools, the version, the Tech Stack's versions, the list of
  evaluations) is filled by a command, and a test fails if any is wrong.
- The writing (the "Latest" line, the features) stays hand-written, but the test also
  fails when "Latest" is older than the newest CHANGELOG entry.
- "Automatic" means that command and test, run with each change: nothing runs on GitHub
  at merge, and a bot committing to `main` was ruled out (ARCHITECTURE #175).

Tracked in TODO.md and ARCHITECTURE #417.

---

## Decision: keep every year's parcel file

**Status:** Approved direction
**Recorded:** 2026-10-22

Promotes item 2 of *Parity with Zillow's home page*, which is otherwise left as written.

NJOGIS replaces the MOD-IV parcel layer with each new tax year and keeps no earlier one,
so a home's tax history can exist only if this project keeps each year's file. From now
on every MOD-IV file fetched is kept, with the tax year it holds (ARCHITECTURE #426). The
2024 file is the first; the next is expected about February 2027.

Showing the history on a page is not part of this decision: it needs two years held
first, and stays with the parity note.

---

## Follow-up: the README note is closed

**Status:** Feedback — closes *README audit and documentation auto-maintenance*; the note
above is left as written
**Recorded:** 2026-10-22

Closed by the owner on 2026-10-22. What it asked for and where it went:

- Status much shorter, latest kept current: done (2026-10-21; "Latest" checked by
  `tests/test_readme.py`, ARCHITECTURE #420).
- Screenshots automated on desktop and mobile: done (ARCHITECTURE #175, #393).
- Features, Tech Stack, sample output: the features were cut to a short list and the
  sample output removed (2026-10-21); the Tech Stack's versions are filled (#420).
- Resource requirements and storage footprint: removed (`hip footprint` measures storage
  on demand).
- Model evaluations as a short story with links: a short list with links (2026-10-21).
- Numbers kept current on every change: `hip readme` and its test (#417, #420).

Not pursued with the note's closing: the TODO usefulness audit, an automated SPEC audit,
and automatic checks of the Setup and Publishing prose. Any of them can be raised again.

---

## Decision: the fuller property page

**Status:** Approved direction — built 2026-10-22
**Recorded:** 2026-10-22

Promotes item 1 of *Parity with Zillow's home page*, which is otherwise left as written.
The owner approved the mockup on 2026-10-22. The tax lookup's property card gains the
lot and the building, what owning the home would cost at its likely sale value and actual
tax bill, the town's rents by size, and the town's prices, flood, water and schools
(ARCHITECTURE #427). The mockup's "last sold" date is left out: a home's own sale history
stays gated on the Daniel's Law question, with item 7.

---

## Visualizing the data: tools, the atlas and visual stories

**Status:** Possible direction, with three items approved (below)
**Recorded:** 2026-10-22

The owner's view: the site holds a lot of data (about 175 measures for 564 towns and 598
ZIP codes), and tool pages alone don't do it justice. It needs visualizations, including
experimental ones, such as a chart of which chains go with pricier homes.

**Approved by the owner, 2026-10-22:**

1. **Upgrade the housing atlas:** town and ZIP layers (outlines already published), many
   more measures than today's 8 county ones, and the atlas's two-place comparison
   replaced by a hand-off to the compare page. The atlas's ranked table stays, renamed as
   a ranking.
2. **Start a "Visual stories" section with three pieces:**
   - *What goes with pricier towns*: each trait's home-value premium against similar
     towns;
   - *The price ladder*: every town's starter, typical and sale price, sorted;
   - *Most and least expensive in each county*: towns and ZIPs.
3. **A commute finder tool:** towns by commute to NYC, Philadelphia or NJ job centres,
   and nearness to a train.

**Possible, not approved:**

- **Tools:** an affordable-housing eligibility checker; a mortgage reality check
  (lending, denial reasons, FHA limits); a tax appeal helper.
- **Atlas:** two-measure maps (such as home value against income); a transit layer; a
  time slider of home values since 2000.
- **Stories:** who's moving in; where the workday goes; whether New Jersey is building;
  what the housing is; the true monthly cost; same house, different tax bill; the
  mortgage market; water you can check; whether today is unusual; how data gets
  rewritten.

**Gated:**

- **A price heat map per property, and distance to a station per house:** need parcel
  locations (the state's shapes are behind bot protection; NJOGIS's address points need
  their terms checked) and the Daniel's Law read. These are the house-level atlas note.
- **National rankings** ("richest counties and ZIPs in the US", the priciest ZIP per
  state): Zillow's national files are already downloaded, but incomes need a national
  Census pull, and the whole idea goes beyond New Jersey and the Northeast plan. A scope
  decision for the owner.

**No tool is to be removed.**

### Visual stories as a curated library — 2026-10-23

**Status:** Approved direction for an experimental frontend pass.

Explore a streaming-inspired story index with themed horizontal rails, a small
editorial selection and story-specific visual covers. Preserve an accessible
all-stories view and the analytical depth inside each story. Refine the actual
stories index before redesigning its homepage preview. No autoplay rail movement;
editorial picks are curated selections, not popularity claims.

### Homepage story sampler — 2026-10-23

**Status:** Approved direction for the experimental frontend pass.

Replace the full-catalogue screenshot with three curated, directly linked previews
using the restored library cards: The Wawa line, Twin towns, and The flood claims
calendar. Keep the current placement after the national backdrop and before Tools,
label the New Jersey scope, and provide a separate link to the full collection.
Show three cards on desktop and a native horizontal strip on mobile, without
autoplay, rotation, extra tagline or carousel buttons.

---

## Professional-practice review (Claude and two Codex runs, via the owner)

**Status:** Feedback — not approved for implementation
**Recorded:** 2026-10-23

The owner asked Claude and Codex (two runs, "6.1 sol") what a housing professional would
consider that the project hasn't. Claude checked every claim against the repository.
Points the code already handles are marked as such. Outside citations (the NJ assessor's
handbook, Zillow's rent-versus-buy method, the CFPB, CNT's H+T Index) have not been
checked.

### Where all three reviews agree

- **Check the likely sale value against real sales.** The property page divides a
  home's assessment by the town's Director's Ratio (`impliedValue`,
  `web/lib/parcels.ts`) and uses the result to price the monthly cost of owning, which
  is also passed to the decision guide. Nothing measures how close that estimate comes
  to the home's later sale price, or for which homes it misses: older assessments,
  condos, price bands, renovated homes. The same per-sale comparison would also test how
  fair assessments are, using the assessors' standard measures (IAAO dispersion and
  regressivity tests). One study could answer both, from SR1A and MOD-IV, with no new
  source.
- **Watch real readers and a practitioner use the site.** There is extensive software
  and model evaluation, but no record of people using the product or of a housing
  professional reviewing whole answers. Both Codex runs suggested giving renters,
  buyers, a housing counselor, an appraiser or a planner concrete tasks, then asking
  what they concluded. The thing to look for is a confident misreading: taking a town's
  flood share as a fact about one property, or an affordability result as mortgage
  eligibility.

### Raised by one or two reviews

- **Inflation.** Every change figure is nominal, including FHFA's history back to 1975.
  Each ACS 5-year income is in the dollars of its final year, so comparing incomes
  across editions mixes dollar years. BLS CPI-U could supply real figures, or the pages
  could at least say the figures are nominal. *(Claude)*
- **Fair housing.** "Somewhere like here, but cheaper" matches on households with
  children, and family status is protected under the Fair Housing Act. School and crime
  figures on the decision guide are the other area where steering is a concern. Fair
  lending was decided deliberately (#325); steering has not been considered. *(Claude;
  Codex flagged scrutiny of recommendation wording)*
- **Affordability benchmark versus a household's real room.** `/afford` counts a place
  within reach at 30% of gross income. The decision guide warns that lenders, savings
  and debts change the answer, but `/afford` has no such warning, and no page takes
  spending, debts or household size as input. Suggested first step: make the
  distinction clearer before building any new calculator. *(both Codex runs)*
- **What the cheaper-place matching assumes.** The four measures and fixed thresholds
  have no sensitivity test. The commute rule is the average for the town's residents,
  not travel to the reader's own job. A rail stop nearby says nothing about how often
  trains run; that question already waits on the NJ TRANSIT GTFS decision in TODO.
  Fares, tolls and car costs aren't modelled. HUD's Location Affordability Index was
  dropped in M45 for its 2012–2016 data; CNT's H+T Index hasn't been looked at. *(both
  Codex runs)*
- **Comparable homes and households.** The rent section already says the home's size
  isn't public. Still, it puts all renters' ACS rents, long-time tenants included,
  beside the cost of buying this home, under the heading "Renting nearby instead". The
  sales-composition caveat exists, but no page warns that a rising median income can
  mean different people moved in, or that a typical price is not a home for sale at
  that price. *(both Codex runs)*
- **A review standard for stories.** "Descriptive, not causal" is already a rule
  (#429). There is no written check of whether a pattern survives another time window
  or base, whether it reflects which places have data, or whether it is big enough to
  matter. *(first Codex run)*
- **Smaller items.** Housing supply against household growth, which `relationships.py`
  deliberately doesn't call a shortage. Local rent-control ordinances, for which there
  is no statewide source. QCEW wages as fresher income for the Milestone 53 nowcasts.
  The rent-versus-buy break-even from the October 3 review, never decided. Short-term
  rentals at the Shore, where nearly all the data is paid. *(Claude)*

### Suggested order (the reviews' view, not a decision)

All three put validating the property estimate first and the reader-and-practitioner
round second. Claude would put inflation adjustment and the fair-housing review next.

Do not implement yet.

### Homepage tool previews and compact national figures — 2026-10-24

**Status:** Approved scope for an exploratory frontend branch.

Explore screenshot-led homepage tool cards using content-only captures of the actual
interfaces, with light/dark variants, live text labels and subtle existing tool accents.
Remove the “The national backdrop” heading and shrink the metric cards while retaining
their luminous trend treatment, values, dates, sources and caveats. Keep the search/map,
Visual stories and overall section order unchanged. This does not approve a wider redesign.

### Single Visual stories gateway — 2026-10-24

**Status:** Approved scope for the experimental homepage branch.

Replace the homepage story previews with one collection-level card. Use minimal
typography, the actual story count and a unified composition of real chart fragments
to suggest the collection's breadth. Keep the whole card linked to the library, with
no tagline, separate outer heading, automatic story rotation or autoplay. Keep the
Tools rail and national figures unchanged. This supersedes the earlier homepage sampler.

### AI reading for the national scoreboard — 2026-10-24

**Status:** Possible direction. To be decided later; do not implement yet.

Consider a model-written reading of the home page's US market strip, like the county
readings, to put the national figures in clearer plain English than a rule-written
summary can.

Open questions recorded when it was raised:

- **Refusal rate is unmeasured.** County readings run 0–33% refused by the first model per
  run (none withheld). National commentary may be refused more: it invites forecasts
  ("rates are likely to ease") and causes ("high rates are why builders pulled back"),
  and eight figures meet a three-figures-per-answer limit. A national evaluation run
  would measure it; the pipeline cannot build a national packet yet.
- **Cost is small.** County readings cost about $0.0009 each (GPT-6 Luna, flex). A weekly
  national reading would cost roughly $0.05 a year, under $0.50 with heavy revisions.
  The real cost is a national packet, its own evaluation cases and a weekly regeneration.
- **Terms.** Freddie Mac forbids "alteration" of its content; whether a sentence about
  the rate counts needs the owner's reading.

---

## Place-page information hierarchy

**Status:** Decided — market-first layout approved for every county, town and ZIP page
(owner, 2026-10-28), and adapted for the New Jersey page (2026-10-29); ARCHITECTURE
#451–#452. Reader testing below has not been done.
**Recorded:** 2026-10-27

This came from outside design advice, reviewed in conversation and again by Codex. The
dissatisfaction with the place pages is real. The diagnosis and the remedy are
hypotheses.

The idea is that repeated visual redesigns may not be what's missing. The place pages
may lack a settled order of importance, and polish keeps standing in for that decision.

### Open question: what should a place page lead with?

Place pages currently bring costs forward (ARCHITECTURE #448, 2026-10-26). That change
was made without a reader study. Meanwhile the header's market summary sits inside a
collapsed "Market context and figures" disclosure.

Candidate hypothesis: place pages could lead with a concise picture of the local
housing market, with prices and rents prominent, followed by household cost and a clear
route into the affordability tools. Test whether this helps visitors understand the
place while keeping common cost questions easy to answer.

This is about the place page's opening, not the whole platform's positioning.
`SPEC.md` already centers understanding housing markets and includes comparison and
affordability. Parts of the current cost-first approach may turn out to deserve to
stay.

### Possible approach

- Leave the homepage as it is. It's in a good place.
- For the length of this exploration, prefer holding off on major changes to Budget
  Explorer, Compare and Atlas. Small fixes are fine.
- Rank visitor questions before choosing facts. Examples: "What do homes and rentals
  typically cost?", "How does that compare with nearby places?", "What has changed?",
  "What kind of housing is here?" Then pick the smallest set of facts that answers
  them.
- Aim to answer those questions in the first view and a short scroll, without opening
  disclosures. Avoid a fixed above-the-fold count, which could crowd mobile.
- Disclosures: keep primary findings visible, along with the qualifications needed to
  read them correctly (date, comparison group, margin, asking vs. existing-tenant
  rent). Use disclosures for supporting detail, extended methodology and additional
  measures. A finding can be a clearly labeled number or a small chart.
- Start with one town (e.g. Princeton). Later, check the result against a contrasting
  town with different housing or thinner data.
- Keep existing data, calculations and capabilities. Order, grouping and visibility are
  free to change.
- If a hierarchy works, consider adapting it for county and state pages, which may
  answer different questions.
- Let specialized tools keep their own layouts. Consistency would come from shared
  design language, not identical structure.

### Reader testing

- Test the current page first, then the candidate, using the same concrete tasks.
- Success means people find the answer, read it correctly, and understand its limits.
  Watch for confident misreadings, as the earlier reader-testing note warns.

### Also noted

There are many stylesheets with overlapping names. That justifies checking how styles
interact, but the count alone doesn't show that the design lacks a system.

Do not implement yet.

---

## Place-linked visual stories

**Status:** Extended — local story cards on every county, town and ZIP page (owner,
2026-10-28; ARCHITECTURE #451), and on the New Jersey page (#452)
**Recorded:** 2026-10-27

Explore turning place-page exhibits into place-aware stories, reusing existing stories
where their questions align. Place pages could show a selected-view screenshot and a
concise local finding linking into that story. Preserve geography, dates, coverage,
sources and practical checks.

The owner approved a local pilot covering one market topic, commute and water on
Princeton. This does not approve migrating every component or rolling out to all places.

### Social export for visual stories

**Status:** Exploratory

Explore a way to export visual story pages for sharing on social media, as part of getting
real users to the site.

Consider:

- Posting stories to r/dataisbeautiful, which needs a Reddit account and a review of its
  current rules.
- Which formats and sizes an export would need.

Do not implement yet.

**Update 2026-11-03 (discussion):** what an export would capture.

- **Leaning toward:** title + takeaway + chart + a one-line source credit + the site
  address. The intro is left out: it is written for a reader already on the page and is too
  long to read in a feed. Chart-only loses meaning and credit once a repost strips the
  caption; a takeaway-only text card has no evidence behind it, so at most a second image.
- **Formats:** 1080×1350 portrait as the likely main export; 1200×630 landscape for link
  previews.
- **Decided:** build the 1200×630 link-preview image for each story first, since it needs no
  button and shows wherever a story's URL is pasted.
- **Open:** whether Zillow's terms allow its figures to travel as images off the site
  (OpenStreetMap's licence asks only for credit); how stories whose chart does not fit a
  frame export (the Wawa line's two charts side by side, the true monthly cost's long
  table), probably with a per-story export view; light by default, dark as an option.
- The export button itself is still not approved.

**Update 2026-11-03 (decided):** the export is a 1080×1350 (4:5) portrait image: title and
takeaway on top, the story's first chart filling the middle and fading out where it is cut,
the credit line and the story's address at the foot, on plain white. 4:5 is the tallest
shape feeds show uncropped, and most of the charts are tall. The 1200×630 card stays for
link previews only. The owner approved building the export button the same day.

**Update 2026-11-03 (answered):** Zillow's terms allow its figures on shared images, as
ARCHITECTURE #272 already read them: section 4C lets derived work travel if Zillow is cited
"on every page where it appears", including "Data Provided by Zillow Group", and the site
stays non-commercial (#323). Every image built from Zillow data now carries that wording in
its credit line. The other open point is settled too: a chart taller than the frame fades
out, a map shrinks to fit whole, and stories that show no chart until a town is picked get
no image.

---

## Data Explorer

**Status:** Exploratory — not approved for implementation
**Recorded:** 2026-10-30

Explore a dedicated Data Explorer showing how the data is organized, where it comes from,
how it's transformed and how datasets relate, kept separate from the reader-facing pages.

Possible areas:

- **Catalog:** a schema explorer and an interactive data dictionary, probably connected to
  the popup definitions.
- **Lineage:** interactive data lineage.
- **Quality:** data profiling.
- **Architecture:** a warehouse relationship diagram and an ERD.

Do not implement yet.

---

## Decision: build the Data Explorer

**Status:** Approved direction — Milestone 59
**Recorded:** 2026-10-30

The owner promoted *Data Explorer* to Milestone 59, ahead of clearing TODO and the open
notes. Metadata and aggregates only, generated at publish time, linked from the footer
rather than the main navigation.

## Automated posting to Bluesky

**Status:** Exploratory — not approved for implementation

**Recorded:** 2026-11-04

The site could post to its Bluesky account (`@housing.jasonli.app`) through Bluesky's
API, using an app password. Not now: hand-written posts and replies build the first
audience, and there aren't yet enough new stories to need automation.

Possible triggers, if it's explored later:

- A new story going live, with its share image and takeaway.
- A monthly data refresh, with one headline change.
- The Friday build, with one notable change each week.

Considerations:

- Accounts that are clearly automated tend to get less engagement.
- A script posting a wrong or misleading figure while nobody is watching is the main
  risk. A safer first step would be a script that drafts each post with its image for
  the owner to approve.
- Bluesky's Automation label should be turned on only if the account becomes mainly
  automated.

Revisit once regular posting shows which kinds of posts get traction.

## Social media lineup

**Status:** Approved direction for the posting plan; the considerations below are not
approved

**Recorded:** 2026-11-04

The goal of posting to social media is both to market the site and to put its data
visualisations in front of people. The owner settled this lineup:

| Platform | Role | What gets posted | Status |
|----------|------|------------------|--------|
| Bluesky (`@housing.jasonli.app`) | Main account | Every story, with links, plus replies and conversation | Account live 2026-11-04 |
| X | Secondary | Every story as its share image and a short summary, no link; the site's address is in the bio and on the image | Account not yet made |
| Reddit | Selected stories | Strong fits only, under each subreddit's rules; r/newjersey first (the Wawa line), then r/dataisbeautiful | Deferred until a separate account exists |

Reasons:

- Bluesky's handle is the site's own domain. It has no karma or account-age gates, and
  it doesn't penalise links.
- Journalists on Bluesky are more active than those on X (2025 surveys), though X still
  has far more accounts and sends far more traffic in total.
- X shows posts with links to fewer people, so posts there carry only the share image,
  which already shows the site's address.
- Reddit has the biggest possible payoff and costs the most time: about 1–2 hours
  answering questions on the day of a post. A new account needs a week or two of
  genuine comments before posting.
- At a few stories a month, all three are manageable. If one has to go, X goes first.

**Update (owner, 2026-11-05): X becomes the main account.**

| Platform | Role | What gets posted | Status |
|----------|------|------------------|--------|
| X (`@HousingIntelHQ`) | Main account | Every story as its share image and a short summary, no link in the post; the site's address is in the bio and on the image | Account live 2026-11-05 |
| Bluesky (`@housing.jasonli.app`) | Secondary | The same post, with the link and hashtags | Account live 2026-11-04 |
| Reddit | Unchanged | | Deferred |

- Reason: X has the larger audience, and the share images carry the site's address, so
  posting without links costs less than first thought.
- Trade-off accepted: X sends less traffic per post, because there's no link in the post
  itself.
- The account is a Creator professional account, category Media & News. Its bio reads
  "Housing data, made readable."
- Schedule: one story a week, Fridays at 9 AM Eastern. The first is the Starbucks index
  on 2026-11-06, with the caveat as a reply in the same thread.
- "If one has to go, X goes first" no longer applies. Which platform to drop, if any, is
  now undecided.

Considerations raised, not decided:

- An RSS feed of new stories, generated at build time, as a channel the site owns.
- ~~Platform tags on links (`?utm_source=bluesky`)~~ — decided against (owner,
  2026-11-05). The site has no analytics: its privacy text promises "no accounts,
  cookies, analytics, advertising or third-party trackers", so nothing would read the
  tags, and adding analytics to read them would break that promise. Each platform's own
  post statistics stand in for now.
- A newsletter, later.
- Getting stories in front of local reporters (NJ.com, NJ Spotlight). This is separate
  from data-source outreach.
- Automated posting, covered in its own note, *Automated posting to Bluesky*.

## Product shape: a funnel on a data foundation

**Status:** Exploratory: an outside review generated with Fable 5.2, which the owner
pasted on 2026-11-10. These are suggestions, not decisions, and nothing is approved for
implementation.

A suggested way to frame the site and what to work on next.

1. **The three pillars as a funnel, not siblings.** Discover (stories), then understand
   (places), then investigate (tools). The hand-offs between them would be the product:
   - each story links to the places it names and to the tool view behind its chart;
   - each place page shows the stories that feature it.
2. **The data library as the foundation, not a fourth pillar.** Much of it already exists
   internally: the source register, the completeness check, the stories register and
   the measured-vs-modelled rule. A suggested order:
   - first, a public catalogue and methodology page, plus "download this chart's data"
     and a citation on every chart;
   - next, bulk downloads (CSV/Parquet) and lineage;
   - last, and only if people ask for it, a public API, which means committing to
     versioning, uptime and support;
   - before any of these, a check of each source's terms for redistribution. Zillow's
     are the obvious risk.
3. **A primary audience.** Movers and buyers, journalists and researchers, and local
   officials and advocates want different things. One possible reason the tools take
   long to refine is that "investigate" has no named investigator. The idea is to choose
   one audience and serve the others incidentally.
4. **Fewer, deeper tools.** Each tool would answer one question that fits in a sentence,
   with the rest merged or cut. Stories could act as prototypes: one that keeps
   prompting "what about my town?" points to the next tool.
5. **Stories that are cheap to maintain.**
   - Prefer stories that regenerate when the data refreshes over one-offs that go
     stale.
   - Pruning, like dropping Twin towns, is healthy.
   - Stories are the distribution channel and place pages are the search long tail, so
     investment could follow those roles.
6. **Measure before the next big direction.** Suggested: privacy-friendly analytics,
   on-site search logs, a feedback link and five conversations with real users. The
   concern is that direction is currently set by what is interesting to build.
7. **Make trust visible.** Sources, as-of dates and measured-vs-modelled labels on every
   page are what Zillow doesn't show, and could be the site's differentiator.
8. **Depth before breadth.** Hold off on other states until the New Jersey loop works end
   to end and refreshes are close to automatic. One flagship topic specific to New
   Jersey could give the site an identity a generic dashboard lacks.

**The review's pick for one short-term move:** the cross-linking in point 1, plus the
catalogue and downloads in point 2. Both mostly expose work already done.

**Conflicts and overlaps with existing decisions** (noted, not resolved):

- **Point 6 and the privacy text.** Point 6 conflicts with the privacy text's promise of
  "no accounts, cookies, analytics, advertising or third-party trackers". On 2026-11-05
  the owner decided against link tags for that reason. Search logs and analytics would
  need that promise revisited.
- **Point 2 and existing work.** Point 2 overlaps the Data Explorer (Milestone 59) and
  the existing source pages.
- **Point 8 and the second state.** Point 8 is close to ROADMAP's current position: the
  second state is on hold until TODO and the open Director Notes are cleared.

## Buyer's guide as a briefing

**Status:** Possible direction (owner, 2026-11-11). Not approved for implementation. A
local mock exists at `/guide/briefing` to judge it by feel; the Buyer's guide itself is
unchanged.

The Buyer's guide causes decision fatigue: it shows the depth of what Housing
Intelligence tracks and leaves the reader to weigh it. A checklist does not fix that.

The idea is to brief a prospective buyer the way advisors brief an executive or a
president: the site does the sorting and the reader takes in a complete, predictable
presentation. The model is a long but comprehensive slideshow, like a college lecture.

- One input: a town. No other choices before the briefing starts.
- A fixed deck: the same slides in the same order for every town, so briefings are
  comparable.
- The bottom line comes first, and detail follows.
- Every slide has the same anatomy: a headline finding, one chart, the town's standing
  against New Jersey, and why it matters to a buyer.
- Unusual findings get emphasis; typical ones get a line.
- Personal numbers are optional, and come at the end.

**Open questions**

- How far the "advisor" voice goes, given the site's practice of figures and next steps
  rather than verdicts.
- How the briefing differs from place pages: those are for exploring, while the briefing
  is linear, complete and tells you what to notice.

## Decision: the briefing replaces the Buyer's guide

**Status:** Approved direction (owner, 2026-11-11). Decides "Buyer's guide as a briefing"
above: the briefing is now the Buyer's guide at `/guide`, and the calculator moved to
`/guide/numbers`. Recorded in ARCHITECTURE #498. The open question on the advisor voice
is settled for now at standing and things to check, never a verdict.

## Decision: social accounts are X and Bluesky only

**Status:** Approved direction (owner, 2026-11-12). Changes "Social media lineup" above.

The site posts only on X (`@HousingIntelHQ`) and Bluesky (`@housing.jasonli.app`) for
now. Reddit is dropped from the plan, including r/newjersey and r/dataisbeautiful, and
the separate Reddit account isn't needed.

- The weekly Friday 9 AM ET schedule doesn't change.
- Switching to `housingintelligence.app` no longer has a deadline. It can happen
  whenever it suits.
- This could be revisited later. It isn't ruled out for good.

## Visual stories beyond housing prices

**Status:** Exploratory (owner, 2026-11-13).

Consider widening visual stories to anything a person living in a place, or planning to,
might want to know, not only home prices. Many recent stories already go beyond prices:
the Wawa line, the pizza bagel line, dark skies, flood claims.

**Possible topics**

- Schools, crime, noise, air quality and broadband.
- Commutes and transit, possibly tied to the distance-to-the-train-station idea.
- Town budgets and what local services cost.
- Political and civic data: possibly election maps, for example with population density
  shown as height in 3D.

**Open questions**

- **Audience.** The spec (2026-11-12) names people who study places as the audience. Do
  stories keep that audience, or may they reach a wider one than the tools?
- **Politics.** Whether to cover it at all, and on what terms. The site's credibility rests
  on neutral, sourced figures. Ideas raised, not decided:
  - results only, with no commentary;
  - turnout and change over time alongside who won;
  - civic facts before party results;
  - both parties shown the same way.
- **Data.** Whether new topics must come from data the site holds, so that they carry over
  to a second state.

**New chart forms**

Open the door to more unusual charts, including 3D and animated ones. Ideas raised for
when they fit, not decided:

- Animation for change over time.
- 3D only where height is a real measure (density, building heights).
- A flat or table view and a one-sentence finding beside every 3D or animated chart.
- Reduced motion respected, a static share image, and the accessibility check still
  passing.
- Short video clips for X and Bluesky.

**Possible first steps** (not approved)

1. A 3D population-density spike map of New Jersey, with nothing political in it, to test
   the technology, phone performance and share images.
2. An animated version of an existing story, such as when the town was built.
3. Elections only after the political rules are decided.

Do not implement yet.

## Decision: two stories a week

**Status:** Approved direction (owner, 2026-11-21). Changes "Social media lineup" and
"Decision: social accounts are X and Bluesky only" above.

Post two stories a week on X and Bluesky, Mondays and Fridays at 9 AM Eastern, instead of
one on Fridays.

- Mondays start on 2026-11-23. The remaining posting order keeps its sequence and moves
  onto the new days.
- The holiday weeks stay free: 2026-12-25, 2026-12-28, 2027-01-01 and 2027-01-04.
- At this pace the reviewed stories run out after 2026-12-11. Which stories are reviewed
  next, and whether to slow down if reviews fall behind, is undecided.

## Tooling worth trying

**Status:** Exploratory (owner, 2026-12-01)

These came out of a review of Claude Code plugins and open-source database tools. The
approved items went to TODO, under "Checks and agent guardrails". Nothing below is
approved, and some may not be worth adopting.

**Database and SQL**

- **SQLFluff with the dbt templater**, to make the SQL consistent across the 91 dbt
  models and the validation gate. Its first run would likely flag many existing issues.
- **dbt-utils or dbt-expectations**, for broader dbt tests. Today there is one `unique`
  test, and range checks use a hand-written macro.
- **dbt-project-evaluator**, to flag structural problems in the dbt models.
- **tbls**, to generate the warehouse schema docs from the live database and check them
  for drift. That could replace or supplement ARCHITECTURE's hand-written "Warehouse
  Schema" section.
- **`pg_stat_statements`**, only if loads slow down as more states are added.
- **Harlequin**, a terminal SQL tool for the owner's own querying of DuckDB and Postgres.

**Claude Code**

- **A read-only Postgres MCP server**, such as Postgres MCP Pro in restricted mode, using
  the read-only role from TODO.
- **Project skills for recurring workflows:** `new-source` (adapter through runbook
  entry) and `new-migration` (revision, `alembic check`, then a trial on a scratch
  database). Others could follow, such as the Friday refresh and check-live triage.
- **Plugins:** `pyright-lsp` and `typescript-lsp` for code navigation, `duckdb-skills`
  for querying the Parquet files, and `context7` for current library docs.
- **The dataink `visualization-review` skill**, already available, for a chart-quality
  pass over the stories.

**Considered and probably not**

- Great Expectations or Soda, which would duplicate the validation gate (ARCHITECTURE
  #15); pgBackRest; SQLMesh.
- `superpowers`, `feature-dev` and similar workflow plugins, which would compete with
  `project-architect`.

Do not implement yet.

## Tableau and Power BI portfolio pieces: a nowcast lab

**Status:** Exploratory (owner, 2026-12-05)

A possible pair of portfolio pieces built from the platform's public data, outside the
website. A Tableau prototype exists on `experiment/tableau-prototype`: "What New Jersey
homes actually sell for", with a town map, trend, budget and assessment-gap views from
SR1A deeds. A Power BI piece might take a more experimental direction than repeating it:
**can the platform's lagging measures be estimated for now, or a little ahead?**

**Possible experiments**

- **Deeds still being recorded.** The Tableau feed marks its last three months as still
  filling. Estimate where they will end up from how earlier months filled in, the
  reporting-delay ("chain-ladder") method insurers and epidemiologists use. Every deed
  carries a sale date and a recording date, so what was known on any past date can be
  rebuilt exactly. That makes it the easiest of the three to test honestly, and possibly
  the place to start.
- **Income now rather than two years ago.** Bring the last Census income forward with
  QCEW wage growth (a bridge regression). Pull small towns toward their county, as
  Census's own SAIPE does (Fay–Herriot). Score each estimate against the Census release
  that later replaces it.
- **Next year's median sale price.** Baselines of no change and a straight line, then
  exponential smoothing (Power BI's built-in forecast, itself worth testing), ARIMA, and
  a pooled model across towns with momentum and drift back toward the county's trend.
  Machine learning only as a challenger: computing power is not the limit, short history
  is.

**How each would be judged**

- Tested on past dates using only the figures known then, with average error and whether
  the uncertainty ranges held as often as they claim.
- Withheld wherever no model beats the baseline.
- Estimates labelled and shaded apart from observed figures. Never ranked.

**Why Power BI.** It plays to Power BI's strengths: a data model, measures written in
DAX, an "as of" date control and drill-down into where the estimates fail. Tableau would
stay the public explorer. The models themselves would run in Python beside the pipeline.
Power BI Desktop runs on Windows only; a possible setup is VMware Fusion with Windows 11
for Arm on the M3 Pro MacBook.

**Constraints if published.** Only redistributable sources, the same rule the Tableau
export enforces: no Zillow or Freddie Mac. A mortgage rate, if needed, would be an input
the viewer sets rather than data.

**Relationship to the roadmap.** This overlaps Milestone 53 (selected nowcasts) and
Milestone 55 (affordability forecasting), and SPEC principle 11. It is not either
milestone. Results from an experiment might inform them, but putting nowcasts or
forecasts on the website stays a separate decision.

Do not implement yet.

## One national AI reading on the home page, with a switch

**Status:** Possible direction (owner, 2026-12-13). Perhaps after Milestone 65.

Instead of a reading for each county or state, consider one AI reading of the national
housing market on the home page.

- **Switch:** while the reading is current, it shows by default, with a switch to the
  structured summary already on the home page ("A typical 30-year mortgage rate is …"),
  much like the briefing and full-page switch on place pages. When it is stale, the
  switch goes away and the structured summary shows on its own.
- **More measures:** the reading may need more national figures than the current 14 to
  give a fuller picture, for example inventory, sales volume or an affordability
  measure.
- **Keeping it current:** the national figures move weekly, so a reading written by hand
  would show for about a week, then fall back to the summary. Keeping it showing would
  mean rewriting it automatically in the Friday refresh, with the existing number checks.
  That reverses "nothing regenerates on its own" for this one reading. Not decided.
- **Cost:** about a cent or two a week. The main cost is upkeep, not the model.

**Context.** All 21 New Jersey county readings date from a single run on 2026-10-22 and
have been stale and hidden since; the Friday refresh never ran `hip explain`. The owner
wants them left hidden for now. A national reading would also touch PRODUCT.md's open
question of whether the home page leads with search, stories or a market summary.

Do not implement yet.

## State briefings

**Status:** Exploratory (owner, 2026-12-13). Perhaps after Milestone 65, scoped together
with "One national AI reading on the home page, with a switch".

Consider a briefing for each state (New Jersey and Pennsylvania), like the town and county
briefings.

- **What a state is set against:** open.
  - **The US median:** simple, but it gives one comparison, not a standing.
  - **All 50 states:** gives "higher than in X% of states", as towns and counties have.
    This would need state-level figures for every state, not just the two covered today.
    Zillow and Census likely publish these cheaply. Not checked.
- **"Its counties" slide:** possibly, the same idea as a county's "Its towns". It would
  show the state's cheapest and dearest counties, each linked to its briefing, with the
  counties shaded on the title map.
- **Where it lives:** open. It could become the state page's address, with the current
  page one switch away, as with towns and counties. Or it could sit beside the state page.
- **Overlap:** a national reading and state briefings both raise what the site says above
  the county level, and which national figures it needs. Deciding them together may avoid
  loading measures twice.

**Context:** Milestone 65 (merged 2026-12-13) gave every county in both states a briefing,
set against its state's median county. States are the one level left without one.

Do not implement yet.

## Filling data gaps, and saying why a figure is missing

**Status:** Exploratory (owner, 2026-12-14). Not scheduled; would follow the queued work.

A coverage check (2026-12-14) found the biggest gap is Pennsylvania, not missing or broken
data:

- Sources that cover only New Jersey (sale prices, assessments, tax rates, construction)
  reach at most its 564 towns.
- Zillow's home values reach about 1,082 of 3,135 towns, and most untracked towns are in
  Pennsylvania.
- Some data is too thin to publish everywhere: Zillow publishes rents for only 340 towns,
  and mortgage-lending data (HMDA) reaches 1,164 towns, since small towns see too few loans
  in one year.
- The Census withholds results where too few homes were surveyed.

Possible scope, in rough order of value:

- **A reason for every blank**, e.g. "source covers New Jersey only", "the Census withholds
  this, too few homes surveyed", "below Zillow's listing threshold". Most could come from
  what each source already declares it covers, not from a stored row per town and measure.
- **Lending pooled over 3 years** for towns too small for one, with the years shown.
- **Check whether withheld Census figures already fall back to the county's figure** (the
  rule that marks such answers "partial", ARCHITECTURE #329) before building anything.
- **Research Pennsylvania equivalents** for the New Jersey-only sources. Candidates are the
  State Tax Equalization Board's market values for each municipality and DCED's tax rates;
  neither is verified. No free statewide sales file is known.

Open question:

- **Zillow values for towns Zillow doesn't track.** Turning ZIP figures into a town figure
  would make a modelled value (SPEC principle 11). Many Pennsylvania towns share one ZIP, so
  the figure could look more precise than it is, and Zillow's terms may not allow derived
  values. One alternative: show the ZIP's own figure, labelled as the ZIP's.

Not now: modelled small-area estimates, paid deed data (ARCHITECTURE #323), and a weekly
automated fix run.

Do not implement yet.

## Decision: state briefings, then one national reading

**Status:** Approved direction (owner, 2026-12-14 and 2026-12-15). Settles "State
briefings" and "One national AI reading on the home page, with a switch" above.

- **Two milestones, briefings first.** Milestone 72 is state briefings and the figures for
  all 50 states; Milestone 73 is the national reading, reusing them.
- **A state is set against the 50 states** (DC and Puerto Rico left out), which means
  loading state-level figures for every state.
- **The other 48 states are stored as regions marked not covered:** they are compared
  against, but get no pages, search entries or sitemap rows.
- **Where it lives:** the state page's address opens the briefing (`/states/new-jersey`,
  `/states/pennsylvania`); today's state page moves to `/full`, with the same switch as
  towns and counties.
- **The deck keeps the town and county order, with measures every state publishes:**
  title (the state, its counties shaded by price), At a glance, what homes cost (Zillow's
  typical value), property taxes (the Census's median tax paid), flood (federal flood
  insurance claims per 1,000 homes), the homes and the market (year built, days on
  market), Its counties, sources.
- **The national reading is rewritten each Friday** in the refresh, its numbers checked,
  and withheld if a check fails. Still open for Milestone 73: Freddie Mac's terms on
  "alteration" for the mortgage rate, and which extra national measures it needs.
