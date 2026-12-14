import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

import { POLICY_TEXT } from "./site";

const WEB = join(__dirname, "..");
const page = (name: string) => readFileSync(join(WEB, "app", name, "page.tsx"), "utf8");

/** A page's words: what is inside `<main>`, with class names, the names of the elements
 *  that hold the words, and spacing set aside, so a restyle leaves it alone and a changed
 *  sentence does not. Attributes stay: a section's title is one (`PolicySection`, M71). */
export function policyFingerprint(source: string): string {
  const main = source.slice(source.indexOf("<main"), source.lastIndexOf("</main>"));
  const words = main
    .replace(/className=("[^"]*"|\{[^}]*\})/g, "")
    .replace(/<\/?[A-Za-z][\w.]*|\/?>|\{" "\}/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  return createHash("sha256").update(words).digest("hex").slice(0, 16);
}

describe("the policy pages' dates", () => {
  for (const name of ["terms", "privacy"] as const) {
    it(`/${name} carries a date that moved with its words`, () => {
      expect(
        POLICY_TEXT[name].fingerprint,
        `/${name}'s text changed: set POLICY_TEXT.${name} in lib/site.ts to today's date and this fingerprint`,
      ).toBe(policyFingerprint(page(name)));
    });
  }
});

/** Every file that writes to the browser's storage, and the words on /privacy that
 *  disclose what it keeps. A new store fails here until the page says so. */
const STORED: Record<string, string> = {
  "components/ThemeToggle.tsx": "the light or dark theme you picked",
  "lib/household.ts": "your household&rsquo;s size, income, rent and savings",
  "lib/costScenario.ts": "the mortgage assumptions you",
  "components/HousingAtlas.tsx": "which of the housing map&rsquo;s panels you put away",
};

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((entry) => {
    const path = join(dir, entry);
    if (statSync(path).isDirectory()) return files(path);
    return /\.tsx?$/.test(entry) && !/\.test\.tsx?$/.test(entry) ? [path] : [];
  });
}

describe("what the privacy page says is stored", () => {
  const writers = ["app", "components", "lib"]
    .flatMap((dir) => files(join(WEB, dir)))
    .filter((path) => /(localStorage|sessionStorage)\.setItem\(|document\.cookie\s*=|indexedDB\.open\(/.test(readFileSync(path, "utf8")))
    .map((path) => path.slice(WEB.length + 1))
    .sort();

  it("knows every file that writes to the browser", () => {
    expect(writers).toEqual(Object.keys(STORED).sort());
  });

  it("lists each of them", () => {
    const privacy = page("privacy").replace(/\s+/g, " ");
    for (const words of Object.values(STORED)) expect(privacy).toContain(words);
  });
});
