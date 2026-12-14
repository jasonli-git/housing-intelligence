import { describe, expect, it } from "vitest";

import { byInstitution, indexName, isRestricted, licenceLine, publisherSlug, shortPublisher, TERMS, termsClass } from "@/lib/sources";

const PD = "Public domain (U.S. Government work)";
const NC = "Free for non-commercial use with attribution";

function source(source_id: string, publisher: string, license = PD) {
  return { source_id, name: source_id, publisher, license, homepage: "https://x", cadence: "annual" };
}

describe("shortPublisher", () => {
  it("gives a known institution the name its data goes by", () => {
    expect(shortPublisher("U.S. Department of Housing and Urban Development")).toBe("HUD");
  });

  it("leaves an unknown institution its full name rather than dropping it", () => {
    expect(shortPublisher("Zillow Research")).toBe("Zillow Research");
    expect(shortPublisher("A New Publisher")).toBe("A New Publisher");
  });
});

describe("byInstitution", () => {
  it("groups by publisher in the order each first appears", () => {
    const groups = byInstitution([
      source("census_acs", "Census"),
      source("hud_fmr", "HUD"),
      source("census_permits", "Census"),
    ]);

    expect(groups.map((g) => g.publisher)).toEqual(["Census", "HUD"]);
    expect(groups[0].sources.map((s) => s.source_id)).toEqual(["census_acs", "census_permits"]);
  });

  it("hoists a licence the whole group shares and leaves a mixed one per source", () => {
    const [shared, mixed] = byInstitution([
      source("zhvi", "Zillow", NC),
      source("zori", "Zillow", NC),
      source("a", "Mixed", PD),
      source("b", "Mixed", NC),
    ]);

    expect(shared.license).toBe(NC);
    expect(mixed.license).toBeNull();
  });

  it("drops no source", () => {
    const all = [source("a", "X"), source("b", "Y"), source("c", "X"), source("d", "Z")];
    expect(byInstitution(all).flatMap((g) => g.sources)).toHaveLength(all.length);
  });
});

describe("isRestricted", () => {
  it("recognises non-commercial terms", () => {
    expect(isRestricted({ license: NC })).toBe(true);
    expect(isRestricted({ license: PD })).toBe(false);
  });

  it("goes by the licence class where a source has one, as the CSV does", () => {
    expect(isRestricted({ license: PD, licence_class: "non_commercial" })).toBe(true);
    expect(isRestricted({ license: NC, licence_class: "public_domain" })).toBe(false);
    expect(isRestricted({ license: PD, licence_class: "display_only" })).toBe(false);
  });
});

describe("licenceLine", () => {
  it("names one restricted source", () => {
    expect(licenceLine(["Zillow Home Value Index"])).toBe(
      "Zillow Home Value Index, and every figure derived from it, reports included.",
    );
  });

  it("names several, joined as prose", () => {
    expect(licenceLine(["A", "B", "C"])).toBe(
      "A, B and C, and every figure derived from them, reports included.",
    );
  });

  it("is absent when nothing is restricted", () => {
    expect(licenceLine([])).toBeNull();
  });
});

describe("the /sources terms and index (Milestone 71)", () => {
  it("takes a source's class, or reads one from its licence wording", () => {
    expect(termsClass({ license: "x", licence_class: "display_only" })).toBe("display_only");
    expect(termsClass({ license: "Free for non-commercial use with attribution" })).toBe("non_commercial");
    expect(termsClass({ license: "CC BY 4.0", licence_class: null })).toBe("attribution");
  });

  it("names the classes least restrictive first, and only the last two limit use", () => {
    expect(TERMS.map((t) => t.cls)).toEqual(["public_domain", "public_record", "attribution", "non_commercial", "display_only"]);
    expect(TERMS.filter((t) => t.limits).map((t) => t.cls)).toEqual(["non_commercial", "display_only"]);
  });

  it("shortens a publisher for the index and makes it an address", () => {
    expect(indexName("Overture Maps Foundation (Meta, Microsoft, Foursquare, BrightQuery and others)")).toBe("Overture Maps Foundation");
    expect(indexName("New Jersey Geological Survey (Bulletin 67, 1969); scan by the New Jersey State Library")).toBe("New Jersey Geological Survey");
    expect(indexName("U.S. Census Bureau")).toBe("Census Bureau");
    expect(publisherSlug("U.S. Department of Energy / National Renewable Energy Laboratory")).toBe("u-s-department-of-energy-national-renewable-energy-laboratory");
  });
});
