/**
 * The site footer's arrangement of `GET /sources`, and the licence line's wording.
 *
 * Pure, so the grouping is tested rather than eyeballed: the footer is a licence
 * condition (ARCHITECTURE #71), and an institution silently dropped from it is a
 * licence problem, not a layout one.
 */

export type SourceLike = {
  source_id: string;
  name: string;
  publisher: string;
  license: string;
  homepage: string;
  cadence: string;
};

export type Institution<T extends SourceLike> = {
  publisher: string;
  /** The licence every source here shares, or null when they differ. */
  license: string | null;
  sources: T[];
};

/**
 * Sources grouped by publisher, in the order the registry first lists each one.
 *
 * A licence the whole group shares is hoisted to the group, which is where the footer
 * saves its room: most institutions publish everything under one term, and saying it
 * once per dataset was most of the old footer's height.
 */
export function byInstitution<T extends SourceLike>(sources: T[]): Institution<T>[] {
  const groups = new Map<string, T[]>();
  for (const source of sources) {
    groups.set(source.publisher, [...(groups.get(source.publisher) ?? []), source]);
  }
  return [...groups].map(([publisher, members]) => ({
    publisher,
    license: members.every((s) => s.license === members[0].license) ? members[0].license : null,
    sources: members,
  }));
}

/**
 * The name the closed footer gives an institution: the short form its data is known by.
 *
 * Presentation, like the section names in `groups.ts`: the registry's `publisher` is the
 * full name, which the open footer and every report still print, and the closed line has
 * to fit nine of them. A publisher missing here keeps its full name, so a new source is
 * only ever left long, never dropped or mislabelled.
 */
const SHORT_PUBLISHERS: Record<string, string> = {
  "U.S. Census Bureau": "Census Bureau",
  "U.S. Department of Housing and Urban Development": "HUD",
  "Federal Reserve Bank of St. Louis": "St. Louis Fed",
  "Federal Housing Finance Agency": "FHFA",
  "U.S. Bureau of Labor Statistics": "BLS",
  "New Jersey Division of Taxation": "NJ Division of Taxation",
  "NJ Office of Information Technology, Office of GIS (NJOGIS)": "NJOGIS",
  "Internal Revenue Service": "IRS",
};

export function shortPublisher(publisher: string): string {
  return SHORT_PUBLISHERS[publisher] ?? publisher;
}

/**
 * Whether a source's terms forbid commercial use — the line a reader must not miss.
 *
 * Decided by its licence class (Milestone 31), the field the CSV's restriction line and
 * a calculated figure's inherited licence are decided by, so the site and the download
 * cannot disagree about which sources are restricted. The licence wording is read only
 * for a source published without a class.
 */
export function isRestricted(source: { license: string; licence_class?: string | null }): boolean {
  if (source.licence_class) return source.licence_class === "non_commercial";
  return /non-commercial/i.test(source.license);
}

function joinNames(names: string[]): string {
  if (names.length <= 1) return names.join("");
  return `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
}

/**
 * What follows "Not for commercial use:" at the top of every page, or null when no
 * source restricts it. Named from the sources, so a new restricted one is covered
 * without anyone editing a template.
 */
export function licenceLine(names: string[]): string | null {
  if (names.length === 0) return null;
  const pronoun = names.length === 1 ? "it" : "them";
  return `${joinNames(names)}, and every figure derived from ${pronoun}, reports included.`;
}

/** A source's licence class, the terms the site works under (Milestone 31, #269). */
export type TermsClass = "public_domain" | "public_record" | "attribution" | "non_commercial" | "display_only";

/**
 * The classes as /sources names and explains them (Milestone 71), least restrictive first,
 * the order of `LICENCE_ORDER` in `hip.config`. The last two limit what may be done with
 * a figure, which is the line the page leads with.
 */
export const TERMS: { cls: TermsClass; label: string; means: string; limits: boolean }[] = [
  { cls: "public_domain", label: "Public domain", means: "No copyright: a U.S. government work, or released to the public. Free to reuse.", limits: false },
  { cls: "public_record", label: "Public record", means: "A state's open public record. The site publishes its factual figures, credited, and assumes no wider licence.", limits: false },
  { cls: "attribution", label: "Credit required", means: "Free to reuse when the publisher is credited, under the terms linked.", limits: false },
  { cls: "non_commercial", label: "Non-commercial", means: "Free for non-commercial use only, with credit. The reason the site is marked not for commercial use.", limits: true },
  { cls: "display_only", label: "Display only", means: "Shown and credited here, and left out of every download.", limits: true },
];

/** The class a source is shown under: its own, or read from its licence wording. */
export function termsClass(source: { license: string; licence_class?: string | null }): TermsClass {
  const known = TERMS.find((t) => t.cls === source.licence_class);
  if (known) return known.cls;
  return isRestricted(source) ? "non_commercial" : "attribution";
}

/**
 * A publisher's name in /sources' index: its short form, without the bracketed or
 * after-a-semicolon detail the full name carries ("Overture Maps Foundation (Meta, …)").
 * The section below gives the full name.
 */
export function indexName(publisher: string): string {
  return shortPublisher(publisher).split(/ \(|; /)[0];
}

/** An address fragment for a publisher, from its index name. */
export function publisherSlug(publisher: string): string {
  return indexName(publisher).toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}
