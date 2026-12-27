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
    "lib/rates.ts": "",
    "app/tax/rates.json/route.ts": 'import { rates } from "@/lib/rates";',
  });
});

afterEach(() => rmSync(root, { recursive: true, force: true }));

const routes = (changed: string[]) => changedPages(root, changed).routes.map((page: { route: string }) => page.route);

describe("changedPages", () => {
  it("finds a page through what it imports, however deep", () => {
    expect(routes(["components/panel.module.css"])).toEqual(["/tax"]);
    expect(routes(["lib/format.ts"])).toEqual(["/", "/tax"]);
  });

  it("follows a lazy import, and the data a page fetches from beside it", () => {
    expect(routes(["components/Map.tsx"])).toEqual(["/[state]/[place]"]);
    expect(routes(["lib/rates.ts"])).toEqual(["/tax"]);
  });

  it("counts the layout's imports and the build's settings on every page", () => {
    expect(routes(["components/Masthead.tsx"])).toHaveLength(3);
    expect(routes(["next.config.mjs"])).toHaveLength(3);
  });

  it("names a file no page renders, a type among them", () => {
    expect(changedPages(root, ["lib/shape.ts", "lib/gone.ts"])).toEqual({ routes: [], unused: ["lib/shape.ts", "lib/gone.ts"] });
  });

  it("reads every form of import but a type's", () => {
    const source = 'import a from "./a";\nimport "./b.css";\nimport type { C } from "./c";\nexport * from "./d";\nawait import("./e");\n@import url("./f.css");';
    expect(imports(source)).toEqual(["./a", "./b.css", "./d", "./e", "./f.css"]);
  });
});

describe("plan", () => {
  const deployed = { terms: ["/", "/tax", "/nj/princeton"], accessibility: ["/", "/afford?income=1", "/nj/absecon"] };
  const page = (route: string, own = false) => ({ route, own });

  it("scans every affected page as the deploy does, and blocks on the glossary only where it does", () => {
    expect(plan([page("/tax"), page("/terms"), page("/[state]/[place]")], deployed, 3)).toEqual({
      glossary: ["/tax", "/nj/princeton"],
      glossaryOnlyReported: ["/terms"],
      accessibility: ["/tax", "/terms", "/nj/absecon"],
      left: [],
    });
  });

  it("scans the atlas with an income too, since the deploy's /afford address opens it", () => {
    expect(plan([page("/atlas")], deployed, 3).accessibility).toEqual(["/atlas", "/afford?income=1"]);
  });

  it("over the limit, checks the pages changed themselves and the deploy's, and names the rest", () => {
    expect(plan([page("/"), page("/tax"), page("/terms", true), page("/guide")], deployed, 3)).toEqual({
      glossary: deployed.terms,
      glossaryOnlyReported: ["/terms"],
      accessibility: ["/terms", ...deployed.accessibility],
      left: ["/tax", "/guide"],
    });
  });
});
