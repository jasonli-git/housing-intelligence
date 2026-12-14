import { describe, expect, it } from "vitest";

import { PLATFORM_SOURCE_ID, publicSources } from "./publicSources";

describe("publicSources", () => {
  it("leaves out the platform's own computed figures, so the home page counts what /sources lists", () => {
    const list = [{ source_id: "bls" }, { source_id: PLATFORM_SOURCE_ID }, { source_id: "fhfa" }];
    expect(publicSources(list).map((s) => s.source_id)).toEqual(["bls", "fhfa"]);
  });
});
