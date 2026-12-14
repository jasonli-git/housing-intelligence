import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

import { COHORT } from "./SourcesCohort";

describe("the pages about the data", () => {
  it("are named the same in the footer as on the pages themselves (critique FR14, CH13)", () => {
    const footer = readFileSync(join(__dirname, "SourceFooter.tsx"), "utf8");
    for (const page of COHORT) expect(footer).toContain(`<Link href="${page.href}">${page.title}</Link>`);
  });
});
