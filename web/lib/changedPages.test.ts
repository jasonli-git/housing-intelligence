import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
// @ts-expect-error a plain script module, without types
import { changedPages, imports, plan } from "../scripts/lib/changedPages.mjs";

let root: string;

function put(files: Record<string, string>) {
  for (const [name, source] of Object.entries(files)) {
    mkdirSync(dirname(join(root, name)), { recursive: true });
    writeFileSync(join(root, name), source);
  }
}

beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), "changed-pages-"));
  put({
    "app/layout.tsx": 'import "./globals.css";\nimport { Masthead } from "@/components/Masthead";',
    "app/globals.css": "",
    "app/page.tsx": 'import { money } from "@/lib/format";',
    "app/tax/page.tsx": 'import {\n  Panel,\n} from "../../components/Panel";\nimport type { Shape } from "@/lib/shape";',
    "app/[state]/[place]/page.tsx": 'const Map = () => import("@/components/Map");',
    "components/Masthead.tsx": "",
    "components/Panel.tsx": 'import styles from "./panel.module.css";\nexport { money } from "@/lib/format";',
    "components/panel.module.css": "",
    "components/Map.tsx": "",
    "lib/format.ts": "",
    "lib/shape.ts": "",
  });
});

afterEach(() => rmSync(root, { recursive: true, force: true }));

describe("changedPages", () => {
  it("finds a page through what it imports, however deep", () => {
    expect(changedPages(root, ["components/panel.module.css"]).affected).toEqual(["/tax"]);
    expect(changedPages(root, ["lib/format.ts"]).affected).toEqual(["/", "/tax"]);
  });

  it("checks example places for a place page, and follows a lazy import", () => {
    expect(changedPages(root, ["components/Map.tsx"]).affected).toEqual(["/nj/mercer-county", "/nj/princeton", "/nj/zip-08540"]);
  });

  it("counts the layout's imports on every page", () => {
    expect(changedPages(root, ["components/Masthead.tsx"]).affected).toHaveLength(5);
  });

  it("names a file no page renders, a type among them", () => {
    expect(changedPages(root, ["lib/shape.ts", "lib/gone.ts"])).toEqual({ affected: [], own: [], unused: ["lib/shape.ts", "lib/gone.ts"] });
  });

  it("reads every form of import but a type's", () => {
    const source = 'import a from "./a";\nimport "./b.css";\nimport type { C } from "./c";\nexport * from "./d";\nawait import("./e");\n@import url("./f.css");';
    expect(imports(source)).toEqual(["./a", "./b.css", "./d", "./e", "./f.css"]);
  });
});

describe("plan", () => {
  const deployed = { terms: ["/", "/tax"], accessibility: ["/", "/afford"] };
  const found = { affected: ["/", "/tax", "/terms", "/guide"], own: ["/terms"] };

  it("checks every affected page within the limit, and blocks on the glossary only where a deploy does", () => {
    expect(plan(found, deployed, 4)).toEqual({
      glossary: ["/", "/tax"],
      glossaryOnlyReported: ["/terms", "/guide"],
      accessibility: ["/", "/tax", "/terms", "/guide"],
      left: [],
    });
  });

  it("over the limit, checks the pages changed themselves and the deploy's, and names the rest", () => {
    expect(plan(found, deployed, 3)).toEqual({
      glossary: ["/", "/tax"],
      glossaryOnlyReported: ["/terms"],
      accessibility: ["/terms", "/", "/afford"],
      left: ["/guide"],
    });
  });
});
